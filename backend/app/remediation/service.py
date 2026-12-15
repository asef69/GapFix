"""Grounded remediation for one gap (contract C4).

gap (C3) → best passage from the student's own material → explanation phrased
by Gemini from that passage only → cached. If Gemini is unavailable, a fixed
fallback sentence is shown with the real passage, so the fix screen always works.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.llm.gemini import LLMUnavailable, get_llm
from app.llm.prompts import (
    PROMPT_VERSION,
    REMEDIATION_SYSTEM,
    remediation_user_prompt,
    strip_citations,
)
from app.remediation.gap_source import GapInfo, get_gap
from app.remediation.models import Remediation
from app.retrieval.search import EvidenceItem, find_evidence, require_concept, why_selected

FALLBACK_EXPLANATION = (
    "Read this passage from your own material carefully, then try the retest. "
    "Focus on the steps it shows for this concept."
)
MIN_EXPLANATION_CHARS = 40


@dataclass(frozen=True)
class RemediationResult:
    gap: GapInfo
    status: str  # "found" | "no_reliable_source"
    evidence: EvidenceItem | None
    why_selected: str | None
    explanation: str | None
    explanation_source: str | None  # "gemini" | "cache" | "fallback"


def remediate(db: Session, student_id: uuid.UUID, gap_id: str) -> RemediationResult:
    gap = get_gap(db, student_id, gap_id)
    if gap is None:
        raise AppError(404, "gap_not_found", "We couldn't find that gap.")
    concept = require_concept(gap.concept_id)

    evidence = find_evidence(db, student_id, concept.id)
    if evidence.status != "found":
        return RemediationResult(gap, "no_reliable_source", None, None, None, None)

    item = evidence.items[0]
    explanation, source = _explanation(db, concept.id, concept.name, item)
    return RemediationResult(gap, "found", item, why_selected(item, concept), explanation, source)


def _explanation(db: Session, concept_id: str, concept_name: str, item: EvidenceItem) -> tuple[str, str]:
    cached = db.scalar(
        select(Remediation).where(
            Remediation.concept_id == concept_id,
            Remediation.chunk_id == item.chunk_id,
            Remediation.prompt_version == PROMPT_VERSION,
        )
    )
    if cached is not None:
        return cached.explanation, "cache"

    llm = get_llm()
    try:
        text = strip_citations(llm.generate(REMEDIATION_SYSTEM, remediation_user_prompt(concept_name, item.passage)))
    except LLMUnavailable:
        return FALLBACK_EXPLANATION, "fallback"
    if len(text) < MIN_EXPLANATION_CHARS:
        return FALLBACK_EXPLANATION, "fallback"

    db.add(
        Remediation(
            concept_id=concept_id,
            chunk_id=item.chunk_id,
            prompt_version=PROMPT_VERSION,
            model=llm.model_name,
            explanation=text,
        )
    )
    try:
        db.commit()
    except IntegrityError:  # another request cached it first
        db.rollback()
    return text, "gemini"
