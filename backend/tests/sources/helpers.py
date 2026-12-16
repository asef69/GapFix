"""Test helpers for Asef's half: offline embedder, fake LLM, PDF factory, gap factory."""

from __future__ import annotations

import re
import uuid
import zlib
from collections.abc import Sequence
from pathlib import Path

import pymupdf

from app.llm.gemini import LLMUnavailable


class HashingEmbedder:
    """Deterministic bag-of-words embedder: no network, no model download."""

    model_name = "test-hashing-embedder"

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        for token in re.findall(r"[a-z]+", text.lower()):
            if len(token) > 2:
                vector[zlib.crc32(token.encode()) % self.dim] += 1.0
        norm = sum(v * v for v in vector) ** 0.5 or 1.0
        return [v / norm for v in vector]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


class FakeLLM:
    model_name = "fake-llm"

    def __init__(self, reply: str | None = None, fail: bool = False) -> None:
        self.reply = reply or (
            "This passage shows how to complete the square step by step. "
            "Move the constant to the other side, then add the square of half the x coefficient to both sides."
        )
        self.fail = fail
        self.calls = 0

    def generate(self, system: str, user: str, *, max_output_tokens: int = 2048) -> str:
        self.calls += 1
        if self.fail:
            raise LLMUnavailable("fake failure")
        return self.reply


def make_pdf(
    path: Path,
    pages: list[str | list[str]],
    toc: list[list] | None = None,
    labels_start: int | None = None,
) -> Path:
    """Write a PDF. Each page is one text, or a list of paragraphs placed top to bottom."""
    pdf = pymupdf.open()
    for content in pages:
        page = pdf.new_page()
        paragraphs = [content] if isinstance(content, str) else content
        y = 50.0
        for paragraph in paragraphs:
            if not paragraph:
                continue
            rect = pymupdf.Rect(50, y, 545, y + 200)
            page.insert_textbox(rect, paragraph, fontsize=10)
            y += 210
    if toc:
        pdf.set_toc(toc)
    if labels_start is not None:
        pdf.set_page_labels([{"startpage": 0, "prefix": "", "style": "D", "firstpagenum": labels_start}])
    pdf.save(path)
    pdf.close()
    return path


LINEAR_TEXT = (
    "Solving linear equations. To solve a linear equation, isolate the variable using the addition "
    "property of equality and the multiplication property of equality. Example: 3x + 5 = 20, so 3x = 15 and x = 5."
)
COMPLETING_TEXT = (
    "Solve by completing the square. Move the constant term to the right side. Add the square of half "
    "the coefficient of x to both sides to make a perfect square trinomial, then take square roots of both sides."
)
QUADRATIC_TEXT = (
    "The quadratic formula. For ax^2 + bx + c = 0 the solutions are given by the quadratic formula. "
    "The discriminant b^2 - 4ac tells how many real solutions the equation has."
)


def upload(client, path: Path, filename: str | None = None, content_type: str = "application/pdf"):
    with open(path, "rb") as fh:
        return client.post("/api/documents", files={"file": (filename or path.name, fh, content_type)})


def make_gap(client, concept_id: str, *, score: float = 50.0, confidence: float = 90.0) -> str:
    """Create a learning gap for the client's student with Dibya's models (contract C3 data).

    Test setup only: the real app creates gaps when PROVE IT is completed.
    """
    from app.assessment.models import AssessmentSession
    from app.core.db import session_scope
    from app.core.identity import COOKIE_NAME
    from app.mastery.models import LearningGap

    if COOKIE_NAME not in client.cookies:
        client.get("/api/documents")  # the first request creates the anonymous student
    student_id = uuid.UUID(client.cookies[COOKIE_NAME].split(".")[0])

    with session_scope() as db:
        session = AssessmentSession(student_id=student_id, concept_ids=[concept_id], phase="prove")
        db.add(session)
        db.flush()
        gap = LearningGap(
            student_id=student_id,
            session_id=session.id,
            concept_id=concept_id,
            level="learning_gap" if score < 60 else "needs_reinforcement",
            gap_type="concept",
            initial_score=score,
            confidence=confidence,
            confidence_gap=confidence - score,
            latest_score=score,
        )
        db.add(gap)
        db.commit()
        return str(gap.id)
