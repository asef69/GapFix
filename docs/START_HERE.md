# GapFix — Before You Start Claude Code

## 0. Read this first

Create/open the repository at its root and make sure these files exist:
- `CLAUDE.md`
- `AGENTS.md`
- `SKILLS.md`
- `.claude/settings.json`
- `.claude/skills/...`
- `docs/PITCH.md`
- `docs/PRODUCT_SPEC.md`
- `docs/PRD.md`
- `docs/MVP.md`
- `docs/TECH_DECISIONS.md`
- `docs/DEFINITION_OF_DONE.md`

Claude Code reads `CLAUDE.md` at session start and supports skills, hooks, MCP, and subagents as extensibility mechanisms. Use project settings for team-shared permissions/hooks and local settings for personal overrides.

## 1. Create the Git repository

- initialize git
- create `main`
- create a `dev` or short-lived feature branch strategy
- make an initial commit containing only project context/config files

## 2. Lock technology decisions

Before asking Claude to generate the application, fill in `docs/TECH_DECISIONS.md`.
Do not allow Claude to choose a stack silently after implementation has started.

## 3. Set secrets locally

Create `.env` locally from `.env.example`.
Never commit `.env`.

Typical keys may include:
- database URL
- LLM API key
- embedding provider key
- vector database key/URL if external
- storage credentials if used
- application secret

Only include variables actually required by the chosen stack.

## 4. Select the demo content

Choose:
- one algebra topic set (programming is deferred; see `docs/PITCH.md` D1)
- one structured syllabus/course map
- 2–3 openly licensed or otherwise legally usable resources
- one known-good PDF for the demo

Verify that every demo citation/page can be reproduced from the actual uploaded file.

## 5. Define the evaluation dataset

Prepare a small set of:
- concepts
- representative questions
- expected answers
- labeled learning gaps
- expected retrieval pages

This makes the system easier to test and the demo much more reliable.

## 6. Install tools

At minimum:
- Git
- chosen runtime
- chosen package manager
- PostgreSQL or selected database
- Claude Code
- editor/IDE

If using PDF/OCR/vector tooling, install only what the selected implementation actually needs.

## 7. Run Claude Code in Plan Mode First

Before implementation, use a planning session and ask Claude to:
- inspect the repository
- inspect this project context
- propose architecture
- identify missing decisions
- write an implementation plan
- not change production code yet

Claude Code supports a plan permission mode that lets it explore and propose a plan before implementation.

## 8. First implementation command

Use a task such as:

"Read CLAUDE.md, AGENTS.md, SKILLS.md, docs/PITCH.md, docs/PRODUCT_SPEC.md, docs/TECH_DECISIONS.md, and docs/DEFINITION_OF_DONE.md. Inspect the repository. Do not implement anything yet. Produce a concrete plan for M0 and M1, including architecture, database changes, APIs, tests, dependencies, and risks. Stop after the plan."

## 9. Keep Claude disciplined

Do not give a giant vague command such as:
"Build the whole app."

Instead work milestone by milestone:
- M0 repo inspection
- M1 data model
- M2 document ingestion
- M3 question engine
- M4 assessment engine
- M5 gap engine
- M6 remediation
- M7 retest
- M8 frontend integration
- M9 UX polish
- M10 evaluation
- M11 demo hardening

## 10. Verify after every milestone

Ask Claude to show:
- files changed
- tests run
- output/results
- unresolved risks
- next milestone

Do not allow a milestone to be called complete solely because code was generated.
