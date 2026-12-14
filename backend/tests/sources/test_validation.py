import io

import pytest

from app.core.errors import AppError
from app.documents.validation import sanitize_filename, save_upload, title_from_filename


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("../../evil.pdf", "evil.pdf"),
        ("..\\..\\windows\\system32\\evil.PDF", "evil.pdf"),
        ("Algebra Ch 9 (2e).pdf", "Algebra Ch 9 (2e).pdf"),
        ("ünïcödé?*<>|.pdf", "unicode.pdf"),
        ("", "document.pdf"),
        (None, "document.pdf"),
        ("....pdf", "document.pdf"),
        ("a" * 300 + ".pdf", "a" * 116 + ".pdf"),
    ],
)
def test_sanitize_filename(raw, expected):
    assert sanitize_filename(raw) == expected


def test_title_from_filename():
    assert title_from_filename("Elementary_Algebra_2e.pdf") == "Elementary Algebra 2e"


def test_save_upload_rejects_non_pdf_and_leaves_no_file(tmp_path):
    dest = tmp_path / "x.pdf"
    with pytest.raises(AppError) as err:
        save_upload(io.BytesIO(b"hello, not a pdf"), dest, 1024)
    assert err.value.code == "not_a_pdf"
    assert list(tmp_path.iterdir()) == []


def test_save_upload_enforces_size_while_streaming(tmp_path):
    dest = tmp_path / "x.pdf"
    data = b"%PDF-1.7\n" + b"0" * (3 * 1024 * 1024)
    with pytest.raises(AppError) as err:
        save_upload(io.BytesIO(data), dest, 2 * 1024 * 1024)
    assert err.value.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_save_upload_returns_size_and_hash(tmp_path):
    dest = tmp_path / "x.pdf"
    size, digest = save_upload(io.BytesIO(b"%PDF-1.7 tiny"), dest, 1024)
    assert size == 13 and len(digest) == 64 and dest.exists()
