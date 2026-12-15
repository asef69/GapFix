# Dibya — Work Plan: the "Measure" Half

Owner: **Dibya** · Branch: `dibya` → merge into `rough` · Owns this file.

Scope: frontend foundation, landing and topic selection, concept map, deterministic question engine, warm-up / practice / PROVE IT with confidence, mastery and gap detection, results and gap map, retest and progress, question-quality checks, classmate pilot, Docker images.

Read first: `CLAUDE.md`, `docs/WORK_SPLIT.md` (ownership + contracts), `docs/TECH_DECISIONS.md`, `.claude/skills/assessment-engine/SKILL.md`, `.claude/skills/frontend-ux/SKILL.md`.

---

## 1. What You Deliver

By the end of Day 3, on `rough`:
1. A student picks Algebra concepts, does a short warm-up and practice, then enters PROVE IT.
2. PROVE IT gives fresh closed-book questions, captures confidence **before** each answer, and scores them deterministically.
3. Results show the independent score and "You felt X% sure, you got Y% right".
4. The gap map shows each concept as Cleared / Needs reinforcement / Learning gap (text + icon, not color alone), and each gap links to Asef's `/fix/{gapId}`.
5. `/retest/{gapId}` gives fresh questions, updates mastery, and shows improvement (e.g. 40% → 80%).

Day 4: classmate pilot, question-quality report, Docker images.

---

## 2. Architecture

### 2.1 Backend layout (your folders only)

```text
backend/app/
  concepts/
    concepts.py              # contract C1: fixed concept IDs, names, descriptions, prerequisites
    router.py                # GET /api/concepts
  questions/
    templates/               # one module per concept
      linear_equations.py
      factoring.py
      quadratic_formula.py
      completing_square.py
      ...
    base.py                  # Template protocol + registry
    generator.py             # seeded parameter generation + validation + non-duplication
    answers.py               # safe answer parsing + equivalence checking
    solutions.py             # contract C6: worked_solution(), has_attempt()
  assessment/
    models.py                # sessions, questions, attempts
    service.py               # phase flow, confidence-before-answer rule
    router.py
  mastery/
    config.py                # thresholds (configurable)
    scoring.py               # per-concept score, confidence gap, level, gap type
    models.py                # mastery records, gaps, retests
    service.py               # gap creation, retest, progress
    router.py                # includes GET /api/gaps/{id} (contract C3)
backend/scripts/
  seed_demo_student.py       # seeds the demo student's practice/PROVE IT history (your tables only)
  sample_questions.py        # prints N questions per concept/difficulty for quality review
backend/tests/measure/
```

`main.py`, `core/`, and the package list are Asef's. Your routers are already registered on Day 0; you just fill them. Need a new dependency? Ask Asef.

### 2.2 Concept map (contract C1)

Start with 5 concepts; IDs never change after Day 0:

| concept_id | Name | Prerequisite |
|---|---|---|
| `linear_equations` | Solving linear equations | none |
| `systems_of_equations` | Systems of two linear equations | `linear_equations` |
| `factoring` | Factoring quadratics | none |
| `quadratic_formula` | The quadratic formula | `factoring` |
| `completing_square` | Completing the square | `factoring` |

Each concept has a one-paragraph description; Asef's retrieval uses it as the search query, so write it in textbook language.

### 2.3 Question engine

Every template implements:

```python
class Template(Protocol):
    template_id: str          # e.g. "qf_two_rational_roots"
    concept_id: str
    difficulty: int           # 1 basic procedure · 2 multi-step · 3 transfer/word problem
    question_type: str        # "number" | "root_set" | "pair"
    def generate(self, rng: random.Random) -> dict: ...      # parameters
    def is_valid(self, params: dict) -> bool: ...            # reject bad cases
    def prompt(self, params: dict) -> str: ...               # question text
    def answer(self, params: dict) -> Answer: ...            # SymPy exact answer
    def steps(self, params: dict) -> list[str]: ...          # worked solution (C6)
```

Pipeline per question:

```text
template → rng(seed) → params → is_valid? → SymPy answer → prompt text → checks:
  • answer computable and exact (Rational / root set), unambiguous
  • fingerprint = template_id + canonical params; not seen before by this student
  • answer differs from every earlier question this student saw for the concept
→ store Question(concept_id, template_id, difficulty, question_type, params, prompt, correct_answer, fingerprint)
```

Rules:
- Seed = hash(student_id, session_id, slot), so the demo is reproducible and retries give the same question.
- Design the parameters backwards from the answer (pick roots first, then build a, b, c) so answers are clean and difficulty is controlled.
- Practice and PROVE IT use **different template variants** for the same concept (e.g. practice: bare equation; PROVE IT: rearranged form or word context), plus different numbers.
- LLM wording is optional and off for the MVP; the template text is the question.
- Reject: negative discriminant where real roots are expected, repeated roots unless the template wants them, division by zero, a = 0, answers with huge denominators.

### 2.4 Answer checking (security-sensitive)

- Whitelist input before parsing: digits, `x`, `+ - * / ^ ( ) . , = √` and spaces, max 60 characters. Reject anything else with a friendly message.
- Never call `eval`. Parse with `sympy.parsing.sympy_parser.parse_expr` only after the whitelist, with an empty `global_dict` containing only the needed symbols and `Rational`/`sqrt`.
- Equivalence: `simplify(student - correct) == 0` for numbers; set equality for root sets ("3, -1/2" = "-0.5, 3"); decimals accepted when they match the exact value to 1e-6.
- Unit-test the parser with malicious input (`__import__`, very long strings, `**` towers).

### 2.5 Assessment flow

| Phase | Questions | Help allowed | Shows correctness |
|---|---|---|---|
| Warm-up | 1 per concept, difficulty 1 | no | immediately |
| Practice ("homework") | 2–3 per concept | yes (helper slot, course rules banner) | immediately |
| PROVE IT | 2 per concept (difficulty 1 and 2, plus a difficulty 3 when time allows), fresh | **no**, full-screen closed-book mode | only after the whole check |
| Retest | 2–3 per gap concept, fresh | no | after the retest |

Confidence rule, enforced on the server:
1. `POST /api/questions/{id}/confidence { value: 0–100 }`
2. `POST /api/questions/{id}/answer { answer }` → **rejected** if no confidence is recorded for that question.

The UI locks the answer box until confidence is chosen (5-point scale: 20/40/60/80/100%, keyboard accessible).

### 2.6 Mastery and gaps

```text
per concept (PROVE IT only):
  score       = correct / attempted × 100
  confidence  = mean confidence on those questions
  conf_gap    = confidence − score
  level       = ≥80 "cleared" · 60–79 "needs_reinforcement" · <60 "learning_gap"   (mastery/config.py)
  gap_type    = failed difficulty 1               → "concept"
                passed 1, failed 2               → "procedure"
                passed 1–2, failed 3             → "transfer"
                too few questions to tell        → "concept-level" (stated plainly)
overall: same formulas over all PROVE IT questions
gap record: created for every concept below 80
summary: "Strong on {cleared concepts}; {gap concepts} need work."   (deterministic text)
```

Retest: fresh questions for the gap's concept → retest score → mastery record updated → `improvement = retest − initial` → gap marked `closed` when ≥ 80.

### 2.7 Data model (your tables)

| Table | Key columns |
|---|---|
| `assessment_sessions` | id, student_id, concept_ids, phase, started_at, completed_at |
| `questions` | id, session_id, phase, concept_id, template_id, difficulty, question_type, params (json), prompt, correct_answer, fingerprint |
| `attempts` | id, question_id, student_id, confidence, confidence_at, answer_raw, is_correct, answered_at |
| `mastery_records` | student_id, concept_id, score, confidence, level, source (`prove`/`retest`), updated_at |
| `learning_gaps` | id, student_id, session_id, concept_id, level, gap_type, initial_score, confidence, confidence_gap, status (`open`/`closed`), created_at |
| `retests` | id, gap_id, session_id, score, improvement, created_at |

### 2.8 API (yours)

```text
GET  /api/concepts
POST /api/sessions                         { concept_ids }
POST /api/sessions/{id}/phase/{phase}      start warmup | practice | prove
GET  /api/sessions/{id}/next-question
POST /api/questions/{id}/confidence
POST /api/questions/{id}/answer
POST /api/sessions/{id}/prove/complete     → results
GET  /api/sessions/{id}/results
GET  /api/sessions/{id}/gaps               gap map
GET  /api/gaps/{gap_id}                    contract C3 (for Asef's fix page)
POST /api/gaps/{gap_id}/retest             creates the retest session
GET  /api/progress
```

Python contract for Asef (C6), in `questions/solutions.py`:
```python
def worked_solution(question_id: str) -> list[str]
def has_attempt(student_id: str, question_id: str) -> bool
```

### 2.9 Frontend (you own the skeleton)

```text
frontend/
  app/layout.tsx, globals.css          # shell, header with loop progress, focus styles
  app/page.tsx                         # landing: pitch + "Start"
  app/topics/page.tsx                  # concept selection → creates session → Asef's /upload (or skip if a document exists)
  app/session/[sessionId]/
    warmup/page.tsx
    practice/page.tsx                  # includes the HelpPanel slot (C7), flag NEXT_PUBLIC_ENABLE_HELPER
    prove/page.tsx                     # closed-book mode: no nav, no helper, clear banner
    results/page.tsx                   # independent score + confidence gap card
    gaps/page.tsx                      # gap map; each gap → /fix/{gapId}
  app/retest/[gapId]/page.tsx
  app/progress/page.tsx                # before/after per concept
  components/ui/                       # Button, Card, Badge, ProgressBar, Banner, Spinner, ErrorState
  components/measure/
    QuestionCard.tsx  ConfidenceScale.tsx  MasteryBadge.tsx
    ConfidenceGapCard.tsx  GapMap.tsx  ScoreDelta.tsx
  lib/api/client.ts                    # fetch wrapper: base URL, credentials: "include", parses C9 error shape
  lib/api/measure.ts                   # typed calls for your API
```

UI rules: calm, non-shaming copy ("This concept needs reinforcement"); every status has text + icon; keyboard-only run-through must work; PROVE IT is the most prominent action.

Styling: Tailwind CSS (create-next-app default). Your call; record it in `docs/TECH_DECISIONS.md` on Day 0.

---

## 3. Contracts You Provide / Consume

Provide: **C1** concept IDs, **C3** gap API, **C6** `worked_solution()` / `has_attempt()`, HelpPanel slot (**C7**), `lib/api/client.ts`.
Consume: **C2/C4** via Asef's pages (you only link to `/fix/{gapId}`), **C8** `get_current_student()`, **C9** error format.
Full definitions: `docs/WORK_SPLIT.md` section 4.

---

## 4. Work Procedure

### Day 0 — Frontend foundation (½ day)

1. Create the app:
   ```powershell
   npx create-next-app@latest frontend --ts --eslint --tailwind --app --no-src-dir --import-alias "@/*"
   ```
2. Layout, `components/ui/`, `lib/api/client.ts`, `.env.local` with `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`.
3. Placeholder pages for **your** routes only (Asef creates `/upload` and `/fix/[gapId]`).
4. HelpPanel slot in the practice page, behind `NEXT_PUBLIC_ENABLE_HELPER` (off).
5. Write `concepts/concepts.py` (C1) and agree it with Asef.
6. Check: `npm run dev` → landing renders; `npx tsc --noEmit` and `npm run lint` pass.
7. Merge into `rough`, tell Asef.

### Day 1 — Question engine (F7, pure Python, no database needed)

1. `base.py`, `generator.py`, `answers.py`.
2. Templates: at least 2 per concept for difficulty 1 and 2, one difficulty-3 word problem for the two gap concepts in the demo.
3. `steps()` for every template (needed for C6).
4. Tests:
   - every template: 1,000 seeds → all valid, all answers exact, solver answer substituted back satisfies the equation
   - edge cases: negative values, zero, fractions, repeated roots, a = 1 vs a ≠ 1
   - non-duplication: 20 questions for one student/concept → no repeated fingerprint
   - parser: equivalent forms accepted, malicious input rejected
5. `scripts/sample_questions.py` → review 5 questions per template by hand.

Done when: `uv run pytest tests/measure` passes and the hand review finds no wrong or trivial question.

### Day 2 — Assessment flow (F8) + landing/topics (F6)

1. `assessment/models.py` + migration; `service.py` phase flow; confidence-first rule.
2. Endpoints from section 2.8 (sessions, next-question, confidence, answer).
3. Pages: landing, topics, warm-up, practice, PROVE IT; QuestionCard + ConfidenceScale.
4. Tests: answer without confidence → 409 · PROVE IT never repeats a practice fingerprint · correctness hidden until PROVE IT completes.

Done when: you can click from landing to the end of PROVE IT with real stored attempts.

### Day 3 — Mastery, gaps, retest (F9, F10) → integration

1. `mastery/` scoring, gap records, C3, retest, progress.
2. Pages: results (ConfidenceGapCard), gap map (GapMap + MasteryBadge, links to `/fix/{gapId}`), retest, progress (ScoreDelta).
3. Implement `worked_solution()` / `has_attempt()` (C6).
4. Swap your evidence stub for Asef's real pages; delete stubs.
5. With Asef on `rough`: run the full loop upload → PROVE IT → gap map → fix → retest.
6. Tests: thresholds at 59/60/79/80 · gap-type rules · retest uses unseen questions · retest updates mastery and closes the gap at ≥ 80.

Done when: the full loop works on `rough` with no manual database edits.

### Day 4 — Evidence, deployment

1. `seed_demo_student.py`: the demo student with practice 9/10 and confidence 90%, then a real PROVE IT run during the demo.
2. Question-quality report → `docs/eval/question_quality.md` (templates, sample checks, issues fixed).
3. Classmate pilot (5–8 people): record practice score, confidence, PROVE IT score, confidence gap, retest score, improvement → `docs/eval/pilot_eval.md`, labeled "preliminary prototype study", no significance claims, no personal data.
4. Docker: `deploy/backend.Dockerfile` (uv sync, pre-downloads the embedding model), `deploy/frontend.Dockerfile` (`output: "standalone"`), `deploy/docker-compose.yml` (frontend, backend, one persistent volume for the SQLite file, `uploads/` and `vector_store/`). Must wrap the same commands used locally.
5. Rehearse the demo with Asef twice.

---

## 5. Definition of Done (your half)

- [ ] Every question has concept_id, template_id, difficulty, question_type, params, correct_answer
- [ ] Answers computed by SymPy; never by the LLM; parser is whitelisted and tested
- [ ] PROVE IT questions are fresh (fingerprints + different variants from practice)
- [ ] Confidence is required before an answer, enforced on the server
- [ ] Thresholds configurable; levels shown with text + icon
- [ ] Confidence gap shown as feedback, not blame
- [ ] Retest uses unseen questions and updates mastery and progress
- [ ] Keyboard-only run-through works; loading/error/empty states everywhere
- [ ] `uv run pytest tests/measure`, `npx tsc --noEmit`, `npm run lint` pass before every merge into `rough`

## 6. Prompting Claude on Your Branch

Start sessions with: "I'm Dibya on branch `dibya`. Read `CLAUDE.md`, `docs/WORK_SPLIT.md` and `docs/dibya_work.md`. Work only on Dibya-owned files. Today's task: Day N, step M."
