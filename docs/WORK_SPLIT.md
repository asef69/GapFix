# GapFix — Work Split (Asef / Dibya)

Goal: two equal halves, **no feature owned by two people, no file edited by two people**. Each person owns whole features end to end (backend + API + screens + tests). The halves meet only through the contracts in section 4.

Branches: Asef works on `asef`, Dibya on `dibya`, both merge into `rough`; `rough` goes to `main` only when the loop works end to end.

Detailed architecture and day-by-day procedure: **`docs/asef_work.md`** (Asef) and **`docs/dibya_work.md`** (Dibya).

---

## 1. Ownership at a Glance

| | **Asef — "Fix" half** (documents → sources → remediation) | **Dibya — "Measure" half** (questions → scores → gaps) |
|---|---|---|
| Foundation | Backend skeleton: FastAPI app, config, DB session, Alembic setup, student/session identity, Gemini client | Frontend skeleton: Next.js app, layout, navigation, design tokens, shared UI components, API fetch wrapper |
| Features | F1 Upload + document processing · F2 Embeddings + retrieval · F3 Fix screen + grounded remediation · F4 Real PDF page view (P1) · F5 Guarded practice helper (P1) | F6 Landing + topic selection · F7 Concept map + question engine · F8 Warm-up / practice / PROVE IT + confidence · F9 Mastery, gaps, results, gap map · F10 Retest + progress |
| Evidence & delivery | Retrieval page-accuracy benchmark · demo PDFs and their labels · pitch slides / demo script | Question-quality checks · classmate pilot · Docker images for hosted deployment |

### Effort estimate (person-days, rough)

| Asef | Days | Dibya | Days |
|---|---|---|---|
| Backend skeleton + DB + identity + Gemini client | 0.5 | Frontend skeleton + design system + API wrapper | 0.5 |
| F1 Upload, validation, page extraction, chunking + upload screen | 1.5 | F6 Landing + topic selection | 0.5 |
| F2 Embedding, Chroma indexing, concept-filtered retrieval, evidence API | 1.5 | F7 Concept map, templates, SymPy solver, validation, tests | 1.5 |
| F3 Fix screen, grounded explanation, explanation cache | 1.0 | F8 Warm-up / practice / PROVE IT flow + confidence + screens | 1.5 |
| F4 PDF page view (P1) | 0.5 | F9 Mastery levels, confidence gap, gap records, results + gap map | 1.0 |
| Retrieval benchmark + demo PDFs + slides | 1.0 | F10 Retest + progress screens | 1.0 |
| F5 Guarded helper (P1) | 1.0 | Pilot + question-quality checks + Docker images | 1.0 |
| **Total** | **7.0** | **Total** | **7.0** |

If time runs short, Asef cuts F5 first, then F4 (both P1), and moves to integration testing.

---

## 2. File Ownership

Only the owner edits a path. Need a change in the other person's area? Message them; they make it.

```text
backend/
  pyproject.toml, uv.lock ........ Asef (adds ALL known deps on Day 0, incl. sympy for Dibya)
  alembic.ini, alembic/env.py .... Asef
  alembic/versions/ .............. both — each person adds NEW migration files for own tables only
  app/main.py .................... Asef (registers every router on Day 0, incl. Dibya's empty ones)
  app/core/ ...................... Asef (config, db session, identity dependency)
  app/llm/ ....................... Asef (Gemini client)
  app/documents/ ................. Asef
  app/retrieval/ ................. Asef
  app/remediation/ ............... Asef
  app/helper/ .................... Asef
  app/concepts/ .................. Dibya (concept IDs + names)
  app/questions/ ................. Dibya (templates, solver, validation)
  app/assessment/ ................ Dibya (warm-up, practice, PROVE IT, attempts, confidence)
  app/mastery/ ................... Dibya (scores, levels, gaps, retest, progress)
  tests/sources/ ................. Asef
  tests/measure/ ................. Dibya

frontend/
  package.json, package-lock.json  Dibya (PDF pages are rendered as images by the backend, so no PDF library is needed)
  app/layout.tsx, globals ........ Dibya
  app/page.tsx (landing) ......... Dibya
  app/topics/ .................... Dibya
  app/upload/ .................... Asef
  app/session/[sessionId]/ ....... Dibya (warmup, practice, prove, results, gaps)
  app/fix/[gapId]/ ............... Asef
  app/retest/[gapId]/ ............ Dibya
  app/progress/ .................. Dibya
  components/ui/ ................. Dibya (shared buttons, cards, layout primitives)
  components/measure/ ............ Dibya
  components/sources/ ............ Asef (citation card, PDF page viewer, HelpPanel)
  lib/api/client.ts .............. Dibya (fetch wrapper, error shape)
  lib/api/measure.ts ............. Dibya
  lib/api/sources.ts ............. Asef

deploy/ (Dockerfiles, compose) ... Dibya
data/demo/ (demo PDFs, retrieval labels) ... Asef
docs/PITCH.md, demo script ....... Asef
docs/asef_work.md ................ Asef
docs/dibya_work.md ............... Dibya
docs/ evaluation results ......... each writes their own file (retrieval_eval.md / pilot_eval.md)
```

Shared docs (`CLAUDE.md`, `docs/TECH_DECISIONS.md`, this file) change only after both agree; whoever edits merges into `rough` the same day.

---

## 3. Who Uses Whose Work

The two halves call each other only here:

- Asef's retrieval tags chunks with Dibya's concept IDs (reads `app/concepts/`).
- Asef's fix screen reads a gap from Dibya's API, then links to Dibya's retest screen.
- Dibya's gap map links to Asef's fix screen.
- Asef's helper (P1) reads Dibya's worked solution; Dibya's practice screen shows Asef's `HelpPanel`.

---

## 4. Contracts (agree on Day 0, then don't change without telling the other)

**C1 — Concept IDs** (owner: Dibya). Fixed list in `backend/app/concepts/`, e.g. `linear_equations`, `factoring`, `quadratic_formula`, `completing_square`. IDs never change after Day 0; names may.

**C2 — Evidence API** (owner: Asef)
```text
GET /api/evidence?concept_id=<id>
→ { "status": "found" | "no_reliable_source",
    "items": [ { "document_id", "document_title", "chapter", "section",
                 "page_number", "chunk_id", "passage", "score" } ] }
```

**C3 — Gap API** (owner: Dibya)
```text
GET /api/gaps/{gap_id}
→ { "gap_id", "concept_id", "concept_name", "level": "cleared" | "needs_reinforcement" | "learning_gap",
    "independent_score", "confidence", "confidence_gap" }
```

Scale (assumed by Asef's fix page, **Dibya to confirm**): `independent_score` and `confidence` are 0–100; `confidence_gap` is in points.

Python access for the backend (**confirmed by Dibya, 2026-12-15**): `app/mastery/service.py: get_gap(db, student_id, gap_id) -> dict | None` returning the C3 fields above. Asef's remediation calls it directly instead of going over HTTP.

**C4 — Remediation API** (owner: Asef)
```text
POST /api/remediation  { "gap_id" }
→ { "gap_id", "concept_id", "explanation", "evidence": <C2 item>, "why_selected" }
```

**C5 — Screen links**
- Gap map → `/fix/{gapId}` (Asef's page)
- Fix page "Retest" button → `/retest/{gapId}` (Dibya's page)
- Proposed by Asef, **Dibya to confirm**: topics page → `/upload?session={sessionId}`; the upload page's "Continue" → `/session/{sessionId}/warmup` (without `?session`, it goes back to `/topics`)

**C6 — Worked solution for the helper** (owner: Dibya), plain Python functions Asef imports from `app/questions/solutions.py`:
```python
def worked_solution(question_id: str) -> list[str]        # deterministic steps from the solver
def has_attempt(student_id: str, question_id: str) -> bool
```
Asef's helper shows the solution only when `has_attempt` is true.

**C7 — HelpPanel slot** (owner of component: Asef; owner of practice page: Dibya)
```tsx
<HelpPanel questionId={id} conceptId={conceptId} attempted={hasAttempt} />
```
Dibya adds the slot on Day 0 behind `NEXT_PUBLIC_ENABLE_HELPER`; until Asef ships it, the flag is off.

**C8 — Student identity** (owner: Asef). Backend dependency `get_current_student()` in `app/core/`. Dibya uses it; never re-implements it.

**C9 — Error format** (owner: Asef, in `app/core/errors.py`). Every API error, from both halves:
```json
{ "error": { "code": "confidence_required", "message": "Choose how sure you are before answering." } }
```
Dibya's `lib/api/client.ts` parses this shape.

Until the real side exists, each person uses a **stub** of the other side's contract (a hardcoded evidence item, a fake gap). Stubs live in your own folders and are deleted on integration day.

---

## 5. Schedule

| Day | Asef | Dibya |
|---|---|---|
| 0 (half day, together for 30 min on contracts) | Backend skeleton, all deps, all routers registered, Alembic, identity, Gemini client; placeholders for `/upload` and `/fix/[gapId]` | Frontend skeleton, design system, API wrapper, placeholders for own routes only, HelpPanel slot, concept list (C1) |
| 1 | F1 upload + extraction + chunking + upload screen | F7 concept map + question engine + solver tests (pure Python, no DB needed) |
| 2 | F2 embeddings, Chroma, evidence API; label demo PDF pages for the benchmark | F8 warm-up / practice / PROVE IT + confidence; F6 landing + topics |
| 3 | F3 fix screen + remediation; F4 PDF page view. **End of day: full loop works on `rough`** | F9 results + gap map; F10 retest + progress. **End of day: full loop works on `rough`** |
| 4 | F5 helper (only if loop is solid), retrieval benchmark, slides, demo script | Pilot with classmates, question-quality checks, Docker images |

---

## 6. Merge Rules

1. Merge your branch into `rough` at least once a day; then merge `rough` back into your branch.
2. Before merging into `rough`, run your own tests (`tests/sources/` or `tests/measure/`).
3. Alembic: if `rough` ends up with two migration heads, the person merging second runs `alembic merge heads` and commits that merge file.
4. Need a new dependency or env var after Day 0? Ask the file's owner (section 2); they add it and merge to `rough` the same day.
5. Never edit a file you don't own to "quickly fix" something. Message the owner instead.
