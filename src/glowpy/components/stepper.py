from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import measure_width, pad_right

StepStatus = Literal["done", "running", "pending", "failed", "skipped"]

SYMBOLS: dict[StepStatus, tuple[str, str]] = {
    "done": ("✓", "DONE"),
    "running": ("●", "RUN"),
    "pending": ("○", "TODO"),
    "failed": ("×", "FAIL"),
    "skipped": ("–", "SKIP"),
}

STYLES: dict[StepStatus, str] = {
    "done": "success bold",
    "running": "info bold",
    "pending": "muted",
    "failed": "error bold",
    "skipped": "muted",
}


@dataclass(frozen=True)
class Step:
    label: object
    status: StepStatus = "pending"
    detail: object | None = None


@dataclass(frozen=True)
class Stepper:
    title: object | None
    steps: tuple[Step, ...]
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def render(self) -> str:
        profile = self.profile or plain_profile()
        lines: list[Line] = []
        if self.title is not None:
            lines.append(Line((Segment(sanitize_line(self.title), "bold"),)))
        for step in self.steps:
            if step.status not in SYMBOLS:
                raise ValueError(f"Unsupported step status: {step.status}")

        detail_label_widths = [
            measure_width(sanitize_line(step.label))
            for step in self.steps
            if step.detail is not None
        ]
        align_width = (
            max(detail_label_widths)
            if len(detail_label_widths) > 1 and max(detail_label_widths) <= 36
            else 0
        )

        for step in self.steps:
            symbols = SYMBOLS[step.status]
            symbol = symbols[0] if profile.supports_unicode else symbols[1]
            label_text = sanitize_line(step.label)
            label_style = "muted" if step.status in {"pending", "skipped"} else None
            if step.detail is not None and align_width:
                display_label = pad_right(label_text, align_width)
            else:
                display_label = label_text
            segments: list[Segment] = [
                Segment(symbol, STYLES[step.status]),
                Segment(" "),
                Segment(display_label, label_style),
            ]
            if step.detail is not None:
                segments.append(Segment(f"  {sanitize_line(step.detail)}", "muted"))
            lines.append(Line(tuple(segments)))
        return Document.from_lines(lines).render(profile=profile, theme=self.theme)

    def __str__(self) -> str:
        return Stepper(self.title, self.steps).render()


def make_steps(
    items: Iterable[tuple[object, StepStatus] | tuple[object, StepStatus, object]],
) -> tuple[Step, ...]:
    steps: list[Step] = []
    for item in items:
        label = item[0]
        status = item[1]
        detail = item[2] if len(item) > 2 else None
        steps.append(Step(label, status, detail))
    return tuple(steps)
