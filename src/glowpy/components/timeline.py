from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.design.variants import Variant, variant_for_status
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import measure_width, pad_right, wrap


@dataclass(frozen=True)
class TimelineEvent:
    label: object
    status: object = "info"
    time: object | None = None
    detail: object | None = None


@dataclass(frozen=True)
class Timeline:
    title: object | None
    events: Iterable[object]
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def __post_init__(self) -> None:
        if not isinstance(self.events, tuple):
            object.__setattr__(self, "events", tuple(self.events))

    def render(self) -> str:
        profile = self.profile or plain_profile()
        width = max(24, profile.width)
        lines: list[Line] = []
        if self.title is not None:
            lines.append(Line((Segment(sanitize_line(self.title), "bold"),)))
        normalized = [_normalize_event(item) for item in self.events]
        time_widths = [
            measure_width(sanitize_line(ev.time)) for ev in normalized if ev.time is not None
        ]
        time_col = max(time_widths) if len(time_widths) > 1 and max(time_widths) <= 16 else 0
        detail_label_widths = [
            measure_width(sanitize_line(ev.label)) for ev in normalized if ev.detail is not None
        ]
        uniform_time = all(ev.time is not None for ev in normalized) or all(
            ev.time is None for ev in normalized
        )
        label_col = (
            max(detail_label_widths)
            if uniform_time and len(detail_label_widths) > 1 and max(detail_label_widths) <= 32
            else 0
        )

        for event in normalized:
            variant = variant_for_status(event.status) or "neutral"
            symbol = _symbol(event.status, variant, unicode=profile.supports_unicode)
            sym_style = f"{variant} bold" if variant in {"success", "warning", "error"} else variant
            if event.time is not None:
                raw_time = sanitize_line(event.time)
                time_str = f"{pad_right(raw_time, time_col) if time_col else raw_time}  "
            else:
                time_str = ""
            raw_label = sanitize_line(event.label)
            label_str = (
                pad_right(raw_label, label_col)
                if event.detail is not None and label_col
                else raw_label
            )
            detail_str = f"  {sanitize_line(event.detail)}" if event.detail is not None else ""
            plain_line = f"{symbol} {time_str}{label_str}{detail_str}"
            if measure_width(plain_line) <= width:
                segments: list[Segment] = [Segment(symbol, sym_style), Segment(" ")]
                if time_str:
                    segments.append(Segment(time_str, "muted"))
                segments.append(Segment(label_str))
                if detail_str:
                    segments.append(Segment(detail_str, "muted"))
                lines.append(Line(tuple(segments)))
            else:
                for idx, part in enumerate(wrap(plain_line, width)):
                    if idx == 0 and part.startswith(symbol):
                        lines.append(
                            Line((Segment(symbol, sym_style), Segment(part[len(symbol) :])))
                        )
                    else:
                        lines.append(Line((Segment(part),)))
        return Document.from_lines(lines).render(profile=profile, theme=self.theme)

    def __str__(self) -> str:
        return Timeline(self.title, self.events).render()


def _normalize_event(value: object) -> TimelineEvent:
    if isinstance(value, TimelineEvent):
        return value
    if isinstance(value, Mapping):
        if "label" not in value and "event" not in value:
            raise TypeError("Timeline mapping events require a label or event field")
        return TimelineEvent(
            label=value.get("label", value.get("event", "")),
            status=value.get("status", "info"),
            time=value.get("time"),
            detail=value.get("detail"),
        )
    if isinstance(value, tuple):
        return _event_from_tuple(value)
    raise TypeError(f"Unsupported timeline event type: {type(value).__name__}")


def _event_from_tuple(value: tuple[Any, ...]) -> TimelineEvent:
    if len(value) == 2:
        return TimelineEvent(value[0], value[1])
    if len(value) == 3:
        return TimelineEvent(value[0], value[1], detail=value[2])
    if len(value) == 4:
        return TimelineEvent(value[1], value[2], time=value[0], detail=value[3])
    raise TypeError("Timeline tuple events must have 2, 3, or 4 values")


def _symbol(status: object, variant: Variant, *, unicode: bool) -> str:
    key = str(status).strip().lower()
    if unicode:
        if variant == "success":
            return "✓"
        if variant == "warning":
            return "!"
        if variant == "error":
            return "×"
        if key in {"running", "run"}:
            return "●"
        return "○"
    if variant == "success":
        return "DONE"
    if variant == "warning":
        return "WARN"
    if variant == "error":
        return "FAIL"
    if key in {"running", "run"}:
        return "RUN"
    if key in {"pending", "todo"}:
        return "TODO"
    return "INFO"
