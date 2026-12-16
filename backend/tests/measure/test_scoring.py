"""Scoring rules: thresholds, gap types, confidence gap, summary text."""

import pytest

from app.mastery.scoring import (
    ScoredAttempt,
    gap_type_for,
    level_for,
    score_concept,
    stats,
    summary_text,
)


def att(d, ok, conf=80, concept="c"):
    return ScoredAttempt(concept, d, ok, conf)


@pytest.mark.parametrize(
    "score, level",
    [
        (0, "learning_gap"),
        (59, "learning_gap"),
        (59.9, "learning_gap"),
        (60, "needs_reinforcement"),
        (79, "needs_reinforcement"),
        (79.9, "needs_reinforcement"),
        (80, "cleared"),
        (100, "cleared"),
    ],
)
def test_thresholds(score, level):
    assert level_for(score) == level


def test_stats_and_confidence_gap():
    s = stats([att(1, True, 90), att(1, False, 90), att(2, False, 90), att(2, False, 90), att(3, True, 90)])
    assert (s.attempted, s.correct, s.score, s.confidence, s.confidence_gap) == (5, 2, 40.0, 90.0, 50.0)


def test_underconfidence_gives_negative_gap():
    s = stats([att(1, True, 20), att(2, True, 40)])
    assert s.score == 100.0 and s.confidence_gap == -70.0


def test_empty_stats():
    assert stats([]).attempted == 0


def test_rounding_to_one_decimal():
    s = stats([att(1, True), att(1, False), att(1, False)])
    assert s.score == 33.3


@pytest.mark.parametrize(
    "attempts, expected",
    [
        # missed a difficulty-1 question -> concept
        ([att(1, False), att(1, True), att(2, False), att(2, True), att(3, True)], "concept"),
        # difficulty 1 right, missed difficulty 2 -> procedure
        ([att(1, True), att(1, True), att(2, False), att(2, False), att(3, True)], "procedure"),
        # difficulty 1-2 right, missed difficulty 3 -> transfer
        ([att(1, True), att(2, True), att(3, False)], "transfer"),
        # no difficulty-1 questions: can't tell -> plainly concept-level
        ([att(2, False), att(3, False)], "concept_level"),
    ],
)
def test_gap_types(attempts, expected):
    assert gap_type_for(attempts, "learning_gap") == expected


def test_cleared_has_no_gap_type():
    assert gap_type_for([att(1, False)], "cleared") is None


def test_score_concept_filters_by_concept():
    attempts = [att(1, True, concept="a"), att(1, False, concept="b"), att(2, True, concept="a")]
    r = score_concept("a", attempts)
    assert r.stats.attempted == 2 and r.level == "cleared" and r.gap_type is None


def test_summary_text():
    names = {"a": "linear equations", "b": "the quadratic formula", "c": "completing the square"}
    cleared = score_concept("a", [att(1, True, concept="a")])
    gap_b = score_concept("b", [att(1, False, concept="b")])
    gap_c = score_concept("c", [att(1, False, concept="c")])
    assert summary_text([cleared, gap_b, gap_c], names) == (
        "Strong on linear equations; the quadratic formula and completing the square need work."
    )
    assert summary_text([cleared, gap_c], names) == "Strong on linear equations; completing the square needs work."
    assert summary_text([cleared], names) == "Cleared: linear equations. Nice work."
    assert summary_text([gap_b], names) == "The quadratic formula needs work."
    capitalised = {"a": "Solving linear equations", "b": "The quadratic formula"}
    assert summary_text([cleared, gap_b], capitalised) == (
        "Strong on solving linear equations; the quadratic formula needs work."
    )
