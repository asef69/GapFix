"""Assessment API (Dibya). Mounted under /api by app/main.py.

POST /api/sessions                          { concept_ids }
GET  /api/sessions/{id}
POST /api/sessions/{id}/phase/{phase}       warmup | practice | prove
GET  /api/sessions/{id}/next-question
POST /api/questions/{id}/confidence         { value: 0-100 }
POST /api/questions/{id}/answer             { answer }   -> 409 confidence_required without confidence
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.assessment import service
from app.assessment.models import AssessmentSession
from app.core.db import get_db
from app.core.identity import get_current_student
from app.core.models import Student

router = APIRouter(tags=["assessment"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class SessionIn(BaseModel):
    concept_ids: list[str] = Field(min_length=1, max_length=service.MAX_CONCEPTS_PER_SESSION)


class ConceptRef(BaseModel):
    id: str
    name: str


class PhaseProgress(BaseModel):
    answered: int
    total: int


class SessionOut(BaseModel):
    session_id: str
    phase: str
    concepts: list[ConceptRef]
    progress: dict[str, PhaseProgress]
    started_at: datetime
    completed_at: datetime | None


class QuestionOut(BaseModel):
    """What the student sees. Never includes the correct answer or the parameters."""

    question_id: str
    session_id: str
    phase: str
    number: int  # 1-based within the phase
    total: int
    concept_id: str
    concept_name: str
    difficulty: int
    question_type: str
    prompt: str
    confidence: int | None


class NextQuestionOut(BaseModel):
    done: bool
    question: QuestionOut | None


class ConfidenceIn(BaseModel):
    value: int = Field(ge=0, le=100)


class ConfidenceOut(BaseModel):
    question_id: str
    confidence: int


class AnswerIn(BaseModel):
    answer: str = Field(max_length=200)


class AnswerOut(BaseModel):
    question_id: str
    phase: str
    accepted: bool
    is_correct: bool | None  # null in PROVE IT and retest: results come after the whole check
    correct_answer: str | None


def _session_out(db: Session, session: AssessmentSession) -> SessionOut:
    return SessionOut(
        session_id=str(session.id),
        phase=session.phase,
        concepts=[ConceptRef(id=c, name=service.concept_name(c)) for c in session.concept_ids],
        progress={k: PhaseProgress(**v) for k, v in service.progress(db, session).items()},
        started_at=session.started_at,
        completed_at=session.completed_at,
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post("/sessions", status_code=201, response_model=SessionOut)
def create_session(
    body: SessionIn,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> SessionOut:
    return _session_out(db, service.create_session(db, student.id, body.concept_ids))


@router.get("/sessions/{session_id}", response_model=SessionOut)
def get_session(
    session_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> SessionOut:
    return _session_out(db, service.get_session(db, student.id, session_id))


@router.post("/sessions/{session_id}/phase/{phase}", response_model=SessionOut)
def start_phase(
    session_id: str,
    phase: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> SessionOut:
    return _session_out(db, service.start_phase(db, student.id, session_id, phase))


@router.get("/sessions/{session_id}/next-question", response_model=NextQuestionOut)
def next_question(
    session_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> NextQuestionOut:
    delivered = service.next_question(db, student.id, session_id)
    if delivered is None:
        return NextQuestionOut(done=True, question=None)
    q = delivered.question
    return NextQuestionOut(
        done=False,
        question=QuestionOut(
            question_id=str(q.id),
            session_id=str(q.session_id),
            phase=q.phase,
            number=delivered.index + 1,
            total=delivered.total,
            concept_id=q.concept_id,
            concept_name=service.concept_name(q.concept_id),
            difficulty=q.difficulty,
            question_type=q.question_type,
            prompt=q.prompt,
            confidence=delivered.confidence,
        ),
    )


@router.post("/questions/{question_id}/confidence", response_model=ConfidenceOut)
def set_confidence(
    question_id: str,
    body: ConfidenceIn,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> ConfidenceOut:
    attempt = service.set_confidence(db, student.id, question_id, body.value)
    return ConfidenceOut(question_id=str(attempt.question_id), confidence=attempt.confidence or 0)


@router.post("/questions/{question_id}/answer", response_model=AnswerOut)
def submit_answer(
    question_id: str,
    body: AnswerIn,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> AnswerOut:
    result = service.submit_answer(db, student.id, question_id, body.answer)
    return AnswerOut(
        question_id=str(result.question.id),
        phase=result.question.phase,
        accepted=True,
        is_correct=result.is_correct,
        correct_answer=result.correct_answer,
    )
