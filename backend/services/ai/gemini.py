# backend/services/ai/gemini.py
# ─────────────────────────────────────────────────────────────
# Google Gemini client — FREE tier AI.
# Uses gemini-1.5-flash: fast, free, 1500 req/day.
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

    async def score_ats(self, raw_text: str) -> dict:
        prompt = f"""
You are an ATS expert. Score this résumé 0-100.
Return ONLY valid JSON:
{{
  "overall_score": 0, "grade": "A|B|C|D|F",
  "breakdown": {{
    "contact_info":        {{"score":0,"max":10,"notes":""}},
    "summary":             {{"score":0,"max":10,"notes":""}},
    "experience_quality":  {{"score":0,"max":25,"notes":""}},
    "skills_section":      {{"score":0,"max":20,"notes":""}},
    "education":           {{"score":0,"max":10,"notes":""}},
    "quantified_results":  {{"score":0,"max":15,"notes":""}},
    "formatting_ats_safe": {{"score":0,"max":10,"notes":""}}
  }},
  "strengths": [], "weaknesses": [], "quick_wins": []
}}

RÉSUMÉ:
{raw_text[:12000]}"""
        result = await self.call_json(prompt)
        return result if isinstance(result, dict) else {"overall_score": 0, "grade": "F", "breakdown": {}, "strengths": [], "weaknesses": [], "quick_wins": []}

    async def rewrite_resume(self, raw_text: str) -> AsyncGenerator[str, None]:
        """Streaming rewrite for real-time UI updates."""
        prompt = f"""
You are an elite résumé writer. Rewrite this résumé for maximum ATS compatibility and impact.
- Strong action verbs (Led, Built, Increased, Reduced)
- Quantify achievements wherever possible
- Plain text only — no tables, columns, or graphics
- Clear section headers in ALL CAPS
Return ONLY the rewritten résumé.

RÉSUMÉ:
{raw_text[:12000]}"""
        async for chunk in self.stream(prompt):
            yield chunk

    async def score_job_vs_resume(self, resume_text: str, job: dict) -> dict:
        prompt = f"""
Score how well this résumé matches this job. Be strict — 90+ means genuinely strong match.
Return ONLY valid JSON:
{{
  "overall_score": 0,
  "breakdown": {{
    "keyword_match":          {{"score":0,"max":30,"matched":[],"missing":[]}},
    "title_alignment":        {{"score":0,"max":20,"notes":""}},
    "experience_years":       {{"score":0,"max":20,"notes":""}},
    "responsibility_overlap": {{"score":0,"max":20,"notes":""}},
    "education_certs":        {{"score":0,"max":10,"notes":""}}
  }},
  "summary":"", "recommendation":""
}}

RÉSUMÉ:
{resume_text[:6000]}

JOB:
Title: {job.get("title","")}
Company: {job.get("company","")}
Description: {job.get("description","")[:4000]}"""
        result = await self.call_json(prompt, max_tokens=800)
        return result if isinstance(result, dict) else {"overall_score": 0, "breakdown": {}}
