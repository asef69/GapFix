"""Page-preserving text extraction with PyMuPDF.

Page numbers, page labels and chapter/section names come only from the PDF
itself. When the PDF has no table of contents or no page labels, the values
stay empty; they are never guessed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pymupdf


class ExtractionError(Exception):
    """A problem the student should see, with a plain-language message."""

    def __init__(self, user_message: str) -> None:
        super().__init__(user_message)
        self.user_message = user_message


@dataclass(frozen=True)
class RawPage:
    page_index: int  # 1-based physical page
    page_label: str | None  # printed page number, if the PDF defines labels
    blocks: list[str]  # text blocks in reading order


@dataclass(frozen=True)
class TocEntry:
    level: int
    title: str
    page_index: int


@dataclass(frozen=True)
class Extracted:
    pages: list[RawPage]
    toc: list[TocEntry]
    has_page_labels: bool


def extract(path: Path, max_pages: int) -> Extracted:
    try:
        pdf = pymupdf.open(path)
    except Exception as exc:
        raise ExtractionError("We couldn't open this PDF. It may be damaged.") from exc

    with pdf:
        if pdf.needs_pass:
            raise ExtractionError("Password-protected PDFs aren't supported.")
        if pdf.page_count == 0:
            raise ExtractionError("This PDF has no pages.")
        if pdf.page_count > max_pages:
            raise ExtractionError(f"This PDF has more than {max_pages} pages. Please upload only the chapters you need.")

        toc = [
            TocEntry(level=level, title=" ".join(title.split()), page_index=page)
            for level, title, page in pdf.get_toc(simple=True)
            if page >= 1 and title.strip()
        ]

        pages: list[RawPage] = []
        has_labels = False
        for index, page in enumerate(pdf, start=1):
            label = (page.get_label() or "").strip() or None
            has_labels = has_labels or label is not None
            blocks = [
                block[4]
                for block in page.get_text("blocks", sort=True)
                if block[6] == 0 and block[4].strip()
            ]
            pages.append(RawPage(page_index=index, page_label=label, blocks=blocks))

    return Extracted(pages=pages, toc=toc, has_page_labels=has_labels)


def assign_structure(page_count: int, toc: list[TocEntry]) -> list[tuple[str | None, str | None]]:
    """Map each page (index 0 = page 1) to (chapter, section) from the TOC.

    Chapter = latest level-1 entry starting on or before the page.
    Section = latest level-2 entry starting on or before the page, within that chapter.
    """
    entries = sorted(toc, key=lambda e: e.page_index)  # stable: keeps TOC order on ties
    result: list[tuple[str | None, str | None]] = []
    for page in range(1, page_count + 1):
        chapter: TocEntry | None = None
        section: TocEntry | None = None
        for entry in entries:
            if entry.page_index > page:
                break
            if entry.level == 1:
                chapter, section = entry, None
            elif entry.level == 2 and (chapter is None or entry.page_index >= chapter.page_index):
                section = entry
        result.append((chapter.title if chapter else None, section.title if section else None))
    return result
