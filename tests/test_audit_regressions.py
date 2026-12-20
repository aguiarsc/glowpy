from __future__ import annotations

import logging
import time
from dataclasses import replace
from io import StringIO
from typing import Any, cast

import glowpy as glow
from glowpy.components.alert import Alert
from glowpy.components.badge import Badge
from glowpy.components.command import CommandResult
from glowpy.components.group import Group
from glowpy.components.panel import Panel
from glowpy.components.progress import Progress
from glowpy.components.spinner import Spinner
from glowpy.components.summary import Summary
from glowpy.components.table import Table
from glowpy.components.timeline import Timeline
from glowpy.integrations.logging import Handler
from glowpy.runtime.console import Console
from glowpy.terminal.capabilities import detect_capabilities, plain_profile
from glowpy.terminal.width import measure_width, wrap_width


def test_wrap_width_preserves_leading_indentation() -> None:
    assert wrap_width("  indented line", 40) == ["  indented line"]
    assert wrap_width("    four spaces", 40) == ["    four spaces"]
    assert wrap_width("  hello world", 8) == ["  hello", "world"]
    assert wrap_width("   ", 10) == ["   "]
    assert wrap_width("      x", 4) == ["    ", "  x"]


def test_command_result_preserves_stdout_indentation() -> None:
    rendered = CommandResult("cmd", 0, stdout="line1\n  indented").render()

    assert "  line1" in rendered
    assert "    indented" in rendered


def test_command_result_sanitizes_multiline_duration() -> None:
    rendered = CommandResult("cmd", 0, duration="1.2s\nextra").render()

    assert "duration: 1.2s extra" in rendered


def test_panel_expands_to_fit_long_title() -> None:
    rendered = Panel("ok", title="Very Long Panel Title Here").render()
    lines = rendered.splitlines()

    assert len(lines) == 3
    widths = {measure_width(line) for line in lines}
    assert len(widths) == 1
    assert "Very Long Panel Title Here" in lines[0]


def test_table_uses_free_width_for_long_columns() -> None:
    rows = [
        {
            "id": 1,
            "st": "ok",
            "n": 2,
            "desc": "a very long description that fits",
        }
    ]
    rendered = Table(rows, profile=plain_profile(width=80)).render()

    assert "a very long description that fits" in rendered
    assert "..." not in rendered


def test_table_group_and_timeline_materialize_generators() -> None:
    table = Table({"a": i} for i in range(2))
    assert table.render() == table.render()
    assert "0" in table.render()

    group = Group(f"item-{i}" for i in range(2))
    assert group.render() == group.render()
    assert "item-1" in group.render()

    timeline = Timeline("Run", ({"label": f"step-{i}", "status": "done"} for i in range(2)))
    assert timeline.render() == timeline.render()
    assert "step-1" in timeline.render()


def test_str_preserves_component_structure() -> None:
    bordered = Table([{"a": 1}]).style("bordered")
    assert "┌" in str(bordered)

    outlined = Badge("BETA", appearance="outline")
    assert str(outlined) == "<BETA>"

    boxed = Alert("Watch out", "warning", icon=True, block=True)
    assert "┌" in str(boxed)
    assert "✓" not in str(boxed)
    assert "!" in str(boxed)


def test_summary_normalizes_multiline_values() -> None:
    rendered = Summary({"note": "first\nsecond"}).render()

    assert rendered == "note : first second"


def test_progress_iter_sets_started_and_flushes_stream() -> None:
    class FlushTrackingIO(StringIO):
        def __init__(self) -> None:
            super().__init__()
            self.flushes = 0

        def flush(self) -> None:
            self.flushes += 1
            super().flush()

    stream = FlushTrackingIO()
    profile = replace(plain_profile(), is_tty=True, interactive=True)
    prog: Progress[int] = Progress(
        [1, 2],
        label="Sync",
        profile=profile,
        stream=stream,
        min_interval=0,
    )

    items = list(prog)
    assert items == [1, 2]
    assert prog.started > 0.0
    assert stream.flushes >= 2

    spinner_stream = FlushTrackingIO()
    with Spinner("Wait", profile=profile, stream=spinner_stream) as sp:
        sp.tick()
    assert spinner_stream.flushes >= 3


def test_progress_iter_reports_rate_after_threshold() -> None:
    stream = StringIO()
    prog: Progress[int] = Progress([1], label="Slow", profile=plain_profile(), stream=stream)
    for _ in prog:
        time.sleep(0.12)

    assert "/s" in stream.getvalue()


def test_capabilities_term_dumb_ci_and_non_utf_encoding() -> None:
    class FakeStream:
        def __init__(self, *, tty: bool, encoding: str | None = None) -> None:
            self._tty = tty
            self.encoding = encoding

        def isatty(self) -> bool:
            return self._tty

    dumb = detect_capabilities(cast(Any, FakeStream(tty=True)), {"TERM": "dumb"})
    assert dumb.color_level == "none"

    cp1252 = detect_capabilities(
        cast(Any, FakeStream(tty=False, encoding="cp1252")),
        {"LANG": "en_US.UTF-8"},
    )
    assert cp1252.unicode_level == "ascii"

    posix_locale = detect_capabilities(
        cast(Any, FakeStream(tty=False)),
        {"LC_ALL": "C"},
    )
    assert posix_locale.unicode_level == "ascii"

    azure = detect_capabilities(cast(Any, FakeStream(tty=False)), {"TF_BUILD": "True"})
    assert azure.is_ci

    gitlab = detect_capabilities(cast(Any, FakeStream(tty=False)), {"GITLAB_CI": "true"})
    assert gitlab.is_ci


def test_logging_handler_calls_handle_error_on_stream_failure() -> None:
    class BrokenStream(StringIO):
        def write(self, s: str) -> int:
            raise OSError("broken pipe")

    errors: list[logging.LogRecord] = []

    class TrackingHandler(Handler):
        def handleError(self, record: logging.LogRecord) -> None:
            errors.append(record)

    console = Console(stdout=BrokenStream(), stderr=BrokenStream(), profile=plain_profile())
    handler = TrackingHandler(console)
    record = logging.LogRecord("test", logging.ERROR, __file__, 1, "boom", (), None)

    handler.emit(record)

    assert errors == [record]


def test_log_console_caches_and_respects_config_context() -> None:
    first_console = glow.log.console
    second_console = glow.log.console
    assert first_console is second_console

    custom_out = StringIO()
    with glow.config(stdout=custom_out, profile=plain_profile()):
        scoped_console = glow.log.console
        assert scoped_console is not first_console
        glow.log.info("inside")

    assert custom_out.getvalue() == "INFO: inside\n"
    restored = glow.log.console
    assert restored is not scoped_console
    assert glow.log.console is restored


def test_page_propagates_profile_to_children_without_profile() -> None:
    ascii_profile = replace(plain_profile(), unicode_level="ascii")
    child = CommandResult("git status", 0, stdout="clean")

    rendered = glow.Console(profile=ascii_profile).page(child, title="Check").render()

    assert "+- Command succeeded" in rendered
    assert "┌" not in rendered


def test_result_wraps_long_detail_inside_panel_width() -> None:
    profile = plain_profile(width=48)
    rendered = (
        glow.Console(profile=profile)
        .result("Deploy warning", status="warning")
        .detail("a very long detail message that should wrap neatly inside the panel border")
        .render()
    )
    lines = rendered.splitlines()

    assert all(measure_width(line) <= 48 for line in lines)
    assert len({measure_width(line) for line in lines}) == 1


def test_visual_polish_unicode_table_alert_wrap_and_ansi_progress() -> None:
    ansi_profile = replace(
        plain_profile(width=48),
        is_tty=True,
        interactive=True,
        color_level="ansi16",
        unicode_level="unicode",
    )
    console = glow.Console(profile=ansi_profile)

    tbl = console.status_table(
        [{"name": "api", "count": 5, "status": "ok"}],
        columns=["name", "count", "status"],
        numeric=["count"],
    ).render()
    assert "├" in tbl and "┤" in tbl

    alert_box = Alert(
        "Long alert message",
        "error",
        detail="a long alert detail line that must wrap cleanly inside the box border",
        icon=True,
        block=True,
        profile=ansi_profile,
    ).render()
    assert all(measure_width(line) <= 48 for line in alert_box.splitlines())

    buf = StringIO()
    prog_console = glow.Console(stdout=buf, profile=ansi_profile)
    list(prog_console.progress([1, 2], label="Build"))
    assert "█" in buf.getvalue()

    prompt_seen: list[str] = []
    from glowpy.components.prompt import ConfirmPrompt, InputPrompt

    InputPrompt(
        "Tag", default="v1", console=console, input_fn=lambda p: prompt_seen.append(p) or ""
    ).ask()
    ConfirmPrompt(
        "Ship", default=True, console=console, input_fn=lambda p: prompt_seen.append(p) or ""
    ).ask()
    assert any("\x1b[" in p for p in prompt_seen)
