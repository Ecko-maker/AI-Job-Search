# backend/services/ai/router.py
# ─────────────────────────────────────────────────────────────
# THE CORE AI ROUTER
# Automatically selects the right AI client based on user tier:
#
#   FREE tier    → Google Gemini  (your free key)
#   PREMIUM tier → Claude  (your paid key)
#   OWN_KEY tier → Claude  (user's own key)
#
# Model names come from settings.GEMINI_MODEL / settings.CLAUDE_MODEL.
#
# Every service imports get_ai_client() and never needs to
# know which AI is actually running.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
from typing import TYPE_CHECKING

from config import settings

if TYPE_CHECKING:
    from models.user import User


def get_ai_client(user: "User"):
    """
    Returns the correct AI client instance for this user.
    Call this at the start of every AI service function.
    """
    from models.user import UserTier

    tier = user.tier if isinstance(user.tier, str) else user.tier.value

    # Mode 3 — user's own Claude key (unlimited, their bill)
    if tier == UserTier.OWN_KEY or (
        hasattr(user, "own_claude_key") and user.own_claude_key
    ):
        from services.ai.claude import ClaudeClient
        return ClaudeClient(api_key=user.own_claude_key)

    # Mode 2 — premium (your Claude key)
    if tier == UserTier.PREMIUM:
        if not settings.ANTHROPIC_API_KEY:
            # Fallback to Gemini if your Claude key not configured
            from services.ai.gemini import GeminiClient
            return GeminiClient()
        from services.ai.claude import ClaudeClient
        return ClaudeClient(api_key=settings.ANTHROPIC_API_KEY)

    # Mode 1 — free (your Gemini key)
    from services.ai.gemini import GeminiClient
    return GeminiClient()


def get_tier_info(user: "User") -> dict:
    """Returns human-readable tier info for API responses."""
    from models.user import UserTier
    tier = user.tier if isinstance(user.tier, str) else user.tier.value

    if tier == UserTier.OWN_KEY or (
        hasattr(user, "own_claude_key") and user.own_claude_key
    ):
        return {
            "tier":     "own_key",
            "ai_model": settings.CLAUDE_MODEL,
            "provider": "Anthropic Claude",
            "label":    "🔑 Own Key",
            "unlimited": True,
        }
    if tier == UserTier.PREMIUM:
        return {
            "tier":     "premium",
            "ai_model": settings.CLAUDE_MODEL,
            "provider": "Anthropic Claude",
            "label":    "⭐ Premium",
            "unlimited": False,
        }
    return {
        "tier":     "free",
        "ai_model": settings.GEMINI_MODEL,
        "provider": "Google Gemini",
        "label":    "🆓 Free",
        "unlimited": False,
    }
