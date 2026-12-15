"""Templates for `quadratic_formula`.

Practice variants: find the discriminant; solve ax² + bx + c = 0.
PROVE IT variants: how many real solutions; solve a monic equation; solve
"ax² + bx = k"; solve with a negative leading coefficient; and a rectangle
word problem (difficulty 3). Roots are chosen first (rational, small
denominators), except the "how many solutions" template, whose discriminant
case is chosen first.
"""

from __future__ import annotations

from sympy import Integer, Poly, roots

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
    discriminant,
    formula_steps,
    is_perfect_square,
    nonzero,
    quad_from_factors,
    quad_str,
    real_root_count,
    satisfies,
    signed,
    solve_roots,
    standard_form,
    verify_quadratic,
    x,
)

CONCEPT = "quadratic_formula"


def _abc_eq(p):
    return standard_form(p["a"], p["b"], p["c"])


def _answer_roots(p):
    return solve_roots(*_abc_eq(p))


def _verify_roots(p, ans):
    return verify_quadratic(*_abc_eq(p), ans)


def _formula_from_params(p):
    return formula_steps(p["a"], p["b"], p["c"], _answer_roots(p).values())


def _factored_quadratic(rng, m_range, p_range, nq_range):
    """Pick (m x + n)(p x + q) with distinct roots -n/m and -q/p."""
    while True:
        m, pp = rng.randint(*m_range), rng.randint(*p_range)
        n, q = nonzero(rng, *nq_range), nonzero(rng, *nq_range)
        if n * pp != q * m:
            return quad_from_factors(m, n, pp, q)


# --- practice d1: compute the discriminant ---------------------------------------


def _disc_gen(rng):
    return {"a": signed(rng, 1, 5), "b": rng.randint(-10, 10), "c": nonzero(rng, -10, 10)}


def _disc_answer(p):
    # SymPy computes b² - 4ac from the polynomial's own discriminant.
    return Answer.number(Poly(p["a"] * x**2 + p["b"] * x + p["c"], x).discriminant())


register(FnTemplate(
    template_id="qf_discriminant_value",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PRACTICE_PHASES,
    generate_fn=_disc_gen,
    prompt_fn=lambda p: f"Find the discriminant (b² - 4ac) of {quad_str(p['a'], p['b'], p['c'])} = 0",
    answer_fn=_disc_answer,
    steps_fn=lambda p: [
        f"Identify the coefficients: a = {p['a']}, b = {p['b']}, c = {p['c']}.",
        f"b² - 4ac = ({p['b']})² - 4({p['a']})({p['c']}) = {discriminant(p['a'], p['b'], p['c'])}.",
    ],
    verify_fn=lambda p, ans: ans.value == discriminant(p["a"], p["b"], p["c"]),
))


# --- practice d2: solve ax² + bx + c = 0 -----------------------------------------


def _solve_gen(rng):
    a, b, c = _factored_quadratic(rng, (1, 3), (1, 2), (-8, 8))
    return {"a": a, "b": b, "c": c}


register(FnTemplate(
    template_id="qf_solve_standard",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PRACTICE_ONLY,
    generate_fn=_solve_gen,
    prompt_fn=lambda p: f"Use the quadratic formula to solve: {quad_str(p['a'], p['b'], p['c'])} = 0",
    answer_fn=_answer_roots,
    steps_fn=_formula_from_params,
    verify_fn=_verify_roots,
))


# --- prove d1: how many real solutions? ------------------------------------------


def _count_gen(rng):
    case = rng.choice(("none", "one", "two_rational", "two_irrational"))
    while True:
        a, b, c = signed(rng, 1, 4), rng.randint(-9, 9), nonzero(rng, -9, 9)
        d = discriminant(a, b, c)
        if case == "one":
            # Perfect square trinomial k(x + h)², rebuilt so D = 0.
            h, k = nonzero(rng, -6, 6), signed(rng, 1, 3)
            a, b, c = k, 2 * k * h, k * h * h
            d = 0
        ok = {
            "none": d < 0,
            "one": d == 0,
            "two_rational": d > 0 and is_perfect_square(d),
            "two_irrational": d > 0 and not is_perfect_square(d),
        }[case]
        if ok:
            return {"a": a, "b": b, "c": c}


def _count_answer(p):
    # SymPy finds the distinct real roots of the polynomial; we count them.
    real = roots(Poly(p["a"] * x**2 + p["b"] * x + p["c"], x), filter="R")
    return Answer.number(Integer(len(real)))


def _count_steps(p):
    a, b, c = p["a"], p["b"], p["c"]
    d = discriminant(a, b, c)
    meaning = (
        "positive, so there are 2 real solutions" if d > 0
        else "zero, so there is 1 real solution" if d == 0
        else "negative, so there are no real solutions"
    )
    return [
        f"Identify the coefficients: a = {a}, b = {b}, c = {c}.",
        f"Discriminant: b² - 4ac = ({b})² - 4({a})({c}) = {d}.",
        f"The discriminant is {meaning}.",
    ]


register(FnTemplate(
    template_id="qf_count_solutions",
    concept_id=CONCEPT, difficulty=1, question_type="number", phases=PROVE_PHASES,
    generate_fn=_count_gen,
    prompt_fn=lambda p: (
        f"How many real solutions does {quad_str(p['a'], p['b'], p['c'])} = 0 have? "
        "Answer 0, 1 or 2."
    ),
    answer_fn=_count_answer,
    steps_fn=_count_steps,
    verify_fn=lambda p, ans: ans.value == real_root_count(p["a"], p["b"], p["c"]),
))


# --- prove d1: solve a monic equation with the formula -----------------------------


def _monic_gen(rng):
    while True:
        r1, r2 = rng.randint(-10, 10), rng.randint(-10, 10)
        if r1 != r2:
            return {"a": 1, "b": -(r1 + r2), "c": r1 * r2}


register(FnTemplate(
    template_id="qf_solve_monic",
    concept_id=CONCEPT, difficulty=1, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_monic_gen,
    prompt_fn=lambda p: f"Solve using the quadratic formula: {quad_str(1, p['b'], p['c'])} = 0",
    answer_fn=_answer_roots,
    steps_fn=_formula_from_params,
    verify_fn=_verify_roots,
))


# --- prove d2: ax² + bx = k ---------------------------------------------------------


def _moved_gen(rng):
    a, b, c = _factored_quadratic(rng, (2, 3), (1, 3), (-7, 7))
    return {"a": a, "b": b, "k": -c}


def _moved_eq(p):
    return p["a"] * x**2 + p["b"] * x, Integer(p["k"])


def _moved_steps(p):
    a, b, c = p["a"], p["b"], -p["k"]
    vals = solve_roots(*_moved_eq(p)).values()
    return [f"Move every term to one side: {quad_str(a, b, c)} = 0."] + formula_steps(a, b, c, vals)


register(FnTemplate(
    template_id="qf_solve_rearranged",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_moved_gen,
    prompt_fn=lambda p: f"Solve using the quadratic formula: {quad_str(p['a'], p['b'], 0)} = {p['k']}",
    answer_fn=lambda p: solve_roots(*_moved_eq(p)),
    steps_fn=_moved_steps,
    verify_fn=lambda p, ans: verify_quadratic(*_moved_eq(p), ans),
    valid_fn=lambda p: p["k"] != 0,
))


# --- prove d2: negative leading coefficient ----------------------------------------


def _negative_gen(rng):
    a, b, c = _factored_quadratic(rng, (1, 3), (1, 2), (-8, 8))
    return {"a": -a, "b": -b, "c": -c}


register(FnTemplate(
    template_id="qf_negative_leading",
    concept_id=CONCEPT, difficulty=2, question_type="root_set", phases=PROVE_PHASES,
    generate_fn=_negative_gen,
    prompt_fn=lambda p: f"Solve using the quadratic formula: {quad_str(p['a'], p['b'], p['c'])} = 0",
    answer_fn=_answer_roots,
    steps_fn=_formula_from_params,
    verify_fn=_verify_roots,
))


# --- prove d3 (word problem): rectangle area ----------------------------------------
# Length is k more than m times the width; area A. Find the width w > 0.
# m w² + k w - A = 0 has one positive root (m, k, A > 0).


def _rect_gen(rng):
    m, k, w = rng.randint(1, 3), rng.randint(1, 9), rng.randint(2, 12)
    return {"m": m, "k": k, "area": m * w * w + k * w}


def _rect_eq(p):
    return p["m"] * x**2 + p["k"] * x, Integer(p["area"])


def _rect_answer(p):
    sols = solve_roots(*_rect_eq(p)).values()
    positive = [v for v in sols if v > 0]
    if len(positive) != 1:
        raise InvalidQuestion("expected exactly one positive width")
    return Answer.number(positive[0])


def _rect_prompt(p):
    m, k = p["m"], p["k"]
    length = f"{k} cm more than its width" if m == 1 else f"{k} cm more than {m} times its width"
    return (
        f"The length of a rectangle is {length}. Its area is {p['area']} cm². "
        "What is the width of the rectangle, in cm?"
    )


def _rect_steps(p):
    m, k, area = p["m"], p["k"], p["area"]
    vals = solve_roots(*_rect_eq(p)).values()
    width = _rect_answer(p).value
    length_expr = f"{'' if m == 1 else m}w + {k}"
    return [
        f"Let the width be w cm. Then the length is {length_expr} cm.",
        f"Area = width × length: w({length_expr}) = {area}.",
        f"Write in standard form: {quad_str(m, k, -area, 'w')} = 0.",
    ] + [s.replace("x = ", "w = ") for s in formula_steps(m, k, -area, vals)[1:-1]] + [
        f"The solutions are {', '.join(str(v) for v in vals)}. A width can't be negative, so w = {width} cm.",
    ]


register(FnTemplate(
    template_id="qf_word_rectangle",
    concept_id=CONCEPT, difficulty=3, question_type="number", phases=PROVE_PHASES,
    generate_fn=_rect_gen,
    prompt_fn=_rect_prompt,
    answer_fn=_rect_answer,
    steps_fn=_rect_steps,
    verify_fn=lambda p, ans: ans.value > 0 and satisfies(*_rect_eq(p), {x: ans.value}),
))
