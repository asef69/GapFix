---
name: assessment-engine
description: Build and validate GapFix's deterministic assessment, confidence, mastery, and learning-gap engine. Use for question generation, scoring, verification, and mastery logic.
---

# Assessment Engine Skill

## Objective
Build a trustworthy assessment engine where the LLM never becomes the final authority on mathematical correctness.

## Workflow
1. Inspect existing concept and question models.
2. Define or reuse a `Concept` representation.
3. Implement question templates.
4. Implement deterministic parameter generation.
5. Implement deterministic solution/answer calculation.
6. Add optional LLM phrasing only after correctness is established.
7. Validate each item before persistence/delivery.
8. Implement answer checking.
9. Capture pre-answer confidence.
10. Aggregate concept-level performance.
11. Apply configured mastery thresholds.
12. Generate gap records.
13. Add tests for representative edge cases.

## Required Question Data
- concept_id
- difficulty
- question_type
- template_id
- parameters
- prompt
- correct_answer
- validation_status

## Verification Rules
Questions must test the same underlying concept while varying surface details.
Do not reuse the exact homework prompt.
Do not reveal the answer path before submission.

## Math Integrity
Prefer exact arithmetic where feasible.
Explicitly define accepted answer formats and tolerances.
Test negative values, zero, fractions, repeated roots, and other domain-specific edge cases when relevant.

## Gap Logic
MVP thresholds:
- >= 80% mastered
- 60–79% reinforcement
- < 60% learning gap

Also calculate:
confidence_gap = confidence - independent_performance

Do not overstate diagnostic precision.

## Done Criteria
The engine can generate a valid fresh question for each supported concept, verify it deterministically, record confidence, calculate performance, and produce a concept-level gap with automated tests.
