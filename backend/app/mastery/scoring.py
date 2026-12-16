"""Deterministic scoring: per-concept score, confidence gap, mastery level, gap type.

Pure functions, no database. Thresholds come from mastery/config.py.

    score          = correct / attempted × 100
    confidence     = mean confidence on those questions
    confidence_gap = confidence − score            (points; positive = overconfident)
    level          = ≥ 80 cleared · 60–79 needs_reinforcement · < 60 learning_gap
    gap_type       = missed a difficulty-1 question                 -> "concept"
                     all difficulty 1 right, missed a difficulty 2   -> "procedure"
                     difficulty 1–2 right, missed difficulty 3       -> "transfer"
                     otherwise (can't tell from the questions asked) -> "concept_level"
                     cleared                                         -> None
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.mastery.config import CLEARED_MIN, NEEDS_REINFORCEMENT_MIN

LEVELS = ("cleared", "needs_reinforcement", "learning_gap")


@dataclass(frozen=True)
class ScoredAttempt:
    concept_id: str
    difficulty: int
    is_correct: bool
    confidence: int


@dataclass(frozen=True)
class Stats:
    attempted: int
    correct: int
    score: float  # 0–100
    confidence: float  # 0–100
    confidence_gap: float  # points


@dataclass(frozen=True)
class ConceptResult:
    concept_id: str
    stats: Stats
    level: str
    gap_type: str | None


def _round(x: float) -> float:
    return round(x, 1)


def stats(attempts: Iterable[ScoredAttempt]) -> Stats:
    items = list(attempts)
    if not items:
        return Stats(0, 0, 0.0, 0.0, 0.0)
    correct = sum(a.is_correct for a in items)
    score = 100 * correct / len(items)
    confidence = sum(a.confidence for a in items) / len(items)
    return Stats(len(items), correct, _round(score), _round(confidence), _round(confidence - score))


def level_for(score: float) -> str:
    if score >= CLEARED_MIN:
        return "cleared"
    if score >= NEEDS_REINFORCEMENT_MIN:
        return "needs_reinforcement"
    return "learning_gap"


def gap_type_for(attempts: Iterable[ScoredAttempt], level: str) -> str | None:
    if level == "cleared":
        return None
    by_diff: dict[int, list[bool]] = {}
    for a in attempts:
        by_diff.setdefault(a.difficulty, []).append(a.is_correct)

    def all_right(d: int) -> bool:
        return d in by_diff and all(by_diff[d])

    def missed(d: int) -> bool:
        return d in by_diff and not all(by_diff[d])

    if missed(1):
        return "concept"
    if all_right(1) and missed(2):
        return "procedure"
    if all_right(1) and all_right(2) and missed(3):
        return "transfer"
    return "concept_level"


def score_concept(concept_id: str, attempts: Iterable[ScoredAttempt]) -> ConceptResult:
    items = [a for a in attempts if a.concept_id == concept_id]
    s = stats(items)
    level = level_for(s.score)
    return ConceptResult(concept_id, s, level, gap_type_for(items, level))


GAP_TYPE_TEXT = {
    "concept": "The basic idea needs work: some first-step questions were missed.",
    "procedure": "The basics are there; the multi-step method needs practice.",
    "transfer": "The method works on plain equations; applying it to word problems needs practice.",
    "concept_level": "This topic needs more work overall.",
}


def _join(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def _mid_sentence(name: str) -> str:
    return name[:1].lower() + name[1:]


def summary_text(results: list[ConceptResult], names: dict[str, str]) -> str:
    """Deterministic one-line summary, e.g. 'Strong on linear equations; completing the square needs work.'"""
    cleared = [_mid_sentence(names[r.concept_id]) for r in results if r.level == "cleared"]
    gaps = [_mid_sentence(names[r.concept_id]) for r in results if r.level != "cleared"]
    if not gaps:
        text = f"Cleared: {_join(cleared)}. Nice work."
    elif not cleared:
        text = f"{_join(gaps)} {'needs' if len(gaps) == 1 else 'need'} work."
    else:
        text = f"Strong on {_join(cleared)}; {_join(gaps)} {'needs' if len(gaps) == 1 else 'need'} work."
    return text[:1].upper() + text[1:]
