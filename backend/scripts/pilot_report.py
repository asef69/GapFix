"""Pilot results table from real app data (docs/eval/pilot_eval.md).

For every student with a finished PROVE IT (the demo student excluded), in the order
they finished: practice score and confidence, PROVE IT score and confidence, the
confidence gap, number of gaps, and retest results. Participants are labelled P1, P2, ...
No ids, names or answers are printed.

Usage (from backend/):
    uv run python scripts/pilot_report.py                  # print markdown
    uv run python scripts/pilot_report.py --since 2026-12-16  # only sessions started on/after a date
"""

from __future__ import annotations

import argparse
import statistics
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.assessment.models import AssessmentSession  # noqa: E402
from app.core.db import session_scope  # noqa: E402
from app.core.model_registry import import_all_models  # noqa: E402
from app.mastery.models import LearningGap, Retest  # noqa: E402
from app.mastery.scoring import stats  # noqa: E402
from app.mastery.service import _scored_attempts  # noqa: E402

DEMO_STUDENT_ID = "00000000-0000-4000-8000-00000000de30"


@dataclass(frozen=True)
class Row:
    practice_score: float | None
    practice_confidence: float | None
    prove_score: float
    prove_confidence: float
    confidence_gap: float
    gaps: int
    retested: int
    retest_before: float | None  # mean PROVE IT score of the retested gaps
    retest_after: float | None  # mean latest retest score of those gaps
    improvement: float | None  # after − before (points)


def collect(db: Session, since: datetime | None = None) -> list[Row]:
    query = (
        select(AssessmentSession)
        .where(AssessmentSession.phase == "prove", AssessmentSession.completed_at.is_not(None))
        .order_by(AssessmentSession.completed_at)
    )
    first_per_student: dict = {}
    for s in db.scalars(query):
        if str(s.student_id) == DEMO_STUDENT_ID:
            continue
        if since and s.started_at.replace(tzinfo=s.started_at.tzinfo or UTC) < since:
            continue
        first_per_student.setdefault(s.student_id, s)  # each person's first finished check

    rows = []
    for s in first_per_student.values():
        practice = _scored_attempts(db, s.id, "practice")
        prove = stats(_scored_attempts(db, s.id, "prove"))
        p = stats(practice) if practice else None
        gaps = list(db.scalars(select(LearningGap).where(LearningGap.session_id == s.id)))
        pairs = []
        for g in gaps:
            last = db.scalar(
                select(Retest)
                .where(Retest.gap_id == g.id, Retest.completed_at.is_not(None))
                .order_by(Retest.completed_at.desc())
            )
            if last is not None and last.score is not None:
                pairs.append((g.initial_score, last.score))
        before = statistics.mean(b for b, _ in pairs) if pairs else None
        after = statistics.mean(a for _, a in pairs) if pairs else None
        rows.append(Row(
            practice_score=p.score if p else None,
            practice_confidence=p.confidence if p else None,
            prove_score=prove.score,
            prove_confidence=prove.confidence,
            confidence_gap=prove.confidence_gap,
            gaps=len(gaps),
            retested=len(pairs),
            retest_before=before,
            retest_after=after,
            improvement=(after - before) if pairs else None,
        ))
    return rows


def _fmt(v: float | None, suffix: str = "%") -> str:
    return "–" if v is None else f"{v:.0f}{suffix}"


def _median(values: list[float | None]) -> float | None:
    present = [v for v in values if v is not None]
    return statistics.median(present) if present else None


def markdown(rows: list[Row]) -> str:
    if not rows:
        return "No finished PROVE IT checks yet (the demo student is excluded)."
    head = ("| Participant | Practice | Practice confidence | PROVE IT | PROVE IT confidence | Confidence gap | "
            "Gaps | Retested | Before → after retest | Improvement |")
    lines = [head, "|" + "---|" * 10]
    for i, r in enumerate(rows, 1):
        retest = f"{_fmt(r.retest_before)} → {_fmt(r.retest_after)}" if r.retested else "–"
        lines.append(
            f"| P{i} | {_fmt(r.practice_score)} | {_fmt(r.practice_confidence)} | {_fmt(r.prove_score)} | "
            f"{_fmt(r.prove_confidence)} | {_fmt(r.confidence_gap, ' pts')} | {r.gaps} | {r.retested} | "
            f"{retest} | {_fmt(r.improvement, ' pts')} |"
        )
    med = {f: _median([getattr(r, f) for r in rows]) for f in Row.__dataclass_fields__}
    lines.append(
        f"| **Median** | {_fmt(med['practice_score'])} | {_fmt(med['practice_confidence'])} | "
        f"{_fmt(med['prove_score'])} | {_fmt(med['prove_confidence'])} | {_fmt(med['confidence_gap'], ' pts')} | "
        f"{_fmt(med['gaps'], '')} | {_fmt(med['retested'], '')} | – | {_fmt(med['improvement'], ' pts')} |"
    )
    lines.append("")
    lines.append(f"n = {len(rows)}. Preliminary prototype study: no significance or causal claims.")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--since", help="only sessions started on/after this date (YYYY-MM-DD)")
    args = parser.parse_args()
    since = datetime.fromisoformat(args.since).replace(tzinfo=UTC) if args.since else None
    import_all_models()
    with session_scope() as db:
        print(markdown(collect(db, since)))


if __name__ == "__main__":
    main()
