from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from typing import Literal

SEMANTIC = {"neutral", "success", "warning", "error", "info", "muted", "primary"}
WEIGHT = {"bold", "dim", "italic", "underline"}
BORDER = {"rounded", "square", "heavy", "none"}
COLOR = {"red", "green", "blue", "yellow", "cyan", "magenta", "gray", "emerald", "violet", "orange"}
BEHAVIOR = {"plain", "compact", "wide", "safe", "bordered"}
VALID_TOKENS = SEMANTIC | WEIGHT | BORDER | COLOR | BEHAVIOR

TokenKind = Literal["semantic", "weight", "border", "color", "behavior"]


class StyleError(ValueError):
    pass


@dataclass(frozen=True)
class Style:
    tokens: tuple[str, ...] = field(default_factory=tuple)

    @property
    def semantic(self) -> str | None:
        return _first(self.tokens, SEMANTIC)

    @property
    def color(self) -> str | None:
        return _first(self.tokens, COLOR)

    @property
    def border(self) -> str | None:
        return _first(self.tokens, BORDER)

    def has(self, token: str) -> bool:
        return token in self.tokens


def parse_style(style: str | Style | None) -> Style:
    if isinstance(style, Style):
        return style
    if not style:
        return Style()

    tokens = tuple(part for part in style.split() if part)
    for token in tokens:
        if token not in VALID_TOKENS:
            raise StyleError(_unknown_token_message(token))
    return Style(tokens)


def _first(tokens: tuple[str, ...], candidates: set[str]) -> str | None:
    for token in tokens:
        if token in candidates:
            return token
    return None


def _unknown_token_message(token: str) -> str:
    suggestion = difflib.get_close_matches(token, sorted(VALID_TOKENS), n=1)
    message = [f'Unknown style token: "{token}"']
    if suggestion:
        message.extend(["", f'Did you mean "{suggestion[0]}"?'])
    message.extend(["", "Valid semantic tokens:", "  " + ", ".join(sorted(SEMANTIC))])
    return "\n".join(message)
