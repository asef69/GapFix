---
name: backend-integration
description: Build GapFix's API, database, orchestration, security, and end-to-end integration. Use for backend architecture and feature integration.
---

# Backend / Integration Skill

## Objective
Provide a stable backend that connects documents, assessments, gaps, remediation, retesting, and mastery without unnecessary architecture.

## Preferred Architecture
Use a modular monolith unless the repository already requires otherwise.
Separate modules conceptually:
- assessment
- document intelligence
- retrieval
- mastery
- analytics
- users/auth if required

## Core Entities
- User
- Course
- Unit
- Topic
- Concept
- Document
- DocumentPage
- DocumentChunk
- QuestionTemplate
- Question
- Assessment
- QuestionAttempt
- MasteryRecord
- LearningGap
- Remediation
- Retest

## API Principles
- validate all input
- stable JSON response shapes
- useful error messages
- explicit authorization checks
- atomic state transitions
- no hidden business logic in controllers

## Suggested Routes
POST /api/courses
GET /api/courses/:id
POST /api/documents/upload
GET /api/documents/:id
POST /api/diagnostic/start
POST /api/diagnostic/:id/answer
POST /api/assessment/start
GET /api/assessment/:id
POST /api/assessment/:id/answer
POST /api/assessment/:id/complete
GET /api/mastery
GET /api/gaps
GET /api/gaps/:id/resources
POST /api/gaps/:id/retest
GET /api/progress

Adapt these to the chosen framework; they are conceptual contracts, not mandatory filenames.

## Security
- document ownership checks
- upload validation
- secret management via environment variables
- safe filenames
- no filesystem path leakage

## Done Criteria
All core frontend states can be driven by real backend state and the complete loop can be exercised from the API without manual database editing.
