import unicodedata
from datetime import UTC, datetime
from uuid import UUID, uuid4

from .models import Language
from .repositories import LanguageRepository
from .schemas import LanguageCreate


def language_slug(name: str) -> str:
    normalized = unicodedata.normalize("NFKC", name).casefold()
    # Keep combining marks so scripts that use them retain their spelling.
    characters = (
        character
        if character.isalnum() or unicodedata.category(character).startswith("M")
        else " "
        for character in normalized
    )
    return "-".join("".join(characters).split())


class LanguageService:
    def __init__(self, repository: LanguageRepository):
        self.repository = repository

    def register(self, data: LanguageCreate) -> Language:
        timestamp = datetime.now(UTC).isoformat()
        return self.repository.add(Language(
            **data.model_dump(),
            id=str(uuid4()),
            slug=language_slug(data.name),
            created_at=timestamp,
            updated_at=timestamp,
        ))

    def list(self) -> list[Language]:
        return self.repository.list()

    def get(self, language_id: UUID) -> Language | None:
        return self.repository.get(str(language_id))
