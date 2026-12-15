"""Keyword hints per concept id (contract C1 ids). Lowercase; matched as substrings
after normalising unicode minus signs. Tune these on the retrieval benchmark."""

CONCEPT_KEYWORDS: dict[str, list[str]] = {
    "linear_equations": [
        "linear equation",
        "solve for x",
        "isolate the variable",
        "addition property of equality",
        "multiplication property of equality",
        "variables on both sides",
        "equivalent equations",
    ],
    "systems_of_equations": [
        "system of equations",
        "system of linear equations",
        "systems of linear equations",
        "substitution method",
        "elimination method",
        "by substitution",
        "by elimination",
        "inconsistent",
        "dependent equations",
    ],
    "factoring": [
        "factor the trinomial",
        "factoring trinomials",
        "greatest common factor",
        "factor by grouping",
        "difference of squares",
        "factor completely",
        "factored form",
    ],
    "quadratic_formula": [
        "quadratic formula",
        "discriminant",
        "b2 - 4ac",
        "b^2 - 4ac",
        "b² - 4ac",
        "-b ±",
    ],
    "completing_square": [
        "completing the square",
        "complete the square",
        "perfect square trinomial",
        "half of the coefficient",
        "(b/2)",
    ],
}
