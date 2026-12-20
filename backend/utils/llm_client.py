# backend/utils/llm_client.py
# ─────────────────────────────────────────────────────────────
# Self-contained Claude API wrapper for the job-search-assistant
# slice. Model name and API key come from backend/config.py
# (CLAUDE_MODEL / ANTHROPIC_API_KEY env vars) — never hard-coded here.
#
# Public interface: call_llm(prompt: str) -> dict
# ─────────────────────────────────────────────────────────────

from __future__ import annotations

import json
import re

import anthropic

from backend.config import settings

_MAX_TOKENS = 2048

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        api_key = settings.ANTHROPIC_API_KEY
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set (env var or backend/.env). "
                "Set it before starting the backend."
            )
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def _strip_code_fences(text: str) -> str:
    text = re.sub(r"^```(?:json)?", "", text.strip(), flags=re.MULTILINE)
    text = re.sub(r"```$", "", text.strip(), flags=re.MULTILINE)
    return text.strip()


def _extract_json(text: str) -> dict:
    """Best-effort parse of a JSON object out of an LLM text response."""
    cleaned = _strip_code_fences(text)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else {"result": parsed}
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return {"raw_text": text}


def call_llm(prompt: str, system: str = "", max_tokens: int = _MAX_TOKENS) -> dict:
    """
    Send `prompt` to Claude and return a dict.

    If the model's response is valid JSON (or JSON embedded in the
    response), that parsed object is returned. Otherwise a dict of
    the form {"raw_text": "..."} is returned so callers never have
    to handle a bare string.
    """
    client = _get_client()

    kwargs: dict = {
        "model": settings.CLAUDE_MODEL,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)
    # Filter on type: thinking blocks precede text on current models, and
    # anthropic 0.28 parses them as TextBlock(text=None).
    text = "".join(
        block.text for block in response.content
        if getattr(block, "type", None) == "text" and isinstance(block.text, str)
    ).strip()

    if not text:
        return {"raw_text": ""}

    return _extract_json(text)
