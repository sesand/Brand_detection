"""Severity normalization utilities."""
from __future__ import annotations

SEVERITY_ORDER = {
    "critical": 0,
    "major": 1,
    "minor": 2,
    "trivial": 3,
}

_ALIASES = {
    "nitpick": "trivial",
    "trivial": "trivial",
    "minor": "minor",
    "major": "major",
    "critical": "critical",
}


def normalize_severity(value: str | None, default: str = "minor") -> str:
    """Normalize severity to critical/major/minor/trivial."""
    raw = (value or "").strip().lower()
    if raw in _ALIASES:
        return _ALIASES[raw]
    fallback = _ALIASES.get((default or "").strip().lower(), "minor")
    return fallback if fallback in SEVERITY_ORDER else "minor"
