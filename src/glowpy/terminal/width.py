from __future__ import annotations

import unicodedata

from .ansi import sanitize_text, strip_ansi


def char_width(char: str) -> int:
    if not char:
        return 0
    if unicodedata.combining(char):
        return 0
    category = unicodedata.category(char)
    if category.startswith("C"):
        return 0
    if unicodedata.east_asian_width(char) in {"F", "W"}:
        return 2
    return 1


def measure_width(value: str) -> int:
    return sum(char_width(char) for char in strip_ansi(value))


def truncate_width(value: object, max_width: int, ellipsis: str = "...") -> str:
    value = sanitize_text(value)
    if max_width <= 0:
        return ""
    if measure_width(value) <= max_width:
        return value
    if max_width <= measure_width(ellipsis):
        return _take_width(ellipsis, max_width)

    target = max_width - measure_width(ellipsis)
    return _take_width(value, target) + ellipsis


def wrap_width(value: object, width: int) -> list[str]:
    value = sanitize_text(value)
    if width <= 0:
        return [""]
    if not value:
        return [""]

    lines: list[str] = []
    for source_line in value.splitlines() or [""]:
        leading = len(source_line) - len(source_line.lstrip(" "))
        indent = " " * leading
        rest = source_line[leading:]
        if not rest:
            lines.extend(_hard_wrap(indent, width) if indent else [""])
            continue
        if measure_width(indent) >= width:
            lines.extend(_hard_wrap(source_line, width))
            continue

        words = rest.split(" ")
        current = indent + words[0]
        for word in words[1:]:
            candidate = current + " " + word
            if measure_width(candidate) > width:
                lines.extend(_hard_wrap(current, width))
                current = word
            else:
                current = candidate
        lines.extend(_hard_wrap(current, width))
    return lines or [""]


def truncate(value: object, max_width: int, ellipsis: str = "...") -> str:
    return truncate_width(value, max_width, ellipsis)


def wrap(value: object, width: int) -> list[str]:
    return wrap_width(value, width)


def pad_right(value: str, width: int) -> str:
    return value + " " * max(0, width - measure_width(value))


def _hard_wrap(value: str, width: int) -> list[str]:
    if measure_width(value) <= width:
        return [value]
    lines: list[str] = []
    current = ""
    current_width = 0
    for char in value:
        char_display_width = char_width(char)
        if current and current_width + char_display_width > width:
            lines.append(current)
            current = char
            current_width = char_display_width
        else:
            current += char
            current_width += char_display_width
    if current:
        lines.append(current)
    return lines or [""]


def _take_width(value: str, width: int) -> str:
    current = 0
    out: list[str] = []
    for char in value:
        char_display_width = char_width(char)
        if current + char_display_width > width:
            break
        out.append(char)
        current += char_display_width
    return "".join(out)
