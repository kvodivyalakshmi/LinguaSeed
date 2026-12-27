from sqlalchemy import JSON, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (Index("ix_conversations_language_updated", "language_id", "updated_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    language_id: Mapped[str] = mapped_column(ForeignKey("languages.id"))
    updated_at: Mapped[str] = mapped_column(String(35))
    version: Mapped[int]
    state: Mapped[dict] = mapped_column(JSON)
