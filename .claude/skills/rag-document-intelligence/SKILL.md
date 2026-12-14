---
name: rag-document-intelligence
description: Build GapFix's page-preserving document ingestion, chunking, embeddings, retrieval, and source-grounded remediation workflow.
---

# RAG / Document Intelligence Skill

## Objective
Turn uploaded study material into trustworthy, page-aware evidence that can be retrieved for a detected learning gap.

## Workflow
1. Validate file type, size, and access ownership.
2. Extract text while preserving page boundaries.
3. Detect extraction quality problems.
4. Normalize text without losing source identity.
5. Chunk by semantic boundaries with page metadata retained.
6. Store document/page/chunk records.
7. Generate embeddings.
8. Index vectors.
9. Implement concept/topic filtering.
10. Retrieve candidate chunks.
11. Rerank where useful.
12. Return source metadata with the passage.
13. Use retrieved evidence for remediation.

## Required Metadata
At minimum:
- document_id
- page_number
- section/chapter where available
- topic/concept where available
- chunk_id
- text
- embedding reference

## Hard Rule
Never fabricate a page, chapter, quote, source title, or citation.
If page mapping is unreliable, return an explicit unavailable/low-confidence state.

## Retrieval Strategy
Prefer:
concept metadata filter → semantic retrieval → optional rerank → evidence validation.

The system should explain why the selected passage is relevant to the detected gap.

Retrieval is a shared dependency of the practice helper, the fix screen, and remediation, so build and evaluate it first.
The same evidence contract (passage + document/page metadata, or an explicit low-confidence state) applies to helper hints.
To support the PDF page view, keep enough to render the original page from the stored upload (document id + page number); never render a substitute page.

## Retrieval Evaluation
Hand-label concept → expected page(s) for a few chapters of the demo resources and report top-1 / top-3 page accuracy.

## Privacy
Uploaded documents are private by default.
Do not log full document contents unless explicitly required for controlled debugging.
Clean temporary files.

## Done Criteria
A real uploaded PDF can be processed into page-aware chunks and a gap can retrieve an actual source passage with correct page metadata.
