from __future__ import annotations

from typing import Any, cast

from pytest import MonkeyPatch

from glowpy.design.themes import DEFAULT_THEME, get_theme
from glowpy.terminal.ansi import strip_ansi
from glowpy.terminal.capabilities import detect_capabilities, plain_profile
from glowpy.terminal.render import render_badge_text, render_text
from glowpy.terminal.width import measure_width, truncate_width


class FakeStream:
    def __init__(self, is_tty: bool) -> None:
        self._is_tty = is_tty

    def isatty(self) -> bool:
        return self._is_tty


def test_plain_profile_renders_without_ansi() -> None:
    rendered = render_text(
        "[red]admin[/red]",
        style="success",
        profile=plain_profile(),
        theme=DEFAULT_THEME,
    )

    assert rendered == "[red]admin[/red]"
    assert strip_ansi(rendered) == rendered


def test_light_theme_differs_from_default_for_structure_and_info() -> None:
    from dataclasses import replace

    profile = replace(plain_profile(), color_level="ansi16")
    default = render_text("x", style="neutral", profile=profile, theme=get_theme("default"))
    light = render_text("x", style="neutral", profile=profile, theme=get_theme("light"))

    assert default != light
    assert get_theme("dark") is get_theme("default")


def test_ansi_profile_renders_color() -> None:
    profile = detect_capabilities(
        cast(Any, FakeStream(True)),
        {"FORCE_COLOR": "1", "LANG": "en_US.UTF-8"},
    )

    rendered = render_text("ok", style="success bold", profile=profile, theme=DEFAULT_THEME)

    assert "\x1b[" in rendered
    assert strip_ansi(rendered) == "ok"


def test_ansi_badge_uses_background_color() -> None:
    profile = detect_capabilities(
        cast(Any, FakeStream(True)),
        {"FORCE_COLOR": "1", "LANG": "en_US.UTF-8"},
    )

    rendered = render_badge_text("BETA", style="warning", profile=profile, theme=DEFAULT_THEME)

    assert "\x1b[" in rendered
    assert strip_ansi(rendered) == " BETA "


def test_ansi_badge_outline_and_subtle() -> None:
    profile = detect_capabilities(
        cast(Any, FakeStream(True)),
        {"FORCE_COLOR": "1", "LANG": "en_US.UTF-8"},
    )

    outline = render_badge_text(
        "DRY RUN",
        style="primary",
        appearance="outline",
        profile=profile,
        theme=DEFAULT_THEME,
    )
    subtle = render_badge_text(
        "INFO",
        style="info",
        appearance="subtle",
        profile=profile,
        theme=DEFAULT_THEME,
    )

    assert strip_ansi(outline) == "[DRY RUN]"
    assert strip_ansi(subtle) == " INFO "


def test_no_color_disables_ansi() -> None:
    profile = detect_capabilities(
        cast(Any, FakeStream(True)),
        {"NO_COLOR": "1", "LANG": "en_US.UTF-8"},
    )

    rendered = render_text("ok", style="success", profile=profile, theme=DEFAULT_THEME)

    assert rendered == "ok"


def test_empty_no_color_does_not_disable_ansi() -> None:
    profile = detect_capabilities(
        cast(Any, FakeStream(True)),
        {"NO_COLOR": "", "LANG": "en_US.UTF-8"},
    )

    assert not profile.no_color
    assert profile.color_level == "ansi16"


def test_explicit_empty_env_does_not_read_process_env(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("NO_COLOR", "1")

    profile = detect_capabilities(cast(Any, FakeStream(True)), {})

    assert not profile.no_color
    assert profile.color_level == "ansi16"


def test_explicit_zero_width_is_preserved() -> None:
    profile = detect_capabilities(cast(Any, FakeStream(True)), {}, width=0)

    assert profile.width == 0


def test_control_sequences_are_stripped_by_default() -> None:
    rendered = render_text("\x1b[31mpwn\x1b[0m", profile=plain_profile(), theme=DEFAULT_THEME)

    assert rendered == "pwn"


def test_osc_control_sequences_are_stripped_by_default() -> None:
    payload = "\x1b]8;;https://example.test\x07link\x1b]8;;\x07"

    assert render_text(payload, profile=plain_profile(), theme=DEFAULT_THEME) == "link"


def test_width_and_truncate_handle_wide_chars() -> None:
    assert measure_width("界") == 2
    assert truncate_width("abcdef", 4) == "a..."
    assert truncate_width("\x1b[31mabc\x1b[0m", 8) == "abc"
