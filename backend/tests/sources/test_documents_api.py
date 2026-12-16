from sqlalchemy import select

from app.core import db as db_module
from app.documents.models import DocumentChunk, DocumentPage
from tests.sources.helpers import COMPLETING_TEXT, LINEAR_TEXT, QUADRATIC_TEXT, make_pdf, upload


def _pages_and_chunks(document_id):
    import uuid

    with db_module.session_scope() as db:
        doc_id = uuid.UUID(document_id)
        pages = db.scalars(
            select(DocumentPage).where(DocumentPage.document_id == doc_id).order_by(DocumentPage.page_index)
        ).all()
        chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.document_id == doc_id)).all()
        return pages, chunks


def test_upload_processes_pdf_and_preserves_pages(client, env):
    pdf = make_pdf(
        env["tmp"] / "algebra.pdf",
        [LINEAR_TEXT, COMPLETING_TEXT, QUADRATIC_TEXT],
        toc=[[1, "Chapter 2 Linear Equations", 1], [1, "Chapter 9 Quadratics", 2], [2, "9.3 Completing the Square", 2], [2, "9.4 Quadratic Formula", 3]],
        labels_start=101,
    )
    response = upload(client, pdf)
    assert response.status_code == 202, response.text
    document_id = response.json()["id"]

    body = client.get(f"/api/documents/{document_id}").json()
    assert body["status"] == "ready"
    assert body["page_count"] == 3
    assert body["chunk_count"] >= 3
    assert body["has_toc"] is True and body["has_page_labels"] is True
    # The stored file name/path is never exposed.
    assert "stored_name" not in body and "uploads" not in response.text

    pages, chunks = _pages_and_chunks(document_id)
    assert [p.page_index for p in pages] == [1, 2, 3]
    assert [p.page_label for p in pages] == ["101", "102", "103"]
    assert "isolate the variable" in pages[0].text
    assert "completing the square" in pages[1].text
    assert "quadratic formula" in pages[2].text
    assert pages[1].chapter == "Chapter 9 Quadratics" and pages[1].section == "9.3 Completing the Square"

    page_text = {p.page_index: p.text for p in pages}
    for chunk in chunks:
        # Every chunk is an exact slice of exactly one page.
        assert page_text[chunk.page_index][chunk.char_start : chunk.char_end] == chunk.text
    tags = {c.page_index: c.concept_id for c in chunks}
    assert tags[2] == "completing_square"
    assert tags[3] == "quadratic_formula"


def test_pdf_without_toc_or_labels_has_no_invented_structure(client, env):
    pdf = make_pdf(env["tmp"] / "notes.pdf", [LINEAR_TEXT])
    document_id = upload(client, pdf).json()["id"]
    body = client.get(f"/api/documents/{document_id}").json()
    assert body["status"] == "ready"
    assert body["has_toc"] is False and body["has_page_labels"] is False
    assert len(body["warnings"]) == 2
    pages, chunks = _pages_and_chunks(document_id)
    assert pages[0].page_label is None and pages[0].chapter is None and pages[0].section is None
    assert all(c.chapter is None and c.section is None for c in chunks)


def test_blank_pages_are_flagged_and_not_chunked(client, env):
    pdf = make_pdf(env["tmp"] / "scan.pdf", [LINEAR_TEXT, ""])
    document_id = upload(client, pdf).json()["id"]
    body = client.get(f"/api/documents/{document_id}").json()
    assert body["low_text_pages"] == 1
    _, chunks = _pages_and_chunks(document_id)
    assert {c.page_index for c in chunks} == {1}


def test_pdf_with_no_text_fails_with_plain_message(client, env):
    pdf = make_pdf(env["tmp"] / "empty.pdf", ["", ""])
    document_id = upload(client, pdf).json()["id"]
    body = client.get(f"/api/documents/{document_id}").json()
    assert body["status"] == "failed"
    assert "scanned image" in body["error_message"]


def test_damaged_pdf_fails_cleanly(client, env):
    bad = env["tmp"] / "broken.pdf"
    bad.write_bytes(b"%PDF-1.7\nthis is not really a pdf")
    response = upload(client, bad)
    assert response.status_code == 202
    body = client.get(f"/api/documents/{response.json()['id']}").json()
    assert body["status"] == "failed"
    assert body["error_message"] == "We couldn't open this PDF. It may be damaged."


def test_rejects_wrong_extension(client, env):
    txt = env["tmp"] / "notes.txt"
    txt.write_text("hello")
    response = upload(client, txt, content_type="text/plain")
    assert response.status_code == 415
    assert response.json() == {"error": {"code": "unsupported_file_type", "message": "Only PDF files are supported."}}


def test_rejects_fake_pdf(client, env):
    fake = env["tmp"] / "fake.pdf"
    fake.write_bytes(b"MZ this is an executable")
    response = upload(client, fake)
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "not_a_pdf"
    assert not any((env["tmp"] / "uploads").rglob("*.pdf"))


def test_rejects_oversized_upload(client, env):
    big = env["tmp"] / "big.pdf"
    big.write_bytes(b"%PDF-1.7\n" + b"0" * (3 * 1024 * 1024))
    response = upload(client, big)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"
    assert not [p for p in (env["tmp"] / "uploads").rglob("*") if p.is_file()]


def test_path_traversal_name_is_sanitized(client, env):
    pdf = make_pdf(env["tmp"] / "a.pdf", [LINEAR_TEXT])
    body = upload(client, pdf, filename="../../evil.pdf").json()
    assert body["filename"] == "evil.pdf"
    stored = list((env["tmp"] / "uploads").rglob("*.pdf"))
    assert len(stored) == 1 and stored[0].name != "evil.pdf"
    assert (env["tmp"] / "uploads") in stored[0].parents


def test_other_students_cannot_see_documents(make_client, env):
    owner, stranger = make_client(), make_client()
    pdf = make_pdf(env["tmp"] / "mine.pdf", [LINEAR_TEXT])
    document_id = upload(owner, pdf).json()["id"]

    response = stranger.get(f"/api/documents/{document_id}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "document_not_found"
    assert stranger.get("/api/documents").json() == []
    assert len(owner.get("/api/documents").json()) == 1


def test_tampered_identity_cookie_gets_a_new_student(client, env):
    pdf = make_pdf(env["tmp"] / "mine.pdf", [LINEAR_TEXT])
    document_id = upload(client, pdf).json()["id"]
    cookie = client.cookies.get("gapfix_student")
    student_id, _, _ = cookie.rpartition(".")
    client.cookies.clear()
    client.cookies.set("gapfix_student", f"{student_id}.forgedsignature")
    assert client.get(f"/api/documents/{document_id}").status_code == 404


def test_unexpected_errors_keep_cors_headers_and_c9_body(env):
    """A bug must reach the browser as a readable 500, not look like the server is down."""
    from fastapi.testclient import TestClient

    from app.main import create_app

    app = create_app()

    @app.get("/api/__boom")
    def boom():
        raise RuntimeError("bug")

    with TestClient(app) as client:
        response = client.get("/api/__boom", headers={"Origin": "http://localhost:3000"})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
