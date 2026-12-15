"""Fixtures for Asef's tests: a temporary SQLite database, upload/cache/vector
folders, an offline embedder and a fake LLM. Nothing touches the network."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core import db as db_module
from app.core.config import get_settings
from app.core.db import Base
from app.core.model_registry import import_all_models
from app.llm.gemini import set_llm
from app.retrieval.embeddings import set_embedder
from app.retrieval.index import ChunkIndex, set_index
from tests.sources.helpers import FakeLLM, HashingEmbedder


@pytest.fixture
def env(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    monkeypatch.setattr(settings, "cache_dir", tmp_path / "cache")
    monkeypatch.setattr(settings, "chroma_path", tmp_path / "vector_store")
    monkeypatch.setattr(settings, "max_upload_mb", 2)
    # Thresholds suited to the hashing test embedder (the real model is tuned on the benchmark).
    monkeypatch.setattr(settings, "similarity_min", 0.1)
    monkeypatch.setattr(settings, "tag_min", 0.25)
    monkeypatch.setattr(settings, "app_secret", "test-secret")

    engine = db_module.init_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    import_all_models()
    Base.metadata.create_all(engine)

    set_embedder(HashingEmbedder())
    set_index(ChunkIndex(tmp_path / "vector_store", "test-hashing-embedder"))
    llm = FakeLLM()
    set_llm(llm)
    yield {"tmp": tmp_path, "settings": settings, "llm": llm}
    set_llm(None)
    set_index(None)
    set_embedder(None)
    engine.dispose()


@pytest.fixture
def make_client(env):
    from app.main import create_app

    app = create_app()
    clients: list[TestClient] = []

    def factory() -> TestClient:
        client = TestClient(app)
        clients.append(client)
        return client

    yield factory
    for client in clients:
        client.close()


@pytest.fixture
def client(make_client):
    return make_client()

