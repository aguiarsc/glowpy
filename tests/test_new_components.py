from __future__ import annotations

from dataclasses import replace
from io import StringIO
from subprocess import CompletedProcess

import glowpy as glow
from glowpy.components.command import CommandResult
from glowpy.components.report import Result
from glowpy.components.section import Section
from glowpy.components.stepper import Stepper, make_steps
from glowpy.components.summary import Summary
from glowpy.components.table import Table
from glowpy.components.timeline import Timeline
from glowpy.runtime.console import Console
from glowpy.terminal.capabilities import plain_profile


def test_stepper_summary_section_and_report_render() -> None:
    assert "Deploy" in Stepper("Deploy", make_steps([("Build", "done")])).render()
    assert "service" in Summary({"service": "api"}, title="Target").render()
    assert "first" in Summary([("first", 1), ("second", 2)]).render()
    assert "Title" in Section("Title").render()
    assert (
        "Migration failed"
        in Result("Migration failed", status="error").suggest("retry").action("act").render()
    )


def test_report_supports_semantic_statuses() -> None:
    warning = Result("Deploy completed with warnings", status="warning").detail("1 warning")
    success = glow.result("Backup completed").action("ship audit log")

    assert isinstance(success, Result)
    assert "Warning report" in warning.render()
    assert "WARNING: Deploy completed with warnings" in warning.render()
    assert "Result" in success.render()
    assert "SUCCESS: Backup completed" in success.render()
    assert "Error report" in Result("Migration failed", status="error").render()


def test_command_result_is_literal_and_truncates_streams() -> None:
    rendered = CommandResult(
        "deploy [red]literal[/red]",
        exit_code=1,
        stdout="one\ntwo\nthree",
        stderr="\x1b[31mtimeout\x1b[0m",
        max_lines=2,
    ).render()

    assert "Command failed" in rendered
    assert "[red]literal[/red]" in rendered
    assert "one" not in rendered
    assert "three" in rendered
    assert "timeout" in rendered
    assert "\x1b[" not in rendered
    assert "... 1 lines omitted" in rendered


def test_command_result_ascii_fallback() -> None:
    profile = replace(plain_profile(), unicode_level="ascii")
    rendered = CommandResult("backup", 0, profile=profile).render()

    assert "+" in rendered
    assert "Command succeeded" in rendered


def test_command_result_wraps_long_lines_and_supports_modes() -> None:
    profile = replace(plain_profile(), width=36)
    rendered = CommandResult(
        "deploy service-with-a-very-long-name",
        0,
        stdout="first\nmiddle\nlast",
        max_lines=2,
        output="head-tail",
        status="warning",
        profile=profile,
    ).render()

    assert "Command warning" in rendered
    assert "first" in rendered
    assert "last" in rendered
    assert "middle" not in rendered
    assert "service-with-a-very-" in rendered
    assert "long-name" in rendered


def test_command_result_from_completed_process() -> None:
    process = CompletedProcess(
        args=["git", "status"],
        returncode=1,
        stdout="clean",
        stderr="failed",
    )

    rendered = CommandResult.from_completed_process(process).render()

    assert "$ ['git', 'status']" in rendered
    assert "exit: 1" in rendered
    assert "failed" in rendered


def test_timeline_renders_mapping_tuple_and_ascii_events() -> None:
    profile = replace(plain_profile(), unicode_level="ascii")
    rendered = Timeline(
        "Deploy timeline",
        [
            {"time": "10:00", "label": "Start", "status": "done", "detail": "ok"},
            ("Apply changes", "running", "47 pending"),
            ("10:03", "Validate", "warning", "annotations present"),
        ],
        profile=profile,
    ).render()

    assert "Deploy timeline" in rendered
    assert "DONE 10:00  Start  ok" in rendered
    assert "RUN Apply changes  47 pending" in rendered
    assert "WARN 10:03  Validate  annotations present" in rendered
    assert "\x1b[" not in rendered


def test_timeline_rejects_mapping_without_label() -> None:
    try:
        Timeline("Bad", [{"status": "done"}]).render()
    except TypeError as exc:
        assert "label or event" in str(exc)
    else:
        raise AssertionError("expected TypeError")


def test_console_new_component_factories() -> None:
    console = Console(stdout=StringIO(), profile=plain_profile())

    assert "Plan" in console.checklist("Plan", [("Build", "done")]).render()
    assert "a" in console.kv({"a": 1}).render()
    assert "Ops" in console.section("Ops").render()
    assert "Result" in console.result("Done").render()
    assert "Command succeeded" in console.command_result("true", exit_code=0).render()
    assert "Timeline" in console.timeline("Timeline", [("Done", "done")]).render()
    assert "Build" in console.tasks("Plan", [console.task("Build", "done")]).render()
    assert (
        "Deploy"
        in console.report(
            "Deploy",
            facts={"service": "api"},
            checks=[("Build", "done")],
            commands=[console.command_result("true", exit_code=0)],
            outcome=console.result("ok"),
        ).render()
    )


def test_top_level_new_component_factories() -> None:
    with glow.config(profile=plain_profile()):
        assert "Plan" in glow.checklist("Plan", [("Build", "done")]).render()
        assert "a" in glow.kv({"a": 1}).render()
        assert "Ops" in glow.section("Ops").render()
        assert "Result" in glow.result("Done").render()
        assert "Command succeeded" in glow.command_result("true", exit_code=0).render()
        assert "Timeline" in glow.timeline("Timeline", [("Done", "done")]).render()
        assert "Build" in glow.tasks("Plan", [glow.task("Build", "done")]).render()
        assert (
            "Deploy"
            in glow.report(
                "Deploy",
                facts={"service": "api"},
                checks=[("Build", "done")],
                commands=[glow.command_result("true", exit_code=0)],
                outcome=glow.result("ok"),
            ).render()
        )


def test_spinner_tick_and_interactive_output() -> None:
    profile = replace(plain_profile(), is_tty=True, interactive=True, unicode_level="unicode")
    stdout = StringIO()
    console = Console(stdout=stdout, profile=profile)

    with console.spinner("Deploy") as spinner:
        spinner.tick()

    assert "Deploy" in stdout.getvalue()
    assert "done in" in stdout.getvalue()


def test_progress_interactive_bar_output() -> None:
    profile = replace(plain_profile(), is_tty=True, interactive=True, unicode_level="unicode")
    stdout = StringIO()
    console = Console(stdout=stdout, profile=profile)

    list(console.progress([1, 2], label="Upload"))

    assert "[##################]" in stdout.getvalue()
    assert "100%" in stdout.getvalue()


def test_table_status_cells_keep_ansi_and_respect_width() -> None:
    profile = replace(plain_profile(), color_level="ansi16", width=24)
    rendered = (
        Table(
            [{"service": "payments-super-long-name", "status": "warning"}],
            profile=profile,
        )
        .columns("service", "status")
        .status()
        .max_width(24)
        .render()
    )

    assert "\x1b[" in rendered
    assert "WARNING" in rendered
    for line in rendered.splitlines():
        assert glow.measure_width(line) <= 24


def test_table_many_columns_still_respects_width() -> None:
    profile = plain_profile(width=8)
    rendered = Table([{str(index): "x" for index in range(5)}], profile=profile).render()

    for line in rendered.splitlines():
        assert glow.measure_width(line) <= 8


def test_command_result_head_tail_respects_single_line_limit() -> None:
    rendered = CommandResult(
        "cmd",
        0,
        stdout="first\nmiddle\nlast",
        max_lines=1,
        output="head-tail",
    ).render()

    assert "first" in rendered
    assert "middle" not in rendered
    assert "last" not in rendered
    assert "... 2 lines omitted" in rendered


def test_bordered_table_compacts_when_width_is_too_narrow_for_border() -> None:
    profile = plain_profile(width=4)
    rendered = Table([{"a": "wide", "b": "x"}], profile=profile).style("bordered").render()

    assert "+" not in rendered
    for line in rendered.splitlines():
        assert glow.measure_width(line) <= 4
