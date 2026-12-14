# GapFix — MVP Specification

## 1. MVP Objective

Build the smallest end-to-end product that convincingly demonstrates GapFix's core thesis:

> A student can complete academic work with course-permitted tools, but GapFix independently verifies what the student can do without assistance, identifies the specific learning gap, uses the student's own learning material to repair that gap, and verifies improvement with a fresh question.

The MVP is successful when a judge can experience this loop from beginning to end without manual backend intervention.

---

## 2. MVP Scope

### In Scope

- One subject: **Mathematics**
- Preferred MVP domain: **Algebra**
- One structured topic/concept map
- Student uploads PDF learning materials
- Page-preserving document ingestion
- Chunking with page/section metadata
- Embedding + semantic/metadata retrieval
- Topic/concept selection
- Short diagnostic/warm-up
- Homework/practice phase
- (P1) Guarded practice helper: hint + page reference first, worked solution only after an attempt, source passage always shown, GapFix practice items only (see `docs/PITCH.md` D2)
- (P1) Real uploaded PDF page rendered at the cited page in the fix screen
- Closed-book **PROVE IT** assessment
- Fresh questions that are not copies of homework questions
- Deterministic answer verification for supported question types
- Student confidence capture before answer submission
- Concept-level mastery calculation
- Learning-gap detection
- Confidence-vs-performance gap calculation
- Source-grounded remediation
- Exact source page/chapter/section display
- Fresh retest question
- Before/after mastery comparison
- Basic progress history
- Evaluation dataset for core system behavior
- Demo-ready seed data / cached deterministic examples where appropriate

### Explicitly Out of Scope

- Multi-subject product support
- Full global curriculum database
- Teacher marketplace
- Coaching marketplace
- Expense management
- Timetable/calendar management
- Social features
- Mobile apps
- LMS integrations
- Institutional administration
- AI homework-solving chatbot (the guarded helper never solves arbitrary pasted homework)
- Programming as a subject (deferred; see `docs/PITCH.md` D1)
- AI cheating detector
- Plagiarism detector
- Generic conversational tutor
- Complex adaptive psychometrics
- Multi-agent architecture unless a concrete blocker requires it
- Unnecessary microservices
- Production-grade enterprise authentication if not required for the hackathon

---

## 3. Core User Journey

```text
Landing
  ↓
Create/select learning session
  ↓
Upload textbook / notes / study guide
  ↓
Process document
  ↓
Select topic / concept
  ↓
Warm-up
  ↓
Practice / Homework
  ↓
PROVE IT
  ↓
Closed-book fresh assessment
  ↓
Confidence capture
  ↓
Independent performance score
  ↓
Gap detection
  ↓
Gap map
  ↓
Source-grounded remediation
  ↓
Retest with fresh question
  ↓
Mastery updated
  ↓
Improvement shown
```

---

## 4. MVP Functional Requirements

### MVP-FR-01 — Document Upload

The system shall allow a student to upload a supported PDF document.

Acceptance criteria:
- File type is validated.
- File size is bounded.
- Filename is sanitized.
- Document is stored securely.
- Processing status is visible.
- Failed processing is reported clearly.

### MVP-FR-02 — Page-Preserving Ingestion

The system shall extract text while preserving page boundaries and useful structural metadata.

Acceptance criteria:
- Each extracted page has a stable page number.
- Chunks reference the original document and page.
- Retrieval results can be traced back to the original page.
- The system never fabricates page numbers.

### MVP-FR-03 — Concept Mapping

The selected Algebra topic set shall map questions and learning material to stable concept identifiers.

Example concepts:
- Linear equations
- Systems of equations
- Factoring
- Quadratic equations
- Quadratic formula
- Completing the square
- Functions
- Inequalities

The final concept set may be smaller for implementation speed.

### MVP-FR-04 — Warm-up / Diagnostic

The student shall answer a short set of questions to establish an initial baseline.

Acceptance criteria:
- Questions are concept-tagged.
- Answers are deterministic where supported.
- The system stores attempts and scores.

### MVP-FR-05 — Practice / Homework Phase

The UI shall clearly distinguish normal practice from independent verification.

The MVP does not need to generate or host a full homework system. A lightweight practice state is sufficient.

The guarded helper (P1) follows `docs/PRD.md` FR-05a. If time runs short, reduce it to hint + page reference, or cut it. Never delay PROVE IT, gap, fix, or retest for it.

### MVP-FR-06 — PROVE IT Assessment

The system shall provide a short independent assessment using fresh questions.

Acceptance criteria:
- Student receives a clear closed-book instruction.
- Questions test the selected concept(s).
- Questions differ from practice/homework questions.
- Difficulty is controlled.
- Each question has a deterministic verification path.

### MVP-FR-07 — Confidence Capture

Before submitting an answer, the student shall record confidence.

Suggested UI:
- 0–100 slider, or
- 5-point confidence scale converted to percentage.

### MVP-FR-08 — Gap Detection

The system shall identify concept-level learning gaps from independent performance.

Suggested initial policy:
- `>= 80%`: Mastered
- `60–79%`: Needs reinforcement
- `< 60%`: Learning gap

These thresholds must be configurable and are product heuristics, not claims of universal educational validity.

User-facing label for `>= 80%` is **Cleared**. Everything below appears on the gap map as a gap with its severity, with plain-language detail such as "strong on linear equations, completing the square needs work".

### MVP-FR-09 — Confidence Gap

The system shall calculate:

```text
confidence_gap = confidence_score - independent_performance
```

Example:

```text
Confidence: 90%
Independent performance: 50%
Confidence gap: 40 percentage points
```

User-facing copy: "You felt 90% sure, you got 50% right." Framed as feedback, not blame.

### MVP-FR-10 — Source-Grounded Remediation

For each detected gap, the system shall retrieve the most relevant passage from the uploaded learning material.

The result must show:
- document title
- chapter/section when available
- page number
- retrieved passage
- short explanation of why the passage is relevant
- (P1) the real PDF page from the upload, opened at the cited page

### MVP-FR-11 — Retest

After remediation, the system shall generate or select a fresh question targeting the same concept.

Acceptance criteria:
- The retest is not a verbatim repeat.
- Correctness can be deterministically verified for supported templates.
- The result updates mastery/progress.

### MVP-FR-12 — Progress Visualization

The student shall see:
- homework/practice performance where available
- independent assessment score
- confidence
- confidence gap
- concept-level gap map
- retest score
- improvement

### MVP-FR-13 — Demo Reliability

Critical demo behavior should not depend on unpredictable runtime generation.

Use seeded/cached questions or verified templates for the demo where practical.

---

## 5. MVP Question Engine

### Design Principle

Separate question generation from correctness verification.

```text
Concept
  ↓
Question Template
  ↓
Parameter Generator
  ↓
Deterministic Correct Answer
  ↓
Optional LLM Wording
  ↓
Validation
  ↓
Question
```

The LLM must not be the sole source of truth for mathematical correctness.

### Example

Template:

`ax² + bx + c = 0`

Parameters:

`a=2, b=-5, c=-3`

Deterministic solution:

`x = 3, -0.5`

The LLM may improve wording, but the deterministic solver owns the correct answer.

---

## 6. MVP RAG Pipeline

```text
PDF
 ↓
Page extraction
 ↓
Cleaning
 ↓
Chunking
 ↓
Metadata attachment
 ↓
Embeddings
 ↓
Vector index
 ↓
Metadata-filtered retrieval
 ↓
Semantic similarity / reranking
 ↓
Top source passages
```

Required chunk metadata:

```json
{
  "document_id": "...",
  "page_number": 127,
  "chapter": "Quadratic Equations",
  "section": "Completing the Square",
  "topic": "Quadratic Equations",
  "concept": "Completing the Square",
  "chunk_id": "ch4-sec2-p127-03",
  "text": "..."
}
```

Never invent page numbers, sections, quotations, or citations.

---

## 7. MVP Data Model

Minimum entities:

- User
- Course
- Topic
- Concept
- Document
- DocumentPage
- DocumentChunk
- QuestionTemplate
- Question
- Assessment
- QuestionAttempt
- MasteryRecord
- LearningGap
- Remediation
- Retest

The MVP may simplify authentication and user identity if the hackathon does not require multi-user production behavior.

---

## 8. MVP API Surface

Suggested routes:

```text
POST /api/courses
GET  /api/courses/:id
POST /api/documents/upload
GET  /api/documents/:id
POST /api/diagnostic/start
POST /api/diagnostic/:id/answer
POST /api/assessment/start
GET  /api/assessment/:id
POST /api/assessment/:id/answer
POST /api/assessment/:id/complete
GET  /api/mastery
GET  /api/gaps
GET  /api/gaps/:id/resources
POST /api/gaps/:id/retest
GET  /api/progress
```

Route names may change with the selected framework, but the responsibilities should remain stable.

---

## 9. MVP UI Screens

1. Landing / value proposition
2. Course/topic selection
3. Material upload
4. Processing state
5. Warm-up
6. Practice/homework state
7. **PROVE IT** assessment
8. Assessment result + confidence gap
9. Gap map
10. Gap detail + exact source passage
11. Retest
12. Improvement / progress

Primary demo flow should be reachable in a small number of clicks.

---

## 10. MVP Evaluation

### A. Gap Detection

Prepare a small manually labeled dataset.

Fields:
- concept
- question
- student answer
- expected correctness
- human-labeled gap
- system-detected gap

Report:
- precision
- recall
- F1

### B. Retrieval Evaluation

Hand-label topic/concept coverage for a few chapters of the demo resources (concept → expected page(s)). Then, for each labeled concept, record:
- expected source page
- expected concept
- retrieved top-k pages/chunks

Report how often retrieval finds the right page (top-1 and top-3).

### C. Prototype User Study

Target approximately 5–8 volunteers/classmates, run through the full loop.

Record:
- practice/homework score
- independent score
- confidence
- confidence gap
- post-remediation score
- improvement

Label the result honestly as a preliminary prototype user study. Do not claim statistical significance from a tiny sample.

---

## 11. MVP Success Criteria

The MVP is complete when a judge can independently perform the following:

1. Upload a textbook/notes PDF.
2. Select a supported concept.
3. Complete the warm-up.
4. Enter practice/homework state.
5. Enter **PROVE IT** mode.
6. Answer fresh closed-book questions.
7. Record confidence.
8. See independent score.
9. See confidence gap.
10. See concept-level learning gap.
11. Open the gap.
12. See the exact supporting source page/passage.
13. Complete remediation.
14. Take a fresh retest.
15. See measurable improvement.

If this loop works reliably, the MVP is strong enough for the hackathon even if several future features are absent.

---

## 12. MVP Failure Conditions

The MVP must not be considered complete if:

- a cited page cannot be traced to the uploaded document
- the system gives incorrect mathematical answers
- concept labels are mostly arbitrary
- the critical loop requires manual backend intervention
- verification questions repeat the original question too closely
- remediation is generic and not source-grounded
- the product behaves primarily like a chatbot
- the interface hides the core verification loop
- AI claims are scientifically exaggerated
- secrets or private student documents are exposed

---

## 13. Four-Day MVP Delivery Plan

### Day 1 — Foundation + RAG

Deliver:
- repository architecture
- database foundation
- PDF ingestion
- page preservation
- chunking
- embeddings
- retrieval

### Day 2 — Assessment + Gap Detection

Deliver:
- question templates + per-template tests (question quality is the biggest product risk)
- deterministic checking
- warm-up
- PROVE IT assessment
- confidence capture
- scoring
- mastery/gap rules

### Day 3 — Fix Loop

Deliver:
- gap → retrieval
- remediation UI
- retest
- mastery update
- frontend integration
- guarded helper, only if the loop above already works end to end

### Day 4 — Winner Mode

Deliver:
- UX polish
- evaluation
- deterministic demo state
- error handling
- performance cleanup
- architecture diagram
- pitch/demo flow
- README

Do not start major new features on Day 4.

---

## 14. MVP Demo Story (3 minutes)

A student finishes algebra homework with AI help and feels confident.

```text
Homework score: 9/10
Confidence: 90%
```

Ask:

> "The student got the homework right. But did they actually learn it?"

Then demonstrate, with the confidence reveal and the page-level fix early:

```text
PROVE IT (fresh, closed-book)
  ↓
55% — "You felt 90% sure, you got 55% right."
  ↓
Gap map: linear equations Cleared; quadratic formula + completing the square are gaps
  ↓
Open a gap → the student's own textbook at the exact page
  ↓
Focused repair grounded in that passage
  ↓
Fresh retest → 40% → 80% on that concept
```

End with:

> **Finish with AI. Prove it yourself. Fix the gap.**

Every number on screen must come from real application state (seeded data is fine; hardcoded UI numbers are not).

---

## 14a. Top Risks

| Risk | Mitigation |
|---|---|
| Bad or too-easy questions make every gap meaningless | Deterministic templates with validated difficulty; per-template tests; manual spot-check before the demo |
| Retrieval fails live | Retrieval built first; known-good demo PDF pre-ingested; labeled retrieval benchmark; explicit "no reliable source" state instead of a fake citation |
| Looks like another study-mode wrapper | Confidence reveal and page-level fix shown early; no chat UI |
| Study overstated | Present it as one school, one subject (`docs/PITCH.md`) |
| Helper consumes build time | P1, cut first |

---

## 15. MVP Principles

1. End-to-end reliability beats feature count.
2. Deterministic verification beats LLM-only correctness.
3. Real source citations beat generated explanations without evidence.
4. One excellent subject beats ten incomplete subjects.
5. A measurable before/after loop beats a large dashboard.
6. The product should demonstrate learning verification, not merely conversation.
