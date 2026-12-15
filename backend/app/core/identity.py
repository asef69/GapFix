"""Anonymous student identity (contract C8).

Each browser gets a signed cookie holding a random student id. This is
prototype identity, not authentication: it only keeps one student's documents
and results apart from another's.
"""

from __future__ import annotations

import hashlib
import hmac
import uuid

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.models import Student

COOKIE_NAME = "gapfix_student"
COOKIE_MAX_AGE = 60 * 60 * 24 * 180  # 180 days


def _signature(student_id: str) -> str:
    key = get_settings().app_secret.encode()
    return hmac.new(key, student_id.encode(), hashlib.sha256).hexdigest()[:32]


def sign_student_id(student_id: uuid.UUID) -> str:
    value = str(student_id)
    return f"{value}.{_signature(value)}"


def verify_cookie(raw: str | None) -> uuid.UUID | None:
    if not raw or "." not in raw:
        return None
    value, _, signature = raw.rpartition(".")
    if not hmac.compare_digest(signature, _signature(value)):
        return None
    try:
        return uuid.UUID(value)
    except ValueError:
        return None


def get_current_student(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> Student:
    """FastAPI dependency. Returns the caller's student, creating one on first visit."""
    student_id = verify_cookie(request.cookies.get(COOKIE_NAME))
    if student_id is not None:
        student = db.get(Student, student_id)
        if student is not None:
            return student

    student = Student()
    db.add(student)
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        sign_student_id(student.id),
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )
    return student
