# GapFix Backend (FastAPI)

Python 3.12 · FastAPI · SQLAlchemy 2 + Alembic · SQLite · Chroma (embedded) · fastembed · PyMuPDF · Gemini.
Decisions: `../docs/TECH_DECISIONS.md`. Who owns what: `../docs/WORK_SPLIT.md`.

## Setup

1. Install [uv](https://docs.astral.sh/uv/). The database is a local SQLite file, so there is nothing else to install.
2. Optional settings go in `.env` (repo root or `backend/`), never committed. Names: see `../docs/TECH_DECISIONS.md`.
   - `DATABASE_URL` defaults to `sqlite:///./gapfix.db` (relative paths resolve from `backend/`).
   - `GEMINI_API_KEY` + `GEMINI_MODEL`: without them, explanations use a fixed fallback sentence.
3. Install and create/upgrade the database (`backend/gapfix.db`):
   ```powershell
   uv sync
   ```
   ```powershell
   uv run alembic upgrade head
   ```

The first document upload downloads the embedding model once (~70 MB) into `backend/cache/models/`.

## Run

```powershell
uv run uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

## Test

```powershell
uv run pytest
```

Tests use a temporary SQLite database per test, an offline test embedder and a fake LLM: no network needed.
Asef's tests live in `tests/sources/`, Dibya's in `tests/measure/`.

## Migrations

Add a migration for your own tables only:

```powershell
uv run alembic revision --autogenerate -m "describe change"
```

If two heads appear after merging `rough`, run `uv run alembic merge heads -m "merge"` and commit the file.
New `app/<module>/models.py` files are found automatically (`app/core/model_registry.py`).

## Layout

| Path | Owner | What |
|---|---|---|
| `app/main.py`, `app/core/`, `app/llm/` | Asef | App, settings, DB, identity (C8), errors (C9), Gemini client |
| `app/documents/` | Asef | Upload, validation, page-preserving extraction, chunking, page images |
| `app/retrieval/` | Asef | Embeddings, Chroma index, concept tagging, evidence API (C2) |
| `app/remediation/` | Asef | Grounded explanation + cache (C4) |
| `app/helper/` | Asef | Guarded practice helper (P1) |
| `app/concepts/`, `app/questions/`, `app/assessment/`, `app/mastery/` | Dibya | Concepts (C1), question engine, assessment, mastery and gaps (C3) |

## API (Asef's half)

| Method | Path | Notes |
|---|---|---|
| POST | `/api/documents` | multipart `file`; PDF only, size-limited; returns 202 and processes in the background |
| GET | `/api/documents` | the caller's documents |
| GET | `/api/documents/{id}` | status (`uploaded`/`processing`/`ready`/`failed`), counts, warnings |
| GET | `/api/documents/{id}/pages/{n}.png` | the real page, rendered |
| GET | `/api/documents/{id}/pages/{n}/highlights?chunk_id=` | where the passage sits on that page |
| GET | `/api/evidence?concept_id=` | C2: passages from the caller's own documents, or `no_reliable_source` |
| POST | `/api/remediation` `{gap_id}` | C4: passage + citation + grounded explanation |

All errors use `{"error": {"code": "...", "message": "..."}}` (C9).
