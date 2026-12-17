# GapFix — Hackathon Submission

Copy each part into the matching field. Every number below comes from the app, its tests, or a cited source.

---

## Project name

**GapFix**

## Elevator pitch (under 200 characters)

> AI can help you finish the homework. GapFix checks whether you actually learned it, and when you haven't, opens the right page in your own textbook.

Shorter, for slides: **Finish with AI. Prove it yourself. Fix the gap.**

---

## Project story

### Inspiration

A finished assignment no longer proves that a student learned anything. An AI assistant can do the work, and the student can feel sure they understood it.

A 2025 field experiment shows how big that gap can get: Bastani et al., *Generative AI without guardrails can harm learning*, PNAS 2025. It was run with about 1,000 students at one high school in Turkey.
- Students with an unrestricted ChatGPT-style assistant did about 48% better on assisted practice.
- On the later exam without the assistant, they did about 17% worse than students who had no assistant.
- A guarded tutor that gave hints instead of answers largely avoided that harm.

It's one school, one subject and one country, so we don't claim AI harms learning in general. The safe claim is narrower: **doing well with help and learning it yourself can come apart.** Students usually find that out on exam day, when it's too late.

We didn't want to build another AI detector, or tell students to stop using AI. We wanted to check the result, however the homework was done, and then help fix what's missing using the books the student already has.

### What it does

GapFix is a short loop a student runs after their homework:

1. **Upload.** The student adds their own textbook chapters or notes as PDFs. GapFix keeps the real page numbers and chapters, and these files are the only source it cites.
2. **Practice.** They practise the topics like homework, with whatever help their course allows.
3. **PROVE IT.** A closed-book check on fresh questions: new numbers and new forms, never the practice questions again. Before each answer, the student rates how sure they are.
4. **The reveal.** "You felt 92% sure, you got 53% right." The confidence gap is shown as feedback, not blame.
5. **Gap map.** Each topic is **Cleared** (80% or more on their own), *Needs reinforcement* or a *Learning gap*, with a plain-language reason. Examples: "the basic idea needs work" (concept), "the multi-step method needs practice" (procedure), "applying it to a new problem" (transfer).
6. **Fix.** For each gap, GapFix opens the exact page in the student's own book, shows that page with the passage highlighted, and explains why that page was chosen. If the material doesn't cover the topic clearly, it says so and never invents a page.
7. **Retest.** Fresh questions on that topic, then the improvement: "40% → 80%, Cleared".

### How we built it

- **Backend:** a FastAPI modular monolith in Python 3.12, with SQLAlchemy 2, Alembic migrations and SQLite.
- **Question engine, with no LLM:**
  - 32 templates across 5 algebra topics. Each picks the answer first and builds the problem from it.
  - SymPy computes the stored answer, then substitutes it back into the original equation as an independent check.
  - Each template was tested with 1,000 random seeds (32,000 questions).
  - Answers are read by a whitelisted parser that never uses `eval`.
  - A fingerprint per question guarantees PROVE IT and retests never repeat a question the student has already seen.
- **Mastery and gaps:** fixed, configurable rules (≥ 80 Cleared, 60–79 Needs reinforcement, < 60 Learning gap). The gap type comes from which difficulty levels were missed. Confidence is required before every answer, and the server enforces it.
- **Documents and retrieval:**
  - PyMuPDF extracts text page by page and keeps printed page labels and the PDF's table of contents.
  - Chunks never cross a page.
  - Local embeddings: FastEmbed with BGE-small, so whole uploads never leave the machine.
  - ChromaDB for search, with a deterministic topic tag on every chunk.
  - The fix screen renders the real PDF page and highlights the quoted lines.
- **Gemini (optional):** only rewords a short explanation of the retrieved passage. It never decides an answer, a score, a page or a citation. Without a key, GapFix shows a fallback sentence and everything else works.
- **Frontend:** Next.js, React, TypeScript and Tailwind CSS.
  - Every screen works keyboard-only.
  - Mastery status is shown with text and symbols, not colour alone.
  - Every screen has loading, error and empty states.
- **Quality:** 324 automated backend tests, Ruff, TypeScript and ESLint. A full browser run-through of the loop, once with the mouse and once keyboard-only.
- **Teamwork:** two developers worked in parallel on separate halves ("Sources" and "Measure"), joined through nine written contracts covering IDs, APIs, links, identity and error format.

### Challenges we ran into

- **Honest page numbers.** A PDF's page 2 is often a book's page 407. We only show a printed page number when the PDF actually contains one, and only show chapter names from the PDF's own table of contents. Otherwise we say "PDF page 2" rather than guess.
- **Keeping the AI out of correctness.** It's tempting to let an LLM write and grade questions. We kept the answers fully deterministic and tested, and limited the LLM to rewording text grounded in the retrieved passage.
- **"Fresh" has to mean fresh.** Checking students on questions they had already practised would measure memory, not learning. Fingerprints and separate closed-book templates solved it.
- **Bugs that only showed up in a real browser.** The API tests all passed, but clicking through found more:
  - A server error reached the browser without the header it needed to be read, so the app wrongly showed "Can't reach the server".
  - Two "start warm-up" requests at the same moment collided.
  - Error logs could include student material.

  We fixed what was ours to fix and tracked the rest.

### Accomplishments that we're proud of

- The whole loop works end to end on real stored data: upload → practice → PROVE IT → confidence reveal → gap map → page-level fix → retest → progress. No hardcoded numbers.
- No fake citations. When the material doesn't cover a topic, GapFix says so.
- Every screen works keyboard-only.

### What we learned

- The most useful number isn't the score. It's the distance between how sure a student felt and what they could do alone.
- Splitting the system into deterministic parts (answers, scores, pages) and wording parts (explanations) made both easier to trust and to test.
- A browser run-through finds bugs that API tests don't.

### What's next for GapFix

- **Pilot:** 5–8 classmates on openly licensed OpenStax textbooks, reported as a preliminary prototype study. We'll also measure how often retrieval finds the right page.
- **Guarded practice helper:** a hint and page reference first, and a worked solution only after an attempt. No chat box.
- **Any-subject mode:** topics from the student's own book, and multiple-choice questions whose answers are backed by a sentence quoted from their page, with two independent checks. The plan is in `docs/ANY_SUBJECT_PLAN.md`.
- **Hosted deployment** with the Docker setup in `deploy/`.

---

## Built with

python · fastapi · sqlalchemy · alembic · sqlite · sympy · pymupdf · chromadb · fastembed · bge-small-en-v1.5 · google-gemini · next.js · react · typescript · tailwindcss · docker · uv · pytest · ruff

## Try it out

- Code: https://github.com/asef69/GapFix
- Run locally: see `README.md` in the repository root
- Demo video: https://youtu.be/LDAU20dck7c
- Devpost project page: https://devpost.com/software/gapfix (submitted to Ryze Hacks 2026, category "AI in Education")

---

## Media (files in this folder)

| File | Use |
|---|---|
| `thumbnail.png` | Project thumbnail, 1500 × 1000 (3:2) |
| `media/01-landing.png` | Landing: the promise |
| `media/02-prove-it.png` | PROVE IT: closed-book mode, confidence before the answer |
| `media/03-confidence-reveal.png` | "You felt 92% sure, you got 53% right" |
| `media/04-gap-map.png` | Gap map: Cleared vs gaps, with reasons |
| `media/05-fix-page.png` | The fix: page 409 of the student's own upload, passage highlighted |
| `media/06-retest.png` | Fresh retest: 40% → 80%, Cleared |
| `media/07-progress.png` | Progress from real stored attempts |
| `gapfix-demo.mp4` | Demo video, 2:50, 1080p, burned-in captions and a synthetic voice-over |
| `gapfix-demo-captions-only.mp4` | Same video with captions and no voice, if you'd rather record your own |
| `algebra-notes-ch9.pdf` | The sample chapter uploaded in the demo |

Screenshots are 1620 × 1080 (3:2), taken from the same run as the video.

### About the demo video

- It's a screen recording of the real app (production build, empty database, Gemini turned off), not a mock-up. Every score, percentage and page number on screen comes from the app.
- The student is played by a script: it picks the topics, uploads `algebra-notes-ch9.pdf` and types the answers, some wrong on purpose so there is a gap to find.
- `algebra-notes-ch9.pdf` is a short algebra chapter we wrote for the demo, not a published textbook. Its printed page numbers start at 405, which is why the fix opens "p. 409".
- Repetitive stretches (practice, most PROVE IT questions, part of the retest) are sped up, and the video says so on screen ("sped up 10×").
- The voice is Windows' built-in text-to-speech (Microsoft Zira), not a team member.
- The published copy is on YouTube: https://youtu.be/LDAU20dck7c

Suggested video description:

> GapFix checks whether students actually learned what AI helped them finish. This is a recording of the working prototype: a closed-book check on fresh algebra questions, the gap between how sure the student felt and what they got right, the exact page in their own textbook, and a fresh retest. The student's answers are entered by a script; every number on screen comes from the app.
