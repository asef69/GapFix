"""Question templates: the Template protocol, a function-backed implementation, the registry.

A template turns random parameters into one question with a deterministic,
exact answer (computed by SymPy) and worked-solution steps.

Phases a template can serve:
- "warmup", "practice": the homework-like variants
- "prove", "retest":    the closed-book variants (different surface form from practice)
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from app.questions.answers import QUESTION_TYPES, Answer

PHASES = ("warmup", "practice", "prove", "retest")
PRACTICE_PHASES = frozenset({"warmup", "practice"})
PRACTICE_ONLY = frozenset({"practice"})
PROVE_PHASES = frozenset({"prove", "retest"})

Params = dict


class InvalidQuestion(Exception):
    """Raised by a template when its parameters don't give a clean, unambiguous question."""


class Template(Protocol):
    template_id: str
    concept_id: str
    difficulty: int  # 1 basic procedure · 2 multi-step · 3 transfer/word problem
    question_type: str  # "number" | "root_set" | "pair"
    phases: frozenset[str]

    def generate(self, rng: random.Random) -> Params: ...
    def is_valid(self, params: Params) -> bool: ...
    def prompt(self, params: Params) -> str: ...
    def answer(self, params: Params) -> Answer: ...
    def steps(self, params: Params) -> list[str]: ...
    def verify(self, params: Params, answer: Answer) -> bool: ...


@dataclass(frozen=True)
class FnTemplate:
    """A Template built from plain functions. Params must be JSON-serialisable."""

    template_id: str
    concept_id: str
    difficulty: int
    question_type: str
    phases: frozenset[str]
    generate_fn: Callable[[random.Random], Params]
    prompt_fn: Callable[[Params], str]
    answer_fn: Callable[[Params], Answer]
    steps_fn: Callable[[Params], list[str]]
    # Independent check: substitute the answer back into the original problem.
    verify_fn: Callable[[Params, Answer], bool]
    valid_fn: Callable[[Params], bool] | None = None
    # Templates that intentionally produce a repeated root (single-element root set).
    allows_repeated_root: bool = False

    def generate(self, rng: random.Random) -> Params:
        return self.generate_fn(rng)

    def is_valid(self, params: Params) -> bool:
        return self.valid_fn(params) if self.valid_fn else True

    def prompt(self, params: Params) -> str:
        return self.prompt_fn(params)

    def answer(self, params: Params) -> Answer:
        return self.answer_fn(params)

    def steps(self, params: Params) -> list[str]:
        return self.steps_fn(params)

    def verify(self, params: Params, answer: Answer) -> bool:
        return self.verify_fn(params, answer)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

_REGISTRY: dict[str, FnTemplate] = {}
_loaded = False


def register(template: FnTemplate) -> FnTemplate:
    from app.concepts.concepts import is_valid_concept_id

    if template.template_id in _REGISTRY:
        raise ValueError(f"duplicate template_id {template.template_id!r}")
    if not is_valid_concept_id(template.concept_id):
        raise ValueError(f"unknown concept_id {template.concept_id!r}")
    if template.difficulty not in (1, 2, 3):
        raise ValueError(f"bad difficulty for {template.template_id}")
    if template.question_type not in QUESTION_TYPES:
        raise ValueError(f"bad question_type for {template.template_id}")
    if not template.phases or not template.phases <= set(PHASES):
        raise ValueError(f"bad phases for {template.template_id}")
    _REGISTRY[template.template_id] = template
    return template


def _ensure_loaded() -> None:
    global _loaded
    if not _loaded:
        import app.questions.templates  # noqa: F401  (registers on import)

        _loaded = True


def all_templates() -> list[FnTemplate]:
    _ensure_loaded()
    return list(_REGISTRY.values())


def get_template(template_id: str) -> FnTemplate:
    _ensure_loaded()
    return _REGISTRY[template_id]


def templates_for(
    concept_id: str, phase: str, difficulty: int | None = None
) -> list[FnTemplate]:
    _ensure_loaded()
    return [
        t
        for t in _REGISTRY.values()
        if t.concept_id == concept_id
        and phase in t.phases
        and (difficulty is None or t.difficulty == difficulty)
    ]
