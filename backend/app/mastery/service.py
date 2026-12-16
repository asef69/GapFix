"""Mastery: finish PROVE IT, results, gap map, gaps (C3), retests, progress (Dibya).

Every number here comes from stored attempts and the rules in mastery/scoring.py.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.assessment.models import AssessmentSession, Attempt, Question
from app.assessment.service import (
    _parse_id,
    answered_ids,
    concept_name,
    generate_phase_questions,
    get_session,
    phase_questions,
)
from app.core.db import utcnow
from app.core.errors import AppError
from app.mastery.config import CLEARED_MIN
from app.mastery.models import LearningGap, MasteryRecord, Retest
from app.mastery.scoring import (
    GAP_TYPE_TEXT,
    ConceptResult,
    ScoredAttempt,
    Stats,
    level_for,
    score_concept,
    stats,
    summary_text,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _scored_attempts(db: Session, session_id: uuid.UUID, phase: str) -> list[ScoredAttempt]:
    rows = db.execute(
        select(Question.concept_id, Question.difficulty, Attempt.is_correct, Attempt.confidence)
        .join(Attempt, Attempt.question_id == Question.id)
        .where(Question.session_id == session_id, Question.phase == phase, Attempt.answered_at.is_not(None))
    ).all()
    return [ScoredAttempt(r[0], r[1], bool(r[2]), int(r[3] or 0)) for r in rows]


def _require_all_answered(db: Session, session: AssessmentSession, phase: str) -> None:
    questions = phase_questions(db, session.id, phase)
    left = len(questions) - len(answered_ids(db, [q.id for q in questions]))
    if not questions or left > 0:
        word = "question is" if left == 1 else "questions are"
        raise AppError(409, "check_incomplete", f"{left} {word} still unanswered.")


def _gap_not_found() -> AppError:
    return AppError(404, "gap_not_found", "We couldn't find that gap.")


def _owned_gap(db: Session, student_id: uuid.UUID, gap_id: str | uuid.UUID) -> LearningGap:
    gid = _parse_id(gap_id)
    gap = db.get(LearningGap, gid) if gid else None
    if gap is None or gap.student_id != student_id:
        raise _gap_not_found()
    return gap


# ---------------------------------------------------------------------------
# Finish PROVE IT
# ---------------------------------------------------------------------------


def complete_prove(db: Session, student_id: uuid.UUID, session_id: str) -> AssessmentSession:
    """Score PROVE IT per concept, record mastery, create a gap for every concept below 80. Idempotent."""
    session = get_session(db, student_id, session_id)
    if session.phase == "retest":
        raise AppError(409, "not_a_check", "This is a retest, not a PROVE IT check.")
    if session.completed_at is not None:
        return session
    if session.phase != "prove":
        raise AppError(409, "prove_not_started", "Start PROVE IT first.")
    _require_all_answered(db, session, "prove")

    attempts = _scored_attempts(db, session.id, "prove")
    for concept_id in session.concept_ids:
        r = score_concept(concept_id, attempts)
        db.add(MasteryRecord(
            student_id=student_id, concept_id=concept_id, session_id=session.id, source="prove",
            score=r.stats.score, confidence=r.stats.confidence, level=r.level,
        ))
        if r.level != "cleared":
            db.add(LearningGap(
                student_id=student_id, session_id=session.id, concept_id=concept_id,
                level=r.level, gap_type=r.gap_type or "concept_level",
                initial_score=r.stats.score, latest_score=r.stats.score,
                confidence=r.stats.confidence, confidence_gap=r.stats.confidence_gap,
            ))
    session.completed_at = utcnow()
    db.commit()
    return session


# ---------------------------------------------------------------------------
# Results and gap map
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ConceptView:
    result: ConceptResult
    name: str
    gap: LearningGap | None


@dataclass(frozen=True)
class ResultsView:
    session: AssessmentSession
    overall: Stats
    practice: Stats | None
    concepts: list[ConceptView]
    summary: str


def results(db: Session, student_id: uuid.UUID, session_id: str) -> ResultsView:
    session = get_session(db, student_id, session_id)
    if session.phase == "retest":
        raise AppError(409, "not_a_check", "This is a retest, not a PROVE IT check.")
    if session.completed_at is None:
        raise AppError(409, "results_not_ready", "Finish PROVE IT to see your results.")

    attempts = _scored_attempts(db, session.id, "prove")
    gaps = {g.concept_id: g for g in db.scalars(select(LearningGap).where(LearningGap.session_id == session.id))}
    names = {c: concept_name(c) for c in session.concept_ids}
    concept_results = [score_concept(c, attempts) for c in session.concept_ids]
    practice_attempts = _scored_attempts(db, session.id, "practice")
    return ResultsView(
        session=session,
        overall=stats(attempts),
        practice=stats(practice_attempts) if practice_attempts else None,
        concepts=[ConceptView(r, names[r.concept_id], gaps.get(r.concept_id)) for r in concept_results],
        summary=summary_text(concept_results, names),
    )


# ---------------------------------------------------------------------------
# One gap (contract C3)
# ---------------------------------------------------------------------------


def gap_dict(gap: LearningGap) -> dict:
    return {
        "gap_id": str(gap.id),
        "concept_id": gap.concept_id,
        "concept_name": concept_name(gap.concept_id),
        "level": gap.level,
        "independent_score": gap.initial_score,  # 0–100
        "confidence": gap.confidence,  # 0–100
        "confidence_gap": gap.confidence_gap,  # points
        # Extra fields beyond C3:
        "gap_type": gap.gap_type,
        "gap_type_text": GAP_TYPE_TEXT.get(gap.gap_type, ""),
        "status": gap.status,
        "latest_score": gap.latest_score,
        "session_id": str(gap.session_id),
    }


def get_gap(db: Session, student_id: uuid.UUID | str, gap_id: str | uuid.UUID) -> dict | None:
    """Contract C3 for Python callers (Asef's remediation). None if missing or not this student's."""
    sid = _parse_id(student_id)
    if sid is None:
        return None
    try:
        return gap_dict(_owned_gap(db, sid, gap_id))
    except AppError:
        return None


# ---------------------------------------------------------------------------
# Retest
# ---------------------------------------------------------------------------


def start_retest(db: Session, student_id: uuid.UUID, gap_id: str) -> tuple[LearningGap, Retest]:
    """Create a retest session with fresh questions, or resume the unfinished one."""
    gap = _owned_gap(db, student_id, gap_id)
    open_retest = db.scalar(select(Retest).where(Retest.gap_id == gap.id, Retest.completed_at.is_(None)))
    if open_retest is not None:
        return gap, open_retest

    session = AssessmentSession(student_id=student_id, concept_ids=[gap.concept_id], phase="retest")
    db.add(session)
    db.flush()  # assigns session.id, used to seed the questions
    generate_phase_questions(db, session, "retest")
    retest = Retest(gap_id=gap.id, session_id=session.id)
    db.add(retest)
    db.commit()
    return gap, retest


@dataclass(frozen=True)
class RetestView:
    gap: LearningGap
    retest: Retest
    level: str


def complete_retest(db: Session, student_id: uuid.UUID, session_id: str) -> RetestView:
    """Score the retest, record mastery, update the gap (closed at >= 80). Idempotent."""
    session = get_session(db, student_id, session_id)
    retest = db.scalar(select(Retest).where(Retest.session_id == session.id))
    if session.phase != "retest" or retest is None:
        raise AppError(409, "not_a_retest", "This session isn't a retest.")
    gap = db.get(LearningGap, retest.gap_id)
    assert gap is not None
    if retest.completed_at is not None:
        return RetestView(gap, retest, level_for(retest.score or 0))
    _require_all_answered(db, session, "retest")

    r = score_concept(gap.concept_id, _scored_attempts(db, session.id, "retest"))
    now = utcnow()
    retest.score = r.stats.score
    retest.confidence = r.stats.confidence
    retest.improvement = round(r.stats.score - gap.initial_score, 1)
    retest.completed_at = now
    db.add(MasteryRecord(
        student_id=student_id, concept_id=gap.concept_id, session_id=session.id, source="retest",
        score=r.stats.score, confidence=r.stats.confidence, level=r.level,
    ))
    gap.latest_score = r.stats.score
    if r.stats.score >= CLEARED_MIN and gap.status != "closed":
        gap.status = "closed"
        gap.closed_at = now
    session.completed_at = now
    db.commit()
    return RetestView(gap, retest, r.level)


# ---------------------------------------------------------------------------
# Progress
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProgressItem:
    concept_id: str
    concept_name: str
    before: float  # latest PROVE IT score
    after: float | None  # latest retest score since then
    improvement: float | None
    level_now: str
    status: str  # "cleared" (never a gap) | "open" | "closed"
    gap_id: str | None


def progress(db: Session, student_id: uuid.UUID) -> list[ProgressItem]:
    records = list(db.scalars(
        select(MasteryRecord).where(MasteryRecord.student_id == student_id).order_by(MasteryRecord.recorded_at)
    ))
    items: list[ProgressItem] = []
    for concept_id in dict.fromkeys(r.concept_id for r in records):
        mine = [r for r in records if r.concept_id == concept_id]
        prove_idx = max((i for i, r in enumerate(mine) if r.source == "prove"), default=None)
        if prove_idx is None:
            continue
        before = mine[prove_idx]
        later = mine[prove_idx + 1:]
        after = later[-1] if later else None
        gap = db.scalar(select(LearningGap).where(
            LearningGap.session_id == before.session_id, LearningGap.concept_id == concept_id
        ))
        items.append(ProgressItem(
            concept_id=concept_id,
            concept_name=concept_name(concept_id),
            before=before.score,
            after=after.score if after else None,
            improvement=round(after.score - before.score, 1) if after else None,
            level_now=(after or before).level,
            status=gap.status if gap else "cleared",
            gap_id=str(gap.id) if gap else None,
        ))
    return items
