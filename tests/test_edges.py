from __future__ import annotations

import logging
from dataclasses import dataclass
from io import StringIO
from typing import Any, cast

import pytest

from glowpy.components.alert import Alert
from glowpy.components.badge import Badge
from glowpy.components.command import CommandResult
from glowpy.components.group import Group
from glowpy.components.panel import Panel
from glowpy.components.progress import Progress
from glowpy.components.section import Section
from glowpy.components.spinner import Spinner
from glowpy.components.stepper import Stepper, make_steps
from glowpy.components.summary import Summary
from glowpy.components.table import Table
from glowpy.components.text import Text
from glowpy.components.timeline import Timeline
from glowpy.components.tree import Tree
from glowpy.design.themes import DEFAULT_THEME, get_theme
from glowpy.integrations.logging import Handler
from glowpy.runtime.config import config, get_config, reset_config
from glowpy.runtime.console import Console
from glowpy.terminal.capabilities import detect_capabilities, plain_profile
from glowpy.terminal.width import char_width, measure_width, pad_right, wrap_width


@dataclass
class Row:
    name: str
    count: int


def test_table_supports_dataclasses_tuples_and_errors() -> None:
    assert "api" in Table([Row("api", 2)]).columns("name", "count").render()
    assert "0" in Table([("api", "ok")]).render()

    try:
        Table([object()]).render()
    except TypeError:
        pass
    else:
        raise AssertionError("expected TypeError")


def test_table_center_alignment_and_str() -> None:
    table = Table([{"name": "api"}]).align(name="center")

    assert "api" in table.render()
    assert "api" in str(table)


def test_group_renders_renderables_and_str() -> None:
    group = Group([Badge("A"), "b"])

    assert group.render() == "[A]\nb"
    assert str(group) == "[A]\nb"


def test_panel_border_variants_and_str() -> None:
    assert "+" in Panel("x").style("square").render()
    assert "┏" in Panel("x").style("heavy").render()
    assert "x" in str(Panel("x"))


def test_text_and_badge_style_and_str() -> None:
    assert Text("hello").style("bold").render() == "hello"
    assert str(Text("hello")) == "hello"
    assert Badge("B").style("success").render() == "[B]"
    assert str(Badge("B")) == "[B]"
    assert str(Badge("\x1b[31mB\x1b[0m\rX")) == "[BX]"


def test_panel_str_is_sanitized() -> None:
    assert str(Panel("\x1b[31mBAD\x1b[0m\rX")) == "BADX"


def test_invalid_badge_variant_raises_value_error() -> None:
    try:
        Badge("B", variant="bad").render()
    except ValueError as exc:
        assert "Unsupported badge variant" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_invalid_step_status_raises_value_error() -> None:
    try:
        Console(profile=plain_profile()).tasks(None, [("Build", cast(Any, "bad"))]).render()
    except ValueError as exc:
        assert "Unsupported step status" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_capability_branches() -> None:
    profile = detect_capabilities(
        None,
        {"TERM": "xterm-256color", "COLORTERM": "truecolor", "LANG": "C.UTF-8"},
        color="ansi256",
        unicode="ascii",
        width=42,
    )

    assert profile.color_level == "ansi256"
    assert profile.unicode_level == "ascii"
    assert profile.width == 42


def test_ci_disables_ansi_even_when_stream_is_tty() -> None:
    class TtyStream(StringIO):
        def isatty(self) -> bool:
            return True

    profile = detect_capabilities(
        TtyStream(),
        {"CI": "1", "COLORTERM": "truecolor", "LANG": "C.UTF-8"},
    )

    assert profile.color_level == "none"
    assert not profile.supports_ansi
    assert not profile.interactive


def test_width_helpers() -> None:
    assert char_width("\x00") == 0
    assert char_width("\u0301") == 0
    assert wrap_width("hello world", 5) == ["hello", "world"]
    assert all(measure_width(line) <= 10 for line in wrap_width("界" * 12, 10))
    assert pad_right("界", 4) == "界  "


def test_tabs_are_expanded_so_width_matches_rendered_text() -> None:
    from glowpy.terminal.ansi import sanitize_text

    rendered = sanitize_text("a\tb")
    assert "\t" not in rendered
    assert measure_width(rendered) == len(rendered)
    assert sanitize_text("x\ty").startswith("x")


def test_config_reset_and_theme_lookup() -> None:
    with config(theme="mono"):
        assert get_config().theme == "mono"
    reset_config()
    assert get_config().theme == "default"
    assert get_theme("missing") == DEFAULT_THEME


def test_logging_handler_levels() -> None:
    stdout = StringIO()
    stderr = StringIO()
    console = Console(stdout=stdout, stderr=stderr, profile=plain_profile())
    handler = Handler(console)

    for level in [logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR]:
        handler.emit(logging.LogRecord("x", level, __file__, 1, "msg", (), None))

    assert "msg" in stdout.getvalue()
    assert "WARNING: msg" in stderr.getvalue()
    assert "ERROR: msg" in stderr.getvalue()


def test_structural_labels_are_single_line() -> None:
    assert Section("A\nB").render().splitlines() == [Section("A B").render()]

    panel = Panel("x", title="T\nU").render()
    assert "T U" in panel.splitlines()[0]
    assert len(panel.splitlines()) == 3

    assert "Target Name" in Summary({"service\nname": "api"}, title="Target\nName").render()
    assert "service name" in Summary({"service\nname": "api"}).render()
    assert "Deploy Plan" in Stepper("Deploy\nPlan", make_steps([("Build\nimage", "done")])).render()
    assert "Deploy timeline" in Timeline("Deploy\ntimeline", [("Apply\nchanges", "done")]).render()
    assert "root node" in Tree("root\nnode").add("child\nnode").render()
    assert Badge("BETA\n1").render() == "[BETA 1]"


def test_alert_block_uses_display_width() -> None:
    rendered = Alert("界界", "warning", block=True).render()
    widths = {measure_width(line) for line in rendered.splitlines()}

    assert len(widths) == 1


def test_invalid_rendering_arguments_raise_value_error() -> None:
    with pytest.raises(ValueError, match="max_width"):
        Table([{"a": "x"}]).max_width(0)

    with pytest.raises(ValueError, match="alignment"):
        Table([{"a": "x"}]).align(a="middle")

    with pytest.raises(ValueError, match="padding"):
        Panel("x").pad(-1)

    with pytest.raises(ValueError, match="max_lines"):
        CommandResult("cmd", 0, max_lines=-1).render()

    with pytest.raises(ValueError, match="output mode"):
        CommandResult("cmd", 0, output=cast(Any, "last")).render()

    with pytest.raises(ValueError, match="total"):
        Progress(total=-1)

    with pytest.raises(ValueError, match="bar_width"):
        Progress(bar_width=0)

    with pytest.raises(ValueError, match="frames"):
        Spinner("x", frames=())
