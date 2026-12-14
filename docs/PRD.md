# GapFix — Product Requirements Document (PRD)

**Product:** GapFix  
**Version:** 1.0  
**Status:** Hackathon MVP PRD  
**Primary Objective:** Demonstrate a credible post-AI learning verification and remediation system.

---

# 1. Executive Summary

GapFix is an AI-era learning verification product for students.

Students increasingly use generative AI and other digital tools while completing academic work. A completed assignment can therefore be a weak proxy for independent understanding. GapFix addresses this gap by separating **task completion** from **learning verification**.

The product allows students to use course-permitted tools during normal academic work. Afterward, GapFix switches to an independent verification mode and gives the student fresh, closed-book questions targeting the same underlying concepts. It compares actual performance with the student's confidence, identifies concept-level gaps, retrieves the most relevant passages from the student's own uploaded learning materials, guides focused remediation, and then retests the concept with a new question.

GapFix is not designed to punish AI use. It is designed to answer a more useful question:

> **"After the tools are gone, what can I actually do myself?"**

---

# 2. Product Vision

## Vision Statement

**GapFix becomes the personal learning verification layer for the AI-powered education era.**

Long-term, GapFix should help a learner continuously answer:

- What do I truly know?
- Where am I overconfident?
- Which concepts are weak?
- What exact source should I review?
- Did the remediation actually work?
- Is my independent mastery improving over time?

---

# 3. Problem Statement

## 3.1 User Problem

A student may successfully complete an assignment while still being unable to reproduce the underlying skill independently.

This creates several problems:

1. **Task-performance ambiguity** — a high assignment score may reflect tool assistance rather than independent mastery.
2. **Metacognitive mismatch** — students may feel confident without being able to perform independently.
3. **Unclear remediation** — after a weak result, students may not know exactly what to review.
4. **Poor feedback loops** — students often review broadly rather than repairing the smallest concept that caused failure.
5. **Repeated failure** — without a retest, students cannot tell whether remediation fixed the problem.

## 3.1a Motivating Evidence

A randomized field study of roughly 1,000 high school mathematics students (Bastani et al., PNAS 2025; one school in Turkey) found that students with an unrestricted ChatGPT-style assistant did better on assisted practice but worse on the later unassisted exam, while a guarded tutor with hints and safeguards largely avoided that harm. GapFix builds on the second condition: guarded help is fine, but independent performance must be checked afterwards.

This is one school and one subject. Present it with that scope and do not claim it is universal. Sources and exact figures: `docs/PITCH.md`.

## 3.2 Product Opportunity

AI systems already make answering, summarizing, explaining, and generating academic work easier. GapFix can occupy the complementary position:

> **AI can help with the work; GapFix verifies the learning.**

---

# 4. Target Users

## Primary Persona — AI-Era Student

A secondary-school, university, or self-directed learner who:

- studies from digital or physical course materials
- completes assignments or practice exercises
- may use course-permitted AI or other tools
- wants to know whether they actually understand the material
- benefits from concise and targeted revision

### User Goals

- verify independent understanding
- discover hidden learning gaps
- avoid wasting time reviewing everything
- understand why a concept is weak
- use existing learning materials efficiently
- measure improvement

### User Frustrations

- "I got the assignment right, but I am not sure I could do it alone."
- "I do not know which part of the chapter I should review."
- "I keep making the same type of mistake."
- "I feel prepared until the test starts."

---

# 5. Product Principles

## 5.1 Verification Over Claims

Do not infer mastery merely because a student completed an assignment.

## 5.2 Evidence Over Generative Confidence

When the product makes a learning claim, it should be backed by observed assessment evidence.

## 5.3 Source Grounding

Remediation should point to the student's actual learning material wherever possible.

## 5.4 Fresh Assessment

Independent verification should test transfer of the concept, not memorization of the previous answer.

## 5.5 Deterministic Correctness

For supported mathematical question types, correctness must not depend exclusively on an LLM judgment.

## 5.6 Student Agency

GapFix should support learning, not police students.

## 5.7 Transparent Uncertainty

When retrieval, classification, or scoring is uncertain, the product should communicate that uncertainty rather than fabricate precision.

---

# 6. Value Proposition

### Primary Value Proposition

> **GapFix tells you what you can actually do without AI, shows you exactly what you need to review, and verifies that the review worked.**

### Supporting Benefits

- catches hidden learning gaps
- exposes confidence mismatches
- reduces unnecessary review time
- makes self-assessment measurable
- creates a closed feedback loop

---

# 7. Core Product Loop

```text
LEARN / WORK
    ↓
USE PERMITTED TOOLS
    ↓
PROVE IT
    ↓
MEASURE INDEPENDENT PERFORMANCE
    ↓
COMPARE WITH CONFIDENCE
    ↓
IDENTIFY GAP
    ↓
RETRIEVE SOURCE EVIDENCE
    ↓
TARGETED REMEDIATION
    ↓
RETEST
    ↓
UPDATE MASTERY
```

This loop is the center of the product. Every MVP feature must support it.

---

# 8. Functional Requirements

## FR-01 — Course / Topic Selection

The product shall allow the user to choose a supported course/topic.

### Requirements
- Topic hierarchy must be stable.
- Questions and learning material must map to concept IDs.
- The architecture must allow additional subjects later.

---

## FR-02 — Learning Material Upload

The product shall allow users to upload study documents.

Supported MVP format:
- PDF

Future possibilities:
- DOCX
- lecture slides
- web resources
- institution-provided materials

### Requirements
- secure upload handling
- file validation
- processing status
- page preservation
- useful error messages

---

## FR-03 — Document Understanding

The system shall process uploaded material into retrievable chunks with structural metadata.

### Required Metadata

```text
Document
Page
Chapter
Section
Topic
Concept
Chunk ID
Text
Embedding
```

### Requirement

The system must be able to navigate from a learning gap to a specific source page/chunk.

---

## FR-04 — Diagnostic / Warm-up

The product shall provide a short baseline assessment.

The purpose is to establish context and optionally pre-identify weak concepts before the main verification flow.

---

## FR-05 — Practice / Homework Context

The system shall distinguish ordinary academic work from independent verification.

The MVP may use a lightweight practice phase rather than reproducing a full homework platform.

The system should explicitly state that any tool use must comply with the student's course rules.

---

## FR-05a — Guarded Practice Helper (P1)

The system may offer a helper on GapFix-generated practice items.

### Requirements
- Only for GapFix practice items; never solves arbitrary pasted or uploaded homework.
- First response is a hint plus a page reference from the student's uploaded material.
- The full worked solution is shown only after the student submits an attempt or explicitly asks.
- Worked steps come from the template's deterministic solver; the LLM may only phrase them.
- Every response shows the retrieved passage and its document/page metadata. When retrieval is unreliable, the helper says so and cites nothing.
- No free-form chat interface.
- The core loop must work without the helper; it is the first feature cut under time pressure.

---

## FR-06 — Independent Verification Assessment

The system shall provide fresh questions designed to test the same concepts without access to assistance.

### Requirements
- closed-book mode
- fresh question instances
- concept labels
- controlled difficulty
- deterministic answer validation where supported
- attempt persistence

---

## FR-07 — Confidence Measurement

The system shall capture the user's confidence before answer submission or before revealing correctness.

### Example

```text
How confident are you?
90%
```

The product shall preserve confidence alongside the corresponding attempt.

---

## FR-08 — Mastery Estimation

The system shall calculate a lightweight concept-level mastery state.

### MVP Suggested States

- Mastered
- Needs reinforcement
- Learning gap

### Suggested Initial Rules

```text
>= 80%  → Mastered  (user-facing label: "Cleared"; this is the clearance threshold)
60–79%  → Needs reinforcement
< 60%   → Learning gap
```

The product should make these thresholds configurable.

This is a product heuristic, not a clinical/educational diagnosis.

---

## FR-09 — Confidence Gap Analysis

The system shall compute the difference between confidence and observed independent performance.

```text
confidence_gap = confidence - independent_score
```

Large positive gaps indicate possible overconfidence and deserve stronger review attention.

User-facing copy is framed as feedback, not blame: "You felt 90% sure, you got 50% right."

---

## FR-10 — Gap Map

The product shall visualize concept-level performance.

Example:

```text
Linear Equations       92%  Mastered
Factoring              81%  Mastered
Quadratic Formula      48%  Learning gap
Completing the Square  35%  Learning gap
```

The visualization must not shame the student.

Use language such as:
- "Needs reinforcement"
- "Review recommended"
- "Learning gap detected"

Avoid:
- "You failed"
- "You are bad at math"

---

## FR-11 — Retrieval-Based Remediation

For a detected gap, the system shall retrieve relevant learning material.

### Required Output

- source name
- chapter/section if available
- exact page number
- relevant passage
- concise explanation
- relationship to the identified concept gap
- (P1) the real uploaded PDF page rendered at the cited page, with the passage highlighted where feasible

### Hard Rule

The system must never fabricate source metadata or pretend to have retrieved information that was not present in the source.

---

## FR-12 — Retest

After remediation, the system shall administer a new question targeting the same concept.

### Requirements
- fresh parameters or structure
- same target concept
- independently scored
- improvement recorded

---

## FR-13 — Progress History

The product shall retain enough state to show improvement over time.

MVP history may be limited to the current learning session plus a basic concept mastery record.

Future versions may maintain longitudinal mastery across courses.

---

# 9. Non-Functional Requirements

## NFR-01 — Reliability

The core demo loop should work repeatedly without manual intervention.

## NFR-02 — Explainability

Every mastery/gap result should be explainable from assessment evidence.

## NFR-03 — Traceability

Every remediation source should be traceable to an uploaded document and page.

## NFR-04 — Security

- secrets must remain outside source control
- uploads must be validated
- private documents must not be exposed across users
- temporary files should be cleaned up
- access paths should not expose arbitrary filesystem locations

## NFR-05 — Accessibility

- readable typography
- sufficient contrast
- keyboard accessibility
- do not rely on color alone
- responsive design

## NFR-06 — Performance

The student should not experience unexplained long waits. Processing states should be explicit.

## NFR-07 — Modularity

The application should be structured so additional subjects, retrieval providers, and assessment templates can be added without rewriting the core domain logic.

---

# 10. System Behavior

## 10.1 Assessment Architecture

```text
Concept
  ↓
Question Template
  ↓
Parameter Generator
  ↓
Deterministic Solver
  ↓
Optional Language Layer
  ↓
Validation
  ↓
Question Delivery
```

### Ownership

- Template system owns structure.
- Parameter generator owns valid inputs.
- Deterministic solver owns correctness.
- LLM may improve wording/explanation.
- Backend owns persistence and scoring.

---

## 10.2 Retrieval Architecture

```text
Gap concept
   ↓
Concept / metadata filter
   ↓
Candidate source chunks
   ↓
Embedding similarity
   ↓
Optional reranking
   ↓
Top evidence
   ↓
Grounded remediation
```

The retrieval system should prefer evidence with direct concept and section alignment rather than returning generic semantically similar text.

---

# 11. User Stories

## Epic A — Setup

**US-A1:** As a student, I want to upload my textbook/notes so that GapFix can use my own learning materials.

**US-A2:** As a student, I want to select the topic I am studying so that verification is relevant.

## Epic B — Verify

**US-B1:** As a student, I want a short independent test so that I can verify whether I truly understand the concept.

**US-B2:** As a student, I want to report my confidence so that I can compare what I think I know with what I can actually do.

## Epic C — Diagnose

**US-C1:** As a student, I want to see which concepts are weak so that I know where to focus.

**US-C2:** As a student, I want to see whether I was overconfident so that I can improve my self-assessment.

## Epic D — Repair

**US-D1:** As a student, I want GapFix to point me to the exact part of my material that addresses the gap.

**US-D2:** As a student, I want a focused explanation so that I can repair the concept efficiently.

## Epic E — Verify Again

**US-E1:** As a student, I want a fresh retest so that I can confirm whether my remediation worked.

**US-E2:** As a student, I want to see my improvement so that I know whether I am progressing.

---

# 12. UX Requirements

## Design Direction

The product should look like a modern, trustworthy EdTech application rather than a generic AI chatbot.

### Desired qualities
- calm
- analytical
- focused
- credible
- approachable
- data-informed

### Avoid
- excessive gradients
- excessive glassmorphism
- cartoon-heavy interfaces
- chatbot-first layouts
- visually dense dashboards
- shame-oriented language

### High-value UI Elements

- mastery bars
- confidence indicator
- confidence-vs-performance comparison
- concept gap map
- source/page citation card
- before/after retest score
- clear progress path

---

# 13. Information Architecture

```text
Landing
 ├── Start Session
 │    ├── Course / Topic
 │    ├── Upload Material
 │    └── Processing
 │
 └── Learning Session
      ├── Warm-up
      ├── Practice
      ├── PROVE IT
      ├── Results
      ├── Gap Map
      ├── Fix Gap
      ├── Retest
      └── Progress
```

---

# 14. Data Model

The system should contain, at minimum:

```text
User
Course
Unit
Topic
Concept
Document
DocumentPage
DocumentChunk
QuestionTemplate
Question
Assessment
QuestionAttempt
MasteryRecord
LearningGap
Remediation
Retest
```

Relationships must support:

```text
student → assessment → attempts → concept
concept → learning gap
learning gap → source chunks
learning gap → remediation
learning gap → retest
retest → updated mastery
```

---

# 15. Analytics and Success Metrics

## Product Metrics

### Core Learning Loop Completion

Percentage of sessions that progress from verification to retest.

### Gap Discovery Rate

Percentage of sessions producing at least one actionable concept gap.

### Retrieval Success

Percentage of gaps for which a human evaluator considers the retrieved source relevant.

### Retest Improvement

Change in score from initial independent verification to post-remediation retest.

```text
improvement = retest_score - initial_independent_score
```

### Confidence Calibration

Measure the difference between confidence and actual performance.

### Demo Reliability

Percentage of successful end-to-end demo runs without manual intervention.

---

# 16. Evaluation Plan

## 16.1 Gap Detection Evaluation

Create a manually labeled dataset containing:
- concept
- question
- student response
- expected correctness
- human gap label
- system label

Calculate:
- precision
- recall
- F1

## 16.2 Retrieval Evaluation

For a small test set, define expected pages and measure top-k retrieval accuracy.

## 16.3 User Evaluation

Conduct a lightweight pilot with classmates/volunteers.

Capture:
- independent score
- confidence
- confidence gap
- retest score
- improvement
- perceived usefulness

Call this a **preliminary prototype evaluation**.

Do not overstate causal or statistical conclusions from a small sample.

---

# 17. Safety, Privacy, and Responsible AI

## Student Data

Uploaded documents may contain private educational content. The prototype should:

- avoid unnecessary content logging
- restrict access to the document owner/session
- delete temporary files
- keep API keys in environment variables
- avoid exposing local filesystem paths

## Assessment Integrity

The system should not claim to create a perfectly cheat-proof environment. "Closed-book" is an interaction design goal, not a cryptographic guarantee.

## AI Transparency

The product should distinguish between:
- deterministic scoring
- retrieved evidence
- generated explanations

## Educational Claims

Do not state that GapFix scientifically proves a student's true knowledge from a tiny number of questions. The product estimates performance using its assessments.

---

# 18. Technical Architecture Requirements

A modular monolith is preferred for the hackathon unless there is a concrete reason to split services.

```text
Frontend
   ↓
Backend API
   ├── Assessment
   ├── Gap Detection
   ├── Resource / Documents
   ├── Retrieval
   ├── Mastery
   └── Analytics

Backend
   ├── SQLite (prototype; see TECH_DECISIONS.md)
   ├── Vector storage
   ├── Object/file storage
   └── LLM / embedding provider
```

The specific framework and provider must be locked in `docs/TECH_DECISIONS.md`.

---

# 19. Hackathon MVP Prioritization

## P0 — Must Have

- upload material
- page-preserving ingestion
- concept mapping
- fresh independent assessment
- deterministic scoring
- confidence capture
- gap detection
- source-grounded retrieval
- remediation
- retest
- measurable improvement
- polished core UI

## P1 — Should Have

- guarded practice helper (FR-05a)
- real PDF page view at the cited page
- warm-up assessment
- richer gap visualization
- evaluation dashboard
- small progress history
- retrieval benchmark

## P2 — Nice to Have

- resource coverage comparison
- automatic resource selection
- more question types
- richer longitudinal analytics

Anything beyond P2 should be treated as future work during the hackathon.

---

# 20. Future Roadmap

### Phase 2 — Broader Academic Coverage

- physics
- chemistry
- programming (considered for the MVP, deferred because answer checking needs sandboxed execution)
- additional mathematics domains
- natural-language subjects

### Phase 3 — Curriculum and Institution Support

- course syllabus import
- LMS integrations
- teacher/institution dashboards
- assignment integrations

### Phase 4 — Longitudinal Mastery

- durable competency graph
- spaced retesting
- adaptive assessment
- concept dependency modeling

### Phase 5 — Personal Learning Verification Layer

A cross-domain learner profile showing what a student can independently demonstrate, not merely what they have completed.

---

# 21. Out of Scope for This PRD's Hackathon Implementation

The following must not distract from the core product:

- anti-cheating surveillance
- proctoring
- plagiarism detection
- financial planning
- coaching marketplace
- teacher marketplace
- generic AI tutor
- course marketplace
- social network
- mobile application
- full university/LMS administration

---

# 22. Definition of Product Success

GapFix succeeds as a hackathon product when a judge can see an obvious transformation:

```text
"I completed the work."
        ↓
"Can I actually do it myself?"
        ↓
GapFix measures it.
        ↓
"Where exactly am I weak?"
        ↓
GapFix retrieves the source.
        ↓
"Did the fix work?"
        ↓
GapFix retests.
```

The strongest product story is not that GapFix generates better explanations than an AI tutor.

It is that GapFix creates a measurable loop between:

**performance → diagnosis → evidence → remediation → verification.**

---

# 23. Product Positioning

### Primary

> **We don't fight AI. We make learning measurable in an AI-powered world.**

### Supporting

> **Finish with AI. Prove it yourself. Fix the gap.**

### Pitch

> **AI can help students finish their homework. GapFix checks whether they actually learned it, and when they haven't, it points them to the right page in their own books.**

### Demo Hook

> **Homework 9/10. Confidence 90%. Independent score 55%. GapFix finds the missing concepts, opens the exact page in the student's own textbook, and retests.**
