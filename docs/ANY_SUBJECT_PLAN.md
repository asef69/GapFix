# Any-Subject Mode — Proposal

Status: **proposal, nothing built** (2026-12-17). For Asef and Dibya to decide together. It changes decision D1 in `docs/PITCH.md` and two rules in `CLAUDE.md`, so no code before both agree.

## 1. Goal

A student uploads material for any subject (biology, history, economics, …). GapFix finds the topics in it, checks them closed-book with fresh questions, shows the gaps, points to the exact page, and retests. Algebra keeps working exactly as it does now.

## 2. What already works for any subject

| Part | Works for any subject? | Notes |
|---|---|---|
| Upload, page text, printed page numbers, table of contents | Yes | `documents/` |
| Chunks, local embeddings, page-level citations, page image | Yes | `retrieval/`, fix screen |
| Confidence before answering, scoring, mastery levels, confidence gap | Yes | `mastery/` |
| Gap types (concept / procedure / transfer) | Yes | Decided by which difficulty levels were missed |
| Retest on unseen questions, progress | Yes | Freshness is by fingerprint |
| Topic list | **No** | Five fixed algebra topics (C1, `concepts/concepts.py`) |
| Tagging chunks with a topic | **No** | Uses the C1 descriptions plus algebra keywords (`retrieval/concept_keywords.py`) |
| Questions and correct answers | **No** | Algebra templates; SymPy computes the answer |
| Answer box and answer checking | **No** | Number, root set or (x, y) pair |
| Worked solutions for the helper (C6) | **No** | Come from the algebra solver |

## 3. The real problem: who decides the right answer?

For algebra, the app computes the answer, so grading is always right. History or biology have no such solver. If an AI writes the questions *and* the answer key unchecked, a wrong key marks a student wrong, and the product's promise ("we check whether you learned it") breaks.

**Rule for any-subject mode:** every answer key must be backed by a sentence quoted word for word from the student's own page, and must pass checks in code plus an independent second check. The AI never grades free-text answers.

## 4. Design

### 4.1 Topics come from the student's material

- **Table of contents present:** each section becomes a topic: document, section title, page range. No AI involved.
- **No table of contents:** topics are page ranges ("Pages 12–21"). An AI may suggest a readable name from the headings on those pages, but never the page range.
- A topic needs at least two pages with text, or it isn't offered.
- Topic IDs are short hashes (`t_<12 hex>`), so they fit the existing `concept_id` columns.
- A chunk belongs to a topic by its page number, so no semantic tagging is needed. This is simpler and more reliable than today's tagging.

### 4.2 Question type for version 1: single-answer multiple choice

- 4 options and one correct option. Grading compares the chosen option, so no judgement is needed.
- Each question stores the evidence: chunk, page and the quoted sentence.
- Difficulty 1 = recall (a term or fact). 2 = understanding (cause, relationship, comparison). 3 = application (a new situation the page's idea explains).
- Not in version 1: free-text or essay answers, true/false (50% guessing), "all/none of the above", questions phrased with NOT.
- Guessing: with 5 questions per topic, reaching Cleared (4 of 5) by pure guessing happens about 1.6% of the time, so the current thresholds still work.

### 4.3 The question bank (built after upload, never during the check)

1. **Pick passages:** chunks in the topic's page range that have enough text.
2. **Draft (Gemini):** for each passage, ask for a few questions as JSON: stem, 4 options, key, difficulty, and the evidence sentence copied word for word.
3. **Checks in code (no AI):**
   - The JSON matches the schema, with exactly 4 different options and one key.
   - The evidence sentence appears in the passage, word for word after normalising spaces and hyphens, and is 8–60 words long.
   - The stem doesn't copy more than 8 words in a row from the evidence. This makes the student understand the idea, not recognise the sentence.
   - For difficulty 1, the key's main words appear in the evidence.
   - The key isn't obviously the longest option. No "all/none of the above".
   - It isn't a near-copy of a question already in the bank. This reuses the local embedding model we already have.
4. **Independent check (second Gemini call):** a separate prompt sees the passage, the stem and shuffled options, but not the key. It must pick the same option and confirm that no other option is supported. If it disagrees, the question is rejected.
5. **Store** validated questions in a new `bank_questions` table. Keep a count of rejections per reason for the quality report.
6. **Sessions draw from the bank:**
   - Practice uses any validated questions.
   - PROVE IT and retests only use questions this student hasn't seen. The fingerprint is a hash of the stem and the key.
   - Option order is shuffled per student.

Bank size per topic: at least 20 validated questions (3 practice + 5 PROVE IT + 2 retests of 5 + spare). A topic with fewer than 10 is shown as "not enough material to check this topic yet" and can't be chosen.

### 4.4 Grading, confidence, gaps, retest

These stay unchanged. The answer is the chosen option. Thresholds (80 / 60), the confidence gap and gap types all work as they do now.

### 4.5 The fix screen gets more precise

Every missed question already knows its page and its evidence sentence. So the fix screen can say "You missed 3 questions on this topic. The answers are on p. 214" and show that page with those sentences highlighted. Retrieval within the topic's pages stays as the fallback.

### 4.6 Practice helper (P1)

The hint is the page reference plus the evidence sentence. There's no worked solver for non-math, so the helper only points to the page.

### 4.7 Screens

- **Answer box:** a choice of 4 options, locked until confidence is chosen, keyboard-usable like the confidence scale.
- **Topics page:** topics grouped by document, with "Algebra (built in)" as its own group.
- **Order for material topics:** upload → topics, since the topics come from the book. Algebra keeps its current order.
- **Upload page:**
  - a new state while the bank is built: "Writing questions… 3 of 8 topics ready";
  - a per-topic note when there isn't enough text.
- **Label on every material question:** "Written from your material by AI and checked against the page." Plus a "Report this question" link; a reported question doesn't count in the score.

## 5. Rule changes this needs (team decision)

- **`docs/PITCH.md` D1:** "Algebra with a math engine, plus any subject from the student's own material (multiple choice anchored to a quoted page)."
- **`CLAUDE.md` section 4, rule 3:** the math rule stays for math. Add: material questions need a word-for-word evidence quote plus an independent check, and the AI never grades free text.
- **`CLAUDE.md` section 3, "Do NOT build" list:** "multi-subject curriculum support" becomes "a global curriculum database". Topics come only from the student's own material.
- **`CLAUDE.md` section 5:** add the bank pipeline (passage → draft → checks in code → independent check → bank).
- **`CLAUDE.md` section 15, failure conditions:** add "a material question whose key isn't supported by its quoted page".
- **`docs/TECH_DECISIONS.md`:** Gemini now also drafts and checks questions (see section 6).

## 6. Privacy and cost

- **What Gemini sees changes.** Today Gemini only sees a few retrieved passages. Any-subject mode sends many passages from every upload.
- **Real student material needs a paid key.** On the free tier Google may use prompts to improve its products, so real student material needs a paid-tier key. The upload page should say that passages are sent to Gemini to write questions.
- **Without a key,** material topics are off and Algebra still works.
- **Rough load:** about 15 Gemini calls per topic (drafts plus checks, batched), so a 10-topic chapter needs about 150 calls and a few minutes. Check the current rate limits before the pilot.

## 7. How we know the questions are good enough

- **Hand review before any pilot use:** two people check 50 random validated questions per subject for wrong key, ambiguous, trivial, or not supported by the page.
  - Gate: **zero wrong keys** and at most 2 ambiguous out of 50.
- **Quality report in `docs/eval/`** with:
  - the pass rate of each check;
  - how often the second check agrees;
  - the number of "Report this question" clicks.
- **Retrieval benchmark** (top-1 / top-3 page accuracy) on the new book, as for algebra.

## 8. Proposed work split and contracts

**Asef (sources):**
- topics from the table of contents or page ranges;
- passages per topic;
- the word-for-word quote check;
- a JSON helper around the Gemini client with rate limiting;
- the fix screen built from question evidence;
- the upload page states and privacy note;
- the demo book, its seed and the retrieval benchmark.

**Dibya (measure):**
- prompts, the checks in code and the second check;
- the `bank_questions` table and building the bank;
- sessions drawing from the bank;
- the multiple-choice type in grading and in the question card;
- topic grouping on the topics page;
- the hand review and quality report.

**New contracts:**
- **C10, topics (owner Asef):**
  - `GET /api/topics` returns `[{id, name, source: "builtin" | "material", document_id, pages, question_status: "ready" | "preparing" | "not_enough_material"}]`;
  - also `list_topics(db, student_id)` in Python.
- **C11, passages (owner Asef):** `passages_for_topic(db, student_id, topic_id)` returns `[{chunk_id, page_index, page_display, text}]`.
- **C12, evidence (owner Dibya):** material questions store `params.evidence = {chunk_id, quote}`. `get_gap()` (C3) adds `missed_evidence: [{chunk_id, quote}]` for the fix screen.

## 9. Phases

- **Phase 0, about 1 hour together:**
  - decide on the rule changes, the paid key and the first book;
  - update D1, `CLAUDE.md` and the contracts.
- **Phase 1, about 2–3 days with both working in parallel:**
  - topics and passages (Asef);
  - bank pipeline and checks (Dibya);
  - the multiple-choice type end to end (Dibya);
  - fix from evidence (Asef);
  - one openly licensed non-math book (check its licence first, e.g. an OpenStax title);
  - hand review against the gate;
  - tests for every check.
- **Phase 2, later:**
  - more question types (matching, ordering, fill-in from a word list);
  - stronger difficulty-3 questions;
  - teacher review of a bank;
  - languages other than English.
- **Not planned:** the AI grading free-text answers or essays, a global curriculum database, a chat box.

## 10. Recommendation for the hackathon demo

- **Keep Algebra as the live demo.** It is deterministic and already tested end to end.
- **Switch only if both conditions hold:** Phase 1 passes the hand-review gate, and the demo has been rehearsed with it. Until then, it stays off the live path.
- **Fallback for the pitch:** if there's no time, show one slide: "Algebra is checked by a math engine. Every other subject is checked against the student's own pages." Then point to this plan.

## 11. Decisions needed

1. Change D1 and the `CLAUDE.md` rules for any-subject mode: yes or no?
2. Get a paid-tier Gemini key for real student material?
3. Hackathon demo: Algebra only, or Algebra plus a short second-subject clip?
4. Which openly licensed non-math book to start with?
