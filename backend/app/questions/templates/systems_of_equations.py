"""Templates for `systems_of_equations`. Answers are ordered pairs (x, y).

Practice variants: "x + y = s, x - y = t" and a general system in standard form.
PROVE IT variants: substitution form (y = mx + k), opposite y-coefficients,
a general system with larger coefficients, and a rearranged system
(variables on both sides). The solution is chosen first.
"""

from __future__ import annotations

from sympy import Integer, Rational

from app.questions.answers import Answer
from app.questions.base import PRACTICE_ONLY, PRACTICE_PHASES, PROVE_PHASES, FnTemplate, register
from app.questions.templates._common import (
    coef,
    expr_str,
    satisfies,
    signed,
    signed_term,
    solve_system,
    x,
    y,
)

CONCEPT = "systems_of_equations"


def _verify(eqs):
    def verify(p: dict, ans: Answer) -> bool:
        xv, yv = ans.value
        return all(satisfies(lhs, rhs, {x: xv, y: yv}) for lhs, rhs in eqs(p))

    return verify


def _answer(eqs):
    def answer(p: dict) -> Answer:
        return solve_system(eqs(p))

    return answer


def _std(a: int, b: int) -> str:
    return expr_str([(a, "x"), (b, "y")])


def _prompt(line1: str, line2: str) -> str:
    return f"Solve the system of equations:\n{line1}\n{line2}"


def _elim_steps(a1, b1, c1, a2, b2, c2) -> list[str]:
    """Generic elimination steps for a1x + b1y = c1, a2x + b2y = c2."""
    det = a1 * b2 - a2 * b1
    xs = Rational(c1 * b2 - c2 * b1, det)
    ys = Rational(a1 * c2 - a2 * c1, det)
    return [
        f"Multiply the first equation by {b2} and the second by {b1} so the y terms match.",
        f"Subtract to eliminate y: {coef(det)} = {c1 * b2 - c2 * b1}, so x = {xs}.",
        f"Substitute x = {xs} into the first equation: "
        f"{a1}({xs}){signed_term(b1, 'y')} = {c1}, so y = {ys}.",
        f"The solution is ({xs}, {ys}).",
    ]


def _pick_solution(rng):
    return rng.randint(-9, 9), rng.randint(-9, 9)


# --- practice d1: x + y = s, x - y = t -----------------------------------------


def _sum_diff_gen(rng):
    while True:
        xs, ys = _pick_solution(rng)
        if (xs, ys) != (0, 0) and ys != 0:
            return {"s": xs + ys, "t": xs - ys}


def _sum_diff_eqs(p):
    return [(x + y, Integer(p["s"])), (x - y, Integer(p["t"]))]


def _sum_diff_steps(p):
    s, t = p["s"], p["t"]
    xs = Rational(s + t, 2)
    return [
        f"Add the two equations to eliminate y: 2x = {s + t}, so x = {xs}.",
        f"Substitute into x + y = {s}: y = {s} - ({xs}) = {s - xs}.",
        f"The solution is ({xs}, {s - xs}).",
    ]


register(FnTemplate(
    template_id="se_sum_difference",
    concept_id=CONCEPT, difficulty=1, question_type="pair", phases=PRACTICE_PHASES,
    generate_fn=_sum_diff_gen,
    prompt_fn=lambda p: _prompt(f"x + y = {p['s']}", f"x - y = {p['t']}"),
    answer_fn=_answer(_sum_diff_eqs),
    steps_fn=_sum_diff_steps,
    verify_fn=_verify(_sum_diff_eqs),
))


# --- practice d2: general system, small coefficients ---------------------------


def _general_gen(lo, hi):
    def gen(rng):
        while True:
            a1, b1, a2, b2 = (signed(rng, lo, hi) for _ in range(4))
            if a1 * b2 - a2 * b1 != 0:
                break
        xs, ys = _pick_solution(rng)
        return {
            "a1": a1, "b1": b1, "c1": a1 * xs + b1 * ys,
            "a2": a2, "b2": b2, "c2": a2 * xs + b2 * ys,
        }

    return gen


def _general_eqs(p):
    return [
        (p["a1"] * x + p["b1"] * y, Integer(p["c1"])),
        (p["a2"] * x + p["b2"] * y, Integer(p["c2"])),
    ]


def _general_prompt(p):
    return _prompt(f"{_std(p['a1'], p['b1'])} = {p['c1']}", f"{_std(p['a2'], p['b2'])} = {p['c2']}")


def _general_steps(p):
    return _elim_steps(p["a1"], p["b1"], p["c1"], p["a2"], p["b2"], p["c2"])


register(FnTemplate(
    template_id="se_general_small",
    concept_id=CONCEPT, difficulty=2, question_type="pair", phases=PRACTICE_ONLY,
    generate_fn=_general_gen(1, 5),
    prompt_fn=_general_prompt,
    answer_fn=_answer(_general_eqs),
    steps_fn=_general_steps,
    verify_fn=_verify(_general_eqs),
))


# --- prove d1: substitution form  y = mx + k ; ax + by = c ----------------------


def _subst_gen(rng):
    while True:
        m, k = signed(rng, 1, 5), rng.randint(-9, 9)
        a, b = signed(rng, 1, 6), signed(rng, 1, 6)
        if a + b * m != 0:  # otherwise no unique solution
            break
    xs = rng.randint(-9, 9)
    ys = m * xs + k
    return {"m": m, "k": k, "a": a, "b": b, "c": a * xs + b * ys}


def _subst_eqs(p):
    return [(y, p["m"] * x + p["k"]), (p["a"] * x + p["b"] * y, Integer(p["c"]))]


def _subst_steps(p):
    m, k, a, b, c = p["m"], p["k"], p["a"], p["b"], p["c"]
    x_coef, const = a + b * m, b * k
    xs = Rational(c - const, x_coef)
    ys = m * xs + k
    line = expr_str([(m, "x"), (k, "")])
    return [
        f"Substitute y = {line} into the second equation: "
        f"{coef(a)}{signed_term(b, f'({line})')} = {c}.",
        f"Simplify: {expr_str([(x_coef, 'x'), (const, '')])} = {c}, so x = {xs}.",
        f"Then y = {m}({xs})" + (f" + {k}" if k > 0 else f" - {-k}" if k < 0 else "") + f" = {ys}.",
        f"The solution is ({xs}, {ys}).",
    ]


register(FnTemplate(
    template_id="se_substitution_form",
    concept_id=CONCEPT, difficulty=1, question_type="pair", phases=PROVE_PHASES,
    generate_fn=_subst_gen,
    prompt_fn=lambda p: _prompt(
        f"y = {expr_str([(p['m'], 'x'), (p['k'], '')])}", f"{_std(p['a'], p['b'])} = {p['c']}"
    ),
    answer_fn=_answer(_subst_eqs),
    steps_fn=_subst_steps,
    verify_fn=_verify(_subst_eqs),
))


# --- prove d1: opposite y coefficients  a1x + by = c1 ; a2x - by = c2 -----------


def _opposite_gen(rng):
    while True:
        a1, a2, b = signed(rng, 1, 6), signed(rng, 1, 6), rng.randint(2, 6)
        if a1 + a2 != 0:
            break
    xs, ys = _pick_solution(rng)
    return {"a1": a1, "a2": a2, "b": b, "c1": a1 * xs + b * ys, "c2": a2 * xs - b * ys}


def _opposite_eqs(p):
    return [
        (p["a1"] * x + p["b"] * y, Integer(p["c1"])),
        (p["a2"] * x - p["b"] * y, Integer(p["c2"])),
    ]


def _opposite_steps(p):
    a1, a2, b, c1, c2 = p["a1"], p["a2"], p["b"], p["c1"], p["c2"]
    xs = Rational(c1 + c2, a1 + a2)
    ys = Rational(c1 - a1 * xs, b)
    return [
        f"Add the equations; the y terms cancel: {coef(a1 + a2)} = {c1 + c2}, so x = {xs}.",
        f"Substitute into the first equation: {a1}({xs}) + {b}y = {c1}, so y = {ys}.",
        f"The solution is ({xs}, {ys}).",
    ]


register(FnTemplate(
    template_id="se_opposite_coefficients",
    concept_id=CONCEPT, difficulty=1, question_type="pair", phases=PROVE_PHASES,
    generate_fn=_opposite_gen,
    prompt_fn=lambda p: _prompt(
        f"{_std(p['a1'], p['b'])} = {p['c1']}", f"{_std(p['a2'], -p['b'])} = {p['c2']}"
    ),
    answer_fn=_answer(_opposite_eqs),
    steps_fn=_opposite_steps,
    verify_fn=_verify(_opposite_eqs),
))


# --- prove d2: general system, larger coefficients ------------------------------

register(FnTemplate(
    template_id="se_general_large",
    concept_id=CONCEPT, difficulty=2, question_type="pair", phases=PROVE_PHASES,
    generate_fn=_general_gen(2, 8),
    prompt_fn=_general_prompt,
    answer_fn=_answer(_general_eqs),
    steps_fn=_general_steps,
    verify_fn=_verify(_general_eqs),
))


# --- prove d2: rearranged  a1x = b1y + c1 ; a2x + b2y + d = 0 -------------------


def _rearranged_gen(rng):
    gen = _general_gen(2, 7)
    p = gen(rng)
    # Line 1 written as a1x = -b1y + c1 ; line 2 written as a2x + b2y - c2 = 0.
    return p


def _rearranged_eqs(p):
    return [
        (p["a1"] * x, -p["b1"] * y + p["c1"]),
        (p["a2"] * x + p["b2"] * y - p["c2"], Integer(0)),
    ]


def _rearranged_prompt(p):
    line1 = f"{p['a1']}x = {expr_str([(-p['b1'], 'y'), (p['c1'], '')])}"
    line2 = f"{expr_str([(p['a2'], 'x'), (p['b2'], 'y'), (-p['c2'], '')])} = 0"
    return _prompt(line1, line2)


def _rearranged_steps(p):
    prefix = [
        f"Rewrite both equations in the form ax + by = c: "
        f"{_std(p['a1'], p['b1'])} = {p['c1']} and {_std(p['a2'], p['b2'])} = {p['c2']}."
    ]
    return prefix + _general_steps(p)


register(FnTemplate(
    template_id="se_rearranged",
    concept_id=CONCEPT, difficulty=2, question_type="pair", phases=PROVE_PHASES,
    generate_fn=_rearranged_gen,
    prompt_fn=_rearranged_prompt,
    answer_fn=_answer(_rearranged_eqs),
    steps_fn=_rearranged_steps,
    verify_fn=_verify(_rearranged_eqs),
))
