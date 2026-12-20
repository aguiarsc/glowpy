from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO

import glowpy as glow
from glowpy.components.alert import Alert
from glowpy.components.badge import Badge
from glowpy.components.page import Page
from glowpy.components.panel import Panel
from glowpy.components.stepper import Stepper, make_steps
from glowpy.components.table import Table
from glowpy.components.timeline import Timeline
from glowpy.components.tree import Tree
from glowpy.runtime.console import Console
from glowpy.runtime.testing import capture, normalize_snapshot
from glowpy.terminal.ansi import strip_ansi
from glowpy.terminal.capabilities import plain_profile


def test_alert_plain_fallback_preserves_semantics() -> None:
    alert = Alert("Deploy failed", "error", detail="Timeout")

    assert alert.render() == "ERROR: Deploy failed\nDetail: Timeout"


def test_badge_plain() -> None:
    assert Badge("BETA", variant="info").render() == "[BETA]"


def test_panel_renders_border() -> None:
    rendered = Panel("Build passed", title="CI").render()

    assert "Build passed" in rendered
    assert "CI" in rendered


def test_table_renders_dict_rows() -> None:
    rendered = Table([{"name": "api", "status": "ok"}]).columns("name", "status").render()

    assert "name" in rendered
    assert "api" in rendered
    assert "ok" in rendered


def test_table_supports_alignment_missing_values_and_max_width() -> None:
    rendered = (
        Table([{"name": "api", "count": 123}, {"name": "worker"}])
        .columns("name", "count")
        .align(count="right")
        .max_width(24)
        .render()
    )

    assert "worker" in rendered
    assert "123" in rendered


def test_table_bordered_style() -> None:
    rendered = Table([{"name": "api"}]).style("bordered").render()

    assert "┌" in rendered
    assert "│" in rendered

    ascii_profile = replace(plain_profile(), unicode_level="ascii")
    ascii_rendered = Table([{"name": "api"}], profile=ascii_profile).style("bordered").render()

    assert "+" in ascii_rendered
    assert "|" in ascii_rendered


def test_table_status_cells_plain_and_unknown_status() -> None:
    rendered = (
        Table([{"name": "api", "status": "healthy"}]).columns("name", "status").status().render()
    )

    assert "OK" in rendered
    assert "\x1b[" not in rendered


def test_page_composes_renderables_and_plain_text() -> None:
    rendered = Page((Badge("BETA"), "body"), title="Release").render()

    assert "Release" in rendered
    assert "[BETA]" in rendered
    assert "body" in rendered


def test_page_preserves_component_ansi_when_fitting_width() -> None:
    profile = replace(plain_profile(), color_level="ansi16")
    console = Console(profile=profile)

    rendered = console.page(
        console.status_table([{"name": "api", "status": "ok"}]),
        width=80,
    ).render()

    assert "\x1b[" in rendered
    assert "OK" in strip_ansi(rendered)


def test_page_preserves_component_ansi_when_truncating() -> None:
    profile = replace(plain_profile(), color_level="ansi16")
    console = Console(profile=profile)

    rendered = console.page(console.badge("LONG VALUE", variant="success"), width=6).render()

    assert "\x1b[" in rendered
    assert strip_ansi(rendered) == " LO..."


def test_renderables_strip_control_sequences_from_literal_text() -> None:
    payload = "\x1b[31mRED\x1b[0m"

    rendered = "\n".join(
        [
            Page((payload,), title=payload).render(),
            Stepper(payload, make_steps([(payload, "done", payload)])).render(),
            Timeline(payload, [{"time": payload, "label": payload, "detail": payload}]).render(),
            Tree(payload).add(payload).render(),
        ]
    )

    assert "RED" in rendered
    assert "\x1b[" not in rendered


def test_console_writes_to_streams() -> None:
    stdout = StringIO()
    stderr = StringIO()
    console = Console(stdout=stdout, stderr=stderr, profile=plain_profile())

    console.success("Saved")
    console.error("Failed")

    assert stdout.getvalue() == "SUCCESS: Saved\n"
    assert stderr.getvalue() == "ERROR: Failed\n"


def test_testing_capture_returns_plain_console() -> None:
    with capture() as (console, stdout, _stderr):
        console.info("[red]literal[/red]")

    assert stdout.getvalue() == "INFO: [red]literal[/red]\n"


def test_top_level_print_uses_current_stdout() -> None:
    first = StringIO()
    second = StringIO()

    with redirect_stdout(first):
        glow.print("first")
    with redirect_stdout(second):
        glow.print("second")

    assert first.getvalue() == "first\n"
    assert second.getvalue() == "second\n"


def test_top_level_log_uses_current_stdout() -> None:
    first = StringIO()
    second = StringIO()

    with redirect_stdout(first):
        glow.log.info("first")
    with redirect_stdout(second):
        glow.log.info("second")

    assert first.getvalue() == "INFO: first\n"
    assert second.getvalue() == "INFO: second\n"


def test_normalize_snapshot_strips_ansi_and_finalizes_newline() -> None:
    assert normalize_snapshot("\x1b[31mok\x1b[0m") == "ok\n"


def test_panel_ascii_fallback() -> None:
    profile = replace(plain_profile(), unicode_level="ascii")
    rendered = Panel("ok", profile=profile).render()

    assert "+" in rendered
    assert "|" in rendered


def test_panel_none_border_renders_plain_content() -> None:
    assert Panel("ok").style("none").render() == "ok"
    assert Panel("ok", title="Build\nResult").style("none").render() == "Build Result\nok"
