from __future__ import annotations

import sys
from contextvars import ContextVar
from typing import TYPE_CHECKING

from .config import GlowConfig, get_config

if TYPE_CHECKING:
    from .console import Console

_log_console_cache: ContextVar[tuple[tuple[GlowConfig, object, object], Console] | None] = (
    ContextVar("glowpy_log_console_cache", default=None)
)


class Log:
    def __init__(self, console: Console | None = None) -> None:
        self._console = console

    @property
    def console(self) -> Console:
        from .console import Console

        if self._console is not None:
            return self._console
        current = get_config()
        stdout = current.stdout if current.stdout is not None else sys.stdout
        stderr = current.stderr if current.stderr is not None else sys.stderr
        cached = _log_console_cache.get()
        if cached is not None:
            key = cached[0]
            if key[0] is current and key[1] is stdout and key[2] is stderr:
                return cached[1]
        console = Console(
            theme=current.theme,
            stdout=current.stdout,
            stderr=current.stderr,
            profile=current.profile,
        )
        _log_console_cache.set(((current, stdout, stderr), console))
        return console

    def info(self, message: object) -> None:
        self.console.info(message)

    def warning(self, message: object) -> None:
        self.console.warning(message)

    def error(self, message: object, *, exc: BaseException | None = None) -> None:
        detail = str(exc) if exc else None
        self.console.error(message, detail=detail)
