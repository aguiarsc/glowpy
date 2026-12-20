from __future__ import annotations

import logging
from dataclasses import replace
from io import StringIO

from glowpy.components.progress import Progress
from glowpy.components.spinner import Spinner
from glowpy.integrations.logging import Handler
from glowpy.runtime.console import Console
from glowpy.terminal.capabilities import plain_profile


def test_progress_iterates_items_in_plain_mode_without_output() -> None:
    seen = list(Progress([1, 2, 3], label="Upload", profile=plain_profile()))

    assert seen == [1, 2, 3]


def test_console_progress_writes_stable_plain_summary() -> None:
    stdout = StringIO()
    console = Console(stdout=stdout, profile=plain_profile())

    assert list(console.progress([1, 2, 3], label="Upload")) == [1, 2, 3]

    assert stdout.getvalue().startswith("Upload: [##################] 100% 3/3")


def test_console_progress_context_writes_manual_summary() -> None:
    stdout = StringIO()
    console = Console(stdout=stdout, profile=plain_profile())

    with console.progress(total=10, label="Deploy") as bar:
        bar.update(4)
        bar.update(6)

    assert stdout.getvalue().startswith("Deploy: [##################] 100% 10/10")


def test_spinner_plain_mode_is_stable() -> None:
    with Spinner("Deploy", profile=plain_profile()):
        pass


def _interactive_profile(*, ansi: bool):
    return replace(
        plain_profile(),
        is_tty=True,
        interactive=True,
        color_level="ansi16" if ansi else "none",
    )


def test_interactive_progress_clears_line_with_ansi() -> None:
    stdout = StringIO()
    profile = _interactive_profile(ansi=True)
    with Progress(total=10, label="Deploy", profile=profile, stream=stdout) as bar:
        bar.update(10)

    assert "\x1b[K" in stdout.getvalue()


def test_interactive_progress_clears_line_with_padding_when_no_ansi() -> None:
    stdout = StringIO()
    profile = _interactive_profile(ansi=False)
    bar = Progress(total=10, label="Deploy", profile=profile, stream=stdout)
    bar.last_width = 80
    bar.__enter__()
    bar.update(10)
    bar.__exit__(None, None, None)

    assert "\x1b" not in stdout.getvalue()


def test_interactive_spinner_clears_line_with_ansi() -> None:
    stdout = StringIO()
    profile = _interactive_profile(ansi=True)
    with Spinner("Deploy", profile=profile, stream=stdout) as spinner:
        spinner.tick()

    assert "\x1b[K" in stdout.getvalue()


def test_console_spinner_writes_stable_plain_status() -> None:
    stdout = StringIO()
    console = Console(stdout=stdout, profile=plain_profile())

    with console.spinner("Deploy"):
        pass

    assert stdout.getvalue().startswith("Deploy: done in")


def test_logging_handler_uses_console_without_global_install() -> None:
    stdout = StringIO()
    stderr = StringIO()
    console = Console(stdout=stdout, stderr=stderr, profile=plain_profile())
    handler = Handler(console)
    record = logging.LogRecord("x", logging.ERROR, __file__, 1, "Broken", (), None)

    handler.emit(record)

    assert stderr.getvalue() == "ERROR: Broken\n"
