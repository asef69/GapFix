"""Where uploaded files live. Paths are built only from ids we generate, and
are never returned to clients."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from app.core.config import get_settings

_STORED_NAME = re.compile(r"^[0-9a-f]{32}\.pdf$")


def new_stored_name() -> str:
    return f"{uuid.uuid4().hex}.pdf"


def student_dir(student_id: uuid.UUID) -> Path:
    return get_settings().upload_dir / student_id.hex


def stored_path(student_id: uuid.UUID, stored_name: str) -> Path:
    if not _STORED_NAME.match(stored_name):
        raise ValueError("invalid stored name")
    root = get_settings().upload_dir.resolve()
    path = (student_dir(student_id) / stored_name).resolve()
    if root not in path.parents:
        raise ValueError("path escapes upload directory")
    return path


def page_cache_dir(document_id: uuid.UUID) -> Path:
    return get_settings().cache_dir / "pages" / document_id.hex
