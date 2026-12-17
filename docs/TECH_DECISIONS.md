# GapFix Technology Decisions

Status: **locked** (2026-12-14). Change only for a real blocker, as a deliberate team decision recorded here.

## Application Stack

Frontend framework:
- [ ] React
- [x] Next.js (App Router)
- [ ] Other: __________

Frontend language:
- [x] TypeScript
- [ ] JavaScript

Backend framework:
- [ ] Django + Django REST Framework
- [x] FastAPI
- [ ] Node.js
- [ ] Other: __________

Primary database:
- [ ] PostgreSQL
- [x] Other: **SQLite**, a local file (`backend/gapfix.db`), changed from PostgreSQL on 2026-12-14
  - Why: zero install and setup on both laptops; one student flow and a few pilot users don't need a database server.
  - How it stays safe: SQLAlchemy 2 + Alembic as before; foreign keys switched on (`PRAGMA foreign_keys=ON`), WAL mode so page reads don't block background processing, 30 s lock wait.
  - Limits: one backend process writing at a time. Fine for the demo and pilot; switching back to PostgreSQL later means changing `DATABASE_URL` and adding a driver, not rewriting code.

Vector storage:
- [ ] pgvector
- [x] Chroma
- [ ] Qdrant
- [ ] Other: __________

Object/file storage:
- [x] local filesystem for prototype
- [ ] S3-compatible storage
- [ ] Cloud provider
- [ ] Other: __________

LLM provider/model:
- Google Gemini via the `google-genai` Python SDK, called only from the backend.
- Use a Flash-tier model for speed and cost. The exact model ID lives in the `GEMINI_MODEL` env var; check the current ID in Google's model list at setup and record it here: `__________`.
- Used only for wording explanations, hints and optional question phrasing (see `CLAUDE.md` section 8). Never for answers, scores, or citations.

Embedding model/provider:
- **`BAAI/bge-small-en-v1.5`** (384-dim), run locally through **`fastembed`** (ONNX on CPU, no PyTorch, no API key).
- Why:
  - Student documents are embedded on our own machine, so whole uploads never go to an external API (`CLAUDE.md` section 9, `AGENTS.md` security rules). Gemini only ever sees the short retrieved passages it has to explain.
  - No rate limits, network calls or API costs during ingestion, so the live demo upload can't fail on a quota.
  - Fast enough on a laptop CPU for textbook-chapter-sized uploads.
  - Retrieval quality leans on concept/section metadata filters first, so a compact English model is sufficient.
- Upgrade path, decided by the retrieval page-accuracy benchmark (`docs/MVP.md` section 10B), not by guesswork: first `BAAI/bge-base-en-v1.5` (still local), then Gemini embeddings if local models fall short.
- Rule: the embedding model name is stored with every Chroma collection. Changing models means re-indexing, never mixing vectors.

## Supporting Choices

Chosen to fit the stack above. Each covers a core-loop need.

| Need | Choice | Note |
|---|---|---|
| Deterministic math (solver, answer checking) | SymPy + Python `fractions` | Exact arithmetic; the LLM never decides correctness |
| PDF text per page + page rendering | PyMuPDF (`pymupdf`) | Page-preserving extraction; can render a real page image for the fix screen. AGPL licensed: fine for an open hackathon repo, revisit before any closed-source use |
| ORM / migrations | SQLAlchemy 2 + Alembic on SQLite (Python's built-in `sqlite3` driver) | Migrations run with `render_as_batch` so column changes work on SQLite |
| Request/response validation | Pydantic v2 (built into FastAPI) | |
| Chroma mode | Embedded `chromadb.PersistentClient` inside the backend, persisted under `vector_store/` | No separate Chroma server for the MVP. The SQLite database is the source of truth for documents, pages and chunks; Chroma holds vectors keyed by `chunk_id` plus filter metadata (document_id, concept, page_number) |
| Backend tests | pytest | |
| Frontend tests / lint | ESLint + `tsc --noEmit`; add a test runner only when a component needs one | |
| Frontend ↔ backend | REST JSON; TypeScript types mirror the Pydantic schemas | |
| Styling | Tailwind CSS v4 (`tailwindcss`, set up by `create-next-app --tailwind`) | Utility classes in components; colours and fonts in `app/globals.css`. Agreed by both developers on 2026-12-17 |

## Local Development

OS:
- Windows 11 (both developers). Keep scripts cross-platform: no bash-only build steps.

Package manager:
- Frontend: npm
- Backend: uv (`uv venv`, `uv add`, lockfile committed)

Runtime versions:
- Node.js 22 LTS (installed: v22.15.1)
- Python 3.12 (pinned via `.python-version`; installed through uv). Several newer Pythons are installed on this machine, but 3.12 has the safest wheel support for chromadb, onnxruntime and pymupdf.
- SQLite: built into Python, nothing to install. Tests use a temporary SQLite file per test.

Containerization:
- [x] no Docker for local MVP development
- [x] Docker for global/hosted deployment only

## Deployment

Frontend:
- Docker image of the Next.js app (`output: "standalone"`). Host: `__________`

Backend:
- Docker image of the FastAPI app (uvicorn). The image contains the embedding model download step so first requests aren't slow. Host: `__________`

Database:
- The SQLite file on a persistent volume mounted into the backend container (e.g. `DATABASE_URL=sqlite:////data/gapfix.db`). Run exactly one backend instance.

Vector store:
- Chroma embedded in the backend container, with `vector_store/` on a persistent volume.

File storage:
- Uploads on a persistent volume mounted into the backend container. Never served directly; only via an authorized backend endpoint.

Docker rule: everything must run locally without Docker, so Docker files only wrap the same commands. No Docker-only behavior.

## Secrets / Environment Variables

Kept in `.env` (never committed); names documented in `.env.example`:
- `DATABASE_URL` (default `sqlite:///./gapfix.db`, resolved from `backend/`)
- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `EMBEDDING_MODEL` (default `BAAI/bge-small-en-v1.5`)
- `CHROMA_PATH` (default `./vector_store`)
- `UPLOAD_DIR` (default `./uploads`)
- `MAX_UPLOAD_MB`
- `APP_SECRET`
- `NEXT_PUBLIC_API_BASE_URL` (frontend)

## Known Risks

- Gemini terms: on the free API tier Google may use prompts and outputs to improve its products. Before sending real classmates' materials in the pilot, use a paid-tier key or seeded demo materials only.
  - Decided 2026-12-17: the pilot uses only the openly licensed OpenStax demo PDFs (`data/demo/`); participants don't upload their own files. Then Gemini only receives public textbook passages and concept names, so the free tier is acceptable. If it hits a rate limit, the fix screen shows its fallback text; the passage and page still come from the database. Using real classmate PDFs would need a paid-tier key first.
- PyMuPDF's AGPL license (see above).
- Gemini availability during the live demo: the critical path must not depend on live generation (`CLAUDE.md` section 15). Cache explanations for the demo topics.

## Decisions That Must Not Be Re-Litigated During Coding

Once this file is filled and agreed by the team, Claude should follow it unless a blocker requires a deliberate architecture change.
