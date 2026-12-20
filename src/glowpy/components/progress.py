from __future__ import annotations

import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import IO, Generic, TypeVar

from glowpy.design.themes import DEFAULT_THEME
from glowpy.terminal.ansi import sanitize_text
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import measure_width

T = TypeVar("T")


@dataclass
class Progress(Generic[T]):
    items: Iterable[T] | None = None
    total: int | None = None
    label: str = "Working"
    profile: CapabilityProfile | None = None
    stream: IO[str] | None = None
    min_interval: float = 0.1
    bar_width: int = 18
    current: int = field(default=0, init=False)
    started: float = field(default=0.0, init=False)
    last_rendered: float = field(default=0.0, init=False)
    last_width: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        if self.total is not None and self.total < 0:
            raise ValueError("Progress total must be >= 0")
        if self.min_interval < 0:
            raise ValueError("Progress min_interval must be >= 0")
        if self.bar_width < 1:
            raise ValueError("Progress bar_width must be >= 1")

    def __iter__(self) -> Iterator[T]:
        if self.items is None:
            return
        self.current = 0
        self.started = time.monotonic()
        self.last_rendered = 0.0
        count = 0
        for item in self.items:
            count += 1
            self.current = count
            self._render(final=False)
            yield item
        self._finish(count)

    def __enter__(self) -> Progress[T]:
        self.current = 0
        self.started = time.monotonic()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if exc_type is None:
            self._finish(getattr(self, "current", 0))

    def update(self, amount: int = 1) -> None:
        self.current = getattr(self, "current", 0) + amount
        self._render(final=False)

    def _finish(self, count: int) -> None:
        self.current = count
        self._render(final=True)

    def _render(self, *, final: bool) -> None:
        stream = self.stream
        if stream is None:
            return
        profile = self.profile or plain_profile()
        now = time.monotonic()
        if not final and now - self.last_rendered < self.min_interval:
            return
        self.last_rendered = now
        total = self.total
        if total is None and self.items is not None and hasattr(self.items, "__len__"):
            total = len(self.items)  # type: ignore[arg-type]
        suffix = f"{self.current}/{total}" if total is not None else str(self.current)
        elapsed = max(0.001, now - (self.started or now))
        rate = self.current / elapsed if self.current else 0.0
        label = sanitize_text(self.label)

        use_rich_bar = profile.supports_ansi and profile.supports_unicode
        if total:
            ratio = min(1.0, self.current / total)
            done = int(self.bar_width * ratio)
            rem = self.bar_width - done
            if use_rich_bar:
                fill_style = "success" if final and ratio >= 1.0 else "info"
                segments: list[Segment] = [
                    Segment(f"{label}: "),
                    Segment("█" * done, fill_style),
                    Segment("░" * rem, "muted"),
                    Segment(f" {ratio:>4.0%}", "bold"),
                    Segment(f" {suffix}", "muted"),
                ]
                if final and self.current and elapsed >= 0.1:
                    segments.append(Segment(f" {rate:.1f}/s", "muted"))
                line = Document.from_lines([Line(tuple(segments))]).render(
                    profile=profile,
                    theme=DEFAULT_THEME,
                )
            else:
                bar = "#" * done + "-" * rem
                line = f"{label}: [{bar}] {ratio:>4.0%} {suffix}"
                if final and self.current and elapsed >= 0.1:
                    line = f"{line} {rate:.1f}/s"
        else:
            if profile.supports_ansi:
                segments = [Segment(f"{label}: "), Segment(suffix, "bold")]
                if final and self.current and elapsed >= 0.1:
                    segments.append(Segment(f" {rate:.1f}/s", "muted"))
                line = Document.from_lines([Line(tuple(segments))]).render(
                    profile=profile,
                    theme=DEFAULT_THEME,
                )
            else:
                line = f"{label}: {suffix}"
                if final and self.current and elapsed >= 0.1:
                    line = f"{line} {rate:.1f}/s"

        if profile.interactive:
            width = measure_width(line)
            clear = "\x1b[K" if profile.supports_ansi else " " * max(0, self.last_width - width)
            stream.write("\r" + line + clear)
            self.last_width = width
            if final:
                stream.write("\n")
            stream.flush()
        elif final:
            stream.write(line + "\n")
            stream.flush()
