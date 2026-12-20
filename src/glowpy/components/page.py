from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, is_dataclass, replace
from typing import Any, cast

from glowpy.components.section import Section
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.ansi import ANSI_RE
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.render import render_text
from glowpy.terminal.width import char_width, measure_width, truncate


@dataclass(frozen=True)
class Page:
    items: tuple[object, ...]
    title: object | None = None
    width: int | None = None
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def render(self) -> str:
        profile = self.profile or plain_profile()
        width = self.width or profile.width
        blocks: list[str] = []
        if self.title is not None:
            blocks.append(Section(self.title, profile=profile, theme=self.theme).render())
        for item in self.items:
            rendered = _render_item(item, profile, self.theme)
            if not rendered.strip():
                continue
            blocks.append(_fit_width(rendered, width))
        return "\n\n".join(blocks)

    def __str__(self) -> str:
        return self.render()


def _render_item(item: object, profile: CapabilityProfile, theme: Theme) -> str:
    if (
        is_dataclass(item)
        and not isinstance(item, type)
        and getattr(item, "profile", False) is None
    ):
        updates: dict[str, Any] = {"profile": profile}
        if hasattr(item, "theme"):
            updates["theme"] = theme
        item = replace(item, **updates)
    render = getattr(item, "render", None)
    return (
        cast(Callable[[], str], render)()
        if callable(render)
        else render_text(item, profile=profile, theme=theme)
    )


def _fit_width(value: str, width: int) -> str:
    if width <= 0:
        return value
    return "\n".join(_fit_line(line, width) for line in value.splitlines())


def _fit_line(line: str, width: int) -> str:
    if measure_width(line) <= width:
        return line
    if "\x1b" not in line:
        return truncate(line, width)
    return _truncate_ansi_line(line, width)


def _truncate_ansi_line(line: str, width: int, ellipsis: str = "...") -> str:
    ellipsis_width = measure_width(ellipsis)
    if width <= ellipsis_width:
        return truncate(ellipsis, width)

    target = width - ellipsis_width
    visible_width = 0
    index = 0
    output: list[str] = []
    saw_ansi = False
    while index < len(line):
        match = ANSI_RE.match(line, index)
        if match:
            output.append(match.group(0))
            saw_ansi = True
            index = match.end()
            continue

        char = line[index]
        char_display_width = char_width(char)
        if visible_width + char_display_width > target:
            break
        output.append(char)
        visible_width += char_display_width
        index += 1

    output.append(ellipsis)
    if saw_ansi:
        output.append("\x1b[0m")
    return "".join(output)
