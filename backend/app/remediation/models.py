from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, utcnow


class Remediation(Base):
    """Cache of grounded explanations, one per (concept, passage, prompt version)."""

    __tablename__ = "remediations"
    __table_args__ = (UniqueConstraint("concept_id", "chunk_id", "prompt_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    concept_id: Mapped[str] = mapped_column(String(64))
    chunk_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("document_chunks.chunk_id", ondelete="CASCADE"), index=True
    )
    prompt_version: Mapped[str] = mapped_column(String(32))
    model: Mapped[str] = mapped_column(String(100))
    explanation: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
