from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import measure_width, pad_right


@dataclass(frozen=True)
class Summary:
    values: Mapping[str, object] | Iterable[tuple[str, object]]
    title: object | None = None
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def __post_init__(self) -> None:
        source = self.values.items() if isinstance(self.values, Mapping) else self.values
        values = tuple((sanitize_line(key), value) for key, value in source)
        object.__setattr__(self, "values", values)

    def render(self) -> str:
        profile = self.profile or plain_profile()
        values = tuple(self.values)
        width = max((measure_width(key) for key, _ in values), default=0)
        lines: list[Line] = []
        if self.title is not None:
            lines.append(Line((Segment(sanitize_line(self.title), "bold"),)))
        for key, value in values:
            lines.append(
                Line(
                    (
                        Segment(pad_right(key, width), "muted"),
                        Segment(" : ", "muted"),
                        Segment(sanitize_line(value)),
                    )
                )
            )
        return Document.from_lines(lines).render(profile=profile, theme=self.theme)

    def __str__(self) -> str:
        return Summary(self.values, self.title).render()
