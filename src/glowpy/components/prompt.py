from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import IO, TYPE_CHECKING

from glowpy.design.themes import DEFAULT_THEME
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.document import Document, Line, Segment

if TYPE_CHECKING:
    from glowpy.runtime.console import Console


@dataclass(frozen=True)
class InputPrompt:
    message: str
    default: str | None = None
    console: Console | None = None
    input_fn: Callable[[str], str] = input

    def ask(self) -> str:
        clean_msg = sanitize_line(self.message)
        suffix = f" [{sanitize_line(self.default)}]" if self.default is not None else ""
        if self.console is not None and self.console.profile.supports_ansi:
            prompt_text = Document.from_lines(
                [
                    Line(
                        (
                            Segment("? ", "info bold"),
                            Segment(clean_msg, "bold"),
                            Segment(suffix, "muted"),
                            Segment(": ", "muted"),
                        )
                    )
                ]
            ).render(profile=self.console.profile, theme=self.console.theme)
        else:
            prompt_text = f"{clean_msg}{suffix}: "
        value = self.input_fn(prompt_text)
        if value == "" and self.default is not None:
            return self.default
        return value


@dataclass(frozen=True)
class ConfirmPrompt:
    message: str
    default: bool = False
    console: Console | None = None
    input_fn: Callable[[str], str] = input
    output: IO[str] | None = None

    def ask(self) -> bool:
        clean_msg = sanitize_line(self.message)
        marker = "Y/n" if self.default else "y/N"
        if self.console is not None and self.console.profile.supports_ansi:
            prompt_text = Document.from_lines(
                [
                    Line(
                        (
                            Segment("? ", "info bold"),
                            Segment(clean_msg, "bold"),
                            Segment(f" [{marker}]", "muted"),
                            Segment(": ", "muted"),
                        )
                    )
                ]
            ).render(
                profile=self.console.profile,
                theme=self.console.theme if self.console else DEFAULT_THEME,
            )
        else:
            prompt_text = f"{clean_msg} [{marker}]: "
        value = self.input_fn(prompt_text).strip().lower()
        if not value:
            return self.default
        return value in {"y", "yes"}
