"""Local embeddings with fastembed (ONNX, CPU). Student documents never leave
the machine for indexing. Tests swap in an offline embedder with `set_embedder`."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.core.config import get_settings

# BGE English models expect this instruction on queries (not on passages).
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Embedder(Protocol):
    model_name: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedEmbedder:
    def __init__(self, model_name: str, cache_dir: str | None = None) -> None:
        self.model_name = model_name
        self._cache_dir = cache_dir
        self._model = None

    def _load(self):
        if self._model is None:
            from fastembed import TextEmbedding

            # First use downloads the model once into cache_dir (~70 MB for bge-small).
            self._model = TextEmbedding(model_name=self.model_name, cache_dir=self._cache_dir)
        return self._model

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vector.tolist() for vector in self._load().embed(list(texts), batch_size=32)]

    def embed_query(self, text: str) -> list[float]:
        prefix = BGE_QUERY_PREFIX if "bge" in self.model_name.lower() else ""
        return next(iter(self._load().embed([prefix + text]))).tolist()


_embedder: Embedder | None = None


def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        settings = get_settings()
        _embedder = FastEmbedEmbedder(settings.embedding_model, str(settings.cache_dir / "models"))
    return _embedder


def set_embedder(embedder: Embedder | None) -> None:
    global _embedder
    _embedder = embedder
