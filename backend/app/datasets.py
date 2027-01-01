"""Bounded, plain-text dataset import with a review bound to the exact upload."""
import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import PurePosixPath
from typing import Annotated, Literal
from uuid import uuid4

from defusedxml import ElementTree
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from openpyxl import Workbook, load_workbook
from pydantic import ValidationError

from .knowledge.api import Workspace
from .knowledge.repository import KnowledgeConflict, KnowledgeRepository
from .knowledge.schemas import Kind, KnowledgeInput
from .knowledge.service import InvalidContribution, KnowledgeService, fingerprint, normalize
from .packs.api import begin_write

router = APIRouter(prefix="/api/languages/{language_id}/datasets", tags=["Dataset import"])
Format = Literal["csv", "xlsx"]
LIMIT = 256 * 1024
EXPANDED = 512 * 1024
ROWS = 150
COLUMNS = 20
HEADERS = ("Native text", "English meaning", "Writing script", "Entry type", "Notes")
SAMPLE = [HEADERS, ("nóru", "tree", "Latin", "vocabulary", "Fictional Meadow"),
          ("ra nóru di", "I see the tree", "Latin", "sentence", "Fictional Meadow")]


@router.get("/template/{format}")
def template(format: Format, workspace: Workspace):
    if format == "csv":
        output = io.StringIO()
        csv.writer(output).writerows(SAMPLE)
        data = output.getvalue().encode("utf-8-sig")
        media = "text/csv"
    else:
        output = io.BytesIO()
        book = Workbook()
        for row in SAMPLE:
            book.active.append(row)
        book.save(output)
        data = output.getvalue()
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(data, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="fictional-meadow.{format}"',
        "Cache-Control": "no-store",
    })


class DatasetError(ValueError):
    pass


def inspect_workbook(data):
    # Inspect every part before asking the workbook library to interpret it.
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        if len(members) > 32 or sum(item.file_size for item in members) > EXPANDED:
            raise DatasetError("The expanded workbook exceeds the size limit.")
        names = set()
        for item in members:
            name = item.filename
            if (name in names or name != item.orig_filename or "\\" in name
                    or PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts
                    or item.flag_bits & 1 or item.compress_type not in (0, 8)
                    or not name.endswith((".xml", ".rels")) or "macro" in name.lower()
                    or "external" in name.lower() or "embedding" in name.lower()):
                raise DatasetError("Use a plain XLSX workbook without macros or embedded files.")
            names.add(name)
            with archive.open(item) as stream:
                raw = stream.read(item.file_size + 1)
            if len(raw) != item.file_size:
                raise DatasetError("Invalid workbook size.")
            root = ElementTree.fromstring(raw, forbid_dtd=True)
            for node in root.iter():
                tag = node.tag.rsplit("}", 1)[-1]
                if (tag in {"f", "formula", "formula1", "formula2", "definedName", "externalLink",
                            "oleObject", "control", "hyperlink"}
                        or "macro" in node.get("ContentType", "").lower()
                        or node.get("TargetMode", "").lower() == "external"):
                    raise DatasetError("Formulas, macros and external links are not allowed.")
                if tag == "row" and int(node.get("r", "0")) > ROWS + 1:
                    raise DatasetError("Use up to 150 data rows.")
                if tag == "c" and not re.fullmatch(r"[A-T][1-9][0-9]{0,2}", node.get("r", "")):
                    raise DatasetError("Use up to 20 columns and 150 data rows.")


def workbook_rows(data):
    inspect_workbook(data)
    book = load_workbook(io.BytesIO(data), read_only=True, keep_links=False)
    try:
        if len(book.sheetnames) != 1 or len(book.worksheets) != 1:
            raise DatasetError("Use a workbook with one worksheet.")
        sheet = book.worksheets[0]
        sheet.reset_dimensions()
        for row in sheet.iter_rows():
            if any(cell.data_type in ("f", "e") for cell in row):
                raise DatasetError("Remove formulas and spreadsheet errors.")
            yield [str(cell.value) if cell.value is not None else "" for cell in row]
    finally:
        book.close()


def read_rows(data: bytes, format: Format):
    try:
        if format == "csv":
            rows = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        else:
            rows = workbook_rows(data)
        result = []
        for row in rows:
            if len(result) > ROWS or len(row) > COLUMNS:
                raise DatasetError("Use up to 150 data rows and 20 columns.")
            if any("\x00" in cell or cell.lstrip().startswith(("=", "+", "-", "@")) for cell in row):
                raise DatasetError("Remove formulas and unsafe spreadsheet values.")
            result.append([cell.strip() for cell in row])
        if len(result) < 2 or not result[0] or any(not name or len(name) > 120 for name in result[0]):
            raise DatasetError("Add a header row with named columns and at least one lesson.")
        if len({normalize(name) for name in result[0]}) != len(result[0]):
            raise DatasetError("Give each column a distinct name.")
        return result
    except DatasetError as error:
        raise HTTPException(422, str(error)) from None
    except Exception:
        raise HTTPException(422, "Invalid dataset. Use a plain CSV or XLSX file.") from None


def columns_for(headers, mapping):
    if mapping is None:
        lookup = {normalize(name): index for index, name in enumerate(headers)}
        return [lookup.get(normalize(name), -1) for name in HEADERS]
    if not re.fullmatch(r"\d{1,2},\d{1,2},\d{1,2},\d{1,2},(?:-1|\d{1,2})", mapping):
        raise HTTPException(422, "Map all four required columns.")
    return [int(value) for value in mapping.split(",")]


def review(workspace, data, format, mapping):
    language, repository = workspace
    headers, *rows = read_rows(data, format)
    columns = columns_for(headers, mapping)
    chosen = [index for index in columns if index >= 0]
    if (min(columns[:4]) < 0 or max(columns) >= len(headers) or len(set(chosen)) != len(chosen)):
        return {"headers": headers, "columns": columns, "rows": [], "review": None}, []
    seen = {(entry.kind, entry.fingerprint) for entry, _ in repository.current(language.id)}
    preview, ready = [], []
    for number, row in enumerate(rows, 2):
        values = [row[i] if 0 <= i < len(row) else "" for i in columns]
        text, meaning, script, kind, notes = values
        item = {"number": number, "values": values, "status": "new", "reason": ""}
        preview.append(item)
        if len(row) != len(headers) or any(len(value) > 2000 for value in row):
            item.update(status="invalid", reason="Check the column count and 2,000-character field limit.")
            continue
        kind = {"word": "vocabulary", "sentence": "sentences"}.get(normalize(kind), normalize(kind))
        if kind not in ("vocabulary", "sentences"):
            item.update(status="invalid", reason="Use vocabulary or sentence.")
            continue
        try:
            lesson = KnowledgeInput(text=text, meaning=meaning, script=script, notes=notes or None,
                                    source={"source_name": f"{format.upper()} dataset · row {number}"})
            lesson = KnowledgeService.validate(language, Kind(kind), lesson)
        except (InvalidContribution, ValidationError):
            item.update(status="invalid", reason="Check the text, English meaning and registered writing script.")
            continue
        identity = kind, fingerprint(lesson, Kind(kind))
        if identity in seen:
            item.update(status="duplicate", reason="This lesson already exists or repeats an earlier row.")
            continue
        seen.add(identity)
        ready.append((Kind(kind), lesson))
    snapshot = [language.id, format, columns, hashlib.sha256(data).hexdigest(), preview]
    digest = hashlib.sha256(json.dumps(snapshot, ensure_ascii=False).encode()).hexdigest()
    return {"headers": headers, "columns": columns, "rows": preview, "review": digest}, ready


async def upload(request: Request):
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Send the original CSV or XLSX bytes.")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > LIMIT:
            raise HTTPException(413, "Datasets must be at most 256 KiB.")
        data.extend(chunk)
    return bytes(data)


Upload = Annotated[bytes, Depends(upload)]


@router.post("/preview")
def preview(data: Upload, workspace: Workspace, format: Format, mapping: str | None = Query(None, max_length=20)):
    return review(workspace, data, format, mapping)[0]


@router.post("/import")
def confirm(data: Upload, workspace: Workspace, format: Format, mapping: str,
            digest: str = Query(pattern=r"^[0-9a-f]{64}$"), confirmed: bool = False):
    if not confirmed:
        raise HTTPException(422, "Confirm the reviewed lessons before importing.")
    language, repository = workspace
    session = repository.session
    begin_write(session)
    plan, ready = review(workspace, data, format, mapping)
    if plan["review"] != digest or not ready:
        raise HTTPException(409, "The dataset or destination changed. Review it again.")
    service = KnowledgeService(KnowledgeRepository(session, commit_on_write=False), source_type="dataset")
    batch = str(uuid4())
    try:
        for kind, lesson in ready:
            service.create(language, kind, lesson, batch_id=batch)
        session.commit()
    except KnowledgeConflict:
        session.rollback()
        raise HTTPException(409, "The destination changed. Review this dataset again.") from None
    return {"imported": len(ready), "duplicates": sum(row["status"] == "duplicate" for row in plan["rows"]),
            "invalid": sum(row["status"] == "invalid" for row in plan["rows"])}
