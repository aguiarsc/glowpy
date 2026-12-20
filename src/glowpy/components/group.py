from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import cast

from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.render import render_text


@dataclass(frozen=True)
class Group:
    items: Iterable[object]
    separator: str = "\n"
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def __post_init__(self) -> None:
        if not isinstance(self.items, tuple):
            object.__setattr__(self, "items", tuple(self.items))

    def render(self) -> str:
        profile = self.profile or plain_profile()
        rendered: list[str] = []
        for item in self.items:
            render = getattr(item, "render", None)
            rendered.append(
                cast(Callable[[], str], render)()
                if callable(render)
                else render_text(item, profile=profile, theme=self.theme)
            )
        return self.separator.join(rendered)

    def __str__(self) -> str:
        return self.render()
