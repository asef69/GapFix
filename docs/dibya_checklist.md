# Dibya — Task Checklist ("Measure" half)

Branch: `dibya` → merge into `rough`. Detailed spec: `docs/dibya_work.md`. Contracts: `docs/WORK_SPLIT.md` section 4.
Tick a box only after the step is done **and verified**. Changes from the original plan are marked **(change)**.

---

## Decisions to settle first

- [x] Agree concept IDs (C1) with Asef: `linear_equations`, `systems_of_equations`, `factoring`, `quadratic_formula`, `completing_square` — Asef's retrieval reads this list (C1)
- [x] **(change)** Questions per concept in PROVE IT and each retest: **4–5** (2 gives only 0/50/100%, so the 60–79 band is unreachable). Final number: **5**
- [x] Put that number in `mastery/config.py` (configurable) — `prove: 5`, `retest: 5`; the 60% "Needs reinforcement" band showed up in the browser run
- [x] Confirm with Asef that his Day 0 (db session, `get_current_student()`, error format, routers registered) is on `rough` before starting Day 2 — on `rough` at 481226a; C3 `get_gap()` confirmed

---

## Day 0 — Frontend foundation

- [x] Create app: `npx create-next-app@latest frontend --ts --eslint --tailwind --app --no-src-dir --import-alias "@/*"`
- [x] `frontend/.env.local`: `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`, `NEXT_PUBLIC_ENABLE_HELPER=false`
- [x] `app/layout.tsx` + `globals.css`: shell, header with loop progress, visible focus styles
- [x] `components/ui/`: Button
- [x] `components/ui/`: Card
- [x] `components/ui/`: Badge
- [x] `components/ui/`: ProgressBar
- [x] `components/ui/`: Banner
- [x] `components/ui/`: Spinner
- [x] `components/ui/`: ErrorState
- [x] `lib/api/client.ts`: base URL, `credentials: "include"`, parses C9 error `{error:{code,message}}`
- [x] Placeholder pages: `/`, `/topics`
- [x] Placeholder pages: `/session/[sessionId]/warmup`, `practice`, `prove`, `results`, `gaps`
- [x] Placeholder pages: `/retest/[gapId]`, `/progress`
- [x] HelpPanel slot (C7) on practice page behind `NEXT_PUBLIC_ENABLE_HELPER`
- [x] `backend/app/concepts/concepts.py` (C1): IDs, names, textbook-language descriptions, prerequisites
- [x] Record "Tailwind CSS" in `docs/TECH_DECISIONS.md` (shared file: only after Asef agrees) — Asef agreed 2026-12-17
- [x] `npm run dev` renders landing
- [x] `npx tsc --noEmit` passes
- [x] `npm run lint` passes
- [x] Commit, merge into `rough`, tell Asef — on `rough` since 04e64ec

---

## Day 1 — Question engine (pure Python, no database)

### Setup
- [x] `sympy` and `pytest` available in `backend/` (ask Asef if missing) — in Asef's `pyproject.toml`; `py -m uv sync`

### Core modules
- [x] `questions/base.py`: Template protocol + registry
- [x] `questions/answers.py`: whitelist (`0-9 x + - * / ^ ( ) . , = √` + space, max 60 chars) — also allows `y` for labelled pair answers
- [x] `questions/answers.py`: `parse_expr` with restricted `global_dict`, never `eval`
- [x] `questions/answers.py`: equivalence (numbers via `simplify`, root sets via set equality, decimals to 1e-6)
- [x] `questions/generator.py`: seed = hash(student_id, session_id, slot)
- [x] `questions/generator.py`: pipeline params → `is_valid` → SymPy answer → prompt → checks
- [x] `questions/generator.py`: fingerprint = template_id + canonical params; no repeats per student
- [x] `questions/generator.py`: reject answer repeated from earlier questions for the concept

### Templates (answer first, then build parameters; separate practice vs PROVE IT variants)
- [x] `linear_equations`: ≥2 at difficulty 1, ≥2 at difficulty 2, with `steps()`
- [x] `systems_of_equations`: ≥2 at difficulty 1, ≥2 at difficulty 2, with `steps()`
- [x] `factoring`: ≥2 at difficulty 1, ≥2 at difficulty 2, with `steps()`
- [x] `quadratic_formula`: ≥2 at difficulty 1, ≥2 at difficulty 2, with `steps()`
- [x] `completing_square`: ≥2 at difficulty 1, ≥2 at difficulty 2, with `steps()`
- [x] Difficulty-3 word problem: `quadratic_formula`
- [x] Difficulty-3 word problem: `completing_square`
- [x] Rejection rules: negative discriminant (where real roots expected), unwanted repeated roots, a=0, division by zero, huge denominators

### Tests (`backend/tests/measure/`)
- [x] Per template: 1,000 seeds all valid, answers exact, answer substituted back satisfies equation
- [x] Edge cases: negatives, zero, fractions, repeated roots, a=1 vs a≠1
- [x] Non-duplication: 20 questions for one student/concept, no repeated fingerprint
- [x] Parser: equivalent forms accepted (`3, -1/2` = `-0.5, 3`)
- [x] Parser: rejects `__import__`, over-long strings, `**` towers

### Quality review
- [x] `scripts/sample_questions.py` prints N questions per concept/difficulty
- [x] Hand-reviewed 5 questions per template: none wrong or trivial
- [x] **Done:** `uv run pytest tests/measure` passes — 199 passed; with Asef's backend merged, `py -m uv run pytest` runs 249 (both suites) and `ruff check .` is clean

---

## Day 2 — Assessment flow + landing/topics

*Requires Asef's Day 0 on `rough`.*

### Backend
- [x] `assessment/models.py`: `assessment_sessions`, `questions`, `attempts`
- [x] Alembic migration (your tables only) — `80419ad3087d`, after Asef's `4f86cf2c8d17`; upgrade/downgrade tested
- [x] `assessment/service.py`: phase flow warm-up → practice → PROVE IT → retest — retest sessions are created on Day 3
- [x] `assessment/service.py`: confidence-before-answer rule
- [x] `GET /api/concepts`
- [x] `POST /api/sessions`
- [x] `POST /api/sessions/{id}/phase/{phase}`
- [x] `GET /api/sessions/{id}/next-question`
- [x] `POST /api/questions/{id}/confidence`
- [x] `POST /api/questions/{id}/answer` (409 `confidence_required` if none recorded)
- [x] Correctness hidden during PROVE IT until the whole check is submitted

### Frontend
- [x] `lib/api/measure.ts`: typed calls
- [x] `components/measure/QuestionCard.tsx`
- [x] `components/measure/ConfidenceScale.tsx` (20/40/60/80/100, keyboard accessible, locks answer box until chosen)
- [x] Landing page (pitch + Start)
- [x] Topics page (select concepts → create session → `/upload`, or skip if a document exists)
- [x] Warm-up page
- [x] Practice page (HelpPanel slot, course-rules banner)
- [x] PROVE IT page (full-screen closed-book, no nav, no helper, clear banner, most prominent action)
- [x] Loading / error / empty states on each page

### Tests
- [x] Answer without confidence → 409
- [x] PROVE IT never repeats a practice fingerprint
- [x] Correctness hidden until PROVE IT completes
- [x] **Done:** can click from landing to end of PROVE IT with real stored attempts — browser click-through on `rough` (2026-12-17), mouse and keyboard-only

---

## Day 3 — Mastery, gaps, retest, integration

### Backend
- [x] `mastery/config.py`: thresholds (80 / 60) and questions per concept
- [x] `mastery/scoring.py`: score, mean confidence, confidence gap
- [x] `mastery/scoring.py`: level (cleared / needs_reinforcement / learning_gap)
- [x] `mastery/scoring.py`: gap_type (concept / procedure / transfer / concept-level fallback)
- [x] `mastery/scoring.py`: overall score + deterministic summary text
- [x] `mastery/models.py`: `mastery_records`, `learning_gaps`, `retests` + migration — migration `eda6542a2526`
- [x] Gap record created for every concept below 80
- [x] `POST /api/sessions/{id}/prove/complete`
- [x] `GET /api/sessions/{id}/results`
- [x] `GET /api/sessions/{id}/gaps`
- [x] `GET /api/gaps/{id}` (C3)
- [x] `POST /api/gaps/{id}/retest` (fresh questions, updates mastery, improvement = retest − initial, closes gap at ≥80)
- [x] `GET /api/progress`
- [x] `questions/solutions.py` (C6): `worked_solution()`
- [x] `questions/solutions.py` (C6): `has_attempt()`

### Frontend
- [x] `components/measure/MasteryBadge.tsx` (text + icon)
- [x] `components/measure/ConfidenceGapCard.tsx` ("You felt X% sure, you got Y% right", framed as feedback)
- [x] `components/measure/GapMap.tsx` (each gap links to `/fix/{gapId}`)
- [x] `components/measure/ScoreDelta.tsx`
- [x] Results page
- [x] Gap map page
- [x] Retest page `/retest/[gapId]`
- [x] Progress page (before/after per concept)

### Tests
- [x] Thresholds at 59 / 60 / 79 / 80
- [x] Gap-type rules
- [x] Retest uses unseen questions
- [x] Retest updates mastery and closes gap at ≥ 80

### Integration (with Asef, on `rough`)
- [x] Delete evidence stub, use Asef's real `/fix/{gapId}` — no stub was needed; gap map links to Asef's `/fix/{gapId}`
- [x] Full loop works: upload → PROVE IT → gap map → fix → retest — browser run on `rough` at 55bdec9 (2026-12-17), production build, fresh database: real PDF upload → warm-up → practice → PROVE IT → results → gap map → fix (cited page, and the honest "no reliable page" case) → retest → progress, once with the mouse and once keyboard-only
- [x] **Done:** loop works with no manual database edits

---

## Day 4 — Evidence and deployment

- [x] `scripts/seed_demo_student.py`: practice 9/10, confidence 90% (own tables only) — real numbers: practice 8/9 (3 topics × 3), PROVE IT 8/15 = 53%; `seed --rehearse` backup, `cheatsheet`, `reset`
- [x] `docs/eval/question_quality.md`: templates, sample checks, issues fixed
- [ ] Pilot: 5–8 classmates run through the full loop — protocol in `docs/eval/pilot_eval.md`
- [ ] Pilot data recorded: practice score, confidence, PROVE IT score, confidence gap, retest score, improvement — `scripts/pilot_report.py` builds the table from the database
- [ ] `docs/eval/pilot_eval.md`: labeled "preliminary prototype study", no significance claims, no personal data — protocol written; results after the pilot
- [x] Checked with Asef on Gemini free-tier risk before using real classmate PDFs — decided 2026-12-17: the pilot uses only the OpenStax demo PDFs, never participants' own files, so a free-tier key is acceptable (see `docs/TECH_DECISIONS.md`, Known Risks)
- [x] `deploy/backend.Dockerfile` (uv sync, pre-downloads embedding model) — written; not built (no Docker on this machine)
- [x] `deploy/frontend.Dockerfile` (`output: "standalone"`) — written; not built (no Docker on this machine)
- [x] `deploy/docker-compose.yml` (frontend, backend, one volume for the SQLite file + `uploads/` + `vector_store/`) — written; not built (no Docker on this machine)
- [x] Docker wraps the same commands used locally (no Docker-only behavior)
- [ ] Build and test both images — still not built: Asef's machine has no Docker either (checked 2026-12-17; WSL Ubuntu has none, installing needs sudo). Options: Docker Desktop, Docker Engine in WSL, or a CI build
- [ ] Demo rehearsal with Asef #1 — before it: the demo path ran clean twice on a production build (`next build` + `next start`); `seed_demo_student.py seed --rehearse` and `cheatsheet` work on the merged code
- [ ] Demo rehearsal with Asef #2

---

## Gate before EVERY merge into `rough`

Last full pass: `rough` at 55bdec9, 2026-12-17 (boxes below are for that merge; untick for the next one).

- [x] `uv run pytest tests/measure` — whole backend suite: 324 passed; `ruff check .` clean
- [x] `npx tsc --noEmit`
- [x] `npm run lint` — and `next build` clean
- [x] Keyboard-only run-through works — see open issues below
- [x] Loading / error / empty states on every screen — server down, unknown session/gap, not-PDF upload, no upload yet, no reliable page all checked; progress "No checks yet" exists in code but needs a fresh browser to see
- [ ] Merged `rough` back into `dibya` afterwards

Open issues found in that run (Dibya's files):
- After a retest, the gap map still shows the old summary ("… needs work") and the old "Learning gap" badge next to "Cleared after retest". The progress page is right.
- `start_phase` (`assessment/service.py`) fails when two requests for the same phase arrive together (UNIQUE constraint → 500). `next dev` sends two on first load (React StrictMode); the production build sends one. Catch the IntegrityError and return the session.
- Focus drops to the page body after the warm-up's Finish, after the last retest answer and after "See my result"; the next Tab still reaches the next action. Move focus to the new heading.
- Unknown retest or session pages offer only "Try again", which can't work on a 404. Add a link back.
- "Skip practice and go to PROVE IT" still shows after practice is finished.
- `pilot_report.py` and `seed_demo_student.py cheatsheet` crash or garble on Windows when output is piped or redirected ("→", "²"). Use `$env:PYTHONUTF8 = "1"` or call `sys.stdout.reconfigure(encoding="utf-8")` in the scripts.
- Question variety: one PROVE IT had "x² - 4x + 12" and "x² - 4x + 8" (same template, only the constant changed), and the retest added "x² - 4x + 2". Fresh by fingerprint, but they look repeated.

---

## Final Definition of Done

Checked 2026-12-17 on `rough` at 55bdec9 (browser run + the 79 questions it stored).

- [x] Every question has concept_id, template_id, difficulty, question_type, params, correct_answer — none missing among the 79
- [x] Answers computed by SymPy, never the LLM; parser whitelisted and tested — no Gemini import in `questions/`, `assessment/` or `mastery/`
- [x] PROVE IT questions fresh (unique fingerprints + different variants from practice) — no fingerprint repeated for any student across warm-up, practice, PROVE IT and retests (see the variety note above)
- [x] Confidence required before an answer, enforced on the server — answer box locked in the UI; 409 test
- [x] Thresholds configurable; levels shown with text + icon — ✓ Cleared, ◐ Needs reinforcement, ○ Learning gap
- [x] Confidence gap shown as feedback, not blame — "You felt 100% sure, you got 53% right … useful to know before an exam"
- [x] Retest uses unseen questions and updates mastery and progress — 20% → 100% and 60% → 100% in the run; the gap map display lags (open issue above)
- [x] Keyboard-only run-through works; loading/error/empty states everywhere — with the focus and 404 notes above
