"""Configurable assessment and mastery rules (product heuristics, not scientific claims).

Change numbers here only; nothing else hardcodes them.
"""

from __future__ import annotations

# Questions per concept in each phase. With 5 in PROVE IT and retest, a concept
# score can be 0/20/40/60/80/100 %, so all three mastery levels are reachable.
QUESTIONS_PER_CONCEPT: dict[str, int] = {
    "warmup": 1,
    "practice": 3,
    "prove": 5,
    "retest": 5,
}

# Mastery thresholds (percent). User-facing label for >= CLEARED_MIN is "Cleared".
CLEARED_MIN = 80
NEEDS_REINFORCEMENT_MIN = 60

# Confidence scale shown in the UI (percent). The API accepts any integer 0-100.
CONFIDENCE_MIN = 0
CONFIDENCE_MAX = 100
CONFIDENCE_SCALE = (20, 40, 60, 80, 100)
