"""Pilot report: anonymous, demo student excluded, numbers from stored attempts."""

from __future__ import annotations

import importlib.util
import sys
import uuid
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look the module up here
    spec.loader.exec_module(module)
    return module


def test_report_rows_and_privacy(db):
    seed = _load("seed_demo_student")
    report = _load("pilot_report")

    seed.seed(db, rehearse=True)  # the demo student: must be excluded
    alice = uuid.uuid4()
    s = seed.seed(db, student_id=alice, practice_correct=9, confidence=80, rehearse=True)

    # Alice retests her completing-the-square gap and gets everything right.
    gap = next(g for g in db.scalars(seed.select(seed.LearningGap).where(seed.LearningGap.session_id == s.id))
               if g.concept_id == "completing_square")
    _, retest = seed.mastery.start_retest(db, alice, str(gap.id))
    for q in seed.assessment.phase_questions(db, retest.session_id, "retest"):
        seed._answer(db, alice, q, right=True, confidence=80)
    seed.mastery.complete_retest(db, alice, str(retest.session_id))

    rows = report.collect(db)
    assert len(rows) == 1  # demo student excluded
    r = rows[0]
    assert (r.practice_score, r.practice_confidence) == (100.0, 80.0)
    assert (r.prove_score, r.prove_confidence, r.confidence_gap) == (53.3, 80.0, 26.7)
    assert (r.gaps, r.retested, r.retest_before, r.retest_after, r.improvement) == (2, 1, 20.0, 100.0, 80.0)

    text = report.markdown(rows)
    assert "| P1 |" in text and "20% → 100%" in text and "| **Median** |" in text
    assert str(alice) not in text and "Preliminary prototype study" in text


def test_empty_report(db):
    assert "No finished PROVE IT checks yet" in _load("pilot_report").markdown([])
