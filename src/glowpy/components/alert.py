from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from glowpy.components.panel import render_panel_document
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import wrap

AlertLevel = Literal["success", "warning", "error", "info"]

PREFIXES: dict[AlertLevel, str] = {
    "success": "SUCCESS",
    "warning": "WARNING",
    "error": "ERROR",
    "info": "INFO",
}

ICONS: dict[AlertLevel, tuple[str, str]] = {
    "success": ("✓", "OK"),
    "warning": ("!", "WARN"),
    "error": ("×", "ERR"),
    "info": ("i", "INFO"),
}


@dataclass(frozen=True)
class Alert:
    message: object
    level: AlertLevel
    detail: object | None = None
    hint: object | None = None
    next_action: object | None = None
    icon: bool = False
    block: bool = False
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def render(self) -> str:
        profile = self.profile or plain_profile()
        prefix = PREFIXES[self.level]
        marker = ""
        if self.icon:
            icon = ICONS[self.level][0] if profile.supports_unicode else ICONS[self.level][1]
            marker = icon + " "
        head = Line(
            (
                Segment(f"{marker}{prefix}:", f"{self.level} bold"),
                Segment(f" {sanitize_line(self.message)}"),
            )
        )
        lines: list[Line] = [head]
        if self.detail is not None:
            lines.append(Line((Segment("Detail: ", "muted"), Segment(sanitize_line(self.detail)))))
        if self.hint is not None:
            lines.append(Line((Segment("Hint: ", "muted"), Segment(sanitize_line(self.hint)))))
        if self.next_action is not None:
            lines.append(
                Line((Segment("Next: ", "muted"), Segment(sanitize_line(self.next_action))))
            )
        if self.block:
            content_width = max(24, profile.width - 6)
            wrapped_lines: list[Line] = []
            head_prefix = f"{marker}{prefix}:"
            for idx, part in enumerate(
                wrap(f"{head_prefix} {sanitize_line(self.message)}", content_width)
            ):
                if idx == 0 and part.startswith(head_prefix):
                    wrapped_lines.append(
                        Line(
                            (
                                Segment(head_prefix, f"{self.level} bold"),
                                Segment(part[len(head_prefix) :]),
                            )
                        )
                    )
                else:
                    wrapped_lines.append(Line((Segment(part),)))
            for lbl, val in (
                ("Detail: ", self.detail),
                ("Hint: ", self.hint),
                ("Next: ", self.next_action),
            ):
                if val is None:
                    continue
                for idx, part in enumerate(wrap(f"{lbl}{sanitize_line(val)}", content_width)):
                    if idx == 0 and part.startswith(lbl):
                        wrapped_lines.append(
                            Line((Segment(lbl, "muted"), Segment(part[len(lbl) :])))
                        )
                    else:
                        wrapped_lines.append(Line((Segment(part),)))
            return render_panel_document(
                wrapped_lines,
                style=self.level,
                padding=1,
                profile=profile,
                theme=self.theme,
            )
        return Document.from_lines(lines).render(profile=profile, theme=self.theme)

    def __str__(self) -> str:
        return Alert(
            self.message,
            self.level,
            self.detail,
            self.hint,
            self.next_action,
            self.icon,
            self.block,
        ).render()
