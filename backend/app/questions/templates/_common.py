"""Shared helpers for templates: random choices, text formatting, SymPy solving, checks."""

from __future__ import annotations

import random
from math import isqrt

from sympy import Basic, Integer, Matrix, Poly, Rational, Symbol, roots, simplify

from app.questions.answers import Answer
from app.questions.base import InvalidQuestion

x = Symbol("x")
y = Symbol("y")


# ---------------------------------------------------------------------------
# Random choices (all params are plain ints so they serialise to JSON)
# ---------------------------------------------------------------------------


def nonzero(rng: random.Random, lo: int, hi: int) -> int:
    """Uniform integer in [lo, hi] excluding 0."""
    choices = [v for v in range(lo, hi + 1) if v != 0]
    return rng.choice(choices)


def signed(rng: random.Random, lo: int, hi: int) -> int:
    """Magnitude in [lo, hi] (lo >= 1) with a random sign."""
    return rng.randint(lo, hi) * rng.choice((1, -1))


# ---------------------------------------------------------------------------
# Text formatting
# ---------------------------------------------------------------------------


def expr_str(terms: list[tuple[int, str]]) -> str:
    """[(3, "x²"), (-1, "x"), (5, "")] -> "3x² - x + 5". Zero terms are skipped."""
    out: list[str] = []
    for coef, var in terms:
        if coef == 0:
            continue
        mag = abs(coef)
        body = (str(mag) if (var == "" or mag != 1) else "") + var
        if not out:
            out.append(("-" if coef < 0 else "") + body)
        else:
            out.append((" - " if coef < 0 else " + ") + body)
    return "".join(out) or "0"


def coef(c: int | Basic, var: str = "x") -> str:
    """3 -> "3x", 1 -> "x", -1 -> "-x"."""
    if c == 1:
        return var
    if c == -1:
        return f"-{var}"
    return f"{c}{var}"


def signed_term(c: int, body: str) -> str:
    """(3, "y") -> " + 3y", (-1, "y") -> " - y", (-2, "(x + 1)") -> " - 2(x + 1)"."""
    mag = abs(c)
    return (" + " if c > 0 else " - ") + ("" if mag == 1 else str(mag)) + body


def quad_str(a: int, b: int, c: int, var: str = "x") -> str:
    return expr_str([(a, f"{var}²"), (b, var), (c, "")])


def lin_str(a: int, b: int, var: str = "x") -> str:
    return expr_str([(a, var), (b, "")])


def num(v: Basic | int) -> str:
    return str(v)


def shift_str(h: Basic | int, var: str = "x") -> str:
    """h -> "x + h" / "x - |h|" / "x"."""
    h = Rational(h)
    if h == 0:
        return var
    return f"{var} + {h}" if h > 0 else f"{var} - {-h}"


def move_const_text(b: Basic | int) -> str:
    b = Rational(b)
    return f"Subtract {b} from both sides" if b > 0 else f"Add {-b} to both sides"


def factored_str(a: int, root_values: list[Basic]) -> str:
    """Factored form of a·(x - r1)(x - r2) using integer factors, e.g. (2x + 1)(x - 3)."""
    lead = Rational(a)
    factors: list[str] = []
    distinct = sorted(set(root_values), key=float)
    repeated = len(distinct) == 1 and len(root_values) == 1
    has_zero_root = False
    for r in distinct:
        r = Rational(r)
        p, q = r.p, r.q  # root = p/q  ->  factor (q x - p)
        lead /= q
        if p == 0:
            has_zero_root = True  # the factor is just x; written first, no brackets
            continue
        factors.append(f"({lin_str(q, -p)})")
    if repeated:
        lead /= Rational(distinct[0]).q  # second copy of the factor
        body = f"{factors[0]}²" if factors else "x²"
    else:
        body = ("x" if has_zero_root else "") + "".join(factors)
    if lead == 1:
        return body
    if lead == -1:
        return f"-{body}"
    return f"{lead}{body}"


# ---------------------------------------------------------------------------
# Solving with SymPy
# ---------------------------------------------------------------------------


def _poly(lhs: Basic, rhs: Basic) -> Poly:
    return Poly(lhs - rhs, x)


def solve_single(lhs: Basic, rhs: Basic) -> Answer:
    """Linear equation in x -> its single exact solution."""
    p = _poly(lhs, rhs)
    if p.degree() != 1:
        raise InvalidQuestion("not a linear equation with one solution")
    sols = roots(p)
    (value,) = sols.keys()
    return Answer.number(value)


def solve_roots(lhs: Basic, rhs: Basic) -> Answer:
    """Quadratic equation in x -> set of distinct real solutions."""
    p = _poly(lhs, rhs)
    if p.degree() != 2:
        raise InvalidQuestion("not a quadratic equation")
    real = roots(p, filter="R")
    if not real:
        raise InvalidQuestion("no real solutions")
    return Answer.root_set(real.keys())


def solve_system(eqs: list[tuple[Basic, Basic]]) -> Answer:
    """Two linear equations in x, y -> the unique solution (x, y)."""
    rows, consts = [], []
    for lhs, rhs in eqs:
        e = (lhs - rhs).expand()
        rows.append([e.coeff(x), e.coeff(y)])
        consts.append(-e.subs({x: 0, y: 0}))
    m = Matrix(rows)
    if m.det() == 0:
        raise InvalidQuestion("system has no unique solution")
    sol = m.LUsolve(Matrix(consts))
    return Answer.pair(sol[0], sol[1])


# ---------------------------------------------------------------------------
# Independent checks (used by verify)
# ---------------------------------------------------------------------------


def satisfies(lhs: Basic, rhs: Basic, subs: dict) -> bool:
    return simplify((lhs - rhs).subs(subs)) == 0


def discriminant(a: int, b: int, c: int) -> int:
    return b * b - 4 * a * c


def real_root_count(a: int, b: int, c: int) -> int:
    d = discriminant(a, b, c)
    return 2 if d > 0 else (1 if d == 0 else 0)


def verify_quadratic(lhs: Basic, rhs: Basic, answer: Answer) -> bool:
    """Every answer root satisfies the equation, and the count matches the discriminant."""
    coeffs = _poly(lhs, rhs).all_coeffs()
    if len(coeffs) != 3:
        return False
    a, b, c = (int(v) for v in coeffs)
    vals = answer.values()
    return len(vals) == real_root_count(a, b, c) and all(
        satisfies(lhs, rhs, {x: v}) for v in vals
    )


def is_perfect_square(n: int) -> bool:
    return n >= 0 and isqrt(n) ** 2 == n


def quad_from_factors(m: int, n: int, p: int, q: int) -> tuple[int, int, int]:
    """(m x + n)(p x + q) = a x² + b x + c."""
    return m * p, m * q + n * p, n * q


def standard_form(a: int, b: int, c: int) -> tuple[Basic, Basic]:
    return Integer(a) * x**2 + Integer(b) * x + Integer(c), Integer(0)


# ---------------------------------------------------------------------------
# Shared worked-solution steps
# ---------------------------------------------------------------------------


def roots_text(values: list[Basic]) -> str:
    vals = sorted(set(values), key=float)
    return " or ".join(f"x = {v}" for v in vals)


def formula_steps(a: int, b: int, c: int, values: list[Basic]) -> list[str]:
    d = discriminant(a, b, c)
    s = isqrt(d) if is_perfect_square(d) else None
    steps = [
        f"Identify the coefficients: a = {a}, b = {b}, c = {c}.",
        f"Discriminant: b² - 4ac = ({b})² - 4({a})({c}) = {d}.",
    ]
    if s is not None:
        steps.append(f"√{d} = {s}.")
        steps.append(f"x = (-b ± √(b² - 4ac)) / (2a) = ({-b} ± {s}) / {2 * a}.")
    else:
        steps.append(f"x = (-b ± √(b² - 4ac)) / (2a) = ({-b} ± √{d}) / {2 * a}.")
    steps.append(f"So {roots_text(values)}.")
    return steps


def factor_steps(a: int, b: int, c: int, values: list[Basic], prefix: list[str] | None = None) -> list[str]:
    steps = list(prefix or [])
    steps.append(f"Factor: {factored_str(a, values)} = 0.")
    if len(set(values)) == 1:
        steps.append("The factor is squared, so there is one (repeated) solution.")
    else:
        steps.append("Set each factor equal to zero (zero product property).")
    steps.append(f"So {roots_text(values)}.")
    return steps


def complete_square_steps(b: int, c: int, values: list[Basic], prefix: list[str] | None = None) -> list[str]:
    """Steps for x² + bx + c = 0 (monic)."""
    h = Rational(b, 2)
    k = h**2 - c
    steps = list(prefix or [])
    steps.append(f"Move the constant to the right: {quad_str(1, b, 0)} = {-c}.")
    steps.append(f"Add (b/2)² = ({h})² = {h**2} to both sides: {quad_str(1, b, 0)} + {h**2} = {k}.")
    steps.append(f"Write the left side as a square: ({shift_str(h)})² = {k}.")
    if k == 0:
        steps.append(f"So {shift_str(h)} = 0.")
    else:
        steps.append(f"Take the square root of both sides: {shift_str(h)} = ±{simplify(k ** Rational(1, 2))}.")
    steps.append(f"So {roots_text(values)}.")
    return steps
