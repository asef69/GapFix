"""The demo seed produces the pitch story from real stored attempts."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "seed_demo_student.py"


@pytest.fixture
def demo():
    spec = importlib.util.spec_from_file_location("seed_demo_student", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_seed_practice_only(demo, db):
    s = demo.seed(db)
    assert s.phase == "practice" and s.concept_ids == demo.DEMO_CONCEPTS
    r = demo.assessment.progress(db, s)
    assert r["practice"] == {"answered": 9, "total": 9}
    assert "prove" not in r  # PROVE IT happens live


def test_rehearsal_tells_the_story(demo, db):
    s = demo.seed(db, rehearse=True)
    r = demo.mastery.results(db, demo.DEMO_STUDENT_ID, str(s.id))
    levels = {c.result.concept_id: c.result.level for c in r.concepts}
    assert levels == {
        "linear_equations": "cleared",
        "quadratic_formula": "learning_gap",
        "completing_square": "learning_gap",
    }
    assert (r.overall.correct, r.overall.attempted) == (8, 15)
    assert r.overall.confidence == 90.0
    assert (r.practice.correct, r.practice.attempted) == (8, 9)
    gap_types = {c.result.gap_type for c in r.concepts if c.gap}
    assert gap_types == {"concept"}


def test_reset_keeps_the_student(demo, db):
    demo.seed(db, rehearse=True)
    assert demo.reset(db) == 1
    assert demo.latest_session(db) is None
    assert db.get(demo.Student, demo.DEMO_STUDENT_ID) is not None
    demo.seed(db)  # can seed again after a reset
