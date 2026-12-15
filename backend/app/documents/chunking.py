"""Page-bounded chunking.

Chunks are contiguous slices of one page's text, so every chunk has exactly one
page and exact offsets back into that page. Chunks prefer to end at paragraph
or sentence boundaries.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass

MIN_CHARS = 800
MAX_CHARS = 1200
OVERLAP_CHARS = 150

_PARAGRAPH_END = re.compile(r"\n\n+")
_SENTENCE_END = re.compile(r"[.!?;:]\s+")


@dataclass(frozen=True)
class ChunkSpan:
    start: int
    end: int
    text: str


def _split_points(text: str) -> list[int]:
    points = {m.end() for m in _PARAGRAPH_END.finditer(text)}
    points |= {m.end() for m in _SENTENCE_END.finditer(text)}
    return sorted(points)


def _trim(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


def chunk_page_text(
    text: str,
    min_chars: int = MIN_CHARS,
    max_chars: int = MAX_CHARS,
    overlap: int = OVERLAP_CHARS,
) -> list[ChunkSpan]:
    n = len(text)
    if not text.strip():
        return []
    points = _split_points(text)
    spans: list[ChunkSpan] = []
    start = 0
    while start < n:
        if n - start <= max_chars:
            end = n
        else:
            low, high = start + min_chars, start + max_chars
            candidates = [p for p in points if low <= p <= high] or [p for p in points if start < p <= high]
            if candidates:
                end = candidates[-1]
            else:
                space = text.rfind(" ", start + 1, high)
                end = space if space > start else high
        s, e = _trim(text, start, end)
        if e > s:
            spans.append(ChunkSpan(start=s, end=e, text=text[s:e]))
        if end >= n:
            break
        next_start = max(end - overlap, start + 1)
        space = text.find(" ", next_start, end)
        if space != -1:
            next_start = space + 1
        start = next_start
    return spans


def make_chunk_id(document_id: uuid.UUID, page_index: int, n: int) -> str:
    return f"{document_id.hex[:12]}-p{page_index:04d}-{n:02d}"
