# GapFix Definition of Done

A feature is done only when its intended behavior works end-to-end and the relevant verification has been run.

## Core Loop Acceptance Test

A clean test user can:
1. upload a PDF
2. see processing status
3. select a concept
4. start a warm-up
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
