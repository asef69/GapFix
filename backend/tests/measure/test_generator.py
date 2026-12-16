"""Seeded generation: reproducible, fresh, non-repeating, difficulty plans."""

import pytest

from app.concepts.concepts import CONCEPT_IDS
from app.questions.base import templates_for
from app.questions.generator import (
    GenerationError,
    difficulty_plan,
    fingerprint,
    generate_question,
    make_seed,
    steps_for,
)


def _gen(concept_id, phase, difficulty, slot, student="stu-1", session="ses-1", **seen):
    return generate_question(
        concept_id=concept_id,
        phase=phase,
        difficulty=difficulty,
        student_id=student,
        session_id=session,
        slot=slot,
        **seen,
    )


def test_seed_is_stable_and_input_sensitive():
    assert make_seed("a", "b", 1) == make_seed("a", "b", 1)
    assert make_seed("a", "b", 1) != make_seed("a", "b", 2)
    assert make_seed("a", "b", 1) != make_seed("a", "c", 1)


def test_fingerprint_ignores_param_order():
    assert fingerprint("t", {"a": 1, "b": 2}) == fingerprint("t", {"b": 2, "a": 1})
    assert fingerprint("t", {"a": 1}) != fingerprint("u", {"a": 1})


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_same_slot_gives_the_same_question(concept_id):
    assert _gen(concept_id, "prove", 1, slot=3) == _gen(concept_id, "prove", 1, slot=3)


def _session(concept_id, phase, n, student="stu-1", session="ses-1", seen_fp=None, seen_ans=None):
    """Generate n questions the way the assessment service will: track what was seen."""
    seen_fp = set() if seen_fp is None else seen_fp
    seen_ans = set() if seen_ans is None else seen_ans
    out = []
    for slot, d in enumerate(difficulty_plan(concept_id, phase, n)):
        q = _gen(concept_id, phase, d, slot, student, session,
                 seen_fingerprints=seen_fp, seen_answers=seen_ans)
        seen_fp.add(q.fingerprint)
        seen_ans.add(q.correct_answer)
        out.append(q)
    return out


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_twenty_questions_never_repeat(concept_id):
    qs = _session(concept_id, "prove", 20)
    assert len({q.fingerprint for q in qs}) == 20
    assert len({q.correct_answer for q in qs}) == 20


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_prove_never_repeats_practice(concept_id):
    seen_fp, seen_ans = set(), set()
    warmup = _session(concept_id, "warmup", 1, seen_fp=seen_fp, seen_ans=seen_ans)
    practice = _session(concept_id, "practice", 3, seen_fp=seen_fp, seen_ans=seen_ans)
    prove = _session(concept_id, "prove", 5, seen_fp=seen_fp, seen_ans=seen_ans)
    retest = _session(concept_id, "retest", 5, session="ses-retest", seen_fp=seen_fp, seen_ans=seen_ans)

    earlier = warmup + practice
    assert {q.fingerprint for q in prove}.isdisjoint(q.fingerprint for q in earlier)
    assert {q.correct_answer for q in prove}.isdisjoint(q.correct_answer for q in earlier)
    # Different surface form, not just different numbers.
    assert {q.template_id for q in prove}.isdisjoint(q.template_id for q in earlier)
    # Retest is fresh against everything before it.
    before_retest = earlier + prove
    assert {q.fingerprint for q in retest}.isdisjoint(q.fingerprint for q in before_retest)
    assert {q.correct_answer for q in retest}.isdisjoint(q.correct_answer for q in before_retest)


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_many_checks_never_run_out_of_fresh_questions(concept_id):
    """A student doing a PROVE IT and seven retests on one topic (8 checks, 40 questions) always
    gets fresh questions with fresh answers: the answer pools are large enough."""
    seen_fp, seen_ans = set(), set()
    for round_no in range(8):
        phase = "prove" if round_no == 0 else "retest"
        _session(concept_id, phase, 5, session=f"ses-{round_no}", seen_fp=seen_fp, seen_ans=seen_ans)
    assert len(seen_fp) == len(seen_ans) == 40


def test_different_students_get_different_questions():
    a = _session("quadratic_formula", "prove", 5, student="alice")
    b = _session("quadratic_formula", "prove", 5, student="bob")
    assert [q.fingerprint for q in a] != [q.fingerprint for q in b]


def test_difficulty_plans():
    assert difficulty_plan("quadratic_formula", "prove", 5) == [1, 1, 2, 2, 3]
    assert difficulty_plan("completing_square", "retest", 3) == [1, 2, 3]
    assert difficulty_plan("linear_equations", "prove", 5) == [1, 1, 1, 2, 2]
    assert difficulty_plan("factoring", "warmup", 2) == [1, 1]
    assert difficulty_plan("factoring", "practice", 3) == [1, 2, 1]


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
@pytest.mark.parametrize("phase", ["warmup", "practice", "prove", "retest"])
def test_plans_only_use_existing_difficulties(concept_id, phase):
    for d in difficulty_plan(concept_id, phase, 5):
        assert templates_for(concept_id, phase, d)


def test_missing_difficulty_raises():
    with pytest.raises(GenerationError):
        _gen("linear_equations", "prove", 3, slot=0)


def test_exhausted_answers_raise_instead_of_repeating():
    q = _gen("systems_of_equations", "warmup", 1, slot=0)
    # Pretend every possible answer was already seen.
    everything = {f"({x}, {y})" for x in range(-20, 21) for y in range(-20, 21)}
    with pytest.raises(GenerationError):
        _gen("systems_of_equations", "warmup", 1, slot=0, seen_answers=everything | {q.correct_answer})


def test_steps_for_returns_worked_solution():
    q = _gen("completing_square", "prove", 2, slot=0)
    steps = steps_for(q.template_id, q.params)
    assert steps and steps[-1].startswith("So x =")
