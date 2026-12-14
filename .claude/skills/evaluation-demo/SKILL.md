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
Manually verify whether retrieved passages are actually relevant and whether page metadata is correct.

## Demo Story
Open with a result rather than setup when possible:
Homework: 9/10
Confidence: 90%
Independent verification: 5/10

Then show:
1. PROVE IT
2. gap map
3. exact source page/passage
4. targeted remediation
5. fresh retest
6. improvement, e.g. 5/10 → 8/10

Suggested narrative:
"The student completed the work. The question is whether they learned it."

## Reliability
Cache/seed critical demo data where appropriate.
Do not depend on live LLM generation for the critical path if a deterministic prevalidated path can deliver the same proof.

## Done Criteria
The full demo can be executed repeatedly without manual database fixes and every metric shown on screen is reproducible from actual application data.
