from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, utcnow


class DocumentStatus(enum.StrEnum):
    uploaded = "uploaded"
    processing = "processing"
    ready = "ready"
    failed = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("students.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    original_filename: Mapped[str] = mapped_column(String(200))  # sanitized, display only
    stored_name: Mapped[str] = mapped_column(String(64))  # "<uuid hex>.pdf"; never sent to clients
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default=DocumentStatus.uploaded.value)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_page_labels: Mapped[bool] = mapped_column(Boolean, default=False)
    has_toc: Mapped[bool] = mapped_column(Boolean, default=False)
    low_text_pages: Mapped[int] = mapped_column(Integer, default=0)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class DocumentPage(Base):
    """One physical PDF page. The source of truth for page numbers."""

    __tablename__ = "document_pages"
    __table_args__ = (UniqueConstraint("document_id", "page_index"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    page_index: Mapped[int] = mapped_column(Integer)  # 1-based physical page in the PDF
    page_label: Mapped[str | None] = mapped_column(String(32), nullable=True)  # printed number, if the PDF has one
    chapter: Mapped[str | None] = mapped_column(String(300), nullable=True)  # only from the PDF's TOC
    section: Mapped[str | None] = mapped_column(String(300), nullable=True)
    text: Mapped[str] = mapped_column(Text)
    char_count: Mapped[int] = mapped_column(Integer)
    low_text: Mapped[bool] = mapped_column(Boolean, default=False)


class DocumentChunk(Base):
    """A passage from exactly one page."""

    __tablename__ = "document_chunks"

    chunk_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    page_index: Mapped[int] = mapped_column(Integer)
    chapter: Mapped[str | None] = mapped_column(String(300), nullable=True)
    section: Mapped[str | None] = mapped_column(String(300), nullable=True)
    concept_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    concept_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    text: Mapped[str] = mapped_column(Text)
    char_start: Mapped[int] = mapped_column(Integer)  # offsets into DocumentPage.text
    char_end: Mapped[int] = mapped_column(Integer)
