"""Mastery API (Dibya). Mounted under /api by app/main.py.

POST /api/sessions/{id}/prove/complete     score PROVE IT, create gaps -> results
GET  /api/sessions/{id}/results            independent score + confidence gap
GET  /api/sessions/{id}/gaps               gap map
GET  /api/gaps/{gap_id}                    contract C3
POST /api/gaps/{gap_id}/retest             create (or resume) a retest session
POST /api/sessions/{id}/retest/complete    score the retest, update mastery and the gap
GET  /api/progress                         before/after per concept
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.identity import get_current_student
from app.core.models import Student
from app.mastery import service
from app.mastery.scoring import GAP_TYPE_TEXT, Stats

router = APIRouter(tags=["mastery"])


# ---------------------------------------------------------------------------
# Schemas (all scores and confidences are 0–100; gaps are in points)
# ---------------------------------------------------------------------------


class StatsOut(BaseModel):
    attempted: int
    correct: int
    score: float
    confidence: float
    confidence_gap: float

    @classmethod
    def of(cls, s: Stats) -> StatsOut:
        return cls(
            attempted=s.attempted, correct=s.correct, score=s.score,
            confidence=s.confidence, confidence_gap=s.confidence_gap,
        )


class ConceptResultOut(BaseModel):
    concept_id: str
    concept_name: str
    level: str
    gap_type: str | None
    gap_type_text: str | None
    stats: StatsOut
    gap_id: str | None
    gap_status: str | None
    latest_score: float | None


class ResultsOut(BaseModel):
    session_id: str
    overall: StatsOut
    practice: StatsOut | None
    concepts: list[ConceptResultOut]
    summary: str


class GapOut(BaseModel):
    """Contract C3 (first seven fields) plus extras."""

    gap_id: str
    concept_id: str
    concept_name: str
    level: str
    independent_score: float
    confidence: float
    confidence_gap: float
    gap_type: str
    gap_type_text: str
    status: str
    latest_score: float
    session_id: str


class RetestStartOut(BaseModel):
    retest_id: str
    session_id: str
    gap: GapOut


class RetestResultOut(BaseModel):
    gap: GapOut
    session_id: str
    initial_score: float
    retest_score: float
    improvement: float
    confidence: float
    level: str


class ProgressItemOut(BaseModel):
    concept_id: str
    concept_name: str
    before: float
    after: float | None
    improvement: float | None
    level_now: str
    status: str
    gap_id: str | None


class ProgressOut(BaseModel):
    items: list[ProgressItemOut]


def _results_out(view: service.ResultsView) -> ResultsOut:
    return ResultsOut(
        session_id=str(view.session.id),
        overall=StatsOut.of(view.overall),
        practice=StatsOut.of(view.practice) if view.practice else None,
        concepts=[
            ConceptResultOut(
                concept_id=c.result.concept_id,
                concept_name=c.name,
                level=c.result.level,
                gap_type=c.result.gap_type,
                gap_type_text=GAP_TYPE_TEXT.get(c.result.gap_type or "", None),
                stats=StatsOut.of(c.result.stats),
                gap_id=str(c.gap.id) if c.gap else None,
                gap_status=c.gap.status if c.gap else None,
                latest_score=c.gap.latest_score if c.gap else None,
            )
            for c in view.concepts
        ],
        summary=view.summary,
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post("/sessions/{session_id}/prove/complete", response_model=ResultsOut)
def complete_prove(
    session_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> ResultsOut:
    service.complete_prove(db, student.id, session_id)
    return _results_out(service.results(db, student.id, session_id))


@router.get("/sessions/{session_id}/results", response_model=ResultsOut)
def get_results(
    session_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> ResultsOut:
    return _results_out(service.results(db, student.id, session_id))


@router.get("/sessions/{session_id}/gaps", response_model=ResultsOut)
def get_gap_map(
    session_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> ResultsOut:
    # The gap map is the per-concept part of the results, with each gap's current status.
    return _results_out(service.results(db, student.id, session_id))


@router.get("/gaps/{gap_id}", response_model=GapOut)
def get_gap(
    gap_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> GapOut:
    data = service.get_gap(db, student.id, gap_id)
    if data is None:
        raise service._gap_not_found()
    return GapOut(**data)


@router.post("/gaps/{gap_id}/retest", response_model=RetestStartOut)
def start_retest(
    gap_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> RetestStartOut:
    gap, retest = service.start_retest(db, student.id, gap_id)
    return RetestStartOut(
        retest_id=str(retest.id), session_id=str(retest.session_id), gap=GapOut(**service.gap_dict(gap))
    )


@router.post("/sessions/{session_id}/retest/complete", response_model=RetestResultOut)
def complete_retest(
    session_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> RetestResultOut:
    view = service.complete_retest(db, student.id, session_id)
    return RetestResultOut(
        gap=GapOut(**service.gap_dict(view.gap)),
        session_id=str(view.retest.session_id),
        initial_score=view.gap.initial_score,
        retest_score=view.retest.score or 0.0,
        improvement=view.retest.improvement or 0.0,
        confidence=view.retest.confidence or 0.0,
        level=view.level,
    )


@router.get("/progress", response_model=ProgressOut)
def get_progress(
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> ProgressOut:
    return ProgressOut(items=[ProgressItemOut(**vars(i)) for i in service.progress(db, student.id)])
