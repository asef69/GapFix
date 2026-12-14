from app.documents.chunking import MAX_CHARS, chunk_page_text, make_chunk_id
from app.documents.cleaning import clean_block, clean_pages
from app.documents.extraction import TocEntry, assign_structure


def test_dehyphenation_joins_words_but_not_maths():
    assert clean_block("an equa-\ntion here") == "an equation here"
    assert clean_block("solve 3x-\n2 = 7") == "solve 3x- 2 = 7"
    assert clean_block("line one\nline two") == "line one line two"


def test_running_headers_and_footers_are_removed():
    pages = [["Elementary Algebra 2e", f"Body text number {i} about factoring.", f"Page {i}"] for i in range(1, 7)]
    texts = clean_pages(pages)
    for i, text in enumerate(texts, start=1):
        assert "Elementary Algebra" not in text
        assert f"Page {i}" not in text
        assert f"Body text number {i}" in text


def test_repeated_body_content_is_kept():
    pages = [["Header", "x = 3", "Body paragraph about factoring.", f"Page {i}"] for i in range(1, 7)]
    assert all("x = 3" in t for t in clean_pages(pages))


def test_no_header_detection_on_short_documents():
    pages = [["Same title", "Body"]] * 3
    assert all("Same title" in t for t in clean_pages(pages))


def test_chunks_are_exact_slices_within_size_limits():
    paragraph = "To complete the square, add the square of half the coefficient. " * 12
    text = "\n\n".join([paragraph] * 6)
    spans = chunk_page_text(text)
    assert len(spans) > 1
    for span in spans:
        assert text[span.start : span.end] == span.text
        assert len(span.text) <= MAX_CHARS
    # Every character of the page is in some chunk (overlap allowed, gaps not).
    covered = set()
    for span in spans:
        covered.update(range(span.start, span.end))
    assert all(i in covered for i, ch in enumerate(text) if not ch.isspace())


def test_text_without_any_boundaries_still_chunks():
    text = "x" * 5000
    spans = chunk_page_text(text)
    assert spans and all(len(s.text) <= MAX_CHARS for s in spans)
    assert spans[-1].end == len(text)


def test_short_and_empty_pages():
    assert chunk_page_text("   \n\n ") == []
    [span] = chunk_page_text("  Short page.  ")
    assert span.text == "Short page."


def test_chunk_id_format():
    import uuid

    doc = uuid.UUID("12345678123456781234567812345678")
    assert make_chunk_id(doc, 7, 3) == "123456781234-p0007-03"


def test_structure_comes_only_from_toc():
    toc = [
        TocEntry(1, "Chapter 9 Quadratic Equations", 2),
        TocEntry(2, "9.1 Square Root Property", 2),
        TocEntry(2, "9.2 Completing the Square", 4),
        TocEntry(1, "Chapter 10", 6),
    ]
    structure = assign_structure(7, toc)
    assert structure[0] == (None, None)
    assert structure[1] == ("Chapter 9 Quadratic Equations", "9.1 Square Root Property")
    assert structure[3] == ("Chapter 9 Quadratic Equations", "9.2 Completing the Square")
    assert structure[5] == ("Chapter 10", None)
    assert assign_structure(3, []) == [(None, None)] * 3
