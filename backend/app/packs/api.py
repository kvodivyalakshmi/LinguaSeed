import sqlite3
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from linguaseed_pack import MAX_UPLOAD, PackError
from ..knowledge.api import Workspace
from ..database import request_engine
from ..knowledge.repository import KnowledgeConflict
from ..knowledge.service import InvalidContribution
from ..repositories import DuplicateSlug
from .archive import Options
from .service import PackConflict, export, export_preview, import_pack, plan

router = APIRouter(prefix="/api", tags=["Language packs"])


async def upload(request: Request):
    if request.headers.get("content-type", "").split(";")[0] != "application/zip":
        raise HTTPException(415, "Upload a ZIP language pack.")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_UPLOAD:
            raise HTTPException(413, "The ZIP exceeds 4 MiB.")
        data.extend(chunk)
    return bytes(data)


Archive = Annotated[bytes, Depends(upload)]


def begin_write(session: Session):
    try:
        session.execute(text("BEGIN IMMEDIATE"))
    except OperationalError as error:
        if getattr(error.orig, "sqlite_errorcode", None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            raise
        raise HTTPException(503, "The database is busy. Try again shortly.", headers={"Retry-After": "2"}) from None


@router.get("/languages/{language_id}/pack")
def preview_export(workspace: Workspace):
    return export_preview(*workspace)


@router.post("/languages/{language_id}/pack")
def download(workspace: Workspace, options: Options):
    language, repository = workspace
    session = repository.session
    try:
        begin_write(session)
        binary = export(language, repository, options)
        session.commit()
    except PackConflict as error:
        raise HTTPException(409, str(error)) from None
    except PackError as error:
        raise HTTPException(422, str(error)) from None
    return Response(binary, media_type="application/zip", headers={
        "Content-Disposition": f'attachment; filename="linguaseed-{options.version}.zip"',
        "Cache-Control": "no-store",
    })


@router.post("/language-packs/preview")
def preview_import(request: Request, binary: Archive, language_id: UUID | None = None):
    with Session(request_engine(request)) as session:
        if request.app.state.hosted:
            session.info["review_scope"] = request.state.visitor.review_scope
        try:
            return plan(session, binary, str(language_id) if language_id else None)[0]
        except (PackError, InvalidContribution) as error:
            raise HTTPException(422, str(error)) from None
        except ValidationError:
            raise HTTPException(422, "The pack contains invalid language or lesson fields.") from None


@router.post("/language-packs/import")
def confirm_import(request: Request, binary: Archive, review: Annotated[str, Query(pattern="^[a-f0-9]{64}$")],
                   language_id: UUID | None = None, trust: bool = False):
    with Session(request_engine(request)) as session:
        if request.app.state.hosted:
            session.info["review_scope"] = request.state.visitor.review_scope
        try:
            begin_write(session)
            result = import_pack(session, binary, str(language_id) if language_id else None, review, trust)
            session.commit()
            return result
        except (PackConflict, KnowledgeConflict) as error:
            raise HTTPException(409, str(error)) from None
        except (DuplicateSlug, IntegrityError):
            raise HTTPException(409, "The destination changed. Review the pack again.") from None
        except (PackError, InvalidContribution) as error:
            raise HTTPException(422, str(error)) from None
        except ValidationError:
            raise HTTPException(422, "The pack contains invalid language or lesson fields.") from None
