"""Tag each chunk with at most one concept id, deterministically.

score = 0.7 * cosine(chunk, concept description) + 0.3 * keyword score
Untagged (None) when the best score is below `tag_min`. No LLM involved.
"""

from __future__ import annotations

import numpy as np

from app.retrieval.concept_keywords import CONCEPT_KEYWORDS
from app.retrieval.concept_source import ConceptInfo

COSINE_WEIGHT = 0.7
KEYWORD_WEIGHT = 0.3


def normalise_text(text: str) -> str:
    return text.lower().replace("−", "-").replace("–", "-")


def keyword_score(text: str, keywords: list[str]) -> float:
    normalised = normalise_text(text)
    hits = sum(1 for keyword in keywords if keyword in normalised)
    return min(1.0, hits / 2)


def _unit(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


def tag_chunks(
    texts: list[str],
    chunk_vectors: list[list[float]],
    concepts: list[ConceptInfo],
    concept_vectors: list[list[float]],
    tag_min: float,
) -> list[tuple[str | None, float | None]]:
    if not texts or not concepts:
        return [(None, None)] * len(texts)
    cosines = _unit(np.asarray(chunk_vectors, dtype=float)) @ _unit(np.asarray(concept_vectors, dtype=float)).T
    results: list[tuple[str | None, float | None]] = []
    for row, text in zip(cosines, texts, strict=True):
        scores = [
            COSINE_WEIGHT * float(cos) + KEYWORD_WEIGHT * keyword_score(text, CONCEPT_KEYWORDS.get(c.id, []))
            for c, cos in zip(concepts, row, strict=True)
        ]
        best = int(np.argmax(scores))
        if scores[best] >= tag_min:
            results.append((concepts[best].id, round(scores[best], 4)))
        else:
            results.append((None, round(scores[best], 4)))
    return results


def concept_text(concept: ConceptInfo) -> str:
    return f"{concept.name}. {concept.description}"
