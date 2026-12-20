from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from glowpy.components.panel import render_panel_document
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.design.variants import VARIANTS, Variant
from glowpy.terminal.ansi import sanitize_line
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Line, Segment
from glowpy.terminal.width import wrap

OutputMode = Literal["head", "tail", "head-tail"]
OUTPUT_MODES: tuple[OutputMode, ...] = ("head", "tail", "head-tail")


@dataclass(frozen=True)
class CommandResult:
    command: object
    exit_code: int
    duration: object | None = None
    cwd: object | None = None
    stdout: object | None = None
    stderr: object | None = None
    max_lines: int = 8
    output: OutputMode = "tail"
    status: Variant | None = None
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    @classmethod
    def from_completed_process(
        cls,
        process: Any,
        *,
        command: object | None = None,
        duration: object | None = None,
        cwd: object | None = None,
        max_lines: int = 8,
        output: OutputMode = "tail",
        status: Variant | None = None,
        profile: CapabilityProfile | None = None,
        theme: Theme = DEFAULT_THEME,
    ) -> CommandResult:
        return cls(
            command if command is not None else getattr(process, "args", ""),
            int(process.returncode),
            duration=duration,
            cwd=cwd,
            stdout=getattr(process, "stdout", None),
            stderr=getattr(process, "stderr", None),
            max_lines=max_lines,
            output=output,
            status=status,
            profile=profile,
            theme=theme,
        )

    def render(self) -> str:
        if self.max_lines < 0:
            raise ValueError("CommandResult max_lines must be >= 0")
        if self.output not in OUTPUT_MODES:
            raise ValueError(f"Unsupported command output mode: {self.output}")
        if self.status is not None and self.status not in VARIANTS:
            raise ValueError(f"Unsupported command status: {self.status}")
        profile = self.profile or plain_profile()
        status = self.status or ("success" if self.exit_code == 0 else "error")
        content_width = max(24, profile.width - 6)

        lines: list[Line] = []
        for idx, part in enumerate(
            _wrap_content(f"$ {sanitize_line(self.command)}", content_width)
        ):
            if idx == 0 and part.startswith("$ "):
                lines.append(Line((Segment("$ ", "muted"), Segment(part[2:], "bold"))))
            else:
                lines.append(Line((Segment(part, "bold"),)))

        if self.cwd is not None:
            for idx, part in enumerate(
                _wrap_content(f"cwd: {sanitize_line(self.cwd)}", content_width)
            ):
                if idx == 0 and part.startswith("cwd: "):
                    lines.append(Line((Segment("cwd: ", "muted"), Segment(part[5:]))))
                else:
                    lines.append(Line((Segment(part),)))

        exit_style = "success" if self.exit_code == 0 else "error bold"
        lines.append(Line((Segment("exit: ", "muted"), Segment(str(self.exit_code), exit_style))))
        if self.duration is not None:
            lines.append(
                Line((Segment("duration: ", "muted"), Segment(sanitize_line(self.duration))))
            )

        lines.extend(
            _stream_lines("stdout", self.stdout, self.max_lines, self.output, content_width)
        )
        lines.extend(
            _stream_lines(
                "stderr",
                self.stderr,
                self.max_lines,
                self.output,
                content_width,
                label_style="error",
                body_style="error" if self.exit_code != 0 else None,
            )
        )
        title = _title(status, self.exit_code)
        return render_panel_document(
            lines,
            title=title,
            style=status,
            padding=1,
            profile=profile,
            theme=self.theme,
        )

    def __str__(self) -> str:
        return CommandResult(
            self.command,
            self.exit_code,
            self.duration,
            self.cwd,
            self.stdout,
            self.stderr,
            self.max_lines,
            self.output,
            self.status,
        ).render()


def _stream_lines(
    name: str,
    value: object | None,
    max_lines: int,
    output: OutputMode,
    width: int,
    *,
    label_style: str = "muted",
    body_style: str | None = None,
) -> list[Line]:
    if value is None:
        return []
    text = str(value)
    if not text:
        return []
    raw_lines = text.splitlines()
    limit = max(0, max_lines)
    visible = _select_lines(raw_lines, limit, output)
    rendered: list[Line] = [Line((Segment(f"{name}:", label_style),))]
    for line in visible:
        for part in _wrap_content(f"  {line}", width):
            rendered.append(Line((Segment(part, body_style),)))
    omitted = len(raw_lines) - len(visible)
    if omitted > 0:
        rendered.append(Line((Segment(f"  ... {omitted} lines omitted", "muted italic"),)))
    return rendered


def _select_lines(lines: list[str], limit: int, output: OutputMode) -> list[str]:
    if limit == 0:
        return []
    if len(lines) <= limit:
        return lines
    if output == "head":
        return lines[:limit]
    if output == "tail":
        return lines[-limit:]
    head_count = (limit + 1) // 2
    tail_count = limit - head_count
    if tail_count == 0:
        return lines[:head_count]
    return [*lines[:head_count], *lines[-tail_count:]]


def _wrap_content(value: str, width: int) -> list[str]:
    return wrap(value, width)


def _title(status: Variant, exit_code: int) -> str:
    if status == "warning":
        return "Command warning"
    if status == "success":
        return "Command succeeded"
    if status == "error":
        return "Command failed"
    return f"Command exited {exit_code}"
