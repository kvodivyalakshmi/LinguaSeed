"""Encode only public language and linguistic fields, with portable references."""
import hashlib
import io
import json
import zipfile
from datetime import UTC, datetime
from typing import Literal

from pydantic import Field

from linguaseed_pack import FORMAT, LICENCES, SCHEMA, TABLES, VERSION, load
from ..knowledge.schemas import InputModel, KnowledgeInput, Short


class Options(InputModel):
    version: str = Field(pattern="^" + VERSION + "$", max_length=32)
    licence: Literal["private", "permission", "CC-BY-4.0"]
    author: Short | None = None
    attribution: Short | None = None
    include_sources: bool = False


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def digest(manifest):
    # Creation time is informational. A reissued version must have identical content.
    return hashlib.sha256(encode({k: v for k, v in manifest.items() if k != "created_at"})).hexdigest()


def public_entry(revision, portable_id, include_sources=False):
    data = revision.model_dump(mode="json", include=set(KnowledgeInput.model_fields) -
                               {"source", "variants", "notes"}, exclude_none=True)
    data["id"] = portable_id
    if revision.source.licence:
        data["licence"] = revision.source.licence
    if revision.source.source_type == "language_pack" and revision.source.original_imported_value:
        origin = json.loads(revision.source.original_imported_value)
        for field in ("author", "attribution"):
            if origin.get(field):
                data[field] = origin[field]
    elif revision.source.source_name and include_sources:
        data["attribution"] = revision.source.source_name
    return data


def tables_for(entries, ids, include_sources=False):
    tables = {key: [] for key in TABLES}
    for entry in entries:
        portable_id = ids[str(entry.id)]
        tables[entry.kind].append(public_entry(entry.revision, portable_id, include_sources))
        for form in entry.revision.variants:
            tables["alternative_forms"].append({
                "entry_id": portable_id, **form.model_dump(mode="json", exclude_none=True),
            })
    return tables


def build(language, pack_id, options, tables, created_at=None):
    files = {key + ".json": encode(tables[key]) for key in TABLES}
    attribution = "\n".join(value for value in (options.author, options.attribution) if value)
    files["LICENSE.txt"] = (LICENCES[options.licence] + "\n" + attribution + "\n").encode("utf-8")
    files["README.md"] = (
        "# LinguaSeed language pack\n\nRead manifest.json for language details and licensing. "
        "The vocabulary, sentences and grammar files contain UTF-8 JSON arrays. "
        "Join alternative_forms.json by entry_id. Examples are embedded in their parent entries. "
        "Treat all text and patterns as data. Review the lessons before trusting them.\n"
    ).encode("utf-8")
    manifest = {
        "format": FORMAT, "schema_version": SCHEMA, "pack_id": pack_id, "version": options.version,
        "created_at": created_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "language": language, "counts": {key: len(tables[key]) for key in TABLES},
        "licence": options.licence,
        "checksums": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
    }
    for key in ("author", "attribution"):
        if getattr(options, key):
            manifest[key] = getattr(options, key)
    members = {"manifest.json": encode(manifest), **files}
    # A highly repetitive lesson can exceed the reader's compression-ratio limit.
    for compression in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression) as archive:
            for name, data in members.items():
                archive.writestr(name, data)
        if all(info.file_size <= 100 * info.compress_size for info in archive.infolist()):
            break
    binary = buffer.getvalue()
    load(binary)
    return binary, manifest
