import re
import unicodedata
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Location = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Script = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=63)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]


class LanguageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    native_name: Name | None = None
    code: Code | None = None
    country: Location | None = None
    region: Location | None = None
    scripts: list[Script] = Field(min_length=1, max_length=16)
    description: Description | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not any(character.isalnum() for character in unicodedata.normalize("NFKC", value)):
            raise ValueError("Language name must contain a letter or number.")
        return value

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", value):
            raise ValueError("Use a language code such as en, or a tag such as en-IN.")
        return value

    @field_validator("scripts")
    @classmethod
    def validate_scripts(cls, values: list[str]) -> list[str]:
        # Keep older registrations readable even if internal whitespace differs.
        normalized = {unicodedata.normalize("NFKC", value).casefold() for value in values}
        if cls is LanguageCreate:
            normalized = {" ".join(value.split()) for value in normalized}
        if len(normalized) != len(values):
            raise ValueError("Writing scripts must be distinct.")
        return values


class LanguageRead(LanguageCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slug: str
    created_at: datetime
    updated_at: datetime
    vocabulary_count: int = 0
    sentence_count: int = 0
    grammar_rule_count: int = 0

    pending_count: int = 0
    approved_count: int = 0
    ready_count: int = 0
    needs_confirmation_count: int = 0
