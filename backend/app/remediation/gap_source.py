"""Read one learning gap from Dibya's mastery module (contract C3).

Python access used here (proposed addition to C3, to confirm with Dibya):
    app/mastery/service.py:  get_gap(db, student_id, gap_id) -> dict | None
returning the C3 fields: gap_id, concept_id, concept_name, level,
independent_score, confidence, confidence_gap.

Until that function exists, a STUB accepts ids of the form "stub-<concept_id>"
so the fix screen can be built. Delete the stub on integration day.
"""

from __future__ import annotations

import importlib
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.retrieval.concept_source import get_concept

STUB_PREFIX = "stub-"


@dataclass(frozen=True)
class GapInfo:
    gap_id: str
    concept_id: str
    concept_name: str
    level: str
    independent_score: float | None
    confidence: float | None
    confidence_gap: float | None
    is_stub: bool = False


def _dibya_get_gap():
    try:
        module = importlib.import_module("app.mastery.service")
    except ModuleNotFoundError as exc:
        if exc.name != "app.mastery.service":
            raise
        return None
    return getattr(module, "get_gap", None)


def _from_mapping(data: Any) -> GapInfo:
    get = data.get if isinstance(data, dict) else lambda k: getattr(data, k, None)
    return GapInfo(
        gap_id=str(get("gap_id")),
        concept_id=str(get("concept_id")),
        concept_name=str(get("concept_name")),
        level=str(get("level")),
        independent_score=get("independent_score"),
        confidence=get("confidence"),
        confidence_gap=get("confidence_gap"),
    )


def get_gap(db: Session, student_id: uuid.UUID, gap_id: str) -> GapInfo | None:
    provider = _dibya_get_gap()
    if provider is not None:
        data = provider(db, student_id, gap_id)
        return _from_mapping(data) if data else None

    # STUB — delete on integration day.
    if gap_id.startswith(STUB_PREFIX):
        concept = get_concept(gap_id[len(STUB_PREFIX):])
        if concept is not None:
            return GapInfo(
                gap_id=gap_id,
                concept_id=concept.id,
                concept_name=concept.name,
                level="learning_gap",
                independent_score=None,
                confidence=None,
                confidence_gap=None,
                is_stub=True,
            )
    return None
