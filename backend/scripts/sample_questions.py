"""Print sample questions per template for hand review.

Usage (from backend/):
    uv run python scripts/sample_questions.py                 # 5 per template
    uv run python scripts/sample_questions.py -n 3 --steps    # with worked solutions
    uv run python scripts/sample_questions.py --concept factoring
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.questions.base import InvalidQuestion, all_templates  # noqa: E402
from app.questions.generator import build_question  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-n", type=int, default=5, help="questions per template (default 5)")
    parser.add_argument("--concept", help="only this concept_id")
    parser.add_argument("--steps", action="store_true", help="also print worked solution steps")
    parser.add_argument("--seed", type=int, default=2026, help="base seed (default 2026)")
    args = parser.parse_args()

    templates = sorted(all_templates(), key=lambda t: (t.concept_id, min(t.phases), t.difficulty, t.template_id))
    for t in templates:
        if args.concept and t.concept_id != args.concept:
            continue
        phases = "/".join(sorted(t.phases))
        print(f"\n=== {t.concept_id} · {t.template_id} · difficulty {t.difficulty} · {t.question_type} · {phases}")
        shown, attempt = 0, 0
        while shown < args.n and attempt < args.n * 20:
            rng = random.Random(f"{args.seed}:{t.template_id}:{attempt}")
            attempt += 1
            try:
                q = build_question(t, rng)
            except InvalidQuestion:
                continue
            shown += 1
            print(f"  {shown}. {q.prompt.replace(chr(10), ' | ')}")
            print(f"     answer: {q.correct_answer}")
            if args.steps:
                for s in t.steps(q.params):
                    print(f"       - {s}")


if __name__ == "__main__":
    main()
