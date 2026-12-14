"""Concept-filtered retrieval over one student's documents.

Every hit is re-loaded from the SQL database (the source of truth) and checked to
belong to the student before it is returned. When nothing passes, the result
is `no_reliable_source`: no citation is ever invented.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.documents.models import Document, DocumentChunk, DocumentPage, DocumentStatus
from app.retrieval.concept_source import ConceptInfo, get_concept
from app.retrieval.concept_tagging import concept_text
from app.retrieval.embeddings import get_embedder
from app.retrieval.index import Hit, get_index

MIN_CONCEPT_HITS = 2


@dataclass(frozen=True)
class EvidenceItem:
    document_id: uuid.UUID
    document_title: str
    chapter: str | None
    section: str | None
    page_number: int  # physical PDF page (1-based)
    page_label: str | None  # printed page number, when the PDF defines one
    page_display: str  # what the UI shows, e.g. "p. 412" or "PDF page 37"
    chunk_id: str
    passage: str
    score: float
    chunk_concept_id: str | None
    concept_filter_relaxed: bool


@dataclass(frozen=True)
class EvidenceResult:
    concept_id: str
    status: str  # "found" | "no_reliable_source"
    items: list[EvidenceItem] = field(default_factory=list)


def page_display(page_index: int, page_label: str | None) -> str:
    return f"p. {page_label}" if page_label else f"PDF page {page_index}"


def require_concept(concept_id: str) -> ConceptInfo:
    concept = get_concept(concept_id)
    if concept is None:
        raise AppError(404, "unknown_concept", "That concept isn't part of this course.")
    return concept


def find_evidence(
    db: Session,
    student_id: uuid.UUID,
    concept_id: str,
    extra_query: str | None = None,
    k: int | None = None,
) -> EvidenceResult:
    settings = get_settings()
    concept = require_concept(concept_id)
    k = k or settings.retrieval_top_k
    query = concept_text(concept) + (f" {extra_query}" if extra_query else "")
    vector = get_embedder().embed_query(query)
    index = get_index()

    hits: list[tuple[Hit, bool]] = [(h, False) for h in index.query(vector, student_id, concept.id, k)]
    if len(hits) < MIN_CONCEPT_HITS:
        seen = {h.chunk_id for h, _ in hits}
        hits += [(h, True) for h in index.query(vector, student_id, None, k) if h.chunk_id not in seen]
    hits = [(h, relaxed) for h, relaxed in hits if h.similarity >= settings.similarity_min]
    if not hits:
        return EvidenceResult(concept_id=concept.id, status="no_reliable_source")

    rows = db.execute(
        select(DocumentChunk, Document, DocumentPage)
        .join(Document, Document.id == DocumentChunk.document_id)
        .join(
            DocumentPage,
            (DocumentPage.document_id == DocumentChunk.document_id)
            & (DocumentPage.page_index == DocumentChunk.page_index),
        )
        .where(
            DocumentChunk.chunk_id.in_([h.chunk_id for h, _ in hits]),
            Document.student_id == student_id,
            Document.status == DocumentStatus.ready.value,
        )
    ).all()
    by_id = {chunk.chunk_id: (chunk, document, page) for chunk, document, page in rows}

    items: list[EvidenceItem] = []
    for hit, relaxed in hits:
        row = by_id.get(hit.chunk_id)
        if row is None:  # stale index entry: never show it
            continue
        chunk, document, page = row
        if relaxed and chunk.concept_id not in (None, concept.id):
            # A passage tagged with a different concept is evidence it is about something
            # else: never offer it as a source for this concept.
            continue
        items.append(
            EvidenceItem(
                document_id=document.id,
                document_title=document.title,
                chapter=chunk.chapter,
                section=chunk.section,
                page_number=chunk.page_index,
                page_label=page.page_label,
                page_display=page_display(chunk.page_index, page.page_label),
                chunk_id=chunk.chunk_id,
                passage=chunk.text,
                score=round(hit.similarity, 4),
                chunk_concept_id=chunk.concept_id,
                concept_filter_relaxed=relaxed,
            )
        )
    # Concept-tagged hits first, then by similarity.
    items.sort(key=lambda i: (i.concept_filter_relaxed, -i.score))
    items = items[:k]
    return EvidenceResult(concept_id=concept.id, status="found" if items else "no_reliable_source", items=items)


def why_selected(item: EvidenceItem, concept: ConceptInfo) -> str:
    """Deterministic explanation of why a passage was chosen. Never LLM-written."""
    parts: list[str] = []
    if item.chunk_concept_id == concept.id:
        parts.append(f"Tagged as {concept.name}")
    else:
        parts.append(f"Closest match for {concept.name} in your material")
    if item.section:
        parts.append(f"section “{item.section}”")
    elif item.chapter:
        parts.append(f"chapter “{item.chapter}”")
    parts.append(f"similarity {item.score:.2f}")
    return " · ".join(parts)
