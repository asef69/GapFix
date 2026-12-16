"""Fixtures for Dibya's tests: a temporary SQLite database and API clients.

Each `make_client()` call is a separate browser, so a separate anonymous student.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core import db as db_module
from app.core.config import get_settings
from app.core.db import Base
from app.core.model_registry import import_all_models


@pytest.fixture
def env(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    monkeypatch.setattr(settings, "cache_dir", tmp_path / "cache")
    monkeypatch.setattr(settings, "chroma_path", tmp_path / "vector_store")
    monkeypatch.setattr(settings, "app_secret", "test-secret")
    engine = db_module.init_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    import_all_models()
    Base.metadata.create_all(engine)
    yield {"tmp": tmp_path}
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


@pytest.fixture
def db(env):
    session = db_module.new_session()
    yield session
    session.close()
