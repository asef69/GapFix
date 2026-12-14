# AGENT.md — GapFix Agent Quick Reference

Canonical repository agent instructions are in `AGENTS.md`.

Use this file as a concise role card when a human or another agent explicitly asks for `AGENT.md`.

## Mission
Build GapFix as a reliable AI-resilient learning verification system.

## Core loop
Upload material → choose concept → practice (optional guarded helper, P1) → PROVE IT closed-book assessment → capture confidence → detect gap → retrieve exact source passage → remediate → fresh retest → update mastery.

## Agent priorities
1. Correctness
2. End-to-end functionality
3. Deterministic assessment verification
4. Source-grounded RAG
5. Clear UX
6. Demo reliability
7. Feature breadth

## Never
- fabricate citations or pages
- let an LLM decide mathematical truth
- repeat homework questions as verification questions
- build a generic chatbot instead of the core product
- let the practice helper show a full solution before an attempt, or answer without a source passage
- add large features before the main loop works
- claim tests passed without running them

For detailed behavior, always read `CLAUDE.md` and `AGENTS.md`.
