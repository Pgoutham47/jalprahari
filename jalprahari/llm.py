"""Thin wrapper around the Claude API for structured extraction.

Claude is optional. With no credentials (ANTHROPIC_API_KEY, or an
`ant auth login` profile) every caller falls back to the offline
heuristics, so the demo always runs.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache



def _load_dotenv() -> None:
    """Read KEY=value lines from a local, git-ignored .env so the key never
    has to be typed into a shared terminal or committed."""
    env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if not os.path.exists(env):
        return
    for line in open(env, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()
MODEL = os.environ.get("JALPRAHARI_MODEL", "claude-opus-5-5")
# Running token totals, so evaluations can report what they used.
USAGE = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0}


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
    u = resp.usage
    USAGE["calls"] += 1
    USAGE["input_tokens"] += u.input_tokens or 0
    USAGE["output_tokens"] += u.output_tokens or 0
    USAGE["cache_read_input_tokens"] += getattr(u, "cache_read_input_tokens", 0) or 0
    if resp.stop_reason in ("refusal", "max_tokens"):
        return None
    text = next((b.text for b in resp.content if b.type == "text"), None)
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None
