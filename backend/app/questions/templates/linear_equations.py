"""Templates for `linear_equations`.

Practice variants: bare "ax + b = c" and "ax + b = cx + d".
PROVE IT variants: rearranged sides, a fraction coefficient, brackets on both
sides, and two fractions. Every template picks the solution first and builds
the coefficients from it, so answers are clean integers.
"""

from __future__ import annotations

from sympy import Integer, Rational

from app.questions.answers import Answer
from app.questions.base import PRACTICE_ONLY, PRACTICE_PHASES, PROVE_PHASES, FnTemplate, register
from app.questions.templates._common import (
    coef,
    lin_str,
    move_const_text,
    nonzero,
    satisfies,
    signed,
    solve_single,
    x,
)

CONCEPT = "linear_equations"


def _verify(eq):
    def verify(p: dict, ans: Answer) -> bool:
        lhs, rhs = eq(p)
        return satisfies(lhs, rhs, {x: ans.value})

    return verify


def _answer(eq):
    def answer(p: dict) -> Answer:
        return solve_single(*eq(p))

    return answer


# --- practice d1: ax + b = c --------------------------------------------------


def _two_step_gen(rng):
    a, b, sol = signed(rng, 2, 9), nonzero(rng, -15, 15), nonzero(rng, -20, 20)
    return {"a": a, "b": b, "c": a * sol + b}


def _two_step_eq(p):
    return Integer(p["a"]) * x + p["b"], Integer(p["c"])


def _two_step_steps(p):
    a, b, c = p["a"], p["b"], p["c"]
    sol = Rational(c - b, a)
    return [
        f"{move_const_text(b)}: {a}x = {c - b}.",
        f"Divide both sides by {a}: x = {sol}.",
        f"Check: {a}({sol}) + {b} = {c}.".replace("+ -", "- "),
    ]


register(FnTemplate(
    template_id="le_two_step",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PRACTICE_PHASES,
    generate_fn=_two_step_gen,
    prompt_fn=lambda p: f"Solve for x: {lin_str(p['a'], p['b'])} = {p['c']}",
    answer_fn=_answer(_two_step_eq),
    steps_fn=_two_step_steps,
    verify_fn=_verify(_two_step_eq),
))


# --- practice d2: ax + b = cx + d ---------------------------------------------


def _both_sides_gen(rng):
    while True:
        a, c = signed(rng, 1, 9), signed(rng, 1, 9)
        if a != c:
            break
    b, sol = nonzero(rng, -12, 12), rng.randint(-15, 15)
    return {"a": a, "b": b, "c": c, "d": (a - c) * sol + b}


def _both_sides_eq(p):
    return Integer(p["a"]) * x + p["b"], Integer(p["c"]) * x + p["d"]


def _both_sides_steps(p):
    a, b, c, d = p["a"], p["b"], p["c"], p["d"]
    sol = Rational(d - b, a - c)
    return [
        f"Collect x terms on the left: {lin_str(a - c, b)} = {d}.",
        f"{move_const_text(b)}: {coef(a - c)} = {d - b}.",
        f"Divide both sides by {a - c}: x = {sol}.",
    ]


register(FnTemplate(
    template_id="le_both_sides",
    concept_id=CONCEPT, difficulty=2, question_type="number", phases=PRACTICE_ONLY,
    generate_fn=_both_sides_gen,
    prompt_fn=lambda p: f"Solve for x: {lin_str(p['a'], p['b'])} = {lin_str(p['c'], p['d'])}",
    answer_fn=_answer(_both_sides_eq),
    steps_fn=_both_sides_steps,
    verify_fn=_verify(_both_sides_eq),
))


# --- prove d1: c = ax + b  or  b - ax = c --------------------------------------


def _reversed_gen(rng):
    form = rng.choice((0, 1))
    a, b, sol = rng.randint(2, 9), nonzero(rng, -15, 15), nonzero(rng, -20, 20)
    if form == 0:
        a *= rng.choice((1, -1))
        return {"form": 0, "a": a, "b": b, "c": a * sol + b}
    return {"form": 1, "a": a, "b": b, "c": b - a * sol}


def _reversed_eq(p):
    if p["form"] == 0:
        return Integer(p["c"]), Integer(p["a"]) * x + p["b"]
    return Integer(p["b"]) - p["a"] * x, Integer(p["c"])


def _reversed_prompt(p):
    if p["form"] == 0:
        return f"Solve for x: {p['c']} = {lin_str(p['a'], p['b'])}"
    return f"Solve for x: {p['b']} - {p['a']}x = {p['c']}"


def _reversed_steps(p):
    a, b, c = p["a"], p["b"], p["c"]
    if p["form"] == 0:
        return [
            f"Swap sides: {lin_str(a, b)} = {c}.",
            f"{move_const_text(b)}: {a}x = {c - b}.",
            f"Divide both sides by {a}: x = {Rational(c - b, a)}.",
        ]
    return [
        f"{move_const_text(b)}: -{a}x = {c - b}.",
        f"Divide both sides by -{a}: x = {Rational(c - b, -a)}.",
    ]


register(FnTemplate(
    template_id="le_rearranged",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PROVE_PHASES,
    generate_fn=_reversed_gen,
    prompt_fn=_reversed_prompt,
    answer_fn=_answer(_reversed_eq),
    steps_fn=_reversed_steps,
    verify_fn=_verify(_reversed_eq),
))


# --- prove d1: x/d + b = c ----------------------------------------------------


def _fraction_gen(rng):
    d, k, b = rng.randint(2, 9), nonzero(rng, -9, 9), nonzero(rng, -10, 10)
    return {"d": d, "b": b, "c": k + b}  # solution x = d·k


def _fraction_eq(p):
    return x / p["d"] + p["b"], Integer(p["c"])


def _fraction_prompt(p):
    b = p["b"]
    sign = f"+ {b}" if b > 0 else f"- {-b}"
    return f"Solve for x: x/{p['d']} {sign} = {p['c']}"


def _fraction_steps(p):
    d, b, c = p["d"], p["b"], p["c"]
    return [
        f"{move_const_text(b)}: x/{d} = {c - b}.",
        f"Multiply both sides by {d}: x = {(c - b) * d}.",
    ]


register(FnTemplate(
    template_id="le_fraction_coefficient",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PROVE_PHASES,
    generate_fn=_fraction_gen,
    prompt_fn=_fraction_prompt,
    answer_fn=_answer(_fraction_eq),
    steps_fn=_fraction_steps,
    verify_fn=_verify(_fraction_eq),
))


# --- prove d2: a(x + b) = c(x + d) + e ----------------------------------------


def _brackets_gen(rng):
    while True:
        a, c = signed(rng, 2, 7), signed(rng, 2, 7)
        b, d = nonzero(rng, -9, 9), nonzero(rng, -9, 9)
        sol = rng.randint(-10, 10)
        e = a * (sol + b) - c * (sol + d)
        if a != c and e != 0:
            return {"a": a, "b": b, "c": c, "d": d, "e": e}


def _brackets_eq(p):
    return p["a"] * (x + p["b"]), p["c"] * (x + p["d"]) + p["e"]


def _brackets_prompt(p):
    e = p["e"]
    tail = f" + {e}" if e > 0 else f" - {-e}"
    return f"Solve for x: {p['a']}({lin_str(1, p['b'])}) = {p['c']}({lin_str(1, p['d'])}){tail}"


def _brackets_steps(p):
    a, b, c, d, e = p["a"], p["b"], p["c"], p["d"], p["e"]
    left_const, right_const = a * b, c * d + e
    sol = Rational(right_const - left_const, a - c)
    return [
        f"Expand the brackets: {lin_str(a, left_const)} = {lin_str(c, right_const)}.",
        f"Collect x terms on the left and numbers on the right: {coef(a - c)} = {right_const - left_const}.",
        f"Divide both sides by {a - c}: x = {sol}.",
    ]


register(FnTemplate(
    template_id="le_brackets_both_sides",
    concept_id=CONCEPT, difficulty=2, question_type="number", phases=PROVE_PHASES,
    generate_fn=_brackets_gen,
    prompt_fn=_brackets_prompt,
    answer_fn=_answer(_brackets_eq),
    steps_fn=_brackets_steps,
    verify_fn=_verify(_brackets_eq),
))


# --- prove d2: (x + b)/p = (x + d)/q ------------------------------------------


def _two_fractions_gen(rng):
    while True:
        p, q = rng.randint(2, 6), rng.randint(2, 6)
        if p != q:
            break
    sol, m = rng.randint(-10, 10), nonzero(rng, -4, 4)
    return {"p": p, "q": q, "b": p * m - sol, "d": q * m - sol}


def _two_fractions_eq(p):
    return (x + p["b"]) / p["p"], (x + p["d"]) / p["q"]


def _frac_side(b, den):
    return f"x/{den}" if b == 0 else f"({lin_str(1, b)})/{den}"


def _times(k, b):
    """k(x + b), or kx when b = 0."""
    return f"{k}({lin_str(1, b)})" if b else f"{k}x"


def _two_fractions_steps(p):
    pp, q, b, d = p["p"], p["q"], p["b"], p["d"]
    sol = Rational(d * pp - b * q, q - pp)
    return [
        f"Cross-multiply: {_times(q, b)} = {_times(pp, d)}.",
        f"Expand: {lin_str(q, q * b)} = {lin_str(pp, pp * d)}.",
        f"Collect terms: {coef(q - pp)} = {d * pp - b * q}.",
        f"Divide both sides by {q - pp}: x = {sol}.",
    ]


register(FnTemplate(
    template_id="le_two_fractions",
    concept_id=CONCEPT, difficulty=2, question_type="number", phases=PROVE_PHASES,
    generate_fn=_two_fractions_gen,
    prompt_fn=lambda p: f"Solve for x: {_frac_side(p['b'], p['p'])} = {_frac_side(p['d'], p['q'])}",
    answer_fn=_answer(_two_fractions_eq),
    steps_fn=_two_fractions_steps,
    verify_fn=_verify(_two_fractions_eq),
))
