"""Read Dibya's concept list (contract C1, `app/concepts/concepts.py`) for retrieval.

Retrieval uses each concept's description as the search query and as the
text a chunk is compared against when it is tagged with a concept.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.concepts.concepts import CONCEPTS


@dataclass(frozen=True)
class ConceptInfo:
    id: str
    name: str
    description: str


def list_concepts() -> list[ConceptInfo]:
    return [ConceptInfo(c.id, c.name, c.description) for c in CONCEPTS]


def get_concept(concept_id: str) -> ConceptInfo | None:
    return next((c for c in list_concepts() if c.id == concept_id), None)
