"""WhatsApp user command parser (HELP, LANG, GUARDIAN ADD/REMOVE, ALERTS, SHARE, PAID, DELETE MY DATA, STOP)."""

from __future__ import annotations

import re
from dataclasses import dataclass

_LANG_RE = re.compile(r"^LANG\s+(TA|EN|HI|TE|ML)$", re.IGNORECASE)
_GUARDIAN_ADD_RE = re.compile(r"^GUARDIAN\s+ADD\s+(\+?\d[\d\s-]{8,15})$", re.IGNORECASE)
_ALERTS_RE = re.compile(r"^ALERTS\s+(ON|OFF)$", re.IGNORECASE)
_SHARE_RE = re.compile(r"^SHARE(?:\s+([A-Za-z0-9_-]+))?$", re.IGNORECASE)
_PAID_RE = re.compile(
    r"^(?:PAID(?:\s+((?:₹|rs\.?|inr)?\s*\d[\d,]*(?:\.\d+)?))?|I\s+ALREADY\s+PAID(?:\s+(.+))?)$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ParsedCommand:
    name: str
    arg: str | None = None


def parse_command(text: str) -> ParsedCommand | None:
    """Return a ParsedCommand if text is an explicit WhatsApp command, else None."""
    s = (text or "").strip()
    if not s:
        return None
    upper = s.upper()

    if upper == "HELP":
        return ParsedCommand("HELP")
    if upper == "1":
        return ParsedCommand("COMPREHENSION_WONT_PAY")
    if upper == "2":
        return ParsedCommand("COMPREHENSION_ALREADY_PAID")
    if upper == "3":
        return ParsedCommand("COMPREHENSION_CALL_FAMILY")
    if upper == "STOP":
        return ParsedCommand("STOP_UNSUBSCRIBE")
    if upper == "DELETE MY DATA":
        return ParsedCommand("DELETE_MY_DATA")
    if upper == "GUARDIAN REMOVE":
        return ParsedCommand("GUARDIAN_REMOVE")

    m = _LANG_RE.match(s)
    if m:
        return ParsedCommand("LANG", m.group(1).lower())

    m = _GUARDIAN_ADD_RE.match(s)
    if m:
        return ParsedCommand("GUARDIAN_ADD", m.group(1).strip())

    m = _ALERTS_RE.match(s)
    if m:
        return ParsedCommand("ALERTS", m.group(1).upper())

    m = _SHARE_RE.match(s)
    if m:
        return ParsedCommand("SHARE", (m.group(1) or "").strip() or None)

    m = _PAID_RE.match(s)
    if m:
        arg = (m.group(1) or m.group(2) or "").strip() or None
        return ParsedCommand("PAID", arg)

    return None
