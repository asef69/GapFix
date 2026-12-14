# GapFix Product Specification

## One-Line Product
AI can help students finish their homework. GapFix checks whether they actually learned it, and when they haven't, it points them to the right page in their own books.

Full pitch, evidence, and pitch-level decisions: `docs/PITCH.md`.

## Problem
Generative AI can make academic tasks easier to complete, but task completion is not identical to independent mastery.

The product should never claim that AI automatically harms learning. The more defensible statement is:
> AI assistance can improve task performance without guaranteeing independent learning.

GapFix adds a verification and remediation layer.

Motivating evidence (one field study, one high school, mathematics; do not present as universal): students with unrestricted AI did better on assisted practice but worse on the later unassisted exam, while a guarded tutor largely avoided the harm. Details and sources in `docs/PITCH.md`.

## Target User
A student who studies from textbooks, lecture notes, study guides, and similar material and may use course-permitted tools while completing academic work.

## Core User Story
"I finished the assignment. Now I want to know whether I can actually do the underlying concepts by myself."

## Core Loop
1. Upload material.
2. Choose concept/topic.
3. Warm-up.
4. Practice / homework (optional guarded helper: hint + page reference first, worked solution only after an attempt; P1).
5. Enter PROVE IT mode.
6. Answer fresh closed-book questions.
7. Record confidence.
8. Detect concept-level gaps.
9. Retrieve exact supporting material.
10. Study a focused remediation.
11. Retest with a fresh question.
12. Update mastery.

## Product Differentiators
- post-AI learning verification
- confidence-versus-performance measurement
- source-grounded remediation from student-owned material
- fresh deterministic verification questions
- checks the result however the homework was done; existing AI study modes only help students who opt into tutoring
- the fix uses material the student already owns, no new course to buy

## Demo Example
Homework score: 90%
Confidence: 90%
Independent score: 55%
Confidence gap: 35 points ("You felt 90% sure, you got 55% right")
Gap map: linear equations Cleared; quadratic formula and completing the square are gaps
Source: exact page of the uploaded textbook
Retest on a gap concept: 40% → 80%

## Guardrails
GapFix is not:
- a cheating detector
- a plagiarism detector
- an anti-AI product
- a generic chatbot
- a homework solver
- a replacement for teachers or tutoring

## Future
- more subjects
- more curricula
- programming/physics/chemistry/natural-language domains (programming was considered for the MVP and deferred; see `docs/PITCH.md` D1)
- LMS integrations
- institutional analytics
- adaptive longitudinal mastery
