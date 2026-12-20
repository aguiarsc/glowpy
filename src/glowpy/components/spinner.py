from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import IO

from glowpy.design.themes import DEFAULT_THEME
from glowpy.terminal.ansi import sanitize_text
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import measure_width


@dataclass
class Spinner:
    label: str
    profile: CapabilityProfile | None = None
    stream: IO[str] | None = None
    frames: tuple[str, ...] = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")
    started: float = field(default=0.0, init=False)
    frame_index: int = field(default=0, init=False)
    last_width: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        if not self.frames:
            raise ValueError("Spinner frames must not be empty")

    def __enter__(self) -> Spinner:
        self.started = time.monotonic()
        profile = self.profile or plain_profile()
        if profile.interactive and self.stream is not None:
            frame = self.frames[0] if profile.supports_unicode else "-"
            rendered = Document.from_lines(
                [Line((Segment(frame, "info"), Segment(f" {sanitize_text(self.label)}")))]
            ).render(profile=profile, theme=DEFAULT_THEME)
            self._write(self.stream, rendered, profile)
        return self

    def tick(self) -> None:
        profile = self.profile or plain_profile()
        if not profile.interactive or self.stream is None:
            return
        self.frame_index = (self.frame_index + 1) % len(self.frames)
        frame = self.frames[self.frame_index] if profile.supports_unicode else "-"
        rendered = Document.from_lines(
            [Line((Segment(frame, "info"), Segment(f" {sanitize_text(self.label)}")))]
        ).render(profile=profile, theme=DEFAULT_THEME)
        self._write(self.stream, f"\r{rendered}", profile)

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        profile = self.profile or plain_profile()
        if self.stream is None:
            return
        status = "failed" if exc_type else "done"
        elapsed = time.monotonic() - self.started if self.started else 0.0
        suffix = f"{status} in {elapsed:.1f}s"
        label = sanitize_text(self.label)
        if profile.interactive:
            mark = ("×" if exc_type else "✓") if profile.supports_unicode else "-"
            mark_style = "error bold" if exc_type else "success bold"
            rendered = Document.from_lines(
                [
                    Line(
                        (
                            Segment(mark, mark_style),
                            Segment(f" {label}"),
                            Segment(f": {suffix}", "muted"),
                        )
                    )
                ]
            ).render(profile=profile, theme=DEFAULT_THEME)
            self._write(self.stream, f"\r{rendered}", profile)
            self.stream.write("\n")
            self.stream.flush()
        else:
            self.stream.write(f"{label}: {suffix}\n")
            self.stream.flush()

    def _write(self, stream: IO[str], line: str, profile: CapabilityProfile) -> None:
        visible = line[1:] if line.startswith("\r") else line
        width = measure_width(visible)
        clear = "\x1b[K" if profile.supports_ansi else " " * max(0, self.last_width - width)
        stream.write(line + clear)
        stream.flush()
        self.last_width = width
