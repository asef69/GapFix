"""Thin Gemini client.

Gemini only phrases explanations and hints from passages we already retrieved.
It never decides answers, scores, page numbers or citations. Every caller must
handle `LLMUnavailable` with a non-LLM fallback so the demo never depends on it.
"""

from __future__ import annotations

import logging
from typing import Protocol

from app.core.config import get_settings

log = logging.getLogger("gapfix.llm")


class LLMUnavailable(Exception):
    """Gemini is not configured, timed out, or returned nothing usable."""


class TextGenerator(Protocol):
    model_name: str

    def generate(self, system: str, user: str, *, max_output_tokens: int = 2048) -> str: ...


class GeminiClient:
    def __init__(self, api_key: str, model: str, timeout_s: float, attempts: int = 2) -> None:
        from google import genai
        from google.genai import types

        self._types = types
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(timeout_s * 1000)),
        )
        self.model_name = model
        self._attempts = attempts

    def generate(self, system: str, user: str, *, max_output_tokens: int = 2048) -> str:
        config = self._types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.2,
            max_output_tokens=max_output_tokens,
        )
        last_error: Exception | None = None
        for _ in range(self._attempts):
            try:
                response = self._client.models.generate_content(
                    model=self.model_name, contents=user, config=config
                )
                text = (response.text or "").strip()
                if text:
                    return text
                last_error = LLMUnavailable("empty response")
            except Exception as exc:  # network, quota, safety block, timeout...
                last_error = exc
        log.warning("Gemini unavailable: %s", type(last_error).__name__)
        raise LLMUnavailable(str(last_error)) from last_error


class _NotConfigured:
    model_name = "none"

    def generate(self, system: str, user: str, *, max_output_tokens: int = 2048) -> str:
        raise LLMUnavailable("GEMINI_API_KEY or GEMINI_MODEL is not set")


_llm: TextGenerator | None = None


def get_llm() -> TextGenerator:
    global _llm
    if _llm is None:
        settings = get_settings()
        if settings.gemini_api_key and settings.gemini_model:
            _llm = GeminiClient(settings.gemini_api_key, settings.gemini_model, settings.gemini_timeout_s)
        else:
            _llm = _NotConfigured()
    return _llm


def set_llm(llm: TextGenerator | None) -> None:
    """Swap the generator (tests use a fake; None resets to the configured one)."""
    global _llm
    _llm = llm
