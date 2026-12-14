# GapFix — Pitch, Evidence, and Pitch-Level Decisions

This file is the canonical pitch and records how the pitch was reconciled with the existing spec (`CLAUDE.md`, `docs/PRD.md`, `docs/MVP.md`). Where the pitch and older docs disagreed, the **Decisions** section below is authoritative.

---

## 1. Pitch

> AI can help students finish their homework. GapFix checks whether they actually learned it, and when they haven't, it points them to the right page in their own books.

Short form for slides: **Finish with AI. Prove it yourself. Fix the gap.**

## 2. Problem and Evidence

A finished assignment no longer proves learning.

Supporting study (cite carefully):
- Bastani, Bastani, Sungu, Ge, Kabakcı, Mariman. *Generative AI without guardrails can harm learning: Evidence from high school mathematics.* PNAS 122(26), 2025.
- Randomized field experiment, ~1,000 students, one large high school in Turkey, mathematics, Fall 2023.
- Students with an unrestricted ChatGPT-style assistant ("GPT Base") did ~48% better on assisted practice but ~17% worse than the control group on the later unassisted exam.
- A guarded tutor ("GPT Tutor", with hints and safeguards against handing out answers) largely avoided that harm.
- Summaries also report that students' own perception of their learning did not reflect the drop. **Check the exact wording in the paper before putting this on a slide.**

Sources: [Wharton Knowledge](https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education), [PsyPost](https://www.psypost.org/unrestricted-generative-ai-harms-high-school-math-learning-by-acting-as-a-crutch/), [Penn CHIBE](https://chibe.upenn.edu/publications/generative-ai-without-guardrails-can-harm-learning-evidence-from-high-school-mathematics).

How to present it:
- One school, one subject, one country. Say so. Do not present it as universal.
- The safe claim is: *assisted task performance and independent learning can come apart.* Not: *AI harms learning.*
- GapFix builds on the second finding: guarded help is fine; what matters is checking independent performance afterwards.

## 3. Target Users

Secondary and early-university students who use AI on homework. MVP subject: **Mathematics → Algebra** (see Decision D1).

## 4. How It Works (pitch view)

| Step | What the student sees | Spec mapping |
|---|---|---|
| Upload | Adds textbook chapters and notes. They become the only source GapFix uses. | Document ingestion + RAG |
| Help | Optional guarded helper on practice items: hint + page reference first, full worked solution only after an attempt or explicit request. Every help response shows its source passage. | Practice phase + guarded helper (P1, see D2) |
| Prove | Short closed-book check on the same concepts with fresh questions (different numbers/context). | PROVE IT |
| Confidence | Rates confidence before each answer. Then: "You felt 90% sure, you got 50% right." Framed as feedback. | Confidence capture + confidence gap |
| Gap or Cleared | Topic map: **Cleared** (≥ 80%) or a gap with plain-language detail ("strong on linear equations, completing the square needs work"). | Mastery states + gap map (see D3) |
| Fix | For each gap, the exact page and passage from the student's own material, then a fresh retest and visible progress ("40% → 80%"). | Remediation + retest |

## 5. What Makes It Different

- Does not try to catch AI use or tell students AI is bad.
- Existing AI "study modes" only help students who choose to be tutored. GapFix checks the result, however the homework was done.
- The fix uses material the student already owns. No new course to buy.

## 6. Technical Core

1. Retrieval over the student's uploads: quotes real passages, never generates page numbers.
2. Deterministic question generator for one subject where answers are checked automatically.
3. Concept mastery tracker with the clearance threshold.
4. Confidence-versus-accuracy calibration view.

Build order: **retrieval first** (helper, check, and fix all depend on it) → question engine + PROVE IT + confidence → fix + retest → helper (only if the loop is solid) → polish.

---

## 7. Decisions (reconciling pitch with existing spec)

**D1 — Subject: Mathematics / Algebra. Programming is not in the MVP.**
The pitch allows "math or programming". Algebra is already locked in the spec, has deterministic answer checking without sandboxed code execution, and fits the demo story. Programming moves to the future roadmap.

**D2 — The "Help" step is a guarded, source-grounded practice helper. It is P1, not P0.**
- It works only on GapFix-generated practice items, not arbitrary pasted homework. This keeps it from becoming an AI homework solver or generic chatbot, and keeps math correctness deterministic: worked solutions come from the template's deterministic solver, and the LLM only phrases them.
- Hint-first: the first response is a hint plus a page reference from the uploaded material.
- The full worked solution unlocks only after the student submits an attempt or explicitly asks.
- Every help response shows the retrieved passage and page it came from. If retrieval finds nothing reliable, it says so and gives no citation.
- No free-form chat box.
- If time runs short, the helper is thinned (hint + page reference only, or cut entirely). The PROVE IT → confidence → gap → fix → retest loop is never sacrificed for it.

**D3 — "Cleared" is the user-facing label for the ≥ 80% clearance threshold.**
Internal mastery states stay three-tier and configurable: ≥ 80% Mastered (shown as **Cleared**), 60–79% Needs reinforcement, < 60% Learning gap. Anything below 80% appears on the map as a gap with its severity. The pitch's binary "cleared or gap" view and the spec's three states are the same rule.

**D4 — The demo opens the actual page, not just a passage.**
Showing the retrieved passage with document/chapter/section/page is P0. Rendering the real PDF page from the student's upload, opened at the cited page with the passage highlighted where feasible, is P1 and has high priority because it is the demo's strongest moment. The rendered page must be the real uploaded file, never a mock.

**D5 — The confidence-gap reveal and the page-level fix come early in the demo.**
Without them up front, GapFix can look like another study-mode wrapper. The demo script (section 9) is ordered accordingly.

**D6 — Warm-up stays thin.**
The pitch omits the warm-up. Keep it to a few questions (it also seeds the gap map), and never let it delay reaching PROVE IT.

**D7 — Evidence is reported as a preliminary prototype evaluation.**
See section 8. No statistical-significance or causal claims from 5–8 users.

---

## 8. Evidence to Collect

1. **Retrieval accuracy:** hand-label topic/concept coverage for a few chapters of the demo resources (concept → expected page(s)), then report how often retrieval returns the right page (top-1 and top-3).
2. **Pilot:** run 5–8 classmates through the full loop. Record practice score, confidence, independent score, confidence gap, retest score, improvement. Report per-person values and a median; label it a preliminary prototype study.
3. **Question quality:** spot-check generated questions per concept for correctness, difficulty, and variation from practice items.

## 9. Demo Story (3 minutes)

1. A student finished algebra homework with AI help and feels confident (practice 9/10, confidence 90%).
2. PROVE IT: fresh closed-book check → **55%**. Reveal: "You felt 90% sure, you got 55% right."
3. Gap map: linear equations **Cleared**. Two gaps: e.g. quadratic formula and completing the square.
4. Open a gap → the student's own textbook opens at the exact page, with the passage and a short grounded explanation.
5. Fresh retest on that concept → improvement shown (e.g. 40% → 80%).
6. Close: **Finish with AI. Prove it yourself. Fix the gap.**

All numbers shown in the live demo must come from real application state (seeded demo data is fine; hardcoded UI numbers are not).

## 10. Biggest Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Bad or too-easy generated questions make every gap meaningless. | Deterministic templates per concept with validated difficulty 1–3; a test suite per template; manual spot-check before the demo. |
| Retrieval fails live and the demo loses its best moment. | Build retrieval first; pre-ingest the known-good demo PDF; evaluate retrieval on the labeled set; show an explicit "no reliable source found" state instead of a fake one. |
| Demo looks like another study-mode wrapper. | Confidence reveal and page-level fix shown early (D5); no chat UI (D2). |
| The cited study gets overstated. | Present it with its scope (one school, one subject) and the safe claim from section 2. |
| Helper eats build time. | It is P1 and cut first (D2). |
