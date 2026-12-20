from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import IO

from glowpy.design.themes import Theme
from glowpy.terminal.capabilities import CapabilityProfile


@dataclass(frozen=True)
class GlowConfig:
    theme: str | Theme = "default"
    profile: CapabilityProfile | None = None
    stdout: IO[str] | None = None
    stderr: IO[str] | None = None


DEFAULT_CONFIG = GlowConfig()
_config: ContextVar[GlowConfig] = ContextVar("glowpy_config", default=DEFAULT_CONFIG)


def get_config() -> GlowConfig:
    return _config.get()


@contextmanager
def config(
    *,
    theme: str | Theme | None = None,
    profile: CapabilityProfile | None = None,
    stdout: IO[str] | None = None,
    stderr: IO[str] | None = None,
) -> Generator[None]:
    current = get_config()
    next_config = GlowConfig(
        theme=current.theme if theme is None else theme,
        profile=current.profile if profile is None else profile,
        stdout=current.stdout if stdout is None else stdout,
        stderr=current.stderr if stderr is None else stderr,
    )
    token = _config.set(next_config)
    try:
        yield
    finally:
        _config.reset(token)


def reset_config() -> None:
    _config.set(DEFAULT_CONFIG)
