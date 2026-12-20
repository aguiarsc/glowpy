from __future__ import annotations

import os
import platform
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import IO, Literal

ColorLevel = Literal["none", "ansi16", "ansi256", "truecolor"]
UnicodeLevel = Literal["ascii", "unicode", "emoji"]


@dataclass(frozen=True)
class CapabilityProfile:
    is_tty: bool
    is_ci: bool
    is_windows: bool
    is_legacy_windows: bool
    color_level: ColorLevel
    unicode_level: UnicodeLevel
    width: int
    height: int | None
    interactive: bool
    no_color: bool
    force_color: bool
    term: str | None

    @property
    def supports_ansi(self) -> bool:
        return self.color_level != "none"

    @property
    def supports_unicode(self) -> bool:
        return self.unicode_level in {"unicode", "emoji"}


def detect_capabilities(
    stream: IO[str] | None = None,
    env: Mapping[str, str] | None = None,
    color: ColorLevel | Literal["auto"] = "auto",
    unicode: UnicodeLevel | Literal["auto"] = "auto",
    width: int | None = None,
) -> CapabilityProfile:
    stream = stream or sys.stdout
    env = os.environ if env is None else env
    is_tty = bool(getattr(stream, "isatty", lambda: False)())
    is_ci = (
        _truthy(env.get("CI"))
        or _truthy(env.get("GITHUB_ACTIONS"))
        or _truthy(env.get("GITLAB_CI"))
        or _truthy(env.get("TF_BUILD"))
    )
    is_windows = platform.system().lower() == "windows"
    term = env.get("TERM")
    is_legacy_windows = is_windows and not env.get("WT_SESSION") and not env.get("ANSICON")
    if is_legacy_windows and is_tty and _enable_windows_vt(stream):
        is_legacy_windows = False
    no_color = bool(env.get("NO_COLOR")) or env.get("CLICOLOR") == "0"
    force_color = _truthy(env.get("FORCE_COLOR")) or _truthy(env.get("CLICOLOR_FORCE"))
    columns, lines = _terminal_size(stream, env)

    color_level = _color_level(env, is_tty, is_ci, no_color, force_color, color)
    unicode_level = _unicode_level(stream, env, is_tty, is_legacy_windows, unicode)
    return CapabilityProfile(
        is_tty=is_tty,
        is_ci=is_ci,
        is_windows=is_windows,
        is_legacy_windows=is_legacy_windows,
        color_level=color_level,
        unicode_level=unicode_level,
        width=columns if width is None else width,
        height=lines,
        interactive=is_tty and not is_ci,
        no_color=no_color,
        force_color=force_color,
        term=term,
    )


def plain_profile(width: int = 80) -> CapabilityProfile:
    return CapabilityProfile(
        is_tty=False,
        is_ci=False,
        is_windows=False,
        is_legacy_windows=False,
        color_level="none",
        unicode_level="unicode",
        width=width,
        height=None,
        interactive=False,
        no_color=False,
        force_color=False,
        term=None,
    )


_FALSY_VALUES = {"", "0", "false", "no", "off", "n"}


def _truthy(value: str | None) -> bool:
    return value is not None and value.strip().lower() not in _FALSY_VALUES


def _enable_windows_vt(stream: object) -> bool:
    """Enable VT processing on a modern Windows console.

    Returns True when the stream is a real console that supports (or now
    supports) ANSI escape sequences. Never raises; returns False on any failure
    so the caller falls back to legacy behaviour.
    """
    try:
        import ctypes

        fileno = stream.fileno()  # type: ignore[attr-defined]
    except (AttributeError, ValueError, OSError):
        return False
    handle_id = -11 if fileno == 1 else -12 if fileno == 2 else None
    if handle_id is None:
        return False
    enable_vt = 0x0004
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(handle_id)
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        if mode.value & enable_vt:
            return True
        return bool(kernel32.SetConsoleMode(handle, mode.value | enable_vt))
    except (OSError, AttributeError):
        return False


def _positive_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        parsed = int(value)
    except ValueError:
        return None
    return parsed if parsed > 0 else None


def _terminal_size(stream: object, env: Mapping[str, str]) -> tuple[int, int]:
    columns = _positive_int(env.get("COLUMNS"))
    lines = _positive_int(env.get("LINES"))
    if columns is None or lines is None:
        try:
            fileno = stream.fileno()  # type: ignore[attr-defined]
            size = os.get_terminal_size(fileno)
        except (AttributeError, ValueError, OSError):
            size = os.terminal_size((80, 24))
        columns = columns or size.columns
        lines = lines or size.lines
    return columns, lines


def _color_level(
    env: Mapping[str, str],
    is_tty: bool,
    is_ci: bool,
    no_color: bool,
    force_color: bool,
    explicit: ColorLevel | Literal["auto"],
) -> ColorLevel:
    if explicit != "auto":
        return explicit
    if no_color:
        return "none"
    if (env.get("TERM") or "").strip().lower() == "dumb":
        return "none"
    if not is_tty and not force_color:
        return "none"
    if force_color:
        return "ansi16"
    if is_ci:
        return "none"
    if env.get("COLORTERM") in {"truecolor", "24bit"}:
        return "truecolor"
    if "256color" in (env.get("TERM") or ""):
        return "ansi256"
    return "ansi16" if is_tty else "none"


def _unicode_level(
    stream: object,
    env: Mapping[str, str],
    is_tty: bool,
    is_legacy_windows: bool,
    explicit: UnicodeLevel | Literal["auto"],
) -> UnicodeLevel:
    if explicit != "auto":
        return explicit
    if is_legacy_windows:
        return "ascii"
    encoding = getattr(stream, "encoding", None)
    if isinstance(encoding, str) and encoding:
        normalized = encoding.lower().replace("_", "-")
        if "utf" not in normalized:
            return "ascii"
    lc_all = (env.get("LC_ALL") or "").strip().upper()
    lang_val = (env.get("LANG") or "").strip().upper()
    locale = lc_all or lang_val
    if locale in {"C", "POSIX"}:
        return "ascii"
    lang = f"{lc_all} {lang_val}"
    if "UTF-8" in lang or "UTF8" in lang:
        return "emoji" if is_tty else "unicode"
    return "unicode"
