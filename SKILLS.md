# GapFix Claude Code Skills Index

`SKILLS.md` is the human-facing index. Claude Code skills are implemented as `SKILL.md` files inside `.claude/skills/<skill-name>/`.

## Included Skills

### 1. assessment-engine
Path: `.claude/skills/assessment-engine/SKILL.md`

Use for:
- question templates
- deterministic parameter generation
- answer verification
- confidence capture
- mastery scoring
- gap detection

### 2. rag-document-intelligence
Path: `.claude/skills/rag-document-intelligence/SKILL.md`

Use for:
- PDF ingestion
- page preservation
- chunking
- embeddings
- vector search
- source-grounded remediation

### 3. frontend-ux
Path: `.claude/skills/frontend-ux/SKILL.md`

Use for:
- verification journey
- dashboard/gap map
- PROVE IT screen
- remediation UI
- retest UX
- responsive/accessibility work

### 4. backend-integration
Path: `.claude/skills/backend-integration/SKILL.md`

Use for:
- API contracts
- database schema
- orchestration
- state transitions
- integration testing
- deployment readiness

### 5. evaluation-demo
Path: `.claude/skills/evaluation-demo/SKILL.md`

Use for:
- evaluation datasets
- pilot metrics
- demo reliability
- seeded data
- pitch evidence
- final hackathon hardening

## Skill Invocation Philosophy

Skills should be used for repeatable workflows, not as giant copies of the entire project specification.
Keep stable project rules in `CLAUDE.md`.
Keep agent behavior in `AGENTS.md`.
Keep task-specific procedures inside skills.

## Product Context Files

Claude should also consult these before implementation:

- `docs/PITCH.md` — canonical pitch, evidence, demo story, risks, and pitch-level decisions (authoritative where docs conflict)
- `docs/PRD.md` — full product requirements and product behavior
- `docs/MVP.md` — hackathon MVP scope, acceptance criteria, and delivery boundaries
- `docs/PRODUCT_SPEC.md` — concise product definition
- `docs/TECH_DECISIONS.md` — locked technology choices
- `docs/DEFINITION_OF_DONE.md` — completion and quality gate
