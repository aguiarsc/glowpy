from __future__ import annotations

from dataclasses import dataclass

from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import measure_width


@dataclass(frozen=True)
class Section:
    title: object
    style_value: str | None = "primary bold"
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def render(self) -> str:
        profile = self.profile or plain_profile()
        label = sanitize_line(self.title)
        title_style = "bold" if self.style_value == "primary bold" else self.style_value
        rule_char = "─" if profile.supports_unicode else "-"
        rule_width = max(0, min(profile.width, 80) - measure_width(label) - 1)
        segments: list[Segment] = [Segment(label, title_style)]
        if rule_width > 0:
            segments.append(Segment(" " + rule_char * rule_width, "muted"))
        return Document.from_lines([Line(tuple(segments))]).render(
            profile=profile,
            theme=self.theme,
        )

    def __str__(self) -> str:
        return sanitize_line(self.title)
