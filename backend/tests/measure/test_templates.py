"""Every template, 1,000 seeds: valid, exact, verified by substitution, checkable."""

import random
from collections import defaultdict

import pytest

from app.concepts.concepts import CONCEPT_IDS
from app.questions.answers import Answer, check_answer
from app.questions.base import PRACTICE_PHASES, PROVE_PHASES, all_templates, templates_for
from app.questions.generator import build_question

SEEDS = 1000
TEMPLATES = sorted(all_templates(), key=lambda t: t.template_id)


def _run(template, seed):
    return build_question(template, random.Random(f"test:{template.template_id}:{seed}"))


# ---------------------------------------------------------------------------
# Registry shape
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_each_concept_has_two_templates_at_difficulty_1_and_2(concept_id):
    for d in (1, 2):
        ids = {t.template_id for t in all_templates() if t.concept_id == concept_id and t.difficulty == d}
        assert len(ids) >= 2, f"{concept_id} has {len(ids)} templates at difficulty {d}"


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_practice_and_prove_use_different_templates(concept_id):
    practice = {t.template_id for p in PRACTICE_PHASES for t in templates_for(concept_id, p)}
    prove = {t.template_id for p in PROVE_PHASES for t in templates_for(concept_id, p)}
    assert practice and prove
    assert practice.isdisjoint(prove)


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_every_phase_has_a_template(concept_id):
    for phase in ("warmup", "practice", "prove", "retest"):
        assert templates_for(concept_id, phase), f"{concept_id} has nothing for {phase}"
    assert templates_for(concept_id, "warmup", 1), "warm-up needs difficulty 1"
    for phase in ("prove", "retest"):
        assert templates_for(concept_id, phase, 1) and templates_for(concept_id, phase, 2)


@pytest.mark.parametrize("concept_id", ["quadratic_formula", "completing_square"])
def test_demo_gap_concepts_have_a_word_problem(concept_id):
    assert templates_for(concept_id, "prove", 3)


# ---------------------------------------------------------------------------
# 1,000 seeds per template
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.template_id)
def test_template_1000_seeds(template):
    for seed in range(SEEDS):
        q = _run(template, seed)  # raises InvalidQuestion if any check fails
        # The question carries everything the database needs.
        assert q.concept_id == template.concept_id
        assert q.template_id == template.template_id
        assert q.difficulty in (1, 2, 3)
        assert q.question_type == template.question_type
        assert q.params and q.prompt.strip() and q.correct_answer
        # Exact answer that round-trips and verifies by substitution.
        ans = Answer.from_stored(q.question_type, q.correct_answer)
        assert all(v.is_Rational for v in ans.values())
        assert template.verify(q.params, ans)
        # A student who types the stored answer is marked correct.
        assert check_answer(q.question_type, q.correct_answer, q.correct_answer)
        # Worked solution exists (contract C6).
        steps = template.steps(q.params)
        assert steps and all(isinstance(s, str) and s.strip() for s in steps)


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.template_id)
def test_template_has_enough_variety(template):
    """Enough distinct questions so fresh ones never run out in a session."""
    fingerprints = {_run(template, seed).fingerprint for seed in range(200)}
    assert len(fingerprints) >= 40, f"only {len(fingerprints)} distinct questions in 200 seeds"


# ---------------------------------------------------------------------------
# Edge cases are actually generated
# ---------------------------------------------------------------------------


def _collect(concept_id, seeds=200):
    """Observed answers and params across every template of a concept."""
    values, params = [], defaultdict(list)
    sizes = set()
    for t in TEMPLATES:
        if t.concept_id != concept_id:
            continue
        for seed in range(seeds):
            q = _run(t, seed)
            ans = Answer.from_stored(q.question_type, q.correct_answer)
            values.extend(ans.values())
            if ans.kind == "root_set":
                sizes.add(len(ans.values()))
            for k, v in q.params.items():
                params[k].append(v)
    return values, params, sizes


@pytest.mark.parametrize("concept_id", CONCEPT_IDS)
def test_negative_answers_occur(concept_id):
    values, _, _ = _collect(concept_id)
    assert any(v < 0 for v in values)


@pytest.mark.parametrize("concept_id", ["linear_equations", "systems_of_equations", "factoring"])
def test_zero_answers_occur(concept_id):
    values, _, _ = _collect(concept_id)
    assert any(v == 0 for v in values)


@pytest.mark.parametrize("concept_id", ["factoring", "quadratic_formula"])
def test_fraction_answers_occur(concept_id):
    values, _, _ = _collect(concept_id)
    assert any(v.q != 1 for v in values)


def test_repeated_roots_occur_only_where_wanted():
    for t in TEMPLATES:
        if t.question_type != "root_set":
            continue
        sizes = {len(Answer.from_stored("root_set", _run(t, s).correct_answer).values()) for s in range(200)}
        if t.allows_repeated_root:
            assert 1 in sizes, f"{t.template_id} never produced its repeated-root case"
        else:
            assert sizes == {2}, f"{t.template_id} produced a repeated root"


@pytest.mark.parametrize("concept_id", ["factoring", "quadratic_formula"])
def test_leading_coefficient_one_and_not_one_occur(concept_id):
    _, params, _ = _collect(concept_id)
    leading = set(params["a"])
    assert 1 in leading
    assert any(a != 1 for a in leading)


def test_count_solutions_covers_all_three_cases():
    t = next(t for t in TEMPLATES if t.template_id == "qf_count_solutions")
    answers = {_run(t, s).correct_answer for s in range(300)}
    assert answers == {"0", "1", "2"}
