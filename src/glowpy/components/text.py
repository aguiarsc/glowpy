from __future__ import annotations

from dataclasses import dataclass

from glowpy.design.style import Style
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.render import render_text


@dataclass(frozen=True)
class Text:
    value: object
    style_value: str | Style | None = None
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME
    raw_ansi: bool = False

    def style(self, value: str | Style) -> Text:
        return Text(self.value, value, self.profile, self.theme, self.raw_ansi)

    def render(self) -> str:
        return render_text(
            self.value,
            style=self.style_value,
            profile=self.profile or plain_profile(),
            theme=self.theme,
            raw_ansi=self.raw_ansi,
        )

    def __str__(self) -> str:
        return render_text(
            self.value,
            style=None,
            profile=plain_profile(),
            theme=self.theme,
            raw_ansi=False,
        )
