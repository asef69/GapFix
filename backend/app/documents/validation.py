"""Upload validation: file name, type, magic bytes and size."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path
from typing import BinaryIO

from app.core.errors import AppError

ALLOWED_CONTENT_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream", ""}
PDF_MAGIC = b"%PDF-"
_READ_CHUNK = 1024 * 1024
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9 ._()\-]+")
MAX_FILENAME = 120


def sanitize_filename(name: str | None) -> str:
    """Return a safe display name ending in .pdf. Directory parts are always dropped."""
    name = (name or "").replace("\\", "/").split("/")[-1]
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = _UNSAFE_CHARS.sub("_", name)
    name = re.sub(r"_+", "_", name)
    stem = name[:-4] if name.lower().endswith(".pdf") else name
    stem = stem.strip(" ._")[: MAX_FILENAME - 4].strip(" ._") or "document"
    return f"{stem}.pdf"


def title_from_filename(safe_name: str) -> str:
    return safe_name[:-4].replace("_", " ").strip() or "Document"


def check_declared_type(filename: str | None, content_type: str | None) -> None:
    if not (filename or "").lower().endswith(".pdf"):
        raise AppError(415, "unsupported_file_type", "Only PDF files are supported.")
    if (content_type or "").split(";")[0].strip().lower() not in ALLOWED_CONTENT_TYPES:
        raise AppError(415, "unsupported_file_type", "Only PDF files are supported.")


def save_upload(source: BinaryIO, destination: Path, max_bytes: int) -> tuple[int, str]:
    """Stream the upload to `destination`, enforcing size and PDF magic bytes.

    Writes to a temporary `.part` file first and removes it on any failure, so a
    rejected upload never leaves a file behind. Returns (size_bytes, sha256).
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(".part")
    digest = hashlib.sha256()
    size = 0
    try:
        with partial.open("wb") as out:
            first = True
            while chunk := source.read(_READ_CHUNK):
                if first:
                    if not chunk.startswith(PDF_MAGIC):
                        raise AppError(415, "not_a_pdf", "This file doesn't look like a PDF.")
                    first = False
                size += len(chunk)
                if size > max_bytes:
                    mb = max_bytes // (1024 * 1024)
                    raise AppError(413, "file_too_large", f"The file is larger than {mb} MB.")
                digest.update(chunk)
                out.write(chunk)
        if size == 0:
            raise AppError(400, "empty_file", "The file is empty.")
        partial.replace(destination)
    finally:
        partial.unlink(missing_ok=True)
    return size, digest.hexdigest()
