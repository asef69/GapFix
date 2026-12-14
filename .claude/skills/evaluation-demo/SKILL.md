---
name: evaluation-demo
description: Prepare GapFix evaluation, pilot metrics, deterministic demo data, failure-path testing, and hackathon presentation evidence.
---

# Evaluation / Demo Skill

## Objective
Turn the working prototype into a believable hackathon demonstration with measurable evidence.

## Evaluation Areas
### 1. Gap detection
Create a small labeled set containing:
- question
- concept
- student answer
- human gap label
- system gap label

Compute precision, recall, and F1 when the sample size is sufficient to report them meaningfully.

### 2. User pilot
A small volunteer pilot can record:
- homework/practice score
- independent score
- confidence
- confidence gap
- post-remediation score
- improvement

Call this a preliminary prototype user study. Do not claim statistical significance from a tiny sample.

### 3. Retrieval quality
Hand-label concept coverage (concept → expected page(s)) for a few chapters and report how often retrieval finds the right page (top-1 / top-3). Manually verify passage relevance and page metadata.

### 4. Question quality
Spot-check generated questions per concept for correctness, difficulty, and variation from practice items. Bad or too-easy questions make every gap meaningless.

## Demo Story
Open with a result rather than setup when possible:
Homework: 9/10
Confidence: 90%
Independent verification: 55% — "You felt 90% sure, you got 55% right."

Then show, keeping the confidence reveal and page-level fix early:
1. PROVE IT
2. gap map (one concept Cleared, two gaps)
3. the student's own textbook opened at the exact page/passage
4. targeted remediation
5. fresh retest
6. improvement, e.g. 40% → 80% on the gap concept

Canonical script and risks: `docs/PITCH.md`.
When citing the motivating study, state its scope (one school, one subject).

Suggested narrative:
"The student completed the work. The question is whether they learned it."

## Reliability
Cache/seed critical demo data where appropriate.
Do not depend on live LLM generation for the critical path if a deterministic prevalidated path can deliver the same proof.

## Done Criteria
The full demo can be executed repeatedly without manual database fixes and every metric shown on screen is reproducible from actual application data.
