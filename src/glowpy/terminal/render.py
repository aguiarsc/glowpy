from __future__ import annotations

from typing import Protocol

from glowpy.design.style import Style, parse_style
from glowpy.design.themes import Theme

from .ansi import sanitize_line, sanitize_text, strip_ansi
from .capabilities import CapabilityProfile
from .document import Document, Segment


class Renderable(Protocol):
    def render(self) -> str: ...


FG_CODES = {
    "black": 30,
    "red": 31,
    "green": 32,
    "yellow": 33,
    "blue": 34,
    "magenta": 35,
    "cyan": 36,
    "gray": 90,
    "emerald": 32,
    "violet": 35,
    "orange": 33,
}

BG_CODES = {
    "black": 40,
    "red": 41,
    "green": 42,
    "yellow": 43,
    "blue": 44,
    "magenta": 45,
    "cyan": 46,
    "gray": 100,
    "emerald": 42,
    "violet": 45,
    "orange": 43,
}

DECORATION_CODES = {
    "bold": 1,
    "dim": 2,
    "italic": 3,
    "underline": 4,
}


def render_text(
    value: object,
    *,
    style: str | Style | None = None,
    profile: CapabilityProfile,
    theme: Theme,
    raw_ansi: bool = False,
) -> str:
    text = str(value) if raw_ansi else sanitize_text(value)
    if not raw_ansi:
        return Document.text(text, style).render(profile=profile, theme=theme)
    return _render_plain_text(text, style=style, profile=profile, theme=theme)


def render_segment(segment: Segment, *, profile: CapabilityProfile, theme: Theme) -> str:
    return _render_plain_text(segment.text, style=segment.style, profile=profile, theme=theme)


def _render_plain_text(
    text: str,
    *,
    style: str | Style | None,
    profile: CapabilityProfile,
    theme: Theme,
) -> str:
    if not profile.supports_ansi:
        return strip_ansi(text)

    parsed = parse_style(style)
    codes = _codes_for_style(parsed, theme)
    if not codes:
        return text
    return f"\x1b[{';'.join(str(code) for code in codes)}m{text}\x1b[0m"


def _codes_for_style(style: Style, theme: Theme) -> list[int]:
    codes: list[int] = []
    color = style.color
    semantic = style.semantic
    if semantic:
        color = theme.tokens.get(f"{semantic}.fg", color)
    if color and color in FG_CODES:
        codes.append(FG_CODES[color])
    for token in style.tokens:
        if token in DECORATION_CODES:
            codes.append(DECORATION_CODES[token])
    return codes


def render_badge_text(
    value: object,
    *,
    style: str | Style | None,
    appearance: str = "filled",
    profile: CapabilityProfile,
    theme: Theme,
) -> str:
    label = sanitize_line(value).strip()
    if not profile.supports_ansi:
        safe = strip_ansi(label)
        return f"<{safe}>" if appearance == "outline" else f"[{safe}]"

    parsed = parse_style(style)
    color = parsed.color
    if parsed.semantic:
        color = theme.tokens.get(f"{parsed.semantic}.fg", color)
    color = color or "gray"
    if appearance == "outline":
        return f"\x1b[{FG_CODES.get(color, 90)};1m[{label}]\x1b[0m"
    if appearance == "subtle":
        return f"\x1b[{FG_CODES.get(color, 90)}m {label} \x1b[0m"
    bg = BG_CODES.get(color, 100)
    fg = 30 if color in {"yellow", "orange"} else 97
    return f"\x1b[{fg};{bg};1m {label} \x1b[0m"
