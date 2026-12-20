from __future__ import annotations

import logging

from glowpy.runtime.console import Console


class Handler(logging.Handler):
    """Logging handler that renders records through a Glowpy console.

    Records at ``WARNING`` and above are written to the console's stderr
    stream; ``INFO`` and ``DEBUG`` records are written to stdout. When both
    streams are captured together the two channels may interleave, so route
    them to separate destinations if strict ordering is required.
    """

    def __init__(self, console: Console | None = None) -> None:
        super().__init__()
        self.console = console or Console()

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            if record.levelno >= logging.ERROR:
                self.console.error(message)
            elif record.levelno >= logging.WARNING:
                self.console.warning(message)
            elif record.levelno >= logging.INFO:
                self.console.info(message)
            else:
                self.console.print(message, style="muted")
        except Exception:
            self.handleError(record)
