from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .knowledge.repository import KnowledgeRepository
from .database import request_engine
from .repositories import DuplicateSlug, LanguageRepository
from .schemas import LanguageCreate, LanguageRead
from .services import LanguageService

router = APIRouter(prefix="/api")


def language_service(request: Request):
    with Session(request_engine(request)) as session:
        yield LanguageService(LanguageRepository(session))


Service = Annotated[LanguageService, Depends(language_service)]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/languages", response_model=LanguageRead, status_code=201)
def register_language(payload: LanguageCreate, service: Service):
    try:
        return service.register(payload)
    except DuplicateSlug as error:
        raise HTTPException(409, "A language with this name is already registered.") from error


@router.get("/languages", response_model=list[LanguageRead])
def list_languages(service: Service):
    languages = service.list()
    counts = KnowledgeRepository(service.repository.session).stats([language.id for language in languages])
    return [
        LanguageRead.model_validate(language).model_copy(update=counts[language.id].model_dump())
        for language in languages
    ]


@router.get("/languages/{language_id}", response_model=LanguageRead)
def get_language(language_id: UUID, service: Service):
    language = service.get(language_id)
    if language is None:
        raise HTTPException(404, "Language not found.")
    counts = KnowledgeRepository(service.repository.session).stats([language.id])[language.id]
    return LanguageRead.model_validate(language).model_copy(update=counts.model_dump())
