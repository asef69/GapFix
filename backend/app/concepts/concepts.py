"""Contract C1: the fixed concept list.

Concept IDs NEVER change after they are agreed with Asef. Names and
descriptions may be reworded.

Asef's retrieval uses each description as the search query for finding the
matching textbook passage, so descriptions are written in textbook language
and mention the terms a textbook section on the topic would use.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Concept:
    id: str
    name: str
    description: str
    prerequisites: tuple[str, ...] = ()


CONCEPTS: tuple[Concept, ...] = (
    Concept(
        id="linear_equations",
        name="Solving linear equations",
        description=(
            "Solve a linear equation in one variable by using the properties of "
            "equality: add, subtract, multiply or divide both sides by the same "
            "number to isolate the variable. Includes equations with "
            "parentheses, the distributive property, variables on both sides, "
            "fractions, and checking the solution by substitution."
        ),
    ),
    Concept(
        id="systems_of_equations",
        name="Systems of two linear equations",
        description=(
            "Solve a system of two linear equations in two variables by "
            "substitution or by elimination (addition method). The solution is "
            "the ordered pair (x, y) that satisfies both equations, which is the "
            "point where the two lines intersect."
        ),
        prerequisites=("linear_equations",),
    ),
    Concept(
        id="factoring",
        name="Factoring quadratics",
        description=(
            "Factor a quadratic trinomial ax^2 + bx + c into the product of two "
            "binomials by finding two numbers whose product is ac and whose sum "
            "is b. Includes factoring out the greatest common factor, the "
            "difference of squares, and using the zero product property to "
            "solve a quadratic equation by factoring."
        ),
    ),
    Concept(
        id="quadratic_formula",
        name="The quadratic formula",
        description=(
            "Solve a quadratic equation ax^2 + bx + c = 0 using the quadratic "
            "formula x = (-b ± sqrt(b^2 - 4ac)) / (2a). Includes identifying "
            "a, b and c, evaluating the discriminant b^2 - 4ac, and deciding "
            "how many real solutions the equation has."
        ),
        prerequisites=("factoring",),
    ),
    Concept(
        id="completing_square",
        name="Completing the square",
        description=(
            "Solve a quadratic equation by completing the square: rewrite "
            "x^2 + bx as a perfect square trinomial by adding (b/2)^2 to both "
            "sides, factor it as (x + b/2)^2, then take the square root of both "
            "sides. Also used to write a quadratic in vertex form."
        ),
        prerequisites=("factoring",),
    ),
)

CONCEPT_IDS: tuple[str, ...] = tuple(c.id for c in CONCEPTS)

_BY_ID: dict[str, Concept] = {c.id: c for c in CONCEPTS}


def get_concept(concept_id: str) -> Concept:
    """Return the concept for an ID, or raise KeyError."""
    return _BY_ID[concept_id]


def is_valid_concept_id(concept_id: str) -> bool:
    return concept_id in _BY_ID
