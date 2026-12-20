from __future__ import annotations

from dataclasses import replace
from io import StringIO

import glowpy as glow
from glowpy.components.prompt import ConfirmPrompt, InputPrompt
from glowpy.components.tree import Tree
from glowpy.terminal.capabilities import plain_profile


def test_context_config_overrides_streams() -> None:
    stdout = StringIO()
    with glow.config(stdout=stdout, profile=plain_profile()):
        glow.success("Saved")

    assert stdout.getvalue() == "SUCCESS: Saved\n"


def test_context_config_is_reversible() -> None:
    stdout = StringIO()
    with glow.config(stdout=stdout, profile=plain_profile()):
        glow.info("Inside")

    assert stdout.getvalue() == "INFO: Inside\n"


def test_input_prompt_uses_default() -> None:
    prompt = InputPrompt("Name", default="Ada", input_fn=lambda _message: "")

    assert prompt.ask() == "Ada"


def test_confirm_prompt_accepts_yes() -> None:
    prompt = ConfirmPrompt("Continue", default=False, input_fn=lambda _message: "yes")

    assert prompt.ask() is True


def test_tree_renders_unicode_and_ascii() -> None:
    tree = Tree("root").add("api").add("worker")

    assert "root" in tree.render()
    assert "└──" in tree.render()

    ascii_tree = Tree("root", (Tree("api"),), replace(plain_profile(), unicode_level="ascii"))
    assert "`-- api" in ascii_tree.render()
