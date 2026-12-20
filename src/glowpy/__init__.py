from __future__ import annotations

import sys
from collections.abc import Iterable, Mapping
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any

from .design.style import Style, StyleError, parse_style
from .design.themes import Theme
from .runtime.config import config, get_config, reset_config
from .runtime.log import Log
from .terminal.ansi import sanitize_text, strip_ansi
from .terminal.capabilities import CapabilityProfile, detect_capabilities, plain_profile
from .terminal.width import measure_width, truncate_width, wrap_width

if TYPE_CHECKING:
    from .components.badge import Badge as _Badge
    from .components.badge import BadgeAppearance as _BadgeAppearance
    from .components.command import CommandResult as _CommandResult
    from .components.command import OutputMode as _OutputMode
    from .components.group import Group as _Group
    from .components.page import Page as _Page
    from .components.panel import Panel as _Panel
    from .components.progress import Progress as _Progress
    from .components.prompt import ConfirmPrompt as _ConfirmPrompt
    from .components.prompt import InputPrompt as _InputPrompt
    from .components.report import Result as _Result
    from .components.section import Section as _Section
    from .components.spinner import Spinner as _Spinner
    from .components.stepper import Step as _Step
    from .components.stepper import Stepper as _Stepper
    from .components.stepper import StepStatus as _StepStatus
    from .components.summary import Summary as _Summary
    from .components.table import Table as _Table
    from .components.text import Text as _Text
    from .components.timeline import Timeline as _Timeline
    from .components.tree import Tree as _Tree
    from .design.variants import Variant as _Variant
    from .runtime.config import GlowConfig
    from .runtime.console import Console

__version__ = "2.0.0"

__all__ = [
    "__version__",
    "CapabilityProfile",
    "Console",
    "Log",
    "Style",
    "StyleError",
    "Theme",
    "badge",
    "checklist",
    "command_result",
    "config",
    "confirm",
    "detect_capabilities",
    "error",
    "group",
    "info",
    "input",
    "kv",
    "log",
    "measure_width",
    "panel",
    "page",
    "parse_style",
    "plain_profile",
    "print",
    "progress",
    "report",
    "reset_config",
    "result",
    "sanitize_text",
    "section",
    "spinner",
    "strip_ansi",
    "success",
    "status_table",
    "table",
    "task",
    "tasks",
    "text",
    "timeline",
    "tree",
    "truncate_width",
    "warning",
    "wrap_width",
]


_console_cache: ContextVar[tuple[tuple[GlowConfig, object, object], Console] | None] = ContextVar(
    "glowpy_console_cache",
    default=None,
)


def _console() -> Console:
    from .runtime.console import Console

    current = get_config()
    stdout = current.stdout if current.stdout is not None else sys.stdout
    stderr = current.stderr if current.stderr is not None else sys.stderr
    cached = _console_cache.get()
    if cached is not None:
        key = cached[0]
        if key[0] is current and key[1] is stdout and key[2] is stderr:
            return cached[1]
    console = Console(
        theme=current.theme,
        stdout=current.stdout,
        stderr=current.stderr,
        profile=current.profile,
    )
    _console_cache.set(((current, stdout, stderr), console))
    return console


def __getattr__(name: str) -> object:
    if name == "Console":
        from .runtime.console import Console

        globals()[name] = Console
        return Console
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def text(value: object, *, style: str | None = None) -> _Text:
    return _console().text(value, style=style)


def print(value: object = "", *, style: str | None = None, stderr: bool = False) -> None:
    _console().print(value, style=style, stderr=stderr)


def success(
    message: object,
    *,
    detail: object | None = None,
    hint: object | None = None,
    next_action: object | None = None,
    icon: bool = False,
    block: bool = False,
) -> None:
    _console().success(
        message,
        detail=detail,
        hint=hint,
        next_action=next_action,
        icon=icon,
        block=block,
    )


def warning(
    message: object,
    *,
    detail: object | None = None,
    hint: object | None = None,
    next_action: object | None = None,
    icon: bool = False,
    block: bool = False,
) -> None:
    _console().warning(
        message,
        detail=detail,
        hint=hint,
        next_action=next_action,
        icon=icon,
        block=block,
    )


def error(
    message: object,
    *,
    detail: object | None = None,
    hint: object | None = None,
    next_action: object | None = None,
    icon: bool = False,
    block: bool = False,
) -> None:
    _console().error(
        message,
        detail=detail,
        hint=hint,
        next_action=next_action,
        icon=icon,
        block=block,
    )


def info(
    message: object,
    *,
    detail: object | None = None,
    hint: object | None = None,
    next_action: object | None = None,
    icon: bool = False,
    block: bool = False,
) -> None:
    _console().info(
        message,
        detail=detail,
        hint=hint,
        next_action=next_action,
        icon=icon,
        block=block,
    )


def badge(
    label: object,
    *,
    variant: str | None = None,
    appearance: _BadgeAppearance = "filled",
) -> _Badge:
    return _console().badge(label, variant=variant, appearance=appearance)


def panel(
    content: object,
    *,
    title: str | None = None,
    style: str | None = None,
    padding: int = 1,
) -> _Panel:
    return _console().panel(content, title=title, style=style, padding=padding)


def group(items: Iterable[object], *, separator: str = "\n") -> _Group:
    return _console().group(items, separator=separator)


def page(*items: object, title: object | None = None, width: int | None = None) -> _Page:
    return _console().page(*items, title=title, width=width)


def table(rows: Iterable[Any]) -> _Table:
    return _console().table(rows)


def status_table(
    rows: Iterable[Any],
    *,
    columns: Iterable[str] | None = None,
    status: str = "status",
    numeric: Iterable[str] | None = None,
    width: int | None = None,
) -> _Table:
    return _console().status_table(
        rows,
        columns=columns,
        status=status,
        numeric=numeric,
        width=width,
    )


def progress(
    items: Iterable[Any] | None = None,
    *,
    total: int | None = None,
    label: str = "Working",
) -> _Progress[Any]:
    return _console().progress(items, total=total, label=label)


def spinner(label: str) -> _Spinner:
    return _console().spinner(label)


def input(message: str, *, default: str | None = None) -> _InputPrompt:
    return _console().input(message, default=default)


def confirm(message: str, *, default: bool = False) -> _ConfirmPrompt:
    return _console().confirm(message, default=default)


def tree(label: object, *children: _Tree) -> _Tree:
    return _console().tree(label, *children)


def checklist(
    title: object | None,
    items: Iterable[tuple[object, _StepStatus] | tuple[object, _StepStatus, object]],
) -> _Stepper:
    return _console().checklist(title, items)


def kv(
    values: Mapping[str, object] | Iterable[tuple[str, object]],
    *,
    title: object | None = None,
) -> _Summary:
    return _console().kv(values, title=title)


def section(title: object, *, style: str | None = "primary bold") -> _Section:
    return _console().section(title, style=style)


def result(title: object, *, status: _Variant = "success") -> _Result:
    return _console().result(title, status=status)


def command_result(
    command: object,
    *,
    exit_code: int,
    duration: object | None = None,
    cwd: object | None = None,
    stdout: object | None = None,
    stderr: object | None = None,
    max_lines: int = 8,
    output: _OutputMode = "tail",
    status: _Variant | None = None,
) -> _CommandResult:
    return _console().command_result(
        command,
        exit_code=exit_code,
        duration=duration,
        cwd=cwd,
        stdout=stdout,
        stderr=stderr,
        max_lines=max_lines,
        output=output,
        status=status,
    )


def timeline(title: object | None, events: Iterable[object]) -> _Timeline:
    return _console().timeline(title, events)


def task(
    label: object,
    status: _StepStatus = "pending",
    detail: object | None = None,
) -> _Step:
    return _console().task(label, status, detail)


def tasks(
    title: object | None,
    items: Iterable[_Step | tuple[object, _StepStatus] | tuple[object, _StepStatus, object]],
) -> _Stepper:
    return _console().tasks(title, items)


def report(
    title: object,
    *,
    facts: Mapping[str, object] | Iterable[tuple[str, object]] | None = None,
    checks: Iterable[_Step | tuple[object, _StepStatus] | tuple[object, _StepStatus, object]]
    | None = None,
    commands: Iterable[_CommandResult] | None = None,
    outcome: _Result | None = None,
    width: int | None = None,
) -> _Page:
    return _console().report(
        title,
        facts=facts,
        checks=checks,
        commands=commands,
        outcome=outcome,
        width=width,
    )


log = Log()
