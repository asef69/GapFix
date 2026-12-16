# syntax=docker/dockerfile:1
# GapFix backend (FastAPI). Build from the repository root:
#   docker build -f deploy/backend.Dockerfile -t gapfix-backend .
# Wraps the same commands used locally: uv sync, alembic upgrade head, uvicorn.

FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first (cached layer), then the code.
COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/ ./
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

# Download the embedding model now, so the first upload in the demo isn't slow.
# It goes to settings.cache_dir/models = /app/cache/models (inside the image, not the volume).
RUN python -c "from app.retrieval.embeddings import get_embedder; get_embedder().embed_query('warm up')"

# Everything that must survive a restart lives on one volume: the SQLite file,
# uploaded PDFs and the vector index. Run exactly ONE backend container (SQLite).
ENV DATABASE_URL=sqlite:////data/gapfix.db \
    UPLOAD_DIR=/data/uploads \
    CHROMA_PATH=/data/vector_store
VOLUME ["/data"]

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
