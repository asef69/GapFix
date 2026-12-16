"""Templates for `completing_square`.

Practice variants: "what number completes the square?"; solve x² + bx = c.
PROVE IT variants: find k in (x + h)² = k; find k in vertex form
(x + h)² + k; solve x² + bx + c = 0; solve ax² + bx + c = 0 (divide by a
first); and a word problem (difficulty 3). Roots are chosen first with
b even, so every completed square is clean.
"""

from __future__ import annotations

from sympy import Integer, Rational, expand

from app.questions.answers import Answer
from app.questions.base import (
    PRACTICE_ONLY,
    PRACTICE_PHASES,
    PROVE_PHASES,
    FnTemplate,
    InvalidQuestion,
    register,
)
from app.questions.templates._common import (
    complete_square_steps,
    nonzero,
    quad_str,
    satisfies,
    shift_str,
    solve_roots,
    verify_quadratic,
    x,
)

CONCEPT = "completing_square"


def _same_parity_roots(rng, lo=-10, hi=10):
    """Two distinct, nonzero integer roots whose sum is even and nonzero.

    Even sum -> b = -(r1 + r2) is even, so the completed square is clean.
    Nonzero sum -> there is an x term to complete. Nonzero roots -> c != 0
    (with c = 0 the equation is solved by factoring out x instead).
    """
    while True:
        r1, r2 = rng.randint(lo, hi), rng.randint(lo, hi)
        if r1 != r2 and 0 not in (r1, r2) and (r1 + r2) % 2 == 0 and r1 + r2 != 0:
            return r1, r2


# --- practice d1: what number completes the square? -------------------------------


def _add_gen(rng):
    return {"b": nonzero(rng, -24, 24)}


def _add_answer(p):
    # The constant that makes x² + bx + t a perfect square: (x + b/2)² - (x² + bx).
    h = Rational(p["b"], 2)
    return Answer.number(expand((x + h) ** 2 - x**2 - p["b"] * x))


register(FnTemplate(
    template_id="cs_number_to_add",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PRACTICE_PHASES,
    generate_fn=_add_gen,
    prompt_fn=lambda p: f"What number must be added to {quad_str(1, p['b'], 0)} to make a perfect square trinomial?",
    answer_fn=_add_answer,
    steps_fn=lambda p: [
        f"Take half of the x coefficient: {p['b']} / 2 = {Rational(p['b'], 2)}.",
        f"Square it: ({Rational(p['b'], 2)})² = {Rational(p['b'], 2) ** 2}.",
        f"So {quad_str(1, p['b'], 0)} + {Rational(p['b'], 2) ** 2} = ({shift_str(Rational(p['b'], 2))})².",
    ],
    verify_fn=lambda p, ans: expand(x**2 + p["b"] * x + ans.value) == expand((x + Rational(p["b"], 2)) ** 2),
))


# --- practice d2: solve x² + bx = c -----------------------------------------------


def _solve_moved_gen(rng):
    r1, r2 = _same_parity_roots(rng)
    return {"b": -(r1 + r2), "k": -(r1 * r2)}  # x² + bx = k


def _solve_moved_eq(p):
    return x**2 + p["b"] * x, Integer(p["k"])


register(FnTemplate(
    template_id="cs_solve_moved",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PRACTICE_ONLY,
    generate_fn=_solve_moved_gen,
    prompt_fn=lambda p: f"Solve by completing the square: {quad_str(1, p['b'], 0)} = {p['k']}",
    answer_fn=lambda p: solve_roots(*_solve_moved_eq(p)),
    steps_fn=lambda p: complete_square_steps(p["b"], -p["k"], solve_roots(*_solve_moved_eq(p)).values()),
    verify_fn=lambda p, ans: verify_quadratic(*_solve_moved_eq(p), ans),
    valid_fn=lambda p: p["k"] != 0,
))


# --- prove d1: x² + bx + c = 0 rewritten as (x + h)² = k. Find k. -------------------


def _square_form_gen(rng):
    return {"b": 2 * nonzero(rng, -7, 7), "c": nonzero(rng, -15, 15)}


def _square_form_k(p):
    # (x + h)² = k  <=>  x² + bx + c = 0 with h = b/2, so k = (x + h)² - (x² + bx + c).
    h = Rational(p["b"], 2)
    return expand((x + h) ** 2 - (x**2 + p["b"] * x + p["c"]))


def _square_form_answer(p):
    k = _square_form_k(p)
    if not k.is_number:
        raise InvalidQuestion("k depends on x")
    return Answer.number(k)


def _square_form_steps(p):
    b, c = p["b"], p["c"]
    h = Rational(b, 2)
    return [
        f"Move the constant to the right: {quad_str(1, b, 0)} = {-c}.",
        f"Add (b/2)² = ({h})² = {h**2} to both sides: ({shift_str(h)})² = {-c} + {h**2}.".replace("+ -", "- "),
        f"So k = {h**2 - c}.",
    ]


register(FnTemplate(
    template_id="cs_find_k_square_form",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PROVE_PHASES,
    generate_fn=_square_form_gen,
    prompt_fn=lambda p: (
        f"Completing the square turns {quad_str(1, p['b'], p['c'])} = 0 into "
        f"({shift_str(Rational(p['b'], 2))})² = k. What is k?"
    ),
    answer_fn=_square_form_answer,
    steps_fn=_square_form_steps,
    verify_fn=lambda p, ans: expand((x + Rational(p["b"], 2)) ** 2 - ans.value)
    == expand(x**2 + p["b"] * x + p["c"]),
))


# --- prove d1: vertex form x² + bx + c = (x + h)² + k. Find k. ----------------------


def _vertex_gen(rng):
    return {"b": 2 * nonzero(rng, -7, 7), "c": rng.randint(-15, 15)}


def _vertex_answer(p):
    h = Rational(p["b"], 2)
    return Answer.number(expand(x**2 + p["b"] * x + p["c"] - (x + h) ** 2))


def _vertex_steps(p):
    b, c = p["b"], p["c"]
    h = Rational(b, 2)
    return [
        f"Half of the x coefficient is {h}, and ({h})² = {h**2}.",
        f"Add and subtract {h**2}: {quad_str(1, b, 0)} + {h**2} - {h**2}"
        + (f" + {c}." if c > 0 else f" - {-c}." if c < 0 else "."),
        f"Group the perfect square: ({shift_str(h)})² + ({c - h**2}).",
        f"So k = {c - h**2}.",
    ]


register(FnTemplate(
    template_id="cs_vertex_form_k",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PROVE_PHASES,
    generate_fn=_vertex_gen,
    prompt_fn=lambda p: (
        f"Write {quad_str(1, p['b'], p['c'])} in the form (x + h)² + k. What is k?"
    ),
    answer_fn=_vertex_answer,
    steps_fn=_vertex_steps,
    verify_fn=lambda p, ans: expand((x + Rational(p["b"], 2)) ** 2 + ans.value)
    == expand(x**2 + p["b"] * x + p["c"]),
))


# --- prove d2: solve x² + bx + c = 0 by completing the square -------------------------


def _solve_std_gen(rng):
    r1, r2 = _same_parity_roots(rng)
    return {"b": -(r1 + r2), "c": r1 * r2}


def _solve_std_eq(p):
    return x**2 + p["b"] * x + p["c"], Integer(0)


register(FnTemplate(
    template_id="cs_solve_standard",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_solve_std_gen,
    prompt_fn=lambda p: f"Solve by completing the square: {quad_str(1, p['b'], p['c'])} = 0",
    answer_fn=lambda p: solve_roots(*_solve_std_eq(p)),
    steps_fn=lambda p: complete_square_steps(p["b"], p["c"], solve_roots(*_solve_std_eq(p)).values()),
    verify_fn=lambda p, ans: verify_quadratic(*_solve_std_eq(p), ans),
    valid_fn=lambda p: p["c"] != 0,
))


# --- prove d2: solve ax² + bx + c = 0, a > 1 (divide by a first) ----------------------


def _solve_lead_gen(rng):
    r1, r2 = _same_parity_roots(rng, -8, 8)
    a = rng.randint(2, 4)
    return {"a": a, "b": -a * (r1 + r2), "c": a * r1 * r2}


def _solve_lead_eq(p):
    return p["a"] * x**2 + p["b"] * x + p["c"], Integer(0)


def _solve_lead_steps(p):
    a, b, c = p["a"], p["b"], p["c"]
    vals = solve_roots(*_solve_lead_eq(p)).values()
    return complete_square_steps(b // a, c // a, vals, prefix=[
        f"Divide every term by {a}: {quad_str(1, b // a, c // a)} = 0."
    ])


register(FnTemplate(
    template_id="cs_solve_leading_coefficient",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_solve_lead_gen,
    prompt_fn=lambda p: f"Solve by completing the square: {quad_str(p['a'], p['b'], p['c'])} = 0",
    answer_fn=lambda p: solve_roots(*_solve_lead_eq(p)),
    steps_fn=_solve_lead_steps,
    verify_fn=lambda p, ans: verify_quadratic(*_solve_lead_eq(p), ans),
    valid_fn=lambda p: p["c"] != 0,
))


# --- prove d3 (word problem): square garden with a strip --------------------------------
# A square garden of side s gets a strip k wide along one side, so it becomes
# s by (s + k) with area A:  s² + k s = A. With k even, completing the square
# is clean. Find s > 0.


def _garden_gen(rng):
    k, s = 2 * rng.randint(1, 6), rng.randint(3, 35)
    return {"k": k, "area": s * s + k * s}


def _garden_eq(p):
    return x**2 + p["k"] * x, Integer(p["area"])


def _garden_answer(p):
    sols = solve_roots(*_garden_eq(p)).values()
    positive = [v for v in sols if v > 0]
    if len(positive) != 1:
        raise InvalidQuestion("expected exactly one positive side length")
    return Answer.number(positive[0])


def _garden_steps(p):
    k, area = p["k"], p["area"]
    vals = solve_roots(*_garden_eq(p)).values()
    side = _garden_answer(p).value
    h = Rational(k, 2)
    return [
        f"Let the side of the square be s m. The new garden is s by s + {k}, so s(s + {k}) = {area}.",
        f"Expand: s² + {k}s = {area}.",
        f"Add (b/2)² = {h}² = {h**2} to both sides: s² + {k}s + {h**2} = {area + h**2}.",
        f"Write the left side as a square: (s + {h})² = {area + h**2}.",
        f"Take the square root of both sides: s + {h} = ±{Rational(area + h**2) ** Rational(1, 2)}.",
        f"The solutions are {', '.join(str(v) for v in vals)}. A length can't be negative, so s = {side} m.",
    ]


register(FnTemplate(
    template_id="cs_word_garden",
    concept_id=CONCEPT, difficulty=3, question_type="number", phases=PROVE_PHASES,
    generate_fn=_garden_gen,
    prompt_fn=lambda p: (
        f"A square garden is made longer by adding a strip {p['k']} m wide along one side, "
        f"so it becomes a rectangle. The rectangle's area is {p['area']} m². "
        "How long is each side of the original square, in metres?"
    ),
    answer_fn=_garden_answer,
    steps_fn=_garden_steps,
    verify_fn=lambda p, ans: ans.value > 0 and satisfies(*_garden_eq(p), {x: ans.value}),
))
