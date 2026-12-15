"""Templates for `factoring`. Answers are root sets (solve by factoring).

Practice variants: monic x² + bx + c = 0, and a x² + bx + c = 0 with a > 1.
PROVE IT variants: terms moved across the equals sign, special forms
(difference of squares, common factor x, perfect square), "x(x + b) = c",
and a non-monic equation written in reverse order. Roots are chosen first.
"""

from __future__ import annotations

from sympy import Integer

from app.questions.answers import Answer
from app.questions.base import PRACTICE_ONLY, PRACTICE_PHASES, PROVE_PHASES, FnTemplate, register
from app.questions.templates._common import (
    expr_str,
    factor_steps,
    nonzero,
    quad_from_factors,
    quad_str,
    solve_roots,
    standard_form,
    verify_quadratic,
    x,
)

CONCEPT = "factoring"


def _answer(eq):
    def answer(p: dict) -> Answer:
        return solve_roots(*eq(p))

    return answer


def _verify(eq):
    def verify(p: dict, ans: Answer) -> bool:
        return verify_quadratic(*eq(p), ans)

    return verify


def _distinct_int_roots(rng, lo=-9, hi=9):
    while True:
        r1, r2 = rng.randint(lo, hi), rng.randint(lo, hi)
        if r1 != r2 and r1 != 0 and r2 != 0:
            return r1, r2


def _abc_eq(p):
    return standard_form(p["a"], p["b"], p["c"])


def _abc_steps(p):
    ans = solve_roots(*_abc_eq(p))
    return factor_steps(p["a"], p["b"], p["c"], ans.values())


# --- practice d1: x² + bx + c = 0 ----------------------------------------------


def _monic_gen(rng):
    r1, r2 = _distinct_int_roots(rng)
    return {"a": 1, "b": -(r1 + r2), "c": r1 * r2}


register(FnTemplate(
    template_id="fa_monic",
    concept_id=CONCEPT, difficulty=1, question_type="root_set", phases=PRACTICE_PHASES,
    generate_fn=_monic_gen,
    prompt_fn=lambda p: f"Solve by factoring: {quad_str(1, p['b'], p['c'])} = 0",
    answer_fn=_answer(_abc_eq),
    steps_fn=_abc_steps,
    verify_fn=_verify(_abc_eq),
))


# --- practice d2: ax² + bx + c = 0, a > 1 --------------------------------------


def _nonmonic_gen(rng):
    while True:
        m, p = rng.randint(1, 3), rng.randint(2, 3)
        n, q = nonzero(rng, -7, 7), nonzero(rng, -7, 7)
        if n * p != q * m:  # distinct roots -n/m, -q/p
            a, b, c = quad_from_factors(m, n, p, q)
            return {"a": a, "b": b, "c": c}


register(FnTemplate(
    template_id="fa_nonmonic",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PRACTICE_ONLY,
    generate_fn=_nonmonic_gen,
    prompt_fn=lambda p: f"Solve by factoring: {quad_str(p['a'], p['b'], p['c'])} = 0",
    answer_fn=_answer(_abc_eq),
    steps_fn=_abc_steps,
    verify_fn=_verify(_abc_eq),
))


# --- prove d1: x² + bx = k (terms moved across) ---------------------------------


def _moved_gen(rng):
    r1, r2 = _distinct_int_roots(rng)
    b, c = -(r1 + r2), r1 * r2
    return {"b": b, "k": -c}  # x² + bx = -c


def _moved_eq(p):
    return x**2 + p["b"] * x, Integer(p["k"])


def _moved_steps(p):
    b, k = p["b"], p["k"]
    ans = solve_roots(*_moved_eq(p))
    return factor_steps(1, b, -k, ans.values(), prefix=[
        f"Move every term to one side: {quad_str(1, b, -k)} = 0."
    ])


register(FnTemplate(
    template_id="fa_moved_terms",
    concept_id=CONCEPT, difficulty=1, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_moved_gen,
    prompt_fn=lambda p: f"Solve by factoring: {quad_str(1, p['b'], 0)} = {p['k']}",
    answer_fn=_answer(_moved_eq),
    steps_fn=_moved_steps,
    verify_fn=_verify(_moved_eq),
))


# --- prove d1: special forms -----------------------------------------------------
# kind 0: x² - k² = 0         (difference of squares)
# kind 1: x² + bx = 0          (common factor x, one root is 0)
# kind 2: x² + 2hx + h² = 0    (perfect square, repeated root)


def _special_gen(rng):
    kind = rng.choice((0, 1, 2))
    if kind == 0:
        k = rng.randint(2, 12)
        return {"kind": 0, "a": 1, "b": 0, "c": -k * k}
    if kind == 1:
        return {"kind": 1, "a": 1, "b": nonzero(rng, -12, 12), "c": 0}
    h = nonzero(rng, -9, 9)
    return {"kind": 2, "a": 1, "b": 2 * h, "c": h * h}


def _special_steps(p):
    ans = solve_roots(*_abc_eq(p))
    hint = {
        0: "This is a difference of two squares: x² - k² = (x - k)(x + k).",
        1: "Each term has a common factor of x.",
        2: "This is a perfect square trinomial: x² + 2hx + h² = (x + h)².",
    }[p["kind"]]
    return factor_steps(p["a"], p["b"], p["c"], ans.values(), prefix=[hint])


register(FnTemplate(
    template_id="fa_special_forms",
    concept_id=CONCEPT, difficulty=1, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_special_gen,
    prompt_fn=lambda p: f"Solve by factoring: {quad_str(1, p['b'], p['c'])} = 0",
    answer_fn=_answer(_abc_eq),
    steps_fn=_special_steps,
    verify_fn=_verify(_abc_eq),
    allows_repeated_root=True,
))


# --- prove d2: x(x + b) = c -------------------------------------------------------


def _product_gen(rng):
    r1, r2 = _distinct_int_roots(rng)
    return {"b": -(r1 + r2), "c": -(r1 * r2)}  # x² + bx - c = 0


def _product_eq(p):
    return x * (x + p["b"]), Integer(p["c"])


def _product_prompt(p):
    inner = expr_str([(1, "x"), (p["b"], "")])
    left = f"x({inner})" if p["b"] != 0 else "x·x"
    return f"Solve for x: {left} = {p['c']}"


def _product_steps(p):
    b, c = p["b"], p["c"]
    ans = solve_roots(*_product_eq(p))
    return factor_steps(1, b, -c, ans.values(), prefix=[
        f"Expand and move every term to one side: {quad_str(1, b, -c)} = 0."
    ])


register(FnTemplate(
    template_id="fa_product_form",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_product_gen,
    prompt_fn=_product_prompt,
    answer_fn=_answer(_product_eq),
    steps_fn=_product_steps,
    verify_fn=_verify(_product_eq),
))


# --- prove d2: non-monic, written in reverse order  c + bx + ax² = 0 --------------


def _reverse_gen(rng):
    while True:
        m, p = rng.randint(2, 4), rng.randint(1, 3)
        n, q = nonzero(rng, -6, 6), nonzero(rng, -6, 6)
        if n * p != q * m:
            a, b, c = quad_from_factors(m, n, p, q)
            return {"a": a, "b": b, "c": c}


def _reverse_prompt(p):
    return f"Solve by factoring: {expr_str([(p['c'], ''), (p['b'], 'x'), (p['a'], 'x²')])} = 0"


def _reverse_steps(p):
    ans = solve_roots(*_abc_eq(p))
    return factor_steps(p["a"], p["b"], p["c"], ans.values(), prefix=[
        f"Rewrite in standard form: {quad_str(p['a'], p['b'], p['c'])} = 0."
    ])


register(FnTemplate(
    template_id="fa_nonmonic_reordered",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_reverse_gen,
    prompt_fn=_reverse_prompt,
    answer_fn=_answer(_abc_eq),
    steps_fn=_reverse_steps,
    verify_fn=_verify(_abc_eq),
))
