from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from ..models import Language
from ..database import request_engine
from .repository import KnowledgeConflict, KnowledgeRepository
from .schemas import Confirmation, Correction, EntryPage, EntryRead, Kind, KnowledgeInput, KnowledgeStats, RevisionRead, StatusFilter
from .service import InvalidContribution, KnowledgeService, entry_read, normalize, revision_read

router = APIRouter(prefix="/api/languages/{language_id}", tags=["Linguistic knowledge"])


def language_repository(language_id: UUID, request: Request):
    with Session(request_engine(request)) as session:
        language = session.get(Language, str(language_id))
        if language is None:
            raise HTTPException(404, "Language not found.")
        yield language, KnowledgeRepository(session)


Workspace = Annotated[tuple[Language, KnowledgeRepository], Depends(language_repository)]


def require_entry(workspace: Workspace, kind: Kind, entry_id: UUID):
    language, repository = workspace
    row = repository.get(language.id, kind, str(entry_id))
    if row is None:
        raise HTTPException(404, "Knowledge entry not found.")
    return row


@router.get("/knowledge-stats", response_model=KnowledgeStats)
def stats(workspace: Workspace):
    language, repository = workspace
    return repository.stats([language.id])[language.id]


@router.post("/knowledge/{kind}", response_model=EntryRead, status_code=201)
def create(kind: Kind, data: KnowledgeInput, workspace: Workspace):
    language, repository = workspace
    try:
        return KnowledgeService(repository).create(language, kind, data)
    except InvalidContribution as error:
        raise HTTPException(422, str(error)) from error
    except KnowledgeConflict as error:
        raise HTTPException(409, str(error)) from error


@router.get("/knowledge/{kind}", response_model=EntryPage)
def list_entries(
    kind: Kind, workspace: Workspace,
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str, Query(max_length=200)] = "",
    script: Annotated[str | None, Query(max_length=80)] = None,
    status: StatusFilter | None = None,
    category: Annotated[str, Query(max_length=120)] = "",
):
    language, repository = workspace
    if script:
        script = next((value for value in language.scripts if normalize(value) == normalize(script)), script)
    rows, total = repository.browse(
        language.id, kind, page, page_size, normalize(search), script, status, normalize(category),
    )
    return EntryPage(items=[entry_read(*row) for row in rows], total=total, page=page, page_size=page_size)


@router.get("/knowledge/{kind}/{entry_id}", response_model=EntryRead)
def get_entry(kind: Kind, entry_id: UUID, workspace: Workspace):
    return entry_read(*require_entry(workspace, kind, entry_id))


@router.get("/knowledge/{kind}/{entry_id}/revisions", response_model=list[RevisionRead])
def history(kind: Kind, entry_id: UUID, workspace: Workspace):
    entry, _ = require_entry(workspace, kind, entry_id)
    return [revision_read(revision) for revision in workspace[1].history(entry.id)]


@router.post("/knowledge/{kind}/{entry_id}/revisions", response_model=EntryRead, status_code=201)
def correct(kind: Kind, entry_id: UUID, data: Correction, workspace: Workspace):
    entry, previous = require_entry(workspace, kind, entry_id)
    language, repository = workspace
    try:
        return KnowledgeService(repository).correct(language, kind, entry, previous, data)
    except InvalidContribution as error:
        raise HTTPException(422, str(error)) from error
    except KnowledgeConflict as error:
        raise HTTPException(409, str(error)) from error

@router.post("/knowledge/{kind}/{entry_id}/confirm", response_model=EntryRead)
def confirm(kind: Kind, entry_id: UUID, data: Confirmation, workspace: Workspace):
    entry, revision = require_entry(workspace, kind, entry_id)
    try:
        return KnowledgeService(workspace[1]).confirm(entry, revision, data)
    except KnowledgeConflict as error:
        raise HTTPException(409, str(error)) from error
