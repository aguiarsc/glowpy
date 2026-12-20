from __future__ import annotations

from dataclasses import dataclass, field

from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment


@dataclass(frozen=True)
class Tree:
    label: object
    children: tuple[Tree, ...] = field(default_factory=tuple)
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def add(self, label: object, *children: Tree) -> Tree:
        return Tree(
            self.label,
            (*self.children, Tree(label, children, self.profile, self.theme)),
            self.profile,
            self.theme,
        )

    def render(self) -> str:
        profile = self.profile or plain_profile()
        lines: list[Line] = [Line((Segment(sanitize_line(self.label), "bold"),))]
        for index, child in enumerate(self.children):
            last = index == len(self.children) - 1
            lines.extend(_render_child(child, "", last, profile))
        return Document.from_lines(lines).render(profile=profile, theme=self.theme)

    def __str__(self) -> str:
        return self.render()


def _render_child(
    node: Tree,
    prefix: str,
    last: bool,
    profile: CapabilityProfile,
) -> list[Line]:
    unicode = profile.supports_unicode
    branch = ("└── " if last else "├── ") if unicode else ("`-- " if last else "|-- ")
    child_prefix = ("    " if last else "│   ") if unicode else ("    " if last else "|   ")
    label_style = "bold" if node.children else None
    lines: list[Line] = [
        Line(
            (
                Segment(f"{prefix}{branch}", "muted"),
                Segment(sanitize_line(node.label), label_style),
            )
        )
    ]
    for index, child in enumerate(node.children):
        lines.extend(
            _render_child(
                child,
                prefix + child_prefix,
                index == len(node.children) - 1,
                profile,
            )
        )
    return lines
