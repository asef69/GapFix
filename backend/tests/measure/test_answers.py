"""Answer parsing and equivalence, including malicious input."""

import time

import pytest
from sympy import Rational

from app.questions import answers
from app.questions.answers import Answer, AnswerFormatError, check_answer


@pytest.mark.parametrize(
    "qtype, given, correct",
    [
        ("number", "3", "3"),
        ("number", "x = 3", "3"),
        ("number", "x=3", "3"),
        ("number", "6/2", "3"),
        ("number", "3.0", "3"),
        ("number", "-1/2", "-1/2"),
        ("number", "-0.5", "-1/2"),
        ("number", "(-1)/2", "-1/2"),
        ("number", "0.333333", "1/3"),  # decimal within 1e-6
        ("number", "√16", "4"),
        ("number", "√(16)", "4"),
        ("number", "2^3", "8"),
        ("number", "0", "0"),
        ("root_set", "3, -1/2", "-1/2, 3"),
        ("root_set", "-0.5, 3", "-1/2, 3"),
        ("root_set", "x = 3, x = -1/2", "-1/2, 3"),
        ("root_set", "-3", "-3"),
        ("root_set", "-3, -3", "-3"),  # repeated root written twice
        ("root_set", "0, -8", "-8, 0"),
        ("pair", "(2, 3)", "(2, 3)"),
        ("pair", "2, 3", "(2, 3)"),
        ("pair", "x = 2, y = 3", "(2, 3)"),
        ("pair", "y = 3, x = 2", "(2, 3)"),
        ("pair", "(-1/2, 0.25)", "(-1/2, 1/4)"),
    ],
)
def test_equivalent_forms_are_accepted(qtype, given, correct):
    assert check_answer(qtype, given, correct) is True


@pytest.mark.parametrize(
    "qtype, given, correct",
    [
        ("number", "4", "3"),
        ("number", "0.33", "1/3"),  # decimal too far from the exact value
        ("number", "-3", "3"),
        ("root_set", "3", "-1/2, 3"),  # missing a root
        ("root_set", "3, -1/2, 7", "-1/2, 3"),  # extra root
        ("root_set", "1/2, 3", "-1/2, 3"),  # wrong sign
        ("pair", "(3, 2)", "(2, 3)"),  # swapped
        ("pair", "x = 3, y = 2", "(2, 3)"),
    ],
)
def test_wrong_answers_are_marked_wrong(qtype, given, correct):
    assert check_answer(qtype, given, correct) is False


@pytest.mark.parametrize(
    "given",
    [
        "__import__('os').system('dir')",
        "exec('1')",
        "lambda: 1",
        "2.__class__",
        "1e999",
        "abc",
        "1" * 61,  # too long
        "2**3",  # Python power syntax
        "2^3^4",  # tower
        "9^99999",  # huge exponent
        "2^(1/2)",  # non-integer exponent
        "1/0",
        "√(-4)",
        "",
        "   ",
        "(2",
        "2)",
        "()",
        "x",
        "1,5",  # decimal comma for a single number
        "3 = 3",
        "y = 3",  # wrong label for a number
    ],
)
def test_bad_or_malicious_input_is_rejected(given):
    with pytest.raises(AnswerFormatError) as exc:
        check_answer("number", given, "3")
    assert exc.value.message  # always a friendly message


def test_parser_has_no_builtins():
    assert answers._GLOBALS["__builtins__"] == {}
    assert set(answers._GLOBALS) == {"__builtins__", "Integer", "Rational", "Float", "sqrt"}


def test_largest_allowed_power_is_still_fast():
    # The biggest power the whitelist allows: a 56-digit base to the 99th.
    start = time.perf_counter()
    assert check_answer("number", "9" * 56 + "^99", "3") is False
    assert time.perf_counter() - start < 1.0


def test_pair_needs_both_labels_or_none():
    with pytest.raises(AnswerFormatError):
        check_answer("pair", "x = 2, 3", "(2, 3)")


def test_too_many_parts_rejected():
    with pytest.raises(AnswerFormatError):
        check_answer("root_set", "1,2,3,4,5,6,7", "1, 2")


@pytest.mark.parametrize(
    "answer",
    [
        Answer.number(Rational(-7, 3)),
        Answer.root_set([Rational(3), Rational(-1, 2)]),
        Answer.root_set([Rational(5)]),
        Answer.pair(Rational(2), Rational(-3)),
    ],
)
def test_display_round_trips(answer):
    text = answer.display()
    assert Answer.from_stored(answer.kind, text) == answer
    assert check_answer(answer.kind, text, text) is True
