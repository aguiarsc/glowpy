from __future__ import annotations

from dataclasses import dataclass

from glowpy.design.style import Style, parse_style
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.ansi import sanitize_line, sanitize_text
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.render import render_text
from glowpy.terminal.width import measure_width


@dataclass(frozen=True)
class Panel:
    content: object
    title: str | None = None
    style_value: str | Style | None = None
    padding: int = 1
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def style(self, value: str | Style) -> Panel:
        return Panel(self.content, self.title, value, self.padding, self.profile, self.theme)

    def pad(self, value: int) -> Panel:
        if value < 0:
            raise ValueError("Panel padding must be >= 0")
        return Panel(self.content, self.title, self.style_value, value, self.profile, self.theme)

    def render(self) -> str:
        if self.padding < 0:
            raise ValueError("Panel padding must be >= 0")
        profile = self.profile or plain_profile()
        style = parse_style(self.style_value)
        raw_lines = sanitize_text(self.content).splitlines() or [""]
        if style.border == "none":
            if self.title is not None:
                raw_lines = [sanitize_line(self.title), *raw_lines]
            return render_text(
                "\n".join(raw_lines),
                style=style,
                profile=profile,
                theme=self.theme,
            )
        doc_lines = [Line((Segment(line),)) for line in raw_lines]
        return render_panel_document(
            doc_lines,
            title=self.title,
            style=style,
            padding=self.padding,
            profile=profile,
            theme=self.theme,
        )

    def __str__(self) -> str:
        return sanitize_text(self.content)


def render_panel_document(
    lines: list[Line],
    *,
    title: str | None = None,
    style: str | Style | None = None,
    padding: int = 1,
    profile: CapabilityProfile,
    theme: Theme,
) -> str:
    parsed = parse_style(style)
    body_lines = lines or [Line((Segment(""),))]
    clean_title = f" {sanitize_line(title)} " if title else ""
    content_width = max(line.width for line in body_lines)
    title_extra = measure_width(clean_title) + 1 if clean_title else 0
    min_width_for_title = max(0, title_extra - padding * 2 - 2)
    width = max(content_width, min_width_for_title)
    gap = " " * max(0, padding)
    top_left, top_right, bottom_left, bottom_right, horizontal, vertical = _border(
        parsed.border,
        ascii_only=not profile.supports_unicode or parsed.has("plain"),
    )
    inner_width = width + padding * 2

    border_style = _border_style(parsed, theme)
    title_style = _title_style(parsed)

    top_segments: list[Segment] = [Segment(top_left, border_style)]
    if clean_title:
        top_segments.append(Segment(horizontal, border_style))
        top_segments.append(Segment(clean_title, title_style))
        top_fill = horizontal * max(0, inner_width + 2 - measure_width(clean_title) - 1)
    else:
        top_fill = horizontal * (inner_width + 2)
    top_segments.append(Segment(top_fill + top_right, border_style))
    top_line = Line(tuple(top_segments))

    framed_body: list[Line] = []
    for line in body_lines:
        pad_after = " " * max(0, width - line.width)
        framed_body.append(
            Line(
                (
                    Segment(f"{vertical} {gap}", border_style),
                    *line.segments,
                    Segment(f"{pad_after}{gap} {vertical}", border_style),
                )
            )
        )

    bottom_line = Line(
        (Segment(bottom_left + horizontal * (inner_width + 2) + bottom_right, border_style),)
    )
    return Document.from_lines([top_line, *framed_body, bottom_line]).render(
        profile=profile,
        theme=theme,
    )


def _border_style(style: Style, theme: Theme) -> str | None:
    if style.semantic:
        return style.semantic
    if style.color:
        return style.color
    return theme.tokens.get("panel.border") or "muted"


def _title_style(style: Style) -> str:
    if style.semantic:
        return f"{style.semantic} bold"
    if style.color:
        return f"{style.color} bold"
    return "bold"


def _border(border: str | None, *, ascii_only: bool) -> tuple[str, str, str, str, str, str]:
    if border == "none":
        return ("", "", "", "", "", "")
    if ascii_only or border == "square":
        return ("+", "+", "+", "+", "-", "|")
    if border is None:
        return ("┌", "┐", "└", "┘", "─", "│")
    if border == "heavy":
        return ("┏", "┓", "┗", "┛", "━", "┃")
    return ("╭", "╮", "╰", "╯", "─", "│")
