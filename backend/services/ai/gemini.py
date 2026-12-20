# backend/services/ai/gemini.py
# ─────────────────────────────────────────────────────────────
# Google Gemini client — FREE tier AI.
# Model comes from settings.GEMINI_MODEL (see config.py).
# Supports both regular responses and streaming.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import json
import re
from typing import AsyncGenerator

import google.generativeai as genai

from config import settings


class GeminiClient:
    """Wraps Google Gemini API for all AI operations."""

    def __init__(self, api_key: str | None = None):
        key = api_key or settings.GEMINI_API_KEY
        if not key:
            raise ValueError(
                "Gemini API key not configured. "
                "Add GEMINI_API_KEY to your environment variables."
            )
        genai.configure(api_key=key)
        self._model_name = settings.GEMINI_MODEL
        self.provider    = "gemini"
        self.model_label = f"Gemini ({self._model_name})"

    def _model(self):
        return genai.GenerativeModel(self._model_name)

    # ── Core call ─────────────────────────────────────────────

    async def call(self, prompt: str, max_tokens: int = 4096) -> str:
        """Async call — returns full response as string."""
        import asyncio
        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._model().generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=max_tokens,
                    temperature=0.3,
                ),
            ),
        )
        return response.text.strip()

    async def stream(self, prompt: str, max_tokens: int = 4096) -> AsyncGenerator[str, None]:
        """Async generator — yields chunks for streaming responses."""
        import asyncio
        loop = asyncio.get_running_loop()

        def _sync_stream():
            return self._model().generate_content(
                prompt,
                stream=True,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=max_tokens,
                    temperature=0.3,
                ),
            )

        response = await loop.run_in_executor(None, _sync_stream)
        for chunk in response:
            if chunk.text:
                yield chunk.text

    # ── JSON helpers ──────────────────────────────────────────

    def _clean_json(self, text: str) -> str:
        text = re.sub(r"^```(?:json)?", "", text, flags=re.MULTILINE).strip()
        text = re.sub(r"```$", "", text, flags=re.MULTILINE).strip()
        return text

    async def call_json(self, prompt: str, max_tokens: int = 4096) -> dict | list:
        """Call and parse JSON response."""
        raw = await self.call(prompt + "\n\nReturn ONLY valid JSON — no markdown, no commentary.", max_tokens)
        raw = self._clean_json(raw)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Try to extract JSON from the response
            match = re.search(r"[\[{].*[\]}]", raw, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except Exception:
                    pass
            return {}

    # ── Resume operations ─────────────────────────────────────

    async def parse_resume(self, raw_text: str) -> dict:
        prompt = f"""
You are an expert résumé parser. Extract every detail and return ONLY valid JSON:
{{
  "contact": {{"name":"","email":"","phone":"","location":"","linkedin":"","github":""}},
  "summary": "",
  "experience": [{{"title":"","company":"","location":"","start_date":"","end_date":"","is_current":false,"bullets":[]}}],
  "education": [{{"degree":"","field":"","institution":"","graduation_year":"","gpa":""}}],
  "skills": {{"technical":[],"soft":[],"tools":[],"certifications":[],"languages":[]}},
  "projects": [{{"name":"","description":"","technologies":[],"url":""}}],
  "awards": [], "publications": [], "volunteer": []
}}

RÉSUMÉ:
{raw_text[:12000]}"""
        result = await self.call_json(prompt)
        return result if isinstance(result, dict) else {}

    # ── Structured JSON calls (match rerank, checked tailoring) ─

    async def complete_json(self, prompt: str, system: str) -> dict | list:
        """One JSON-returning call; used by matching/ and tailoring/ pipelines."""
        return await self.call_json(f"{system}\n\n{prompt}", max_tokens=8192)
