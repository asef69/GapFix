"""Contract C2 response shapes (docs/WORK_SPLIT.md section 4)."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel

from app.retrieval.search import EvidenceItem, EvidenceResult


class EvidenceItemOut(BaseModel):
    document_id: uuid.UUID
    document_title: str
    chapter: str | None
    section: str | None
    page_number: int
    page_label: str | None
    page_display: str
    chunk_id: str
    passage: str
    score: float
    concept_filter_relaxed: bool

    @classmethod
    def from_item(cls, item: EvidenceItem) -> EvidenceItemOut:
        return cls(
            document_id=item.document_id,
            document_title=item.document_title,
            chapter=item.chapter,
            section=item.section,
            page_number=item.page_number,
            page_label=item.page_label,
            page_display=item.page_display,
            chunk_id=item.chunk_id,
            passage=item.passage,
            score=item.score,
            concept_filter_relaxed=item.concept_filter_relaxed,
        )


class EvidenceOut(BaseModel):
    concept_id: str
    status: Literal["found", "no_reliable_source"]
    items: list[EvidenceItemOut]

    @classmethod
    def from_result(cls, result: EvidenceResult) -> EvidenceOut:
        return cls(
            concept_id=result.concept_id,
            status=result.status,  # type: ignore[arg-type]
            items=[EvidenceItemOut.from_item(i) for i in result.items],
        )
