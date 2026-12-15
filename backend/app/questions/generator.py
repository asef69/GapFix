"""Seeded, validated, non-repeating question generation.

Pipeline per question (docs/dibya_work.md section 2.3):

    template -> rng(seed) -> params -> is_valid? -> SymPy answer -> prompt -> checks:
      * answer exact (Rational), unambiguous, not huge; independent verify() passes
      * fingerprint (template_id + canonical params) not seen before by this student
      * answer differs from every earlier answer this student saw for the concept

Seed = sha256(student_id, session_id, slot), so the same slot always gives the
same question (reproducible demo, safe retries).
"""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Iterable
from dataclasses import dataclass, field

from app.concepts.concepts import is_valid_concept_id
from app.questions.answers import Answer
from app.questions.base import (
    PHASES,
    FnTemplate,
    InvalidQuestion,
    get_template,
    templates_for,
)

MAX_ATTEMPTS = 200
MAX_DENOMINATOR = 100
MAX_ABS_VALUE = 10_000
MAX_ROOTS = 2


class GenerationError(RuntimeError):
    """No fresh, valid question could be produced for the request."""


@dataclass(frozen=True)
class GeneratedQuestion:
    concept_id: str
    template_id: str
    difficulty: int
    question_type: str
    params: dict
    prompt: str
    correct_answer: str  # Answer.display(); parse back with Answer.from_stored()
    fingerprint: str
    validation_status: str = field(default="valid")


# ---------------------------------------------------------------------------
# Seeds and fingerprints
# ---------------------------------------------------------------------------


def make_seed(student_id: str, session_id: str, slot: int | str) -> int:
    digest = hashlib.sha256(f"{student_id}|{session_id}|{slot}".encode()).hexdigest()
    return int(digest[:16], 16)


def canonical_params(params: dict) -> str:
    return json.dumps(params, sort_keys=True, separators=(",", ":"))


def fingerprint(template_id: str, params: dict) -> str:
    digest = hashlib.sha256(canonical_params(params).encode()).hexdigest()[:16]
    return f"{template_id}:{digest}"


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _check_value(v) -> None:
    if not getattr(v, "is_Rational", False):
        raise InvalidQuestion(f"answer {v} is not an exact rational number")
    if v.q > MAX_DENOMINATOR or abs(v.p) > MAX_ABS_VALUE * v.q:
        raise InvalidQuestion(f"answer {v} is too large or has a huge denominator")


def validate(template: FnTemplate, params: dict, answer: Answer, prompt: str) -> None:
    """Raise InvalidQuestion if the question must not be shown."""
    if not is_valid_concept_id(template.concept_id):
        raise InvalidQuestion("unknown concept")
    if answer.kind != template.question_type:
        raise InvalidQuestion("answer type doesn't match the template")
    values = answer.values()
    for v in values:
        _check_value(v)
    if answer.kind == "root_set":
        if not 1 <= len(values) <= MAX_ROOTS:
            raise InvalidQuestion("unexpected number of roots")
        if len(values) == 1 and not template.allows_repeated_root:
            raise InvalidQuestion("repeated root in a template that expects two")
    if not prompt.strip():
        raise InvalidQuestion("empty prompt")
    if not template.verify(params, answer):
        raise InvalidQuestion("answer failed the substitution check")
    # The stored text must round-trip to the same answer.
    if Answer.from_stored(answer.kind, answer.display()) != answer:
        raise InvalidQuestion("answer does not round-trip through its stored form")


def build_question(template: FnTemplate, rng: random.Random) -> GeneratedQuestion:
    """One attempt: generate params and run every check. Raises InvalidQuestion."""
    params = template.generate(rng)
    if not template.is_valid(params):
        raise InvalidQuestion("params rejected by template")
    answer = template.answer(params)
    prompt = template.prompt(params)
    validate(template, params, answer, prompt)
    return GeneratedQuestion(
        concept_id=template.concept_id,
        template_id=template.template_id,
        difficulty=template.difficulty,
        question_type=template.question_type,
        params=params,
        prompt=prompt,
        correct_answer=answer.display(),
        fingerprint=fingerprint(template.template_id, params),
    )


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------


def difficulty_plan(concept_id: str, phase: str, n: int) -> list[int]:
    """Difficulties for n questions in a phase, easiest first.

    warm-up: all 1 · practice: alternating 1, 2 · prove/retest: cycle 1, 2, 3
    (3 only if the concept has a difficulty-3 template). A difficulty with no
    template falls back to the nearest one that exists.
    """
    if phase not in PHASES:
        raise ValueError(f"unknown phase {phase!r}")
    if phase == "warmup":
        wanted = [1] * n
    elif phase == "practice":
        wanted = [1 if i % 2 == 0 else 2 for i in range(n)]
    else:
        base = [1, 2, 3] if templates_for(concept_id, phase, 3) else [1, 2]
        wanted = sorted(base[i % len(base)] for i in range(n))

    available = {t.difficulty for t in templates_for(concept_id, phase)}
    if not available:
        raise GenerationError(f"no templates for {concept_id} in phase {phase}")
    return [min(available, key=lambda d: (abs(d - w), -d)) for w in wanted]


def generate_question(
    *,
    concept_id: str,
    phase: str,
    difficulty: int,
    student_id: str,
    session_id: str,
    slot: int | str,
    seen_fingerprints: Iterable[str] = (),
    seen_answers: Iterable[str] = (),
) -> GeneratedQuestion:
    """A fresh, validated question for one slot. Deterministic for the same inputs."""
    candidates = sorted(templates_for(concept_id, phase, difficulty), key=lambda t: t.template_id)
    if not candidates:
        raise GenerationError(f"no templates for {concept_id}, phase {phase}, difficulty {difficulty}")

    seen_fp, seen_ans = set(seen_fingerprints), set(seen_answers)
    seed = make_seed(student_id, session_id, slot)
    for attempt in range(MAX_ATTEMPTS):
        rng = random.Random(f"{seed}:{attempt}")
        template = rng.choice(candidates)
        try:
            q = build_question(template, rng)
        except InvalidQuestion:
            continue
        if q.fingerprint in seen_fp or q.correct_answer in seen_ans:
            continue
        return q
    raise GenerationError(
        f"could not make a fresh question for {concept_id}/{phase}/d{difficulty} "
        f"after {MAX_ATTEMPTS} attempts"
    )


def steps_for(template_id: str, params: dict) -> list[str]:
    """Worked solution steps from the deterministic solver (used by C6)."""
    return get_template(template_id).steps(params)
