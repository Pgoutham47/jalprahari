"""Thin wrapper around the Claude API for structured extraction.

Claude is optional. With no credentials (ANTHROPIC_API_KEY, or an
`ant auth login` profile) every caller falls back to the offline
heuristics, so the demo always runs.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

MODEL = os.environ.get("JALPRAHARI_MODEL", "claude-opus-5-5")


def enabled() -> bool:
    if os.environ.get("JALPRAHARI_OFFLINE") == "1":
        return False
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
                or os.environ.get("ANTHROPIC_PROFILE"))


@lru_cache(maxsize=1)
def _client():
    import anthropic
    return anthropic.Anthropic()


def structured(system: str, user: str, schema: dict, effort: str = "low", max_tokens: int = 2000) -> dict | None:
    """Ask Claude for JSON that matches `schema`. Returns None on any failure
    so callers can fall back to heuristics."""
    if not enabled():
        return None
    import anthropic
    try:
        resp = _client().beta.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        )
    except anthropic.RateLimitError:
        return None
    except anthropic.APIStatusError:
        return None
    except anthropic.APIConnectionError:
        return None
    if resp.stop_reason in ("refusal", "max_tokens"):
        return None
    text = next((b.text for b in resp.content if b.type == "text"), None)
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None
