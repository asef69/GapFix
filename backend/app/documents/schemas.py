from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.documents.models import Document


class DocumentOut(BaseModel):
    id: uuid.UUID
    title: str
    filename: str
    status: str
    page_count: int | None
    chunk_count: int
    has_page_labels: bool
    has_toc: bool
    low_text_pages: int
    warnings: list[str]
    error_message: str | None
    created_at: datetime

    @classmethod
    def from_model(cls, document: Document) -> DocumentOut:
        return cls(
            id=document.id,
            title=document.title,
            filename=document.original_filename,
            status=document.status,
            page_count=document.page_count,
            chunk_count=document.chunk_count,
            has_page_labels=document.has_page_labels,
            has_toc=document.has_toc,
            low_text_pages=document.low_text_pages,
            warnings=document_warnings(document),
            error_message=document.error_message,
            created_at=document.created_at,
        )


def document_warnings(document: Document) -> list[str]:
    if document.status != "ready":
        return []
    warnings: list[str] = []
    if document.low_text_pages:
        warnings.append(
            f"{document.low_text_pages} page(s) had no readable text (they may be scanned images) "
            "and can't be cited."
        )
    if not document.has_toc:
        warnings.append("This PDF has no table of contents, so chapter and section names won't be shown.")
    if not document.has_page_labels:
        warnings.append("This PDF has no printed page numbers, so citations use PDF page numbers.")
    return warnings


class HighlightRect(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float


class HighlightsOut(BaseModel):
    document_id: uuid.UUID
    page_index: int
    chunk_id: str
    rects: list[HighlightRect]
