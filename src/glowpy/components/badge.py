from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from glowpy.design.style import Style
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.design.variants import VARIANTS
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.render import render_badge_text

BadgeAppearance = Literal["filled", "subtle", "outline"]
APPEARANCES: tuple[BadgeAppearance, ...] = ("filled", "subtle", "outline")


@dataclass(frozen=True)
class Badge:
    label: object
    variant: str | None = None
    appearance: BadgeAppearance = "filled"
    style_value: str | Style | None = None
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def style(self, value: str | Style) -> Badge:
        return Badge(self.label, self.variant, self.appearance, value, self.profile, self.theme)

    def subtle(self) -> Badge:
        return Badge(self.label, self.variant, "subtle", self.style_value, self.profile, self.theme)

    def outline(self) -> Badge:
        return Badge(
            self.label,
            self.variant,
            "outline",
            self.style_value,
            self.profile,
            self.theme,
        )

    def render(self) -> str:
        if self.variant is not None and self.variant not in VARIANTS:
            raise ValueError(f"Unsupported badge variant: {self.variant}")
        if self.appearance not in APPEARANCES:
            raise ValueError(f"Unsupported badge appearance: {self.appearance}")
        style = self.style_value or self.variant
        return render_badge_text(
            self.label,
            style=style,
            appearance=self.appearance,
            profile=self.profile or plain_profile(),
            theme=self.theme,
        )

    def __str__(self) -> str:
        return Badge(
            self.label,
            self.variant,
            self.appearance,
            self.style_value,
        ).render()
