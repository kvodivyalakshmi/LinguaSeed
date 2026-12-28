from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class Release(Base):
    __tablename__ = "pack_releases"

    language_id: Mapped[str] = mapped_column(ForeignKey("languages.id"), primary_key=True)
    pack_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    version: Mapped[str] = mapped_column(String(32), primary_key=True)
    direction: Mapped[str] = mapped_column(String(8), primary_key=True)
    digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[str] = mapped_column(String(35))
    trusted: Mapped[bool]


class Member(Base):
    __tablename__ = "pack_members"

    language_id: Mapped[str] = mapped_column(ForeignKey("languages.id"), primary_key=True)
    pack_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    portable_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    entry_id: Mapped[str] = mapped_column(ForeignKey("knowledge_entries.id"))
    revision: Mapped[int]
