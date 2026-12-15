"""Read Dibya's concept list (contract C1) for retrieval.

Until `app/concepts/concepts.py` exists, a STUB copy of the planned list from
docs/dibya_work.md section 2.2 is used. On integration day the stub is deleted
and only Dibya's list is read.
"""

from __future__ import annotations

import importlib
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ConceptInfo:
    id: str
    name: str
    description: str


# STUB — delete on integration day (docs/WORK_SPLIT.md section 4).
_STUB_CONCEPTS = [
    ConceptInfo(
        "linear_equations",
        "Solving linear equations",
        "Solve a linear equation in one variable by using the addition and multiplication "
        "properties of equality to isolate the variable, including equations with variables "
        "on both sides, parentheses and fractions.",
    ),
    ConceptInfo(
        "systems_of_equations",
        "Systems of two linear equations",
        "Solve a system of two linear equations in two variables by graphing, substitution or "
        "elimination, and decide whether the system has one solution, no solution or infinitely many.",
    ),
    ConceptInfo(
        "factoring",
        "Factoring quadratics",
        "Factor a quadratic trinomial, find the greatest common factor, factor by grouping, and "
        "recognise special products such as the difference of squares and perfect square trinomials.",
    ),
    ConceptInfo(
        "quadratic_formula",
        "The quadratic formula",
        "Solve a quadratic equation ax^2 + bx + c = 0 with the quadratic formula "
        "x = (-b ± √(b^2 - 4ac)) / 2a, and use the discriminant to find the number of solutions.",
    ),
    ConceptInfo(
        "completing_square",
        "Completing the square",
        "Solve a quadratic equation by completing the square: move the constant, add the square of "
        "half the coefficient of x to both sides, write a perfect square trinomial, and take square roots.",
    ),
]


def _field(item: Any, name: str) -> Any:
    return item.get(name) if isinstance(item, dict) else getattr(item, name, None)


def _from_dibya() -> list[ConceptInfo] | None:
    try:
        module = importlib.import_module("app.concepts.concepts")
    except ModuleNotFoundError as exc:
        if exc.name != "app.concepts.concepts":
            raise  # Dibya's module exists but is broken: fail loudly, don't fall back
        return None
    raw: Iterable[Any] | None = getattr(module, "CONCEPTS", None)
    if not raw:
        return None
    if isinstance(raw, dict):
        raw = raw.values()
    return [
        ConceptInfo(str(_field(c, "id")), str(_field(c, "name")), str(_field(c, "description") or ""))
        for c in raw
    ]


def list_concepts() -> list[ConceptInfo]:
    return _from_dibya() or list(_STUB_CONCEPTS)


def get_concept(concept_id: str) -> ConceptInfo | None:
    return next((c for c in list_concepts() if c.id == concept_id), None)
