from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from io import StringIO

from glowpy.terminal.ansi import strip_ansi
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile

from .console import Console


@dataclass(frozen=True)
class CapturedOutput:
    stdout: str
    stderr: str


@contextmanager
def capture(
    profile: CapabilityProfile | None = None,
) -> Generator[tuple[Console, StringIO, StringIO]]:
    stdout = StringIO()
    stderr = StringIO()
    console = Console(stdout=stdout, stderr=stderr, profile=profile or plain_profile())
    yield console, stdout, stderr


def normalize_snapshot(value: str) -> str:
    return strip_ansi(value).replace("\r\n", "\n").rstrip() + "\n"
