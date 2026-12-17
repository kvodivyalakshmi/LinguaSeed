from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .repositories import DuplicateSlug, LanguageRepository
from .schemas import LanguageCreate, LanguageRead
from .services import LanguageService

router = APIRouter(prefix="/api")


def language_service(request: Request):
    with Session(request.app.state.engine) as session:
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
    return service.list()


@router.get("/languages/{language_id}", response_model=LanguageRead)
def get_language(language_id: UUID, service: Service):
    language = service.get(language_id)
    if language is None:
        raise HTTPException(404, "Language not found.")
    return language
