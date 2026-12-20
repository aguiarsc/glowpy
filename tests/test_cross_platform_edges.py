from __future__ import annotations

from dataclasses import replace
from io import StringIO
from typing import Any, cast

from glowpy.components.section import Section
from glowpy.components.stepper import Stepper, make_steps
from glowpy.components.table import Table
from glowpy.terminal.capabilities import detect_capabilities, plain_profile


def test_terminal_size_falls_back_for_streams_without_fileno() -> None:
    profile = detect_capabilities(stream=StringIO())

    assert profile.width == 80
    assert profile.height == 24


def test_terminal_size_honors_columns_and_lines_env() -> None:
    profile = detect_capabilities(stream=StringIO(), env={"COLUMNS": "120", "LINES": "40"})

    assert profile.width == 120
    assert profile.height == 40


def test_windows_vt_enable_is_safe_for_non_console_streams() -> None:
    class FakeTty:
        def isatty(self) -> bool:
            return True

    profile = detect_capabilities(stream=cast(Any, FakeTty()), env={"LANG": "en_US.UTF-8"})

    assert profile.is_tty
    assert profile.width >= 1


def test_windows_legacy_profile_uses_ascii_stepper_and_section() -> None:
    profile = detect_capabilities(
        env={"LANG": "C.UTF-8"},
        unicode="ascii",
        width=40,
    )

    assert "DONE Build" in Stepper("Plan", make_steps([("Build", "done")]), profile).render()
    assert "-" in Section("Plan", profile=profile).render()


def test_ci_like_falsy_values_are_not_treated_as_truthy() -> None:
    assert not detect_capabilities(stream=StringIO(), env={"CI": "false"}).is_ci
    assert not detect_capabilities(stream=StringIO(), env={"CI": "off"}).is_ci
    assert detect_capabilities(stream=StringIO(), env={"CI": "true"}).is_ci


def test_narrow_width_table_truncates_without_ansi() -> None:
    profile = replace(plain_profile(), width=24)
    rendered = (
        Table(
            [
                {
                    "service": "payments-super-long-name",
                    "status": "warning",
                    "owner": "team-platform",
                }
            ],
            profile=profile,
        )
        .columns("service", "status", "owner")
        .status()
        .render()
    )

    assert "..." in rendered
    assert "\x1b[" not in rendered
