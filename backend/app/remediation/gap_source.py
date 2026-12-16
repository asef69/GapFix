"""Read one learning gap from Dibya's mastery module (contract C3).

Python access (confirmed by Dibya on 2026-12-15):
    app/mastery/service.py:  get_gap(db, student_id, gap_id) -> dict | None
returning the C3 fields: gap_id, concept_id, concept_name, level,
independent_score (0–100), confidence (0–100), confidence_gap (points).
It returns None when the gap doesn't exist or belongs to another student.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.mastery import service as mastery


@dataclass(frozen=True)
class GapInfo:
    gap_id: str
    concept_id: str
    concept_name: str
    level: str
    independent_score: float
    confidence: float
    confidence_gap: float


def get_gap(db: Session, student_id: uuid.UUID, gap_id: str) -> GapInfo | None:
    data = mastery.get_gap(db, student_id, gap_id)
    if not data:
        return None
    return GapInfo(
        gap_id=str(data["gap_id"]),
        concept_id=str(data["concept_id"]),
        concept_name=str(data["concept_name"]),
        level=str(data["level"]),
        independent_score=float(data["independent_score"]),
        confidence=float(data["confidence"]),
        confidence_gap=float(data["confidence_gap"]),
    )
