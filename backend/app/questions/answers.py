"""Answers: exact representation, safe parsing of student input, equivalence.

Security rules (docs/dibya_work.md section 2.4):
- Whitelist the raw input BEFORE parsing; reject anything else with a friendly
  message. Max 60 characters.
- Never call `eval` ourselves. SymPy's `parse_expr` is used only after the
  whitelist, with a restricted global namespace (no builtins).
- Exponent towers are rejected (at most one `^`, small integer exponent).

Accepted formats:
- number:    "3", "-1/2", "0.5", "x = 3", "√(16)"
- root_set:  "3, -1/2"  (order and duplicates don't matter; "x = 3, x = -1/2" ok)
- pair:      "(2, 3)", "2, 3", "x = 2, y = 3"  (x first, unless labelled)

Equivalence: exact (`simplify(student - correct) == 0`). If the student typed a
decimal, it also counts when it is within 1e-6 of the exact value.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from sympy import Basic, Float, Integer, Rational, simplify, sqrt
from sympy.parsing.sympy_parser import (
    parse_expr,
    rationalize,
    standard_transformations,
)

MAX_INPUT_LENGTH = 60
MAX_PARTS = 6
DECIMAL_TOLERANCE = Rational(1, 10**6)

QUESTION_TYPES = ("number", "root_set", "pair")

# Digits, x, y, + - * / ^ ( ) . , = √ and spaces. `y` is allowed (beyond the
# original whitelist) so students can label pair answers "x = 2, y = 3".
_ALLOWED = re.compile(r"^[0-9xy+\-*/^().,=√ ]*$")
_EXPONENT = re.compile(r"\^\s*(\(\s*-?\d{1,2}\s*\)|-?\d{1,2})(?!\d)")
_LABEL = re.compile(r"^\s*([xy])\s*=\s*(.*)$")

# The only names parsed text may resolve to. No builtins.
_GLOBALS: dict[str, object] = {
    "__builtins__": {},
    "Integer": Integer,
    "Rational": Rational,
    "Float": Float,
    "sqrt": sqrt,
}
_TRANSFORMS = standard_transformations + (rationalize,)


class AnswerFormatError(ValueError):
    """The input could not be read as an answer. `message` is shown to the student."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


# ---------------------------------------------------------------------------
# Exact answer values
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Answer:
    """An exact answer. `value` is a SymPy number, a frozenset of them, or an (x, y) tuple."""

    kind: str
    value: object

    @staticmethod
    def number(v: Basic) -> Answer:
        return Answer("number", v)

    @staticmethod
    def root_set(values: Iterable[Basic]) -> Answer:
        return Answer("root_set", frozenset(values))

    @staticmethod
    def pair(x: Basic, y: Basic) -> Answer:
        return Answer("pair", (x, y))

    def values(self) -> list[Basic]:
        if self.kind == "number":
            return [self.value]  # type: ignore[list-item]
        if self.kind == "root_set":
            return sorted(self.value, key=lambda v: float(v))  # type: ignore[arg-type]
        return list(self.value)  # type: ignore[arg-type]

    def display(self) -> str:
        """Canonical text form, stored as `correct_answer` and parseable again."""
        parts = [str(v) for v in self.values()]
        if self.kind == "pair":
            return f"({parts[0]}, {parts[1]})"
        return ", ".join(parts)

    @staticmethod
    def from_stored(kind: str, text: str) -> Answer:
        """Rebuild an Answer from its `display()` text."""
        if kind == "number":
            return Answer.number(parse_number_answer(text)[0])
        if kind == "root_set":
            return Answer.root_set(v for v, _ in parse_root_set_answer(text))
        if kind == "pair":
            (xv, _), (yv, _) = parse_pair_answer(text)
            return Answer.pair(xv, yv)
        raise ValueError(f"unknown question type {kind!r}")


# ---------------------------------------------------------------------------
# Parsing student input
# ---------------------------------------------------------------------------


def _prepare(text: str) -> str:
    if not isinstance(text, str):
        raise AnswerFormatError("Enter your answer as text.")
    text = text.strip()
    if not text:
        raise AnswerFormatError("Enter an answer before submitting.")
    if len(text) > MAX_INPUT_LENGTH:
        raise AnswerFormatError(
            f"That answer is too long. Keep it under {MAX_INPUT_LENGTH} characters."
        )
    if not _ALLOWED.match(text):
        raise AnswerFormatError(
            "Use only numbers and + - * / ^ ( ) . , = √. "
            "Separate several solutions with commas."
        )
    if "**" in text:
        raise AnswerFormatError("Use ^ for powers, for example 2^3.")
    carets = text.count("^")
    if carets > 1:
        raise AnswerFormatError("Use at most one power (^) in an answer.")
    if carets == 1:
        i = text.index("^")
        if not _EXPONENT.match(text, i):
            raise AnswerFormatError("Powers must be a small whole number, like 2^3.")
    return text


def _split_top_level(text: str) -> list[str]:
    """Split on commas that are not inside parentheses."""
    parts, depth, current = [], 0, []
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise AnswerFormatError("Check your brackets.")
        if ch == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    if depth != 0:
        raise AnswerFormatError("Check your brackets.")
    parts.append("".join(current))
    return [p.strip() for p in parts]


def _strip_outer_parens(text: str) -> str:
    """'(2, 3)' -> '2, 3', but '(1)+(2)' is left alone."""
    if not (text.startswith("(") and text.endswith(")")):
        return text
    depth = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and i != len(text) - 1:
                return text
    return text[1:-1].strip()


def _parse_value(piece: str) -> tuple[Basic, bool]:
    """One numeric expression -> (exact SymPy value, typed_a_decimal)."""
    piece = piece.strip()
    if not piece:
        raise AnswerFormatError("Enter a number in each part of your answer.")
    if "=" in piece or "x" in piece or "y" in piece:
        raise AnswerFormatError("Enter a number, like 3 or -1/2.")
    # √9 -> sqrt(9); √(...) -> sqrt(...)
    piece = re.sub(r"√\s*(\d+(?:\.\d+)?)", r"sqrt(\1)", piece)
    piece = re.sub(r"√\s*\(", "sqrt(", piece)
    if "√" in piece:
        raise AnswerFormatError("Write square roots as √9 or √(9).")
    piece = piece.replace("^", "**")
    try:
        value = parse_expr(
            piece,
            local_dict={},
            global_dict=dict(_GLOBALS),
            transformations=_TRANSFORMS,
            evaluate=True,
        )
    except Exception:  # noqa: BLE001 - any parse failure is a format problem
        raise AnswerFormatError("We couldn't read that number. Try a form like -1/2.") from None
    if not isinstance(value, Basic) or not value.is_number:
        raise AnswerFormatError("Enter a number, like 3 or -1/2.")
    if value.is_finite is not True:
        raise AnswerFormatError("That value is undefined. Check for division by zero.")
    if value.is_real is not True:
        raise AnswerFormatError("That value isn't a real number.")
    return value, "." in piece


def _strip_label(piece: str, allowed: str) -> tuple[str | None, str]:
    m = _LABEL.match(piece)
    if not m:
        return None, piece
    label, rest = m.group(1), m.group(2)
    if label not in allowed:
        raise AnswerFormatError("Use x for this answer.")
    return label, rest


def parse_number_answer(text: str) -> tuple[Basic, bool]:
    text = _prepare(text)
    parts = _split_top_level(text)
    if len(parts) != 1:
        raise AnswerFormatError("Enter a single number. Use a decimal point, not a comma.")
    _, rest = _strip_label(parts[0], "x")
    return _parse_value(rest)


def parse_root_set_answer(text: str) -> list[tuple[Basic, bool]]:
    text = _prepare(text)
    parts = [p for p in _split_top_level(text) if p]
    if not parts:
        raise AnswerFormatError("Enter your solutions, separated by commas.")
    if len(parts) > MAX_PARTS:
        raise AnswerFormatError("That's too many solutions. Check your answer.")
    return [_parse_value(_strip_label(p, "x")[1]) for p in parts]


def parse_pair_answer(text: str) -> tuple[tuple[Basic, bool], tuple[Basic, bool]]:
    text = _strip_outer_parens(_prepare(text))
    parts = _split_top_level(text)
    if len(parts) != 2:
        raise AnswerFormatError("Enter x and y separated by a comma, like (2, 3).")
    labelled = [_strip_label(p, "xy") for p in parts]
    labels = [lab for lab, _ in labelled]
    if labels == [None, None]:
        return _parse_value(labelled[0][1]), _parse_value(labelled[1][1])
    if sorted(lab or "" for lab in labels) != ["x", "y"]:
        raise AnswerFormatError("Label both values, like x = 2, y = 3, or leave both unlabelled.")
    by_label = {lab: _parse_value(rest) for lab, rest in labelled}
    return by_label["x"], by_label["y"]


# ---------------------------------------------------------------------------
# Equivalence
# ---------------------------------------------------------------------------


def _equal(student: Basic, typed_decimal: bool, correct: Basic) -> bool:
    diff = student - correct
    if diff == 0:
        return True
    if not diff.is_Rational and simplify(diff) == 0:
        return True
    if typed_decimal:
        return bool(abs(diff).evalf() <= DECIMAL_TOLERANCE)
    return False


def check_answer(question_type: str, student_text: str, correct_answer: str) -> bool:
    """True if the student's text matches the stored correct answer.

    Raises AnswerFormatError when the text can't be read. The caller should
    show the message and not count it as an attempt.
    """
    correct = Answer.from_stored(question_type, correct_answer)

    if question_type == "number":
        value, dec = parse_number_answer(student_text)
        return _equal(value, dec, correct.value)  # type: ignore[arg-type]

    if question_type == "root_set":
        given = parse_root_set_answer(student_text)
        expected = list(correct.value)  # type: ignore[arg-type]
        every_given_is_right = all(any(_equal(v, d, c) for c in expected) for v, d in given)
        every_root_found = all(any(_equal(v, d, c) for v, d in given) for c in expected)
        return every_given_is_right and every_root_found

    if question_type == "pair":
        (xv, xd), (yv, yd) = parse_pair_answer(student_text)
        cx, cy = correct.value  # type: ignore[misc]
        return _equal(xv, xd, cx) and _equal(yv, yd, cy)

    raise ValueError(f"unknown question type {question_type!r}")
