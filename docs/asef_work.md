# Asef — Work Plan: the "Fix" Half

Owner: **Asef** · Branch: `asef` → merge into `rough` · Owns this file.

Scope: backend foundation, document upload and processing, embeddings and retrieval, grounded remediation, fix screen, real PDF page view (P1), guarded practice helper (P1), retrieval benchmark, demo PDFs, slides.

Read first: `CLAUDE.md`, `docs/WORK_SPLIT.md` (ownership + contracts), `docs/TECH_DECISIONS.md`, `.claude/skills/rag-document-intelligence/SKILL.md`, `.claude/skills/backend-integration/SKILL.md`.

## Progress (updated 2026-12-16)

Done on `asef` (backend in `backend/`; 50 tests in `backend/tests/sources/` pass; ruff clean):
- [x] Day 0: FastAPI skeleton, settings, DB session, Alembic (first migration), identity (C8), error format (C9), Gemini client, all routers registered incl. Dibya's empty ones
- [x] Day 1: upload validation (type, magic bytes, size, filename), storage, page-preserving extraction, cleaning, page-bounded chunking, background pipeline, document status API
- [x] Day 2: local embeddings (bge-small via fastembed), Chroma index, concept tagging, evidence API (C2) with `no_reliable_source`, `scripts/eval_retrieval.py`
- [x] Day 3 backend: remediation (C4) with cache + Gemini fallback + page-reference stripping; page PNG + highlight endpoints (F4)
- [x] Live smoke test against a running server (SQLite): upload → ready → evidence → remediation → page image
- [x] Frontend: `/upload` (drag-and-drop, client-side checks, upload progress, status polling, warnings) and `/fix/[gapId]` (gap summary from C3 when available, citation + passage + why selected, explanation, real page with highlight and zoom, no-source state, retest link) in `components/sources/` + `lib/api/sources.ts`. Checked in the browser on a sample PDF
- [x] Concept stub removed: retrieval reads Dibya's `app/concepts/concepts.py` (C1)

Still to do:
- [x] Database switched to local SQLite (`backend/gapfix.db`, created by `uv run alembic upgrade head`)
- [ ] Add the variable names to `.env.example` (see `docs/TECH_DECISIONS.md`)
- [ ] Download the OpenStax demo PDFs into `data/demo/`, write `SOURCES.md`, label `retrieval_labels.json`, run the benchmark
- [x] Integration: gap stub removed; remediation reads Dibya's `get_gap()` (C3). Tests create real gaps; another student's gap is a 404. Fix page checked against a real gap and the handoff to Dibya's retest page
- [ ] Day 4: helper (P1), `scripts/seed_demo_documents.py`, slides

---

## 1. What You Deliver

By the end of Day 3, on `rough`:
1. A student can upload a PDF, see processing status, and the document becomes searchable.
2. For any gap (Dibya's C3 API), `/fix/{gapId}` shows the real passage with document / chapter / section / page, why it was chosen, and a short explanation grounded in that passage.
3. The real page from the uploaded PDF is shown with the passage highlighted (P1).
4. No citation is ever invented. When nothing reliable is found, the screen says so.

Day 4: guarded helper (P1, only if the loop is solid), retrieval benchmark numbers, demo PDFs, slides.

---

## 2. Architecture

### 2.1 Backend layout (all yours unless marked)

```text
backend/
  pyproject.toml / uv.lock
  alembic.ini
  alembic/env.py
  alembic/versions/             # your migration files (Dibya adds Dibya's own here too)
  app/
    main.py                     # FastAPI app, CORS, error handlers, ALL routers registered on Day 0
    core/
      config.py                 # pydantic-settings: reads .env
      db.py                     # engine, SessionLocal, Base, get_db()
      identity.py               # get_current_student()  (contract C8)
      errors.py                 # stable error format    (contract C9)
      models.py                 # Student table
    llm/
      gemini.py                 # thin client: generate(prompt) with timeout + retry + fallback
      prompts.py                # versioned prompt templates (PROMPT_VERSION constant)
    documents/
      router.py                 # upload, status, page image, highlight rects
      models.py                 # Document, DocumentPage, DocumentChunk
      storage.py                # safe file paths, never exposed
      validation.py             # type, magic bytes, size, filename sanitizing
      extraction.py             # PyMuPDF per-page text, page labels, TOC → chapter/section
      cleaning.py               # de-hyphenation, repeated header/footer removal
      chunking.py               # page-bounded chunks
      pipeline.py               # orchestration: extract → clean → chunk → tag → embed → index
      rendering.py              # page → PNG (cached), passage → highlight rectangles
    retrieval/
      embeddings.py             # fastembed wrapper (query prefix for bge)
      index.py                  # Chroma collection per embedding model
      concept_tagging.py        # chunk → concept_id (keywords + similarity), uses Dibya's concept list
      concept_keywords.py       # keyword lists keyed by Dibya's concept IDs
      search.py                 # concept-filtered retrieval + fallback + threshold
      router.py                 # GET /api/evidence (contract C2)
    remediation/
      service.py                # evidence + grounded explanation + cache + fallback
      models.py                 # Remediation cache table
      router.py                 # POST /api/remediation (contract C4)
    helper/                     # P1
      service.py
      router.py
  scripts/
    seed_demo_documents.py      # ingests data/demo PDFs for the demo student
    eval_retrieval.py           # benchmark → docs/eval/retrieval_eval.md
  tests/sources/
```

### 2.2 Data model (your tables)

| Table | Key columns | Notes |
|---|---|---|
| `students` | id (uuid), created_at | Anonymous prototype identity (C8) |
| `documents` | id, student_id, title, original_filename (sanitized), stored_name (uuid.pdf), size_bytes, sha256, status (`uploaded`/`processing`/`ready`/`failed`), error_message, page_count, has_page_labels, has_toc, created_at | `stored_name` never leaves the backend |
| `document_pages` | id, document_id, page_index (1-based physical page), page_label (printed number from the PDF, nullable), text, char_count, low_text (bool) | Source of truth for page numbers |
| `document_chunks` | chunk_id, document_id, page_index, chapter, section, concept_id (nullable), concept_score, text, char_start, char_end | One chunk = exactly one page |
| `remediations` | id, concept_id, chunk_id, prompt_version, model, explanation, created_at | Cache, unique on (concept_id, chunk_id, prompt_version) |

Page number rule: show `page_label` (the number printed in the book) when the PDF provides one; otherwise show "PDF page {page_index}". Never compute or guess a printed number.

### 2.3 Upload and processing flow

```text
POST /api/documents (multipart)
  → validate: extension .pdf, content-type, first bytes "%PDF-", size ≤ MAX_UPLOAD_MB
  → sanitize filename (strip path parts, whitelist chars, cap length) — kept only as a display title
  → store as UPLOAD_DIR/{student_id}/{uuid}.pdf ; record sha256 ; status=uploaded
  → BackgroundTasks: pipeline.run(document_id)  → status=processing
       1. extraction: for each page → get_text("text"), get_label(); doc.get_toc() → page ranges
       2. cleaning: join hyphenated line breaks; drop lines repeated on >50% of pages (headers/footers)
       3. mark low_text pages (likely scanned; no OCR in MVP → excluded from retrieval, reported)
       4. chapter/section: from TOC page ranges; if no TOC → null (never invented)
       5. chunking: split each page by paragraphs into ~800–1,200 chars, 150-char overlap, never across pages
          chunk_id = "{doc12}-p{page_index:04d}-{n:02d}"
       6. concept tagging (keywords + embedding similarity to concept descriptions; below threshold → null)
       7. embed chunks (fastembed, batch) → Chroma upsert with metadata
  → status=ready (or failed + plain-language error_message)
GET /api/documents/{id}  → status, page_count, counts, warnings (e.g. "12 pages had no extractable text")
```

Temporary files are deleted in a `finally` block. Document text is never logged.

### 2.4 Retrieval

```text
Chroma collection: "chunks__bge_small_en_v1_5" (cosine)
  id = chunk_id
  metadata = { student_id, document_id, page_index, concept_id, chapter, section }

search(student_id, concept_id, query_text, k=5):
  1. query = concept name + concept description (+ missed question prompt when available)
     embedded with the bge query prefix
  2. Chroma query where {student_id, concept_id}
  3. if < 2 hits: retry where {student_id} only, and mark results "concept_filter_relaxed"
  4. drop hits below SIMILARITY_MIN (tune on the benchmark; default 0.6) and, for relaxed hits,
     drop chunks tagged with a different concept
  5. re-load every hit from SQLite by chunk_id (the SQL database is the truth; Chroma is only the index)
  6. nothing left → { status: "no_reliable_source", items: [] }
```

`why_selected` is built deterministically from metadata, e.g. "Tagged Completing the Square · section 'Solving by Completing the Square' · similarity 0.71". Never written by the LLM.

### 2.5 Grounded remediation

```text
POST /api/remediation { gap_id }
  → read gap via Dibya's C3 (concept_id, scores)
  → evidence = search(...).items[0]   (or no_reliable_source → return that state, no explanation)
  → cache hit on (concept_id, chunk_id, PROMPT_VERSION)? return it
  → Gemini prompt: passage text + concept name only.
       "Explain using ONLY this passage. If it does not cover the concept, say so.
        Do not mention page numbers, chapters or sources." (UI renders those from the database)
  → on Gemini error/timeout: fallback text "Study this passage from your material, then try the retest."
  → store in cache, return C4
```

Demo hardening: `seed_demo_documents.py` pre-warms the cache for all demo gaps so the live demo never waits on Gemini.

### 2.6 PDF page view (P1)

Server-side rendering, so the frontend needs no PDF library:
- `GET /api/documents/{id}/pages/{page_index}.png` → PyMuPDF renders at 2× zoom, cached under `cache/pages/`, ownership checked.
- `GET /api/documents/{id}/pages/{page_index}/highlights?chunk_id=…` → rectangles from `page.search_for()` on a few sentences of the chunk, as fractions of page width/height. Empty list if not found (no highlight, never a fake one).

### 2.7 Guarded helper (P1, Day 4 only if the loop works)

- `POST /api/helper/hint { question_id }` → retrieval for the question's concept → 1–2 sentence hint phrased by Gemini from the passage + citation card. No answer.
- `POST /api/helper/solution { question_id }` → requires `has_attempt(student_id, question_id)` (Dibya, C6) → steps from `worked_solution(question_id)` (Dibya, C6), lightly phrased by Gemini, + citation.
- No free-text input anywhere.

### 2.8 Frontend (your files only)

```text
frontend/app/upload/page.tsx          # drag-and-drop, client-side type/size check, progress, status polling
frontend/app/fix/[gapId]/page.tsx     # gap summary (C3) → remediation (C4) → citation + explanation + page view → "Retest" → /retest/{gapId}
frontend/components/sources/
  CitationCard.tsx                    # title · chapter · section · page label · passage · why selected
  PageViewer.tsx                      # <img> of the page + highlight overlay; keyboard zoom
  NoSourceNotice.tsx                  # honest "no reliable source found" state
  HelpPanel.tsx                       # P1 (contract C7)
frontend/lib/api/sources.ts           # typed calls for C2, C4, documents, helper
```

Use Dibya's `components/ui/` and `lib/api/client.ts`; don't edit them, ask for changes.

---

## 3. Contracts You Provide / Consume

Provide: **C2** evidence, **C4** remediation, **C8** `get_current_student()`, **C9** error format, HelpPanel (**C7**).
Consume: **C1** concept IDs, **C3** gap API, **C6** `worked_solution()` / `has_attempt()`.
Full definitions: `docs/WORK_SPLIT.md` section 4.

---

## 4. Work Procedure

### Day 0 — Backend foundation (½ day)

1. Database: local SQLite, nothing to install. `uv run alembic upgrade head` creates `backend/gapfix.db`.
2. Create the backend:
   ```powershell
   uv init backend --python 3.12
   ```
   ```powershell
   cd backend; uv add fastapi "uvicorn[standard]" sqlalchemy alembic pydantic-settings python-multipart chromadb fastembed pymupdf google-genai sympy
   ```
   ```powershell
   cd backend; uv add --dev pytest httpx
   ```
3. `uv run alembic init alembic` (inside `backend/`); point `env.py` at `app.core.config` and `Base.metadata`.
4. Write `core/` (config, db, identity, errors), `llm/gemini.py`, and `main.py` with CORS for `http://localhost:3000`.
5. Register **all** routers in `main.py`, including Dibya's (`concepts`, `assessment`, `mastery`) as empty `APIRouter()` stubs in Dibya's folders, so nobody edits `main.py` again.
6. Create placeholder pages `app/upload/page.tsx` and `app/fix/[gapId]/page.tsx` once Dibya's skeleton is on `rough`.
7. Check: `uv run uvicorn app.main:app --reload --port 8000` → `GET /api/health` returns ok.
8. Merge into `rough`, tell Dibya.

### Day 1 — Upload and processing (F1)

1. `validation.py`, `storage.py`, `documents/models.py` + migration.
2. `extraction.py`, `cleaning.py`, `chunking.py`, `pipeline.py` (embedding step stubbed until Day 2).
3. Upload + status endpoints; upload screen with polling.
4. Download the demo PDFs into `data/demo/` (see section 6) and ingest one.
5. Tests: non-PDF rejected · oversize rejected · `../../evil.pdf` sanitized · page count and page text preserved on a fixture PDF generated in the test · no chunk spans two pages · other student gets 404.

Done when: uploading the demo PDF shows `ready` with correct page count, and a spot-checked chunk's text really is on its recorded page.

### Day 2 — Embeddings and retrieval (F2)

1. `embeddings.py`, `index.py`, `concept_keywords.py`, `concept_tagging.py`; plug into the pipeline.
2. `search.py` + `GET /api/evidence` (C2), including `no_reliable_source`.
3. Label the benchmark: for each concept, open the demo PDF and write the correct page(s) into `data/demo/retrieval_labels.json`:
   ```json
   [{ "concept_id": "completing_square", "document": "<demo file>.pdf", "expected_pages": ["<page you verified>"] }]
   ```
4. `scripts/eval_retrieval.py` → top-1 / top-3 page accuracy. Tune `SIMILARITY_MIN` and keywords here, not by guessing.
5. Tests: retrieval on the fixture returns the expected page · filter by student · empty corpus → `no_reliable_source`.

Done when: every demo concept returns a correct page in the top 3.

### Day 3 — Fix screen + remediation (F3) + page view (F4) → integration

1. `remediation/` + C4 + cache + Gemini fallback.
2. `/fix/[gapId]` page with CitationCard, explanation, NoSourceNotice.
3. Page PNG + highlight endpoints; PageViewer.
4. Swap your gap stub for Dibya's real C3; delete stubs.
5. With Dibya on `rough`: run the full loop upload → PROVE IT → gap map → fix → retest. Fix anything in your half.
6. Tests: remediation with mocked Gemini · Gemini failure → fallback · page image denied for another student.

Done when: the full loop works on `rough` with no manual database edits.

### Day 4 — Helper (P1), evidence, demo

1. Only if Day 3 is green: helper endpoints + HelpPanel; Dibya turns on `NEXT_PUBLIC_ENABLE_HELPER`.
2. Final benchmark run → `docs/eval/retrieval_eval.md` (numbers + method + limits).
3. `seed_demo_documents.py` pre-ingests the demo PDF and pre-warms explanations.
4. Slides and demo script from `docs/PITCH.md` section 9; rehearse with Dibya twice.

---

## 5. Definition of Done (your half)

- [ ] Uploads validated (type, magic bytes, size, filename); paths never exposed
- [ ] Page numbers come only from the PDF (index or printed label); tested
- [ ] Chunks never cross pages; chapter/section only from the PDF's TOC
- [ ] Retrieval filtered by student; `no_reliable_source` shown honestly
- [ ] Explanations use only the retrieved passage; cached; fallback when Gemini fails
- [ ] Real page image shown with highlight or none (P1)
- [ ] Retrieval benchmark reported with top-1/top-3
- [ ] `uv run pytest tests/sources` passes before every merge into `rough`

## 6. Demo Material

Use openly licensed algebra textbooks, e.g. OpenStax *Elementary Algebra 2e* and *Intermediate Algebra 2e* (CC BY 4.0). Keep only the chapters you need, record the license and attribution in `data/demo/SOURCES.md`, and verify every demo citation against the actual file.

## 7. Prompting Claude on Your Branch

Start sessions with: "I'm Asef on branch `asef`. Read `CLAUDE.md`, `docs/WORK_SPLIT.md` and `docs/asef_work.md`. Work only on Asef-owned files. Today's task: Day N, step M."
