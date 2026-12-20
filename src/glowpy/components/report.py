from __future__ import annotations

from dataclasses import dataclass

from glowpy.components.panel import render_panel_document
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.design.variants import VARIANTS, Variant
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Line, Segment
from glowpy.terminal.width import wrap


@dataclass(frozen=True)
class Result:
    title: object
    status: Variant = "error"
    message: object | None = None
    hint: object | None = None
    next_action: object | None = None
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def detail(self, value: object) -> Result:
        return Result(
            self.title,
            self.status,
            value,
            self.hint,
            self.next_action,
            self.profile,
            self.theme,
        )

    def suggest(self, value: object) -> Result:
        return Result(
            self.title,
            self.status,
            self.message,
            value,
            self.next_action,
            self.profile,
            self.theme,
        )

    def next(self, value: object) -> Result:
        return Result(
            self.title,
            self.status,
            self.message,
            self.hint,
            value,
            self.profile,
            self.theme,
        )

    def action(self, value: object) -> Result:
        return self.next(value)

    def render(self) -> str:
        if self.status not in VARIANTS:
            raise ValueError(f"Unsupported result status: {self.status}")
        profile = self.profile or plain_profile()
        content_width = max(24, profile.width - 6)
        heading = _heading(self.status, self.title, unicode=profile.supports_unicode)
        lines: list[Line] = [
            Line((Segment(part, f"{self.status} bold"),)) for part in wrap(heading, content_width)
        ]
        if self.message is not None:
            lines.extend(_labeled_lines("Detail: ", sanitize_line(self.message), content_width))
        if self.hint is not None:
            lines.extend(_labeled_lines("Hint: ", sanitize_line(self.hint), content_width))
        if self.next_action is not None:
            lines.extend(_labeled_lines("Next: ", sanitize_line(self.next_action), content_width))
        return render_panel_document(
            lines,
            title=_panel_title(self.status),
            style=self.status,
            padding=1,
            profile=profile,
            theme=self.theme,
        )

    def __str__(self) -> str:
        return Result(self.title, self.status, self.message, self.hint, self.next_action).render()


def _labeled_lines(label: str, text: str, width: int) -> list[Line]:
    wrapped = wrap(f"{label}{text}", width)
    out: list[Line] = []
    for idx, part in enumerate(wrapped):
        if idx == 0 and part.startswith(label):
            out.append(Line((Segment(label, "muted"), Segment(part[len(label) :]))))
        else:
            out.append(Line((Segment(part),)))
    return out


def _panel_title(status: Variant) -> str:
    if status == "success":
        return "Result"
    if status == "warning":
        return "Warning report"
    if status == "error":
        return "Error report"
    if status == "info":
        return "Info report"
    return "Result"


def _heading(status: Variant, title: object, *, unicode: bool) -> str:
    prefixes: dict[Variant, str] = {
        "success": "SUCCESS",
        "warning": "WARNING",
        "error": "ERROR",
        "info": "INFO",
        "neutral": "RESULT",
        "primary": "RESULT",
    }
    icons: dict[Variant, tuple[str, str]] = {
        "success": ("✓", "OK"),
        "warning": ("!", "WARN"),
        "error": ("×", "ERR"),
        "info": ("i", "INFO"),
        "neutral": ("•", "RESULT"),
        "primary": ("•", "RESULT"),
    }
    icon = icons[status][0] if unicode else icons[status][1]
    return f"{icon} {prefixes[status]}: {sanitize_line(title)}"
