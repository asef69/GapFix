# GapFix Definition of Done

A feature is done only when its intended behavior works end-to-end and the relevant verification has been run.

## Core Loop Acceptance Test

A clean test user can:
1. upload a PDF
2. see processing status
3. select a concept
4. start a short warm-up
5. complete practice
6. enter PROVE IT mode
7. answer a fresh verification question
8. submit confidence
9. see independent performance
10. see a concept-level gap when appropriate
11. open the gap
12. see an actual retrieved source page/passage
13. complete remediation
14. take a fresh retest
15. see updated mastery and improvement

## Technical Acceptance

- deterministic math verification tested
- source page metadata preserved and tested
- retrieval returns actual document evidence
- unauthorized document access is blocked
- invalid uploads are rejected
- loading/error states are handled
- no secrets are committed
- focused tests pass
- demo path requires no manual database edits

## Product Acceptance

- the verification step is clearly independent/closed-book
- the user can understand why a gap was detected
- the system shows evidence for remediation
- the user can see improvement after retesting
- the interface does not shame the learner
- the confidence gap is shown as feedback ("You felt X% sure, you got Y% right")
- concepts at or above the clearance threshold (80%) are labeled "Cleared"

## Guarded Helper Acceptance (only if the P1 helper is built)

- first response is a hint plus a page reference, not a full solution
- full worked solution appears only after an attempt or explicit request
- worked steps match the deterministic solver
- every response shows its source passage and page, or says no reliable source was found
- the helper cannot be used on arbitrary pasted problems
- the core loop still works with the helper disabled
