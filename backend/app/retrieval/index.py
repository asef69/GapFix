"""Chroma vector index.

Chroma is only an index: PostgreSQL holds the real chunk text and page
metadata, and every hit is re-loaded from PostgreSQL before it is shown.
One collection per embedding model, so vectors from different models never mix.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from pathlib import Path

import chromadb

from app.core.config import get_settings

_BATCH = 500


def collection_name(model_name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", model_name.split("/")[-1].lower()).strip("_")
    return f"chunks__{slug}"


@dataclass(frozen=True)
class IndexItem:
    chunk_id: str
    embedding: list[float]
    student_id: uuid.UUID
    document_id: uuid.UUID
    page_index: int
    concept_id: str | None


@dataclass(frozen=True)
class Hit:
    chunk_id: str
    similarity: float


class ChunkIndex:
    def __init__(self, path: Path, model_name: str) -> None:
        path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(path), settings=chromadb.Settings(anonymized_telemetry=False)
        )
        self._collection = self._client.get_or_create_collection(
            collection_name(model_name),
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
            metadata={"embedding_model": model_name},
        )

    def upsert(self, items: list[IndexItem]) -> None:
        for i in range(0, len(items), _BATCH):
            batch = items[i : i + _BATCH]
            self._collection.upsert(
                ids=[item.chunk_id for item in batch],
                embeddings=[item.embedding for item in batch],
                metadatas=[
                    {
                        "student_id": str(item.student_id),
                        "document_id": str(item.document_id),
                        "page_index": item.page_index,
                        "concept_id": item.concept_id or "",
                    }
                    for item in batch
                ],
            )

    def delete_document(self, document_id: uuid.UUID) -> None:
        self._collection.delete(where={"document_id": str(document_id)})

    def query(
        self,
        embedding: list[float],
        student_id: uuid.UUID,
        concept_id: str | None,
        k: int,
    ) -> list[Hit]:
        where: dict = {"student_id": str(student_id)}
        if concept_id:
            where = {"$and": [where, {"concept_id": concept_id}]}
        result = self._collection.query(
            query_embeddings=[embedding], n_results=k, where=where, include=["distances"]
        )
        ids = (result.get("ids") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        # Cosine distance -> similarity.
        return [Hit(chunk_id=cid, similarity=1.0 - float(d)) for cid, d in zip(ids, distances, strict=True)]

    def count(self) -> int:
        return self._collection.count()


_index: ChunkIndex | None = None


def get_index() -> ChunkIndex:
    global _index
    if _index is None:
        settings = get_settings()
        _index = ChunkIndex(settings.chroma_path, settings.embedding_model)
    return _index


def set_index(index: ChunkIndex | None) -> None:
    global _index
    _index = index
