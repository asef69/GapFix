"""Demo student for the 3-minute demo (docs/PITCH.md section 9). Dibya's tables only.

Story: a student finished algebra homework (practice) with help and feels confident.
Then a REAL PROVE IT runs live; linear equations is Cleared, the quadratic formula
and completing the square are gaps; fix; retest.

Commands (run from backend/):
    uv run python scripts/seed_demo_student.py seed          practice done (default 8/9 right, 90 % sure)
    uv run python scripts/seed_demo_student.py seed --rehearse   also play PROVE IT to the story (backup)
    uv run python scripts/seed_demo_student.py cheatsheet    answers for the open questions + which to miss
    uv run python scripts/seed_demo_student.py reset         delete the demo student's sessions and results

All numbers shown in the app then come from these stored attempts (no hardcoded UI numbers).
The demo student has a FIXED id, so Asef's document seed can attach the textbook to the same student.
"""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.assessment import service as assessment  # noqa: E402
from app.assessment.models import AssessmentSession, Question  # noqa: E402
from app.core.db import session_scope  # noqa: E402
from app.core.identity import COOKIE_NAME, sign_student_id  # noqa: E402
from app.core.model_registry import import_all_models  # noqa: E402
from app.core.models import Student  # noqa: E402
from app.mastery import service as mastery  # noqa: E402
from app.mastery.config import QUESTIONS_PER_CONCEPT  # noqa: E402
from app.mastery.models import LearningGap, MasteryRecord  # noqa: E402

DEMO_STUDENT_ID = uuid.UUID("00000000-0000-4000-8000-00000000de30")
DEMO_CONCEPTS = ["linear_equations", "quadratic_formula", "completing_square"]
# PROVE IT story: how many of each concept's questions to get right.
PROVE_PLAN = {"linear_equations": 5, "quadratic_formula": 2, "completing_square": 1}
WRONG = {"number": "123456", "root_set": "123456", "pair": "(123456, 1)"}
FRONTEND = "http://localhost:3000"


# ---------------------------------------------------------------------------
# Building blocks (also used by tests)
# ---------------------------------------------------------------------------


def ensure_student(db: Session, student_id: uuid.UUID = DEMO_STUDENT_ID) -> Student:
    student = db.get(Student, student_id)
    if student is None:
        student = Student(id=student_id)
        db.add(student)
        db.commit()
    return student


def latest_session(db: Session, student_id: uuid.UUID = DEMO_STUDENT_ID) -> AssessmentSession | None:
    return db.scalar(
        select(AssessmentSession)
        .where(AssessmentSession.student_id == student_id, AssessmentSession.phase != "retest")
        .order_by(AssessmentSession.started_at.desc())
    )


def _answer(db: Session, student_id: uuid.UUID, q: Question, right: bool, confidence: int) -> None:
    assessment.set_confidence(db, student_id, str(q.id), confidence)
    assessment.submit_answer(db, student_id, str(q.id), q.correct_answer if right else WRONG[q.question_type])


def should_get_right(questions: list[Question], q: Question, plan: dict[str, int]) -> bool:
    """Get the HARDEST `plan[concept]` questions right, so the misses are the basic ones
    (the gap then reads as a concept gap, which matches the story)."""
    same = [x for x in questions if x.concept_id == q.concept_id]
    keep = plan.get(q.concept_id, len(same))
    return same.index(q) >= len(same) - keep


def seed(
    db: Session,
    student_id: uuid.UUID = DEMO_STUDENT_ID,
    practice_correct: int = 8,
    confidence: int = 90,
    rehearse: bool = False,
) -> AssessmentSession:
    ensure_student(db, student_id)
    session = assessment.create_session(db, student_id, DEMO_CONCEPTS)
    assessment.start_phase(db, student_id, str(session.id), "practice")
    practice = assessment.phase_questions(db, session.id, "practice")
    # Miss the last (practice_total - practice_correct) questions.
    for i, q in enumerate(practice):
        _answer(db, student_id, q, right=i < practice_correct, confidence=confidence)

    if rehearse:
        assessment.start_phase(db, student_id, str(session.id), "prove")
        prove = assessment.phase_questions(db, session.id, "prove")
        for q in prove:
            _answer(db, student_id, q, right=should_get_right(prove, q, PROVE_PLAN), confidence=confidence)
        mastery.complete_prove(db, student_id, str(session.id))
    return session


def reset(db: Session, student_id: uuid.UUID = DEMO_STUDENT_ID) -> int:
    """Delete the demo student's sessions and everything that hangs off them. Keeps the student row
    (and so Asef's documents)."""
    sessions = list(db.scalars(select(AssessmentSession.id).where(AssessmentSession.student_id == student_id)))
    db.execute(delete(MasteryRecord).where(MasteryRecord.student_id == student_id))
    db.execute(delete(LearningGap).where(LearningGap.student_id == student_id))
    db.execute(delete(AssessmentSession).where(AssessmentSession.student_id == student_id))
    db.commit()
    return len(sessions)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_login() -> None:
    print("\nMake your browser the demo student (once per browser):")
    print(f"  1. Open {FRONTEND} and press F12 -> Application -> Cookies -> {FRONTEND}")
    print(f"  2. Set (or add) the cookie  {COOKIE_NAME}  to:")
    print(f"       {sign_student_id(DEMO_STUDENT_ID)}")
    print("     (The value is signed with APP_SECRET; re-run this after changing APP_SECRET.)")


def cmd_seed(args) -> None:
    with session_scope() as db:
        s = seed(db, practice_correct=args.practice_correct, confidence=args.confidence, rehearse=args.rehearse)
        total = QUESTIONS_PER_CONCEPT["practice"] * len(DEMO_CONCEPTS)
        print(f"Demo session {s.id}")
        print(f"  practice: {args.practice_correct}/{total} right, {args.confidence}% sure")
        if args.rehearse:
            r = mastery.results(db, DEMO_STUDENT_ID, str(s.id))
            print(f"  PROVE IT: {r.overall.correct}/{r.overall.attempted} = {r.overall.score:.0f}%, "
                  f"{r.overall.confidence:.0f}% sure")
            for c in r.concepts:
                print(f"    {c.name}: {c.result.stats.score:.0f}% -> {c.result.level}"
                      + (f"   fix: {FRONTEND}/fix/{c.gap.id}" if c.gap else ""))
            print(f"  Results: {FRONTEND}/session/{s.id}/results")
        else:
            print(f"  Live demo starts at: {FRONTEND}/session/{s.id}/prove")
            print("  During PROVE IT, run 'cheatsheet' to see which answers to give.")
    _print_login()


def cmd_cheatsheet(_args) -> None:
    with session_scope() as db:
        s = latest_session(db)
        if s is None:
            sys.exit("No demo session. Run 'seed' first.")
        if s.phase not in ("prove", "practice", "warmup"):
            sys.exit(f"The demo session is in '{s.phase}'.")
        questions = assessment.phase_questions(db, s.id, s.phase)
        done = assessment.answered_ids(db, [q.id for q in questions])
        print(f"Session {s.id}, phase {s.phase}. Story: " +
              ", ".join(f"{c} {k}/{QUESTIONS_PER_CONCEPT['prove']}" for c, k in PROVE_PLAN.items()))
        for i, q in enumerate(questions, 1):
            plan = "RIGHT" if s.phase != "prove" or should_get_right(questions, q, PROVE_PLAN) else "MISS "
            mark = "done" if q.id in done else plan
            print(f"{i:>2}. [{mark}] {q.concept_id:<18} answer: {q.correct_answer:<14} {q.prompt.splitlines()[0][:70]}")


def cmd_reset(_args) -> None:
    with session_scope() as db:
        n = reset(db)
    print(f"Deleted {n} demo session(s) and their results. The demo student (and its documents) remain.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("seed", help="create the demo session with practice done")
    p.add_argument("--practice-correct", type=int, default=8)
    p.add_argument("--confidence", type=int, default=90)
    p.add_argument("--rehearse", action="store_true", help="also complete PROVE IT to the story")
    p.set_defaults(func=cmd_seed)
    sub.add_parser("cheatsheet", help="show answers for the open questions").set_defaults(func=cmd_cheatsheet)
    sub.add_parser("reset", help="delete the demo student's sessions").set_defaults(func=cmd_reset)
    args = parser.parse_args()

    import_all_models()
    try:
        args.func(args)
    except OperationalError as exc:
        sys.exit(f"Database not ready ({exc.orig}). Run:  uv run alembic upgrade head")


if __name__ == "__main__":
    main()
