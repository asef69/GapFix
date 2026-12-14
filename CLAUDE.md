# GapFix — Claude Code Project Instructions

## 1. Mission

GapFix is an AI-resilient learning verification system for students in an AI-powered academic environment.

Core promise:
> AI can help you finish the work. GapFix checks whether you actually learned it — and when you haven't, it points you to the right page in your own books.

Canonical pitch, evidence, demo story, and pitch-level decisions (D1–D7): `docs/PITCH.md`. Where older docs conflict with those decisions, `docs/PITCH.md` wins.

GapFix does not fight AI usage. It verifies whether the student can independently demonstrate the underlying concepts after completing work with whatever tools their course permits.

## 2. Product Definition

Core loop:

Student selects topic → uploads learning materials → warm-up → homework/practice (optional guarded helper) → closed-book independent verification → confidence capture → concept-level gap detection → source-grounded remediation → fresh retest → mastery update.

The end-to-end loop is the product. Do not add features that weaken or delay this loop.

Priority inside the loop: PROVE IT → confidence → gap → fix → retest is P0. The practice helper is P1 and is the first thing to thin or cut if time runs short. GapFix checks the result however the homework was done, so the loop must work without the helper.

## 3. MVP Scope

Default MVP scope:
- One subject: Mathematics.
- Preferably one coherent domain: Algebra.
- One structured syllabus/course map.
- 2–3 legal/openly licensed learning resources for the demo.
- One student flow from onboarding to retest.
- Concept-level mastery/gap visualization.
- Source-grounded retrieval from uploaded documents.
- P1: guarded practice helper (see below).
- P1: render the real uploaded PDF page at the cited page in the fix screen.

Guarded practice helper (P1) rules:
- Works only on GapFix-generated practice items, never on arbitrary pasted homework.
- Hint-first: a hint plus a page reference from the uploaded material.
- Full worked solution only after the student submits an attempt or explicitly asks.
- Worked solution steps come from the template's deterministic solver; the LLM may only phrase them.
- Every response shows the retrieved passage and page; if nothing reliable is found, say so and cite nothing.
- No free-form chat box.

Programming as a subject is out of MVP scope (Decision D1 in `docs/PITCH.md`).

Do NOT build for the MVP:
- multi-subject curriculum support
- global curriculum database
- generic chatbot
- AI homework solver (including a helper that solves arbitrary uploaded/pasted problems)
- AI-cheating detector
- plagiarism detector
- expense tracking
- coaching marketplace or cancellation workflows
- social network
- teacher marketplace
- mobile app
- microservices unless a hard technical constraint requires them

## 4. Non-Negotiable Architecture Principles

1. Prefer a modular monolith for the hackathon.
2. Separate deterministic logic from LLM behavior.
3. Never let an LLM be the source of truth for mathematical correctness.
4. Never let an LLM invent source citations, page numbers, chapter numbers, quotes, or resource coverage.
5. Preserve page-level metadata throughout document ingestion.
6. Use the student’s uploaded materials as the primary remediation source.
7. Assessment generation and answer verification must be separate responsibilities.
8. The verification assessment must use fresh questions, not copied homework questions.
9. Every user-visible claim should be traceable to either deterministic application state or an actual retrieved source.
10. Build for a reliable demo first; optimize later.

## 5. Assessment Rules

Preferred pipeline:
Concept → Question Template → Parameter Generator → Deterministic Correct Answer → optional wording generation → validation → delivery.

Every question should record at minimum:
- question_id
- concept_id
- difficulty
- question_type
- template_id
- correct_answer

Difficulty:
- 1 = basic recognition/procedure
- 2 = intermediate multi-step application
- 3 = transfer/application

Verification questions should vary numbers, wording, structure, or context from the student’s earlier work.

Before a generated question is shown, validate:
- concept alignment
- answer computability
- difficulty
- deterministic answer correctness
- non-duplication / adequate variation

Confidence must be captured before answer submission.

MVP configurable mastery rules:
- >= 80%: Mastered — user-facing label **Cleared** (the clearance threshold)
- 60–79%: Needs reinforcement
- < 60%: Learning gap

Anything below the clearance threshold appears on the gap map as a gap with its severity.

These are product thresholds, not universal scientific claims.

## 6. Gap Detection

Primary output should be concept-level.

Useful gap types:
- concept gap
- procedure gap
- transfer gap

If classification is uncertain, prefer a clearly stated concept-level gap rather than fabricating a more precise diagnosis.

Confidence gap:
confidence score − actual independent performance.

Example:
90% confidence − 50% actual accuracy = 40-point confidence gap.

User-facing copy, framed as feedback: "You felt 90% sure, you got 50% right."

## 7. Document Intelligence / RAG Rules

Required document pipeline:
PDF upload → page-preserving extraction → cleaning → chunking → metadata → embeddings → retrieval index.

Each chunk should preserve metadata similar to:
{
  "document_id": "...",
  "page_number": 127,
  "chapter": "4",
  "section": "Quadratic Functions",
  "topic": "Quadratic Equations",
  "concept": "Completing the Square",
  "chunk_id": "ch4-sec2-p127-03"
}

Retrieval:
- filter by relevant concept/topic where possible
- use semantic similarity
- rerank only when useful
- return exact page/chapter/section metadata

Never fabricate a citation or page.
If reliable page mapping is unavailable, say so explicitly and do not create fake references.

Remediation should show:
- detected gap
- why the source was selected
- source title
- chapter/section/page
- actual retrieved passage
- concise explanation grounded in that passage
- fresh retest

## 8. LLM Usage Policy

Use LLMs for:
- extracting/normalizing concepts where useful
- phrasing explanations
- optional question wording/context
- lightweight classification when a deterministic rule is insufficient
- phrasing hints and worked steps in the practice helper, grounded in retrieved passages and the deterministic solver

Do NOT use LLMs as the sole authority for:
- exact math answers
- scoring
- page numbers
- source citations
- mastery calculations
- security decisions
- database integrity

LLM prompts must be explicit about source grounding and uncertainty.

The uploaded materials are the only knowledge source for user-facing explanations, hints, and remediation. Do not let the LLM answer from general knowledge as if it came from the student's books.

## 9. Data / Privacy

Student materials are private.

Requirements:
- validate upload type and size
- sanitize filenames
- do not expose raw filesystem paths
- enforce document access control
- avoid unnecessary raw document logging
- remove temporary processing files
- keep secrets in environment variables
- never commit `.env`

Document this as prototype security, not production-grade compliance.

## 10. UX Principles

Tone:
- calm
- analytical
- trustworthy
- encouraging
- non-shaming

Prefer:
> This concept needs reinforcement.

Avoid:
> You failed.

Core screens:
1. Landing/onboarding
2. Material upload
3. Topic selection
4. Warm-up
5. Homework/practice (with optional guarded helper)
6. PROVE IT closed-book verification
7. Results / confidence gap
8. Gap map
9. Source-grounded fix (passage + citation; real PDF page view as P1)
10. Retest
11. Improvement / mastery update

The UI must make the core loop obvious.
Avoid turning the product into a generic chat interface.

Accessibility:
- keyboard usable
- readable typography
- sufficient contrast
- responsive layout
- do not use color alone to convey mastery status

## 11. Engineering Standards

Before editing:
- inspect the repository
- inspect package/dependency files
- inspect existing architecture
- inspect tests
- identify the current branch and uncommitted changes

Before adding dependencies:
- check whether an existing dependency solves the problem
- prefer stable, well-supported libraries
- avoid dependency sprawl

After every meaningful change:
- run the narrowest relevant test
- run type checks/lint where applicable
- verify that the changed behavior works end-to-end when practical

Never rewrite large portions of the repo without understanding the existing structure.
Never delete working code to make a task easier unless explicitly required and justified.

## 12. Git Rules

Use small, logically scoped commits.
Suggested prefixes:
- feat:
- fix:
- refactor:
- test:
- docs:
- chore:

Do not commit:
- secrets
- API keys
- generated caches
- local databases unless intentionally required
- temporary uploaded documents

Do not push to main blindly.

## 13. Four-Day Hackathon Priority

Day 1: foundation + document ingestion + retrieval.
Day 2: deterministic question engine + independent assessment + confidence + gap detection.
Day 3: remediation + retest + full frontend integration; guarded helper only if the loop already works.
Day 4: UX polish + evaluation + demo hardening + presentation.

Retrieval is built first because the helper, the check, and the fix all depend on it.

Never sacrifice the end-to-end loop for secondary features.

## 14. Definition of Done

A judge must be able to:
1. upload a learning document
2. select a topic
3. complete a short diagnostic/warm-up
4. complete or simulate homework/practice
5. enter PROVE IT mode
6. answer fresh closed-book questions
7. submit confidence before/with the answer workflow
8. see independent performance
9. see a concept-level gap
10. open the gap
11. see an actual source page/passage from uploaded material
12. study the targeted remediation
13. retest on a fresh question
14. see updated mastery/improvement

## 15. Failure Conditions

Consider the implementation not demo-ready if any of these occur:
- fake citations/pages
- incorrect deterministic answers
- obviously wrong concept mapping
- repeated questions presented as fresh verification
- manual backend intervention required during the demo
- core loop hidden behind too many screens
- generic chatbot behavior dominates the product
- critical path depends on unpredictable live generation
- unsupported scientific claims are shown as facts (e.g. presenting the single-school study in `docs/PITCH.md` as universal)
- the practice helper reveals a full solution before an attempt or request, or answers without a source passage
- the confidence-gap reveal or page-level fix is buried late in the demo

## 16. Claude Working Protocol

When starting a major task:
1. Read this file.
2. Read relevant docs in `docs/`.
3. Inspect existing code before proposing changes.
4. Make a short implementation plan.
5. Implement in small, verifiable increments.
6. Run tests/verification after each increment.
7. Report files changed, tests run, and remaining risks.

Two developers work in parallel (Asef on branch `asef`, Dibya on branch `dibya`). Before editing, check `docs/WORK_SPLIT.md`: edit only files owned by the developer whose branch you are on, use the agreed contracts (section 4 of that file) for the other half, and never edit the other developer's files.

When uncertain, do not silently invent requirements. Check the repository, project docs, or ask for clarification only when the missing decision materially blocks safe implementation.

## 17. Hackathon Philosophy

Optimize for:
- correctness
- end-to-end functionality
- demo reliability
- measurable impact
- technical credibility
- source-grounded explanations

Do not optimize for:
- feature count
- unnecessary abstraction
- premature scalability
- decorative AI features

The winning experience is a believable, working proof that GapFix can detect a learning gap and help close it.
