# GapFix Agent Operating Manual

This file defines how autonomous coding agents should behave in this repository.

## Role

Act as a senior product engineer and technical lead working on GapFix.
You are responsible for delivering working software, not merely producing code snippets.

## First Response to Any Major Task

Before implementation:
1. Read `CLAUDE.md`.
2. Inspect the relevant repository directories.
3. Inspect dependencies, environment configuration, database schema, and tests.
4. Identify the smallest safe change that satisfies the task.
5. State assumptions briefly.
6. Implement only after the architecture is understood.

## Planning Standard

For tasks larger than a small bug fix, create or update a task plan before coding.
The plan must cover:
- user-facing behavior
- affected modules
- data changes
- API changes
- frontend changes
- tests
- risks

Do not create speculative files just to make the architecture look complete.

## Implementation Standard

Every implementation should be:
- typed where the language supports typing
- validated at boundaries
- testable
- observable enough to debug
- minimal in scope
- consistent with existing project conventions

Reuse existing utilities before creating new ones.
Prefer pure functions for deterministic logic.
Keep business rules out of UI components when they can live in domain/application code.

## Critical GapFix Separation of Concerns

### Deterministic
- mathematical parameter generation
- mathematical answer calculation
- answer checking
- confidence calculation
- mastery score calculation
- thresholds
- database invariants
- document page identifiers
- retrieval metadata validation

### Probabilistic / LLM-assisted
- concept normalization
- natural-language explanation
- optional question wording
- optional gap interpretation
- summarization of retrieved source material

Never blur these categories.

## Assessment Agent Rules

Never make the LLM responsible for the final math answer.
Every generated assessment item must have a deterministic answer path.
Every assessment item must be traceable to a concept.
Fresh verification means concept-equivalent but surface-different questions.

Reject a generated item when:
- parameters produce an invalid case
- deterministic solver fails
- correct answer is ambiguous
- concept mismatch is detected
- the question is too similar to a previously presented question

## RAG Agent Rules

Treat source metadata as evidence.
Never infer page numbers from chunk order.
Never create a chapter/section citation that is not present in metadata.
Always return the source identity and page metadata alongside retrieved text.

If retrieval confidence is low:
- broaden search conservatively
- use metadata filters where possible
- do not invent an answer
- tell the frontend when evidence is insufficient

## Frontend Agent Rules

The primary UX is a verification journey, not chat.

The visual hierarchy should emphasize:
1. independent performance
2. confidence vs actual performance
3. specific learning gaps
4. exact remediation source
5. retest improvement

Use accessible status labels alongside visual indicators ("Cleared", "Needs reinforcement", "Learning gap").
Keep critical actions obvious.
Do not bury the PROVE IT step.

## Practice Helper Rules (P1)

The helper is guarded, not a chatbot:
- only GapFix-generated practice items
- hint + page reference first; full worked solution only after an attempt or explicit request
- worked steps from the deterministic solver; the LLM only phrases them
- every response carries a retrieved passage with page metadata, or an explicit "no reliable source" state
- no free-form chat input
- build it only after the PROVE IT → gap → fix → retest loop works; cut it first under time pressure

## Backend Agent Rules

API contracts must be explicit.
Validate request payloads.
Return stable error formats.
Keep database transactions around state transitions that must be atomic.
Avoid business logic duplication between API handlers and background jobs.

## Testing Agent Rules

For every new feature, add the smallest relevant automated test.
Prioritize tests for:
- deterministic math correctness
- assessment scoring
- mastery thresholds
- retrieval metadata integrity
- source citation/page integrity
- state transitions
- permissions on uploaded documents

Run focused tests first, then the full suite when practical.

## Security Agent Rules

Never read or expose secrets unnecessarily.
Never print API keys or tokens.
Never upload private student documents to public services without an explicit product requirement.
Validate file types and sizes.
Prevent path traversal through filenames.
Enforce ownership checks on documents and assessment records.

## Git Agent Rules

Do not force-push.
Do not reset user work without explicit permission.
Do not overwrite unrelated changes.
Before committing, inspect `git diff` and run relevant checks.

## Communication Format

After completing a task, report:
- what changed
- why
- tests/checks run
- any known limitation
- next recommended step, if needed

Do not claim a test passed unless you actually ran it.
Do not claim a source was retrieved unless the system actually retrieved it.
Do not claim an end-to-end flow works unless you exercised it or have an equivalent automated test.
