from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"
    __table_args__ = (
        UniqueConstraint("language_id", "kind", "fingerprint", name="uq_knowledge_identity"),
        CheckConstraint("kind IN ('vocabulary', 'sentences', 'grammar')", name="ck_knowledge_kind"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    language_id: Mapped[str] = mapped_column(ForeignKey("languages.id"))
    kind: Mapped[str] = mapped_column(String(16))
    fingerprint: Mapped[str] = mapped_column(String(64))
    current_revision: Mapped[int]
    created_at: Mapped[str] = mapped_column(String(35))
    updated_at: Mapped[str] = mapped_column(String(35))


class Contribution(Base):
    __tablename__ = "knowledge_contributions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_type: Mapped[str] = mapped_column(String(40))
    contributor_ref: Mapped[str | None] = mapped_column(String(120))
    source_name: Mapped[str | None] = mapped_column(String(200))
    source_url: Mapped[str | None] = mapped_column(Text)
    dataset_version: Mapped[str | None] = mapped_column(String(100))
    licence: Mapped[str | None] = mapped_column(String(200))
    original_imported_value: Mapped[str | None] = mapped_column(Text)
    import_batch_ref: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[str] = mapped_column(String(35))


class EntryRevision(Base):
    __tablename__ = "knowledge_revisions"
    __table_args__ = (
        UniqueConstraint("entry_id", "number", name="uq_knowledge_revision_number"),
        CheckConstraint(
            "status IN ('draft', 'pending_review', 'self_confirmed', 'approved', 'rejected', 'superseded')",
            name="ck_knowledge_review_status",
        ),
        Index("ix_knowledge_revision_filters", "status", "script", "category_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    entry_id: Mapped[str] = mapped_column(ForeignKey("knowledge_entries.id"))
    contribution_id: Mapped[str] = mapped_column(ForeignKey("knowledge_contributions.id"), unique=True)
    previous_revision_id: Mapped[str | None] = mapped_column(ForeignKey("knowledge_revisions.id"))
    number: Mapped[int]
    status: Mapped[str] = mapped_column(String(20))
    confirmed_at: Mapped[str | None] = mapped_column(String(35))
    superseded_from_status: Mapped[str | None] = mapped_column(String(20))
    correction_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String(35))
    text: Mapped[str] = mapped_column(Text)
    search_text: Mapped[str] = mapped_column(Text)
    script: Mapped[str] = mapped_column(String(80))
    meaning: Mapped[str | None] = mapped_column(Text)
    meaning_language: Mapped[str] = mapped_column(String(80))
    category: Mapped[str | None] = mapped_column(String(120))
    category_key: Mapped[str | None] = mapped_column(String(120))
    pronunciation: Mapped[str | None] = mapped_column(Text)
    context: Mapped[str | None] = mapped_column(Text)
    formality: Mapped[str | None] = mapped_column(Text)
    dialect: Mapped[str | None] = mapped_column(Text)
    explanation: Mapped[str | None] = mapped_column(Text)
    pattern: Mapped[str | None] = mapped_column(Text)
    exceptions: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    contribution: Mapped[Contribution] = relationship(lazy="joined")
    forms: Mapped[list["RevisionForm"]] = relationship(lazy="selectin", order_by="RevisionForm.id")
    attributes: Mapped[list["GrammarAttribute"]] = relationship(lazy="selectin", order_by="GrammarAttribute.id")


class RevisionForm(Base):
    __tablename__ = "knowledge_forms"

    id: Mapped[int] = mapped_column(primary_key=True)
    revision_id: Mapped[str] = mapped_column(ForeignKey("knowledge_revisions.id"), index=True)
    kind: Mapped[str] = mapped_column(String(24))
    text: Mapped[str] = mapped_column(Text)
    script: Mapped[str | None] = mapped_column(String(80))
    meaning: Mapped[str | None] = mapped_column(Text)


class GrammarAttribute(Base):
    __tablename__ = "knowledge_attributes"
    __table_args__ = (UniqueConstraint("revision_id", "key", name="uq_knowledge_attribute_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    revision_id: Mapped[str] = mapped_column(ForeignKey("knowledge_revisions.id"))
    key: Mapped[str] = mapped_column(String(80))
    value: Mapped[str] = mapped_column(String(120))
