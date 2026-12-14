"""Real PDF page view (P1): render the student's own page as a PNG and locate
the cited passage on it. Never renders a substitute page or a guessed highlight."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

import pymupdf

from app.documents import storage

RENDER_ZOOM = 2.0
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def render_page_png(student_id: uuid.UUID, document_id: uuid.UUID, stored_name: str, page_index: int) -> Path:
    cache_dir = storage.page_cache_dir(document_id)
    target = cache_dir / f"{page_index:04d}@{RENDER_ZOOM:g}x.png"
    if target.exists():
        return target
    cache_dir.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(storage.stored_path(student_id, stored_name)) as pdf:
        page = pdf[page_index - 1]
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(RENDER_ZOOM, RENDER_ZOOM))
        partial = target.with_suffix(".part")
        partial.write_bytes(pixmap.tobytes("png"))
        partial.replace(target)
    return target


def _snippets(passage: str, max_snippets: int = 4) -> list[str]:
    """Short phrases from the passage that are likely to appear verbatim on the page."""
    snippets: list[str] = []
    for sentence in _SENTENCE.split(passage):
        words = sentence.split()
        if len(words) < 4:
            continue
        snippets.append(" ".join(words[:8]))
        if len(snippets) >= max_snippets:
            break
    return snippets


def highlight_rects(
    student_id: uuid.UUID, stored_name: str, page_index: int, passage: str
) -> list[dict[str, float]]:
    """Rectangles (as fractions of page width/height) where passage phrases appear."""
    rects: list[dict[str, float]] = []
    with pymupdf.open(storage.stored_path(student_id, stored_name)) as pdf:
        page = pdf[page_index - 1]
        width, height = page.rect.width, page.rect.height
        seen: set[tuple[int, int, int, int]] = set()
        for snippet in _snippets(passage):
            for rect in page.search_for(snippet):
                key = (round(rect.x0), round(rect.y0), round(rect.x1), round(rect.y1))
                if key in seen:
                    continue
                seen.add(key)
                rects.append(
                    {
                        "x0": max(0.0, rect.x0 / width),
                        "y0": max(0.0, rect.y0 / height),
                        "x1": min(1.0, rect.x1 / width),
                        "y1": min(1.0, rect.y1 / height),
                    }
                )
    return rects
