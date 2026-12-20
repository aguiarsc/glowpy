from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Mapping
from typing import IO, Any, cast

from glowpy.components.alert import Alert, AlertLevel
from glowpy.components.badge import Badge, BadgeAppearance
from glowpy.components.command import CommandResult, OutputMode
from glowpy.components.group import Group
from glowpy.components.page import Page
from glowpy.components.panel import Panel
from glowpy.components.progress import Progress
from glowpy.components.prompt import ConfirmPrompt, InputPrompt
from glowpy.components.report import Result
from glowpy.components.section import Section
from glowpy.components.spinner import Spinner
from glowpy.components.stepper import Step, Stepper, StepStatus, make_steps
from glowpy.components.summary import Summary
from glowpy.components.table import Table
from glowpy.components.text import Text
from glowpy.components.timeline import Timeline
from glowpy.components.tree import Tree
from glowpy.design.themes import Theme, get_theme
from glowpy.design.variants import Variant
from glowpy.terminal.capabilities import CapabilityProfile, detect_capabilities


class Console:
    def __init__(
        self,
        *,
        theme: str | Theme = "default",
        stdout: IO[str] | None = None,
        stderr: IO[str] | None = None,
        profile: CapabilityProfile | None = None,
    ) -> None:
        self.stdout = stdout or sys.stdout
        self.stderr = stderr or sys.stderr
        self.theme = get_theme(theme)
        self.profile = profile or detect_capabilities(self.stdout)

    def render(self, value: object) -> str:
        render = getattr(value, "render", None)
        return cast(Callable[[], str], render)() if callable(render) else self.text(value).render()

    def print(self, value: object = "", *, style: str | None = None, stderr: bool = False) -> None:
        output = self.text(value, style=style).render()
        stream = self.stderr if stderr else self.stdout
        stream.write(output + "\n")

    def text(self, value: object, *, style: str | None = None) -> Text:
        return Text(value, style, self.profile, self.theme)

    def alert(
        self,
        level: AlertLevel,
        message: object,
        *,
        detail: object | None = None,
        hint: object | None = None,
        next_action: object | None = None,
        icon: bool = False,
        block: bool = False,
    ) -> Alert:
        return Alert(
            message,
            level,
            detail,
            hint,
            next_action,
            icon,
            block,
            self.profile,
            self.theme,
        )

    def success(
        self,
        message: object,
        *,
        detail: object | None = None,
        hint: object | None = None,
        next_action: object | None = None,
        icon: bool = False,
        block: bool = False,
    ) -> None:
        self.stdout.write(
            self.alert(
                "success",
                message,
                detail=detail,
                hint=hint,
                next_action=next_action,
                icon=icon,
                block=block,
            ).render()
            + "\n"
        )

    def warning(
        self,
        message: object,
        *,
        detail: object | None = None,
        hint: object | None = None,
        next_action: object | None = None,
        icon: bool = False,
        block: bool = False,
    ) -> None:
        self.stderr.write(
            self.alert(
                "warning",
                message,
                detail=detail,
                hint=hint,
                next_action=next_action,
                icon=icon,
                block=block,
            ).render()
            + "\n"
        )

    def error(
        self,
        message: object,
        *,
        detail: object | None = None,
        hint: object | None = None,
        next_action: object | None = None,
        icon: bool = False,
        block: bool = False,
    ) -> None:
        self.stderr.write(
            self.alert(
                "error",
                message,
                detail=detail,
                hint=hint,
                next_action=next_action,
                icon=icon,
                block=block,
            ).render()
            + "\n"
        )

    def info(
        self,
        message: object,
        *,
        detail: object | None = None,
        hint: object | None = None,
        next_action: object | None = None,
        icon: bool = False,
        block: bool = False,
    ) -> None:
        self.stdout.write(
            self.alert(
                "info",
                message,
                detail=detail,
                hint=hint,
                next_action=next_action,
                icon=icon,
                block=block,
            ).render()
            + "\n"
        )

    def badge(
        self,
        label: object,
        *,
        variant: str | None = None,
        appearance: BadgeAppearance = "filled",
    ) -> Badge:
        return Badge(label, variant, appearance=appearance, profile=self.profile, theme=self.theme)

    def panel(
        self,
        content: object,
        *,
        title: str | None = None,
        style: str | None = None,
        padding: int = 1,
    ) -> Panel:
        return Panel(content, title, style, padding, self.profile, self.theme)

    def group(self, items: Iterable[object], *, separator: str = "\n") -> Group:
        return Group(items, separator, self.profile, self.theme)

    def page(
        self,
        *items: object,
        title: object | None = None,
        width: int | None = None,
    ) -> Page:
        return Page(items, title=title, width=width, profile=self.profile, theme=self.theme)

    def table(self, rows: Iterable[Any]) -> Table:
        return Table(rows, profile=self.profile, theme=self.theme)

    def status_table(
        self,
        rows: Iterable[Any],
        *,
        columns: Iterable[str] | None = None,
        status: str = "status",
        numeric: Iterable[str] | None = None,
        width: int | None = None,
    ) -> Table:
        table = Table(rows, profile=self.profile, theme=self.theme).status(status).style("bordered")
        if columns is not None:
            table = table.columns(*tuple(columns))
        if width is not None:
            table = table.max_width(width)
        alignments = {column: "right" for column in numeric or ()}
        return table.align(**alignments) if alignments else table

    def progress(
        self,
        items: Iterable[Any] | None = None,
        *,
        total: int | None = None,
        label: str = "Working",
    ) -> Progress[Any]:
        return Progress(items, total, label, self.profile, self.stdout)

    def spinner(self, label: str) -> Spinner:
        return Spinner(label, self.profile, self.stdout)

    def input(self, message: str, *, default: str | None = None) -> InputPrompt:
        return InputPrompt(message, default, self)

    def confirm(self, message: str, *, default: bool = False) -> ConfirmPrompt:
        return ConfirmPrompt(message, default, self)

    def tree(self, label: object, *children: Tree) -> Tree:
        return Tree(label, children, self.profile, self.theme)

    def checklist(
        self,
        title: object | None,
        items: Iterable[tuple[object, StepStatus] | tuple[object, StepStatus, object]],
    ) -> Stepper:
        return Stepper(title, make_steps(items), self.profile, self.theme)

    def kv(
        self,
        values: Mapping[str, object] | Iterable[tuple[str, object]],
        *,
        title: object | None = None,
    ) -> Summary:
        return Summary(values, title, self.profile, self.theme)

    def section(self, title: object, *, style: str | None = "primary bold") -> Section:
        return Section(title, style, self.profile, self.theme)

    def result(self, title: object, *, status: Variant = "success") -> Result:
        return Result(title, status=status, profile=self.profile, theme=self.theme)

    def command_result(
        self,
        command: object,
        *,
        exit_code: int,
        duration: object | None = None,
        cwd: object | None = None,
        stdout: object | None = None,
        stderr: object | None = None,
        max_lines: int = 8,
        output: OutputMode = "tail",
        status: Variant | None = None,
    ) -> CommandResult:
        return CommandResult(
            command,
            exit_code,
            duration=duration,
            cwd=cwd,
            stdout=stdout,
            stderr=stderr,
            max_lines=max_lines,
            output=output,
            status=status,
            profile=self.profile,
            theme=self.theme,
        )

    def timeline(self, title: object | None, events: Iterable[object]) -> Timeline:
        return Timeline(title, events, profile=self.profile, theme=self.theme)

    def task(
        self,
        label: object,
        status: StepStatus = "pending",
        detail: object | None = None,
    ) -> Step:
        return Step(label, status, detail)

    def tasks(
        self,
        title: object | None,
        items: Iterable[Step | tuple[object, StepStatus] | tuple[object, StepStatus, object]],
    ) -> Stepper:
        steps = tuple(
            item if isinstance(item, Step) else make_steps([item])[0]  # type: ignore[list-item]
            for item in items
        )
        return Stepper(title, steps, self.profile, self.theme)

    def report(
        self,
        title: object,
        *,
        facts: Mapping[str, object] | Iterable[tuple[str, object]] | None = None,
        checks: Iterable[Step | tuple[object, StepStatus] | tuple[object, StepStatus, object]]
        | None = None,
        commands: Iterable[CommandResult] | None = None,
        outcome: Result | None = None,
        width: int | None = None,
    ) -> Page:
        items: list[object] = []
        if facts is not None:
            items.append(self.kv(facts, title="Facts"))
        if checks is not None:
            items.append(self.tasks("Tasks", checks))
        if commands is not None:
            items.extend(commands)
        if outcome is not None:
            items.append(outcome)
        return self.page(*items, title=title, width=width)
