from __future__ import annotations

import re

ANSI_RE = re.compile(
    r"\x1b(?:"
    r"\[[0-?]*[ -/]*[@-~]|"
    r"\][^\x07\x1b]*(?:\x07|\x1b\\)|"
    r"[PX^_][^\x1b]*(?:\x1b\\)|"
    r"[@-_]"
    r")"
)
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0d-\x1f\x7f]")
TAB_SIZE = 8


def strip_ansi(value: str) -> str:
    return ANSI_RE.sub("", value)


def escape_control(value: str) -> str:
    value = strip_ansi(value).expandtabs(TAB_SIZE)
    return CONTROL_RE.sub("", value)


def sanitize_text(value: object) -> str:
    return escape_control(str(value))


def sanitize_line(value: object) -> str:
    return " ".join(sanitize_text(value).splitlines())
