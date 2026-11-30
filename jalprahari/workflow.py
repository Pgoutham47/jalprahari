"""Alert workflow: what the water department did about an alert.

An alert episode is identified by `{locality_key}:{YYYY-MM-DD}`, the day it
opened (`open_since` in the replay). Its state is derived from the ordered
list of actions stored for it:

    open --acknowledge--> acknowledged --assign / field_test--> investigating
    acknowledged | investigating --resolve--> resolved
    acknowledged | investigating --false_alarm--> false_alarm
    resolved | false_alarm --reopen--> open
    note: allowed in any state, changes nothing but the history
"""
from __future__ import annotations

import re
from datetime import date

ACTIONS = ("acknowledge", "assign", "field_test", "note", "resolve", "false_alarm", "reopen")
ALERT_KEY_RE = re.compile(r"^([a-z0-9_]{1,40}):(\d{4}-\d{2}-\d{2})$")

# action -> (allowed from statuses, resulting status); None = any / unchanged
TRANSITIONS: dict[str, tuple[tuple[str, ...] | None, str | None]] = {
    "acknowledge": (("open",), "acknowledged"),
    "assign": (("acknowledged", "investigating"), "investigating"),
    "field_test": (("acknowledged", "investigating"), "investigating"),
    "resolve": (("acknowledged", "investigating"), "resolved"),
    "false_alarm": (("acknowledged", "investigating"), "false_alarm"),
    "reopen": (("resolved", "false_alarm"), "open"),
    "note": (None, None),
}


class TransitionError(ValueError):
    pass


def parse_key(key: str) -> tuple[str, str] | None:
    """(locality_key, opened_date) or None if the key is malformed."""
    m = ALERT_KEY_RE.match(key or "")
    if not m:
        return None
    try:
        date.fromisoformat(m.group(2))
    except ValueError:
        return None
    return m.group(1), m.group(2)


def initial(key: str) -> dict:
    return {"key": key, "status": "open", "assignee": None, "acknowledged_at": None,
            "resolved_at": None, "last_chlorine_mg_l": None, "history": []}


def check(status: str, action: str) -> str:
    """Return the status after `action`, or raise TransitionError."""
    if action not in TRANSITIONS:
        raise TransitionError(f"unknown action '{action}'")
    allowed, to = TRANSITIONS[action]
    if allowed is not None and status not in allowed:
        hint = {
            "acknowledge": "only an open alert can be acknowledged",
            "reopen": "only a resolved or false-alarm alert can be reopened",
        }.get(action, "acknowledge the alert first" if status == "open" else
              f"allowed only when the alert is {' or '.join(allowed)}")
        raise TransitionError(f"cannot {action.replace('_', ' ')} an alert that is {status.replace('_', ' ')}: {hint}")
    return to or status


def apply(state: dict, ev: dict) -> dict:
    """Apply one stored action to a state (in place) and return it."""
    action = ev["action"]
    state["status"] = check(state["status"], action)
    if action == "acknowledge":
        state["acknowledged_at"] = ev["at"]
    elif action == "assign":
        state["assignee"] = ev.get("note") or ev["by"]
    elif action == "field_test":
        state["last_chlorine_mg_l"] = ev.get("chlorine_mg_l")
    elif action in ("resolve", "false_alarm"):
        state["resolved_at"] = ev["at"]
    elif action == "reopen":
        state["acknowledged_at"] = None
        state["resolved_at"] = None
    state["history"].append({"at": ev["at"], "action": action, "by": ev["by"],
                             "note": ev.get("note"), "chlorine_mg_l": ev.get("chlorine_mg_l")})
    return state


def build(key: str, events: list[dict]) -> dict:
    state = initial(key)
    for ev in events:
        try:
            apply(state, ev)
        except TransitionError:
            continue  # stored history is validated on write; skip anything inconsistent
    return state
