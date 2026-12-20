# backend/services/ai/claude.py
# ─────────────────────────────────────────────────────────────
# Anthropic Claude client — PREMIUM + OWN_KEY tier AI.
# Used for Mode 2 (your key) and Mode 3 (user's own key).
# Supports streaming, web search tool, and JSON responses.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import json
import re
from typing import AsyncGenerator

import anthropic

from config import settings


def _text_of(response, sep: str = "") -> str:
    """Join only the text blocks. Current Claude models return thinking
    blocks before the text; anthropic 0.28 parses those as TextBlock with
    text=None, so filter on block.type rather than taking content[0]."""
    return sep.join(
        b.text for b in response.content
        if getattr(b, "type", None) == "text" and isinstance(b.text, str)
    ).strip()


class ClaudeClient:
    """Wraps Anthropic Claude API for all AI operations."""

    def __init__(self, api_key: str | None = None):
        key = api_key or settings.ANTHROPIC_API_KEY
        if not key:
            raise ValueError("Claude API key not configured.")
        self._client  = anthropic.AsyncAnthropic(api_key=key)
        self.provider  = "claude"
        self.model     = settings.CLAUDE_MODEL
        self.model_label = f"Claude ({self.model})"

    # ── Core calls ────────────────────────────────────────────

    async def call(
        self,
        system: str,
        user: str,
        max_tokens: int = settings.CLAUDE_MAX_TOKENS,
    ) -> str:
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return _text_of(response)

    async def stream(
        self,
        system: str,
        user: str,
        max_tokens: int = settings.CLAUDE_MAX_TOKENS,
    ) -> AsyncGenerator[str, None]:
        """Yields text chunks for real-time streaming."""
        async with self._client.messages.stream(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as s:
            async for text in s.text_stream:
                yield text

    async def call_with_search(
        self,
        system: str,
        user: str,
        max_tokens: int = settings.CLAUDE_MAX_TOKENS,
    ) -> str:
        """Claude with live web search tool — premium only."""
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            tools=[{"type": "web_search_20250305", "name": "web_search"}],
            messages=[{"role": "user", "content": user}],
        )
        return _text_of(response, sep=" ")

    # ── JSON helper ───────────────────────────────────────────

    def _clean_json(self, text: str) -> str:
        text = re.sub(r"^```(?:json)?", "", text, flags=re.MULTILINE).strip()
        text = re.sub(r"```$", "", text, flags=re.MULTILINE).strip()
        return text

    async def call_json(
        self,
        system: str,
        user: str,
        max_tokens: int = settings.CLAUDE_MAX_TOKENS,
    ) -> dict | list:
        raw = await self.call(system, user, max_tokens)
        raw = self._clean_json(raw)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"[\[{].*[\]}]", raw, re.DOTALL)
            if match:
                try:    return json.loads(match.group(0))
                except json.JSONDecodeError: pass
            return {}

    # ── Resume operations ─────────────────────────────────────

    async def parse_resume(self, raw_text: str) -> dict:
        system = """Expert résumé parser. Return ONLY valid JSON:
{"contact":{"name":"","email":"","phone":"","location":"","linkedin":"","github":""},
"summary":"","experience":[{"title":"","company":"","location":"","start_date":"","end_date":"","is_current":false,"bullets":[]}],
"education":[{"degree":"","field":"","institution":"","graduation_year":"","gpa":""}],
"skills":{"technical":[],"soft":[],"tools":[],"certifications":[],"languages":[]},
"projects":[{"name":"","description":"","technologies":[],"url":""}],
"awards":[],"publications":[],"volunteer":[]}"""
        result = await self.call_json(system, f"Parse:\n\n{raw_text[:12000]}")
        return result if isinstance(result, dict) else {}

    # ── Structured JSON calls (match rerank, checked tailoring) ─

    async def complete_json(self, prompt: str, system: str) -> dict | list:
        """One JSON-returning call; used by matching/ and tailoring/ pipelines."""
        return await self.call_json(system, prompt)

    # ── Company research (with live web search) ───────────────

    async def research_company(self, company: str, title: str = "", job_desc: str = "") -> dict:
        system = """Research analyst with web search. Return ONLY valid JSON:
{"overview":{"name":"","founded":"","headquarters":"","size":"","stage":"","mission":"",
"products_services":[],"key_competitors":[],"revenue_or_valuation":"","notable_facts":[],"glassdoor_rating":""},
"culture":{"overall_sentiment":"","glassdoor_pros":[],"glassdoor_cons":[],"work_life_balance":"",
"remote_policy":"","culture_keywords":[],"summary":""},
"recent_news":[{"headline":"","summary":"","date":"","category":"","sentiment":"","relevance_to_candidate":""}],
"role_context":{"team_likely_structure":"","reporting_to":"","green_flags_in_jd":[],"red_flags_in_jd":[],
"key_challenges":[],"success_metrics":[]},
"risk_assessment":{"overall_risk":"low|medium|high",
"red_flags":[{"flag":"","severity":"","explanation":""}],
"green_flags":[{"flag":"","explanation":""}],
"questions_to_clarify":[],"verdict":""},
"talking_points":[{"point":"","when_to_use":"","example_phrasing":"","category":""}]}"""
        raw = await self.call_with_search(
            system,
            f"Research {company} for a {title} role. Job: {job_desc[:2000]}"
        )
        try:
            raw = self._clean_json(raw)
            return json.loads(raw)
        except Exception:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                try: return json.loads(match.group(0))
                except json.JSONDecodeError: pass
            return {}

    # ── Verify key ────────────────────────────────────────────

    async def verify_key(self) -> tuple[bool, str]:
        try:
            await self._client.messages.create(
                model=self.model, max_tokens=10,
                messages=[{"role": "user", "content": "Hi"}],
            )
            return True, "✅ Key verified"
        except anthropic.AuthenticationError:
            return False, "❌ Invalid API key"
        except Exception as e:
            return False, f"❌ Error: {str(e)}"
