"""Document processing: extract → clean → chunk → tag concepts → embed → index.

Runs as a FastAPI background task after upload. Document text is never logged.
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy import delete

from app.core.config import get_settings
from app.core.db import session_scope
from app.documents import storage
from app.documents.chunking import chunk_page_text, make_chunk_id
from app.documents.cleaning import clean_pages
from app.documents.extraction import ExtractionError, assign_structure, extract
from app.documents.models import Document, DocumentChunk, DocumentPage, DocumentStatus
from app.retrieval.concept_source import list_concepts
from app.retrieval.concept_tagging import concept_text, tag_chunks
from app.retrieval.embeddings import get_embedder
from app.retrieval.index import IndexItem, get_index

log = logging.getLogger("gapfix.pipeline")

LOW_TEXT_CHARS = 40
GENERIC_FAILURE = "Processing failed unexpectedly. Please try uploading the file again."


def process_document(document_id: uuid.UUID) -> None:
    settings = get_settings()
    with session_scope() as db:
        document = db.get(Document, document_id)
        if document is None:
            return
        document.status = DocumentStatus.processing.value
        document.error_message = None
        db.commit()

        try:
            _clear_previous_results(db, document)
            path = storage.stored_path(document.student_id, document.stored_name)
            extracted = extract(path, settings.max_pdf_pages)
            structure = assign_structure(len(extracted.pages), extracted.toc)
            texts = clean_pages([page.blocks for page in extracted.pages])

            pages: list[DocumentPage] = []
            chunks: list[DocumentChunk] = []
            for raw, text, (chapter, section) in zip(extracted.pages, texts, structure, strict=True):
                low_text = len(text) < LOW_TEXT_CHARS
                pages.append(
                    DocumentPage(
                        document_id=document.id,
                        page_index=raw.page_index,
                        page_label=raw.page_label,
                        chapter=chapter,
                        section=section,
                        text=text,
                        char_count=len(text),
                        low_text=low_text,
                    )
                )
                if low_text:
                    continue  # likely a scanned image; no OCR in the MVP, so it can't be cited
                for n, span in enumerate(chunk_page_text(text)):
                    chunks.append(
                        DocumentChunk(
                            chunk_id=make_chunk_id(document.id, raw.page_index, n),
                            document_id=document.id,
                            page_index=raw.page_index,
                            chapter=chapter,
                            section=section,
                            text=span.text,
                            char_start=span.start,
                            char_end=span.end,
                        )
                    )

            embedder = get_embedder()
            vectors = embedder.embed_documents([chunk.text for chunk in chunks])
            concepts = list_concepts()
            concept_vectors = embedder.embed_documents([concept_text(c) for c in concepts])
            tags = tag_chunks([c.text for c in chunks], vectors, concepts, concept_vectors, settings.tag_min)
            for chunk, (concept_id, score) in zip(chunks, tags, strict=True):
                chunk.concept_id = concept_id
                chunk.concept_score = score

            db.add_all(pages)
            db.add_all(chunks)
            db.flush()
            get_index().upsert(
                [
                    IndexItem(
                        chunk_id=chunk.chunk_id,
                        embedding=vector,
                        student_id=document.student_id,
                        document_id=document.id,
                        page_index=chunk.page_index,
                        concept_id=chunk.concept_id,
                    )
                    for chunk, vector in zip(chunks, vectors, strict=True)
                ]
            )

            document.page_count = len(pages)
            document.has_page_labels = extracted.has_page_labels
            document.has_toc = bool(extracted.toc)
            document.low_text_pages = sum(1 for p in pages if p.low_text)
            document.chunk_count = len(chunks)
            if not chunks:
                raise ExtractionError(
                    "We couldn't find any text in this PDF. It may be a scanned image, which isn't supported yet."
                )
            document.status = DocumentStatus.ready.value
            db.commit()
        except ExtractionError as exc:
            _mark_failed(db, document, exc.user_message)
        except Exception as exc:
            log.error("Document processing failed: %s", type(exc).__name__, exc_info=exc)
            _mark_failed(db, document, GENERIC_FAILURE)


def _clear_previous_results(db, document: Document) -> None:
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
    db.execute(delete(DocumentPage).where(DocumentPage.document_id == document.id))
    get_index().delete_document(document.id)
    db.commit()


def _mark_failed(db, document: Document, message: str) -> None:
    db.rollback()
    try:
        _clear_previous_results(db, document)
    except Exception as exc:  # keep the failure visible even if cleanup has trouble
        log.error("Cleanup after failure failed: %s", type(exc).__name__)
        db.rollback()
    document.status = DocumentStatus.failed.value
    document.error_message = message
    document.chunk_count = 0
    db.commit()
