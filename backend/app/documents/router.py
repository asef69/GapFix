from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.errors import AppError
from app.core.identity import get_current_student
from app.core.models import Student
from app.documents import storage
from app.documents.models import Document, DocumentChunk, DocumentStatus
from app.documents.pipeline import process_document
from app.documents.rendering import highlight_rects, render_page_png
from app.documents.schemas import DocumentOut, HighlightRect, HighlightsOut
from app.documents.validation import (
    check_declared_type,
    sanitize_filename,
    save_upload,
    title_from_filename,
)

router = APIRouter(tags=["documents"])


def _not_found() -> AppError:
    return AppError(404, "document_not_found", "We couldn't find that document.")


def _owned_document(db: Session, student: Student, document_id: uuid.UUID) -> Document:
    document = db.get(Document, document_id)
    # Same 404 for "missing" and "someone else's", so ids can't be probed.
    if document is None or document.student_id != student.id:
        raise _not_found()
    return document


def _ready_page(document: Document, page_index: int) -> None:
    if document.status != DocumentStatus.ready.value:
        raise AppError(409, "document_not_ready", "This document is still being processed.")
    if not (1 <= page_index <= (document.page_count or 0)):
        raise AppError(404, "page_not_found", "That page isn't in this document.")


@router.post("/documents", status_code=202, response_model=DocumentOut)
def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> DocumentOut:
    check_declared_type(file.filename, file.content_type)
    safe_name = sanitize_filename(file.filename)
    stored_name = storage.new_stored_name()
    size, sha256 = save_upload(
        file.file,
        storage.student_dir(student.id) / stored_name,
        get_settings().max_upload_bytes,
    )
    document = Document(
        student_id=student.id,
        title=title_from_filename(safe_name),
        original_filename=safe_name,
        stored_name=stored_name,
        size_bytes=size,
        sha256=sha256,
        status=DocumentStatus.uploaded.value,
    )
    db.add(document)
    db.commit()
    background.add_task(process_document, document.id)
    return DocumentOut.from_model(document)


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> list[DocumentOut]:
    documents = db.scalars(
        select(Document).where(Document.student_id == student.id).order_by(Document.created_at.desc())
    )
    return [DocumentOut.from_model(d) for d in documents]


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> DocumentOut:
    return DocumentOut.from_model(_owned_document(db, student, document_id))


@router.get("/documents/{document_id}/pages/{page_index}.png", response_class=FileResponse)
def get_page_image(
    document_id: uuid.UUID,
    page_index: int,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> FileResponse:
    document = _owned_document(db, student, document_id)
    _ready_page(document, page_index)
    path = render_page_png(student.id, document.id, document.stored_name, page_index)
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})


@router.get("/documents/{document_id}/pages/{page_index}/highlights", response_model=HighlightsOut)
def get_page_highlights(
    document_id: uuid.UUID,
    page_index: int,
    chunk_id: str,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
) -> HighlightsOut:
    document = _owned_document(db, student, document_id)
    _ready_page(document, page_index)
    chunk = db.get(DocumentChunk, chunk_id)
    if chunk is None or chunk.document_id != document.id or chunk.page_index != page_index:
        raise AppError(404, "chunk_not_found", "That passage isn't on this page.")
    rects = highlight_rects(student.id, document.stored_name, page_index, chunk.text)
    return HighlightsOut(
        document_id=document.id,
        page_index=page_index,
        chunk_id=chunk_id,
        rects=[HighlightRect(**r) for r in rects],
    )
