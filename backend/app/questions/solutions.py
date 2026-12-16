"""Contract C6: worked solutions for Asef's guarded practice helper.

    worked_solution(question_id) -> list[str]     deterministic steps from the template's solver
    has_attempt(student_id, question_id) -> bool  True once the student has submitted an answer

The helper shows the worked solution only when has_attempt() is True. Steps
come from the template, never from the LLM (the LLM may only rephrase them).
Both functions open their own database session, so callers need no setup.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.assessment.models import Attempt, Question
from app.core.db import session_scope
from app.questions.generator import steps_for


def _as_uuid(value: str | uuid.UUID) -> uuid.UUID | None:
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except ValueError:
        return None


def worked_solution(question_id: str | uuid.UUID) -> list[str]:
    """Steps for a stored question. Empty list if the question doesn't exist."""
    qid = _as_uuid(question_id)
    if qid is None:
        return []
    with session_scope() as db:
        question = db.get(Question, qid)
        if question is None:
            return []
        return steps_for(question.template_id, question.params)


def has_attempt(student_id: str | uuid.UUID, question_id: str | uuid.UUID) -> bool:
    """True if this student has submitted an answer to this question."""
    sid, qid = _as_uuid(student_id), _as_uuid(question_id)
    if sid is None or qid is None:
        return False
    with session_scope() as db:
        return db.scalar(
            select(Attempt.id).where(
                Attempt.question_id == qid,
                Attempt.student_id == sid,
                Attempt.answered_at.is_not(None),
            )
        ) is not None
