# GapFix Product Specification

## One-Line Product
GapFix checks what students can actually do without AI after they finish their work, then fixes the gap using the exact learning materials they already own.

## Problem
Generative AI can make academic tasks easier to complete, but task completion is not identical to independent mastery.

The product should never claim that AI automatically harms learning. The more defensible statement is:
> AI assistance can improve task performance without guaranteeing independent learning.

GapFix adds a verification and remediation layer.

## Target User
A student who studies from textbooks, lecture notes, study guides, and similar material and may use course-permitted tools while completing academic work.

## Core User Story
"I finished the assignment. Now I want to know whether I can actually do the underlying concepts by myself."

## Core Loop
1. Upload material.
2. Choose concept/topic.
3. Warm-up.
4. Practice / homework.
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

## Demo Example
Homework score: 90%
Independent score: 50%
Confidence: 90%
Confidence gap: 40 points
Detected gap: quadratic formula
Source: exact uploaded textbook page
Retest: 80%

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
- programming/physics/chemistry/natural-language domains
- LMS integrations
- institutional analytics
- adaptive longitudinal mastery
