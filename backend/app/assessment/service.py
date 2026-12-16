"""Assessment flow: sessions, phases, question delivery, confidence-first answers (Dibya).

Rules enforced here (never only in the UI):
- A session belongs to one student; anyone else gets "not found".
- Phases only move forward: warm-up -> practice -> PROVE IT. Warm-up and practice may be
  skipped. Once PROVE IT starts there is no way back (closed-book).
- Only questions of the session's current phase can be answered.
- Confidence must be recorded before the answer (409 confidence_required otherwise).
- One answer per question.
- PROVE IT and retest answers are stored without revealing correctness.
- Questions are generated when a phase starts, fresh against everything this student has seen.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.assessment.models import AssessmentSession, Attempt, Question
from app.concepts.concepts import get_concept, is_valid_concept_id
from app.core.db import utcnow
from app.core.errors import AppError
from app.mastery.config import CONFIDENCE_MAX, CONFIDENCE_MIN, QUESTIONS_PER_CONCEPT
from app.questions.answers import AnswerFormatError, check_answer
from app.questions.generator import GenerationError, difficulty_plan, generate_question

MAX_CONCEPTS_PER_SESSION = 5
STARTABLE_PHASES = ("warmup", "practice", "prove")
_ORDER = {"created": 0, "warmup": 1, "practice": 2, "prove": 3}
REVEALS_CORRECTNESS = frozenset({"warmup", "practice"})


# ---------------------------------------------------------------------------
# Lookups with ownership checks
# ---------------------------------------------------------------------------


def _parse_id(raw: str | uuid.UUID) -> uuid.UUID | None:
    if isinstance(raw, uuid.UUID):
        return raw
    try:
        return uuid.UUID(str(raw))
    except ValueError:
        return None


def _session_not_found() -> AppError:
    return AppError(404, "session_not_found", "We couldn't find that session.")


def _question_not_found() -> AppError:
    return AppError(404, "question_not_found", "We couldn't find that question.")


def get_session(db: Session, student_id: uuid.UUID, session_id: str | uuid.UUID) -> AssessmentSession:
    sid = _parse_id(session_id)
    session = db.get(AssessmentSession, sid) if sid else None
    if session is None or session.student_id != student_id:
        raise _session_not_found()
    return session


def _get_question(db: Session, student_id: uuid.UUID, question_id: str | uuid.UUID) -> tuple[Question, AssessmentSession]:
    qid = _parse_id(question_id)
    question = db.get(Question, qid) if qid else None
    if question is None:
        raise _question_not_found()
    session = db.get(AssessmentSession, question.session_id)
    if session is None or session.student_id != student_id:
        raise _question_not_found()
    return question, session


def _attempt_for(db: Session, question_id: uuid.UUID) -> Attempt | None:
    return db.scalar(select(Attempt).where(Attempt.question_id == question_id))


# ---------------------------------------------------------------------------
# Sessions and phases
# ---------------------------------------------------------------------------


def create_session(db: Session, student_id: uuid.UUID, concept_ids: list[str]) -> AssessmentSession:
    cleaned = list(dict.fromkeys(concept_ids))  # de-duplicate, keep order
    if not cleaned:
        raise AppError(422, "no_concepts", "Choose at least one topic.")
    if len(cleaned) > MAX_CONCEPTS_PER_SESSION:
        raise AppError(422, "too_many_concepts", f"Choose at most {MAX_CONCEPTS_PER_SESSION} topics.")
    unknown = [c for c in cleaned if not is_valid_concept_id(c)]
    if unknown:
        raise AppError(422, "unknown_concept", "One of the chosen topics isn't available.")
    session = AssessmentSession(student_id=student_id, concept_ids=cleaned, phase="created")
    db.add(session)
    db.commit()
    return session


def start_phase(db: Session, student_id: uuid.UUID, session_id: str, phase: str) -> AssessmentSession:
    session = get_session(db, student_id, session_id)
    if phase not in STARTABLE_PHASES:
        raise AppError(404, "unknown_phase", "That step doesn't exist.")
    if session.phase == "retest" or session.completed_at is not None:
        raise AppError(409, "session_complete", "This session is already finished.")
    if session.phase == phase:
        return session  # idempotent: reloading the page doesn't regenerate questions
    if session.phase == "prove":
        raise AppError(409, "closed_book_locked", "PROVE IT has started. Finish it before going back.")
    if _ORDER[phase] < _ORDER[session.phase]:
        raise AppError(409, "phase_passed", "You've already moved past that step.")

    _generate_phase_questions(db, session, phase)
    session.phase = phase
    db.commit()
    return session


def _seen_for(db: Session, student_id: uuid.UUID, concept_id: str) -> tuple[set[str], set[str]]:
    """Fingerprints and answers of every question this student has been given for a concept."""
    rows = db.execute(
        select(Question.fingerprint, Question.correct_answer)
        .join(AssessmentSession, AssessmentSession.id == Question.session_id)
        .where(AssessmentSession.student_id == student_id, Question.concept_id == concept_id)
    ).all()
    return {r[0] for r in rows}, {r[1] for r in rows}


def _generate_phase_questions(db: Session, session: AssessmentSession, phase: str) -> None:
    """Create this phase's questions, interleaving concepts (easiest first)."""
    n = QUESTIONS_PER_CONCEPT[phase]
    plans = {c: difficulty_plan(c, phase, n) for c in session.concept_ids}
    seen = {c: _seen_for(db, session.student_id, c) for c in session.concept_ids}
    position = 0
    try:
        for i in range(n):
            for concept_id in session.concept_ids:
                fps, answers = seen[concept_id]
                q = generate_question(
                    concept_id=concept_id,
                    phase=phase,
                    difficulty=plans[concept_id][i],
                    student_id=str(session.student_id),
                    session_id=str(session.id),
                    slot=f"{phase}:{concept_id}:{i}",
                    seen_fingerprints=fps,
                    seen_answers=answers,
                )
                fps.add(q.fingerprint)
                answers.add(q.correct_answer)
                db.add(Question(
                    session_id=session.id,
                    phase=phase,
                    position=position,
                    concept_id=q.concept_id,
                    template_id=q.template_id,
                    difficulty=q.difficulty,
                    question_type=q.question_type,
                    params=q.params,
                    prompt=q.prompt,
                    correct_answer=q.correct_answer,
                    fingerprint=q.fingerprint,
                ))
                position += 1
    except GenerationError as exc:
        db.rollback()
        raise AppError(
            503, "questions_unavailable", "We couldn't prepare fresh questions. Please try again."
        ) from exc


# ---------------------------------------------------------------------------
# Delivery
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DeliveredQuestion:
    question: Question
    index: int  # 0-based among this phase's questions
    total: int
    confidence: int | None


def phase_questions(db: Session, session_id: uuid.UUID, phase: str) -> list[Question]:
    return list(db.scalars(
        select(Question).where(Question.session_id == session_id, Question.phase == phase).order_by(Question.position)
    ))


def answered_ids(db: Session, question_ids: list[uuid.UUID]) -> set[uuid.UUID]:
    if not question_ids:
        return set()
    return set(db.scalars(
        select(Attempt.question_id).where(Attempt.question_id.in_(question_ids), Attempt.answered_at.is_not(None))
    ))


def next_question(db: Session, student_id: uuid.UUID, session_id: str) -> DeliveredQuestion | None:
    """The first unanswered question of the current phase, or None when the phase is done."""
    session = get_session(db, student_id, session_id)
    if session.phase not in ("warmup", "practice", "prove", "retest"):
        raise AppError(409, "phase_not_started", "Start a step before asking for questions.")
    questions = phase_questions(db, session.id, session.phase)
    done = answered_ids(db, [q.id for q in questions])
    for i, q in enumerate(questions):
        if q.id not in done:
            attempt = _attempt_for(db, q.id)
            return DeliveredQuestion(q, i, len(questions), attempt.confidence if attempt else None)
    return None


def progress(db: Session, session: AssessmentSession) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for phase in ("warmup", "practice", "prove", "retest"):
        qs = phase_questions(db, session.id, phase)
        if qs:
            out[phase] = {"answered": len(answered_ids(db, [q.id for q in qs])), "total": len(qs)}
    return out


# ---------------------------------------------------------------------------
# Confidence, then answer
# ---------------------------------------------------------------------------


def _check_open(question: Question, session: AssessmentSession) -> None:
    if session.completed_at is not None or question.phase != session.phase:
        raise AppError(409, "phase_closed", "This question is no longer open.")


def set_confidence(db: Session, student_id: uuid.UUID, question_id: str, value: int) -> Attempt:
    question, session = _get_question(db, student_id, question_id)
    _check_open(question, session)
    if not CONFIDENCE_MIN <= value <= CONFIDENCE_MAX:
        raise AppError(422, "invalid_confidence", "Confidence must be between 0 and 100.")
    attempt = _attempt_for(db, question.id)
    if attempt is not None and attempt.answered_at is not None:
        raise AppError(409, "already_answered", "You've already answered this question.")
    if attempt is None:
        attempt = Attempt(question_id=question.id, student_id=student_id)
        db.add(attempt)
    attempt.confidence = value
    attempt.confidence_at = utcnow()
    db.commit()
    return attempt


@dataclass(frozen=True)
class AnswerResult:
    question: Question
    is_correct: bool | None  # None while correctness is hidden (PROVE IT, retest)
    correct_answer: str | None


def submit_answer(db: Session, student_id: uuid.UUID, question_id: str, raw: str) -> AnswerResult:
    question, session = _get_question(db, student_id, question_id)
    _check_open(question, session)
    attempt = _attempt_for(db, question.id)
    if attempt is not None and attempt.answered_at is not None:
        raise AppError(409, "already_answered", "You've already answered this question.")
    if attempt is None or attempt.confidence is None:
        raise AppError(409, "confidence_required", "Choose how sure you are before answering.")
    try:
        correct = check_answer(question.question_type, raw, question.correct_answer)
    except AnswerFormatError as exc:
        # Not counted as an attempt: the student can fix the format and resubmit.
        raise AppError(422, "answer_format", exc.message) from None

    attempt.answer_raw = raw.strip()
    attempt.is_correct = correct
    attempt.answered_at = utcnow()
    db.commit()

    if question.phase in REVEALS_CORRECTNESS:
        return AnswerResult(question, correct, question.correct_answer)
    return AnswerResult(question, None, None)


def concept_name(concept_id: str) -> str:
    return get_concept(concept_id).name
