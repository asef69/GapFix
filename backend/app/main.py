"""GapFix API entry point.

Every router is registered here once, including Dibya's (concepts, assessment,
mastery), so neither developer needs to edit this file again. Each router is
mounted under /api and defines its own full sub-paths.

Run locally:  uv run uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.assessment.router import router as assessment_router
from app.concepts.router import router as concepts_router
from app.core.config import get_settings
from app.core.errors import error_body, install_error_handlers, internal_error_response
from app.core.model_registry import import_all_models
from app.documents.router import router as documents_router
from app.helper.router import router as helper_router
from app.mastery.router import router as mastery_router
from app.remediation.router import router as remediation_router
from app.retrieval.router import router as retrieval_router

health_router = APIRouter()
_MULTIPART_OVERHEAD = 64 * 1024


@health_router.get("/health")
def health() -> dict:
    return {"status": "ok"}


def create_app() -> FastAPI:
    settings = get_settings()
    import_all_models()
    for directory in (settings.upload_dir, settings.cache_dir, settings.chroma_path):
        directory.mkdir(parents=True, exist_ok=True)

    app = FastAPI(title="GapFix API", version="0.1.0")
    install_error_handlers(app)

    @app.middleware("http")
    async def reject_oversized_uploads(request: Request, call_next):
        # Refuse obviously oversized uploads before the body is read and spooled to disk.
        # The exact limit is still enforced while streaming in documents/validation.py.
        if request.method == "POST" and request.url.path == "/api/documents":
            length = request.headers.get("content-length")
            if length and length.isdigit() and int(length) > settings.max_upload_bytes + _MULTIPART_OVERHEAD:
                return JSONResponse(
                    status_code=413,
                    content=error_body("file_too_large", f"The file is larger than {settings.max_upload_mb} MB."),
                )
        return await call_next(request)

    @app.middleware("http")
    async def errors_inside_cors(request: Request, call_next):
        # Without this, Starlette turns an unhandled exception into a 500 in its outermost
        # middleware, outside CORS. The browser then hides the response and the app shows
        # "Can't reach the server" instead of the real C9 error.
        try:
            return await call_next(request)
        except Exception as exc:
            return internal_error_response(exc)

    # Added last so it is the outermost middleware: early 413 and 500 responses still get CORS headers.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for router in (
        health_router,
        # Asef — documents, sources, remediation, helper
        documents_router,
        retrieval_router,
        remediation_router,
        helper_router,
        # Dibya — concepts, assessment, mastery
        concepts_router,
        assessment_router,
        mastery_router,
    ):
        app.include_router(router, prefix="/api")
    return app


app = create_app()
