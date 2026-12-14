"""Text cleaning that keeps source identity: it only joins broken lines,
normalises whitespace, and drops running headers/footers."""

from __future__ import annotations

import re

# Join a word hyphenated across a line break ("equa-\ntion" -> "equation").
# Requires lowercase letters on both sides so maths such as "3x-\n2" is left alone.
_HYPHEN_BREAK = re.compile(r"([a-z]{2})-\n([a-z]{2})")
_LINE_BREAK = re.compile(r"[ \t]*\n[ \t]*")
_SPACES = re.compile(r"[ \t ]+")
_DIGITS = re.compile(r"\d+")

HEADER_MAX_CHARS = 120
MIN_PAGES_FOR_HEADER_DETECTION = 4


def clean_block(text: str) -> str:
    text = text.replace("\r", "")
    text = _HYPHEN_BREAK.sub(r"\1\2", text)
    text = _LINE_BREAK.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def _normalise(block: str) -> str:
    return _DIGITS.sub("#", block.lower()).strip()


def _edge_positions(count: int) -> set[int]:
    """Block positions where running headers/footers live: the top and bottom of the page."""
    width = 2 if count >= 5 else 1
    return set(range(min(width, count))) | set(range(max(0, count - width), count))


def find_repeated_blocks(pages: list[list[str]]) -> set[str]:
    """Short top/bottom blocks (after digit normalisation) that appear on at least half the pages.

    Only page edges are considered, so repeated content in the body (e.g. "x = 3")
    is never removed.
    """
    if len(pages) < MIN_PAGES_FOR_HEADER_DETECTION:
        return set()
    counts: dict[str, int] = {}
    for blocks in pages:
        edges = _edge_positions(len(blocks))
        keys = {_normalise(b) for i, b in enumerate(blocks) if i in edges and len(b) <= HEADER_MAX_CHARS}
        for key in keys:
            counts[key] = counts.get(key, 0) + 1
    threshold = max(3, len(pages) / 2)
    return {key for key, count in counts.items() if count >= threshold}


def clean_pages(pages_blocks: list[list[str]]) -> list[str]:
    """Return one cleaned text per page; paragraphs separated by blank lines."""
    cleaned = [[clean_block(b) for b in blocks] for blocks in pages_blocks]
    cleaned = [[b for b in blocks if b] for blocks in cleaned]
    repeated = find_repeated_blocks(cleaned)
    texts: list[str] = []
    for blocks in cleaned:
        edges = _edge_positions(len(blocks))
        kept = [b for i, b in enumerate(blocks) if not (i in edges and _normalise(b) in repeated)]
        texts.append("\n\n".join(kept))
    return texts
