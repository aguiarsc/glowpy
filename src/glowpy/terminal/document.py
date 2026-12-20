from __future__ import annotations

from dataclasses import dataclass

from glowpy.design.style import Style
from glowpy.design.themes import Theme

from .ansi import sanitize_text
from .capabilities import CapabilityProfile
from .width import measure_width


@dataclass(frozen=True)
class Segment:
    text: str
    style: str | Style | None = None


@dataclass(frozen=True)
class Line:
    segments: tuple[Segment, ...] = ()

    @property
    def width(self) -> int:
        return sum(measure_width(segment.text) for segment in self.segments)

    @property
    def plain(self) -> str:
        return "".join(segment.text for segment in self.segments)


@dataclass(frozen=True)
class Document:
    lines: tuple[Line, ...] = ()

    @classmethod
    def text(cls, value: object, style: str | Style | None = None) -> Document:
        lines = tuple(
            Line((Segment(line, style),)) for line in sanitize_text(value).splitlines() or [""]
        )
        return cls(lines)

    @classmethod
    def from_lines(cls, lines: list[Line]) -> Document:
        return cls(tuple(lines))

    def render(self, *, profile: CapabilityProfile, theme: Theme) -> str:
        from .render import render_segment

        return "\n".join(
            "".join(
                render_segment(segment, profile=profile, theme=theme) for segment in line.segments
            )
            for line in self.lines
        )
