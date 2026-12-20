from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    tokens: dict[str, str]


DEFAULT_THEME = Theme(
    name="default",
    tokens={
        "success.fg": "green",
        "warning.fg": "yellow",
        "error.fg": "red",
        "info.fg": "cyan",
        "neutral.fg": "gray",
        "muted.fg": "gray",
        "primary.fg": "blue",
        "panel.border": "gray",
    },
)

LIGHT_THEME = Theme(
    name="light",
    tokens={
        "success.fg": "green",
        "warning.fg": "yellow",
        "error.fg": "red",
        "info.fg": "blue",
        "neutral.fg": "black",
        "muted.fg": "black",
        "primary.fg": "blue",
        "panel.border": "black",
    },
)

THEMES = {
    "default": DEFAULT_THEME,
    "dark": DEFAULT_THEME,
    "light": LIGHT_THEME,
    "minimal": Theme("minimal", {}),
    "mono": Theme("mono", {}),
}


def get_theme(name: str | Theme = "default") -> Theme:
    if isinstance(name, Theme):
        return name
    return THEMES.get(name, DEFAULT_THEME)
