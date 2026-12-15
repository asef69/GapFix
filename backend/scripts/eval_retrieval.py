"""Retrieval page-accuracy benchmark (docs/asef_work.md, Day 2 and Day 4).

Labels: data/demo/retrieval_labels.json (repo root), hand-checked against the real PDFs:

    [
      {"concept_id": "completing_square", "document": "elementary-algebra-2e-ch9.pdf", "expected_pages": [12, 13]}
    ]

`expected_pages` are PHYSICAL PDF page numbers (the page counter in a PDF viewer,
starting at 1), not the numbers printed on the pages.

Runs against a throwaway SQLite database and vector index, with the real embedding
model, so it never touches the app's database.

    uv run python scripts/eval_retrieval.py
    uv run python scripts/eval_retrieval.py --write   # also writes docs/eval/retrieval_eval.md
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import db as db_module  # noqa: E402
from app.core.config import REPO_DIR, get_settings  # noqa: E402
from app.core.db import Base  # noqa: E402
from app.core.model_registry import import_all_models  # noqa: E402
from app.core.models import Student  # noqa: E402
from app.documents import storage  # noqa: E402
from app.documents.models import Document  # noqa: E402
from app.documents.pipeline import process_document  # noqa: E402
from app.retrieval.index import ChunkIndex, set_index  # noqa: E402
from app.retrieval.search import find_evidence  # noqa: E402

DEMO_DIR = REPO_DIR / "data" / "demo"
REPORT = REPO_DIR / "docs" / "eval" / "retrieval_eval.md"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore # Windows consoles default to cp1252
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", type=Path, default=DEMO_DIR / "retrieval_labels.json")
    parser.add_argument("--write", action="store_true", help=f"write {REPORT.relative_to(REPO_DIR)}")
    args = parser.parse_args()

    if not args.labels.exists():
        print(f"No labels file at {args.labels}. See the docstring for the format.")
        return 1
    labels = json.loads(args.labels.read_text(encoding="utf-8"))

    settings = get_settings()
    work = Path(tempfile.mkdtemp(prefix="gapfix-eval-"))
    settings.upload_dir = work / "uploads"
    settings.chroma_path = work / "vector_store"
    engine = db_module.init_engine(f"sqlite:///{(work / 'eval.db').as_posix()}")
    import_all_models()
    Base.metadata.create_all(engine)
    set_index(ChunkIndex(settings.chroma_path, settings.embedding_model))

    rows: list[dict] = []
    try:
        with db_module.session_scope() as db:
            student = Student()
            db.add(student)
            db.commit()
            student_id = student.id

        for name in sorted({label["document"] for label in labels}):
            source = args.labels.parent / name
            with db_module.session_scope() as db:
                stored_name = storage.new_stored_name()
                target = storage.student_dir(student_id) / stored_name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                document = Document(
                    student_id=student_id, title=name, original_filename=name, stored_name=stored_name,
                    size_bytes=target.stat().st_size, sha256="-",
                )
                db.add(document)
                db.commit()
                document_id = document.id
            print(f"Ingesting {name} ...")
            process_document(document_id)
            with db_module.session_scope() as db:
                document = db.get(Document, document_id)
                print(f"  {document.status}: {document.page_count} pages, {document.chunk_count} chunks")

        with db_module.session_scope() as db:
            for label in labels:
                result = find_evidence(db, student_id, label["concept_id"], k=3)
                pages = [item.page_number for item in result.items if item.document_title == label["document"]]
                expected = set(label["expected_pages"])
                rows.append(
                    {
                        "concept_id": label["concept_id"],
                        "document": label["document"],
                        "expected": sorted(expected),
                        "retrieved": pages,
                        "top1": bool(pages[:1]) and pages[0] in expected,
                        "top3": any(p in expected for p in pages[:3]),
                    }
                )
    finally:
        set_index(None)
        db_module.get_engine().dispose()
        shutil.rmtree(work, ignore_errors=True)

    n = len(rows)
    top1 = sum(r["top1"] for r in rows)
    top3 = sum(r["top3"] for r in rows)
    lines = [
        "# Retrieval Page-Accuracy Benchmark",
        "",
        f"Date: {date.today().isoformat()} · Embedding model: `{settings.embedding_model}` · "
        f"similarity_min {settings.similarity_min} · tag_min {settings.tag_min}",
        "",
        f"**Top-1 page accuracy: {top1}/{n}** · **Top-3 page accuracy: {top3}/{n}**",
        "",
        "| Concept | Document | Expected pages | Retrieved (top 3) | Top-1 | Top-3 |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['concept_id']} | {r['document']} | {r['expected']} | {r['retrieved'] or 'none'} "
            f"| {'yes' if r['top1'] else 'no'} | {'yes' if r['top3'] else 'no'} |"
        )
    lines += [
        "",
        "Method: concept -> expected pages labelled by hand from the real PDFs; pages are physical PDF pages.",
        "Small hand-labelled set: an indicator for tuning, not a statistical claim.",
    ]
    report = "\n".join(lines) + "\n"
    print()
    print(report)
    if args.write:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(report, encoding="utf-8")
        print(f"Wrote {REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
