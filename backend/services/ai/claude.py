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
        return response.content[0].text.strip()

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
        texts = [b.text for b in response.content if hasattr(b, "text")]
        return " ".join(texts).strip()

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

    async def score_ats(self, raw_text: str) -> dict:
        system = """ATS expert. Score 0-100. Return ONLY valid JSON:
{"overall_score":0,"grade":"",
"breakdown":{"contact_info":{"score":0,"max":10,"notes":""},"summary":{"score":0,"max":10,"notes":""},
"experience_quality":{"score":0,"max":25,"notes":""},"skills_section":{"score":0,"max":20,"notes":""},
"education":{"score":0,"max":10,"notes":""},"quantified_results":{"score":0,"max":15,"notes":""},
"formatting_ats_safe":{"score":0,"max":10,"notes":""}},
"strengths":[],"weaknesses":[],"quick_wins":[]}"""
        result = await self.call_json(system, f"Score:\n\n{raw_text[:12000]}")
        return result if isinstance(result, dict) else {"overall_score": 0, "grade": "F", "breakdown": {}, "strengths": [], "weaknesses": [], "quick_wins": []}

    async def rewrite_resume(self, raw_text: str) -> AsyncGenerator[str, None]:
        """Streaming rewrite."""
        system = "Elite résumé writer. Rewrite for ATS + impact. Strong verbs, quantify achievements, plain text only. Return ONLY the résumé."
        async for chunk in self.stream(system, f"Rewrite:\n\n{raw_text[:12000]}"):
            yield chunk

    async def score_job_vs_resume(self, resume_text: str, job: dict) -> dict:
        system = """Score résumé vs job. Strict — 90+ = genuinely strong match. Return ONLY valid JSON:
{"overall_score":0,"breakdown":{"keyword_match":{"score":0,"max":30,"matched":[],"missing":[]},
"title_alignment":{"score":0,"max":20,"notes":""},"experience_years":{"score":0,"max":20,"notes":""},
"responsibility_overlap":{"score":0,"max":20,"notes":""},"education_certs":{"score":0,"max":10,"notes":""}},
"summary":"","recommendation":""}"""
        user = f"RÉSUMÉ:\n{resume_text[:6000]}\n\nJOB:\nTitle:{job.get('title','')}\nCompany:{job.get('company','')}\n{job.get('description','')[:4000]}"
        result = await self.call_json(system, user, max_tokens=800)
        return result if isinstance(result, dict) else {"overall_score": 0, "breakdown": {}}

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
