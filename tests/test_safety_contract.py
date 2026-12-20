from __future__ import annotations

import re
from dataclasses import replace
from io import StringIO

from hypothesis import given, settings
from hypothesis import strategies as st

import glowpy as glow
from glowpy.components.prompt import ConfirmPrompt, InputPrompt
from glowpy.components.table import Table
from glowpy.terminal.ansi import strip_ansi

CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0d-\x1f\x7f]")

TEXT = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\n"),
    max_size=80,
)

DANGEROUS_TEXT = st.one_of(
    TEXT,
    st.sampled_from(
        [
            "\x1b[31mred\x1b[0m",
            "\x1b]8;;https://example.test\x07link\x1b]8;;\x07",
            "\rrewrite",
            "[red]literal[/red]",
            "界 wide value",
            "combining e\u0301 value",
            "https://example.test/[red]",
        ]
    ),
)


@given(DANGEROUS_TEXT)
@settings(max_examples=120)
def test_user_text_is_literal_and_control_free_in_plain_output(value: str) -> None:
    rendered = "\n".join(_render_surfaces(value, glow.plain_profile()))

    assert "\x1b" not in rendered
    assert "\r" not in rendered
    assert not CONTROL_RE.search(rendered)


@given(DANGEROUS_TEXT)
@settings(max_examples=80)
def test_user_text_control_sequences_do_not_survive_ansi_output(value: str) -> None:
    profile = replace(glow.plain_profile(), color_level="ansi16")
    rendered = "\n".join(_render_surfaces(value, profile))
    plain = strip_ansi(rendered)

    assert "\x1b" not in plain
    assert "\r" not in plain
    assert not CONTROL_RE.search(plain)


def test_multiline_table_cells_are_single_line_and_safe() -> None:
    rendered = (
        Table(
            [{"name": "api\nworker", "status": "ok\rrewrite"}],
            profile=glow.plain_profile(),
        )
        .status()
        .render()
    )

    assert "api worker" in rendered
    assert "\r" not in rendered
    assert "\x1b" not in rendered


def test_dynamic_surfaces_are_literal_and_control_free() -> None:
    payload = "\x1b[31mDeploy\x1b[0m\rrewrite"
    stdout = StringIO()
    console = glow.Console(stdout=stdout, profile=glow.plain_profile())

    list(console.progress([1], label=payload))
    with console.spinner(payload):
        pass
    input_seen = InputPrompt(payload, input_fn=lambda prompt: prompt).ask()
    prompt_seen: list[str] = []
    ConfirmPrompt(payload, input_fn=lambda prompt: prompt_seen.append(prompt) or "").ask()

    rendered = stdout.getvalue() + input_seen + "".join(prompt_seen)
    assert "\x1b" not in rendered
    assert "\r" not in rendered
    assert not CONTROL_RE.search(rendered)


def _render_surfaces(value: str, profile: glow.CapabilityProfile) -> list[str]:
    console = glow.Console(profile=profile)
    return [
        console.text(value).render(),
        console.badge(value).render(),
        console.panel(value, title=value).render(),
        console.group([value, console.text(value)]).render(),
        console.page(value, title=value).render(),
        console.table([{"value": value, "status": value}]).status().render(),
        console.status_table([{"value": value, "status": value}]).render(),
        console.tree(value, console.tree(value)).render(),
        console.checklist(value, [(value, "done", value)]).render(),
        console.kv({value: value}, title=value).render(),
        console.section(value).render(),
        console.result(value).detail(value).suggest(value).action(value).render(),
        console.command_result(value, exit_code=1, stdout=value, stderr=value).render(),
        console.timeline(value, [{"time": value, "label": value, "detail": value}]).render(),
    ]
