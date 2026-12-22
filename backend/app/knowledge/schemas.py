from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, HttpUrl, StringConstraints


class Kind(StrEnum):
    VOCABULARY = "vocabulary"
    SENTENCES = "sentences"
    GRAMMAR = "grammar"


class Status(StrEnum):
    DRAFT = "draft"
    PENDING = "pending_review"
    SELF_CONFIRMED = "self_confirmed"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


READY_STATUSES = (Status.SELF_CONFIRMED, Status.APPROVED)
CONFIRMABLE_STATUSES = (Status.DRAFT, Status.PENDING)
StatusFilter = Status | Literal["ready", "needs_confirmation"]


class FormKind(StrEnum):
    SPELLING = "spelling"
    EXPRESSION = "expression"
    TRANSLITERATION = "transliteration"
    SYNONYM = "synonym"
    INFLECTION = "inflection"


def nonblank(value: str) -> str:
    if not value.strip() or "\x00" in value:
        raise ValueError("Enter text without null characters.")
    return value


Text = Annotated[str, StringConstraints(min_length=1, max_length=2000), AfterValidator(nonblank)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120), AfterValidator(nonblank)]
Script = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80), AfterValidator(nonblank)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Variant(InputModel):
    kind: FormKind
    text: Text
    script: Script | None = None
    meaning: Text | None = None


class Example(InputModel):
    text: Text
    meaning: Text
    script: Script | None = None


class SourceInput(InputModel):
    contributor_ref: Short | None = None
    source_name: Short | None = None
    source_url: HttpUrl | None = None
    licence: Short | None = None


class SourceRead(SourceInput):
    source_type: str
    dataset_version: str | None = None
    original_imported_value: str | None = None
    import_batch_ref: str | None = None


class KnowledgeInput(InputModel):
    text: Text
    script: Script
    meaning: Text | None = None
    meaning_language: Script = "English"
    category: Short | None = None
    pronunciation: Text | None = None
    context: Text | None = None
    formality: Short | None = None
    dialect: Short | None = None
    explanation: Text | None = None
    pattern: Text | None = None
    exceptions: Text | None = None
    notes: Text | None = None
    additional_meanings: list[Text] = Field(default_factory=list, max_length=20)
    variants: list[Variant] = Field(default_factory=list, max_length=20)
    examples: list[Example] = Field(default_factory=list, max_length=20)
    attributes: dict[Script, Short] = Field(default_factory=dict, max_length=20)
    source: SourceInput = Field(default_factory=SourceInput)


class Correction(KnowledgeInput):
    expected_revision: int = Field(ge=1)
    correction_reason: Text | None = None


class Confirmation(InputModel):
    expected_revision: int = Field(ge=1)


class RevisionRead(KnowledgeInput):
    id: UUID
    previous_revision_id: UUID | None
    number: int
    status: Status
    confirmed_at: datetime | None
    superseded_from_status: Status | None
    created_at: datetime
    correction_reason: str | None
    source: SourceRead


class EntryRead(BaseModel):
    id: UUID
    language_id: UUID
    kind: Kind
    created_at: datetime
    updated_at: datetime
    revision: RevisionRead


class EntryPage(BaseModel):
    items: list[EntryRead]
    total: int
    page: int
    page_size: int


class KnowledgeStats(BaseModel):
    vocabulary_count: int = 0
    sentence_count: int = 0
    grammar_rule_count: int = 0
    pending_count: int = 0
    approved_count: int = 0
    ready_count: int = 0
    needs_confirmation_count: int = 0
