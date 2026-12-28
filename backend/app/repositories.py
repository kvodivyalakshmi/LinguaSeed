from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import Language


class DuplicateSlug(Exception):
    pass


class LanguageRepository:
    def __init__(self, session: Session, *, commit_on_write: bool = True):
        self.commit_on_write = commit_on_write
        self.session = session

    def add(self, language: Language) -> Language:
        self.session.add(language)
        try:
            if self.commit_on_write:
                self.session.commit()
            else:
                self.session.flush()
        except IntegrityError as error:
            self.session.rollback()
            if "UNIQUE constraint failed: languages.slug" in str(error.orig):
                raise DuplicateSlug from error
            raise
        self.session.refresh(language)
        return language

    def list(self) -> list[Language]:
        rows = self.session.scalars(select(Language).order_by(Language.created_at.desc(), Language.id))
        return list(rows)

    def get(self, language_id: str) -> Language | None:
        return self.session.get(Language, language_id)
