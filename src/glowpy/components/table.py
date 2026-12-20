from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, field, is_dataclass
from typing import Any

from glowpy.design.style import Style, parse_style
from glowpy.design.themes import DEFAULT_THEME, Theme
from glowpy.design.variants import label_for_status, variant_for_status
from glowpy.terminal.ansi import sanitize_line, sanitize_text
from glowpy.terminal.capabilities import CapabilityProfile, plain_profile
from glowpy.terminal.document import Document, Line, Segment
from glowpy.terminal.width import measure_width, pad_right, truncate_width

ALIGNMENTS = {"left", "right", "center"}
MAX_COLUMN_WIDTH = 40


@dataclass(frozen=True)
class Table:
    rows: Iterable[object]
    selected_columns: tuple[str, ...] | None = None
    alignments: dict[str, str] = field(default_factory=dict)
    max_width_value: int | None = None
    status_column: str | None = None
    style_value: str | Style | None = None
    profile: CapabilityProfile | None = None
    theme: Theme = DEFAULT_THEME

    def __post_init__(self) -> None:
        if not isinstance(self.rows, tuple):
            object.__setattr__(self, "rows", tuple(self.rows))

    def columns(self, *names: str) -> Table:
        return Table(
            self.rows,
            tuple(sanitize_line(name) for name in names),
            self.alignments,
            self.max_width_value,
            self.status_column,
            self.style_value,
            self.profile,
            self.theme,
        )

    def align(self, **columns: str) -> Table:
        invalid = {name: value for name, value in columns.items() if value not in ALIGNMENTS}
        if invalid:
            details = ", ".join(f"{name}={value!r}" for name, value in sorted(invalid.items()))
            raise ValueError(f"Unsupported table alignment: {details}")
        return Table(
            self.rows,
            self.selected_columns,
            {**self.alignments, **{sanitize_line(name): value for name, value in columns.items()}},
            self.max_width_value,
            self.status_column,
            self.style_value,
            self.profile,
            self.theme,
        )

    def max_width(self, value: int) -> Table:
        if value < 1:
            raise ValueError("Table max_width must be >= 1")
        return Table(
            self.rows,
            self.selected_columns,
            self.alignments,
            value,
            self.status_column,
            self.style_value,
            self.profile,
            self.theme,
        )

    def status(self, column: str = "status") -> Table:
        return Table(
            self.rows,
            self.selected_columns,
            self.alignments,
            self.max_width_value,
            sanitize_line(column),
            self.style_value,
            self.profile,
            self.theme,
        )

    def style(self, value: str | Style) -> Table:
        return Table(
            self.rows,
            self.selected_columns,
            self.alignments,
            self.max_width_value,
            self.status_column,
            value,
            self.profile,
            self.theme,
        )

    def render(self) -> str:
        if self.max_width_value is not None and self.max_width_value < 1:
            raise ValueError("Table max_width must be >= 1")
        invalid = {
            name: value for name, value in self.alignments.items() if value not in ALIGNMENTS
        }
        if invalid:
            details = ", ".join(f"{name}={value!r}" for name, value in sorted(invalid.items()))
            raise ValueError(f"Unsupported table alignment: {details}")
        profile = self.profile or plain_profile()
        style = parse_style(self.style_value)
        rows = [_normalize_row(row) for row in self.rows]
        columns = self.selected_columns or (tuple(rows[0].keys()) if rows else ())
        if not columns:
            return ""

        table_width = self.max_width_value or profile.width
        bordered = style.has("bordered") and table_width >= 5
        content_width = max(1, table_width - 4) if bordered else table_width
        columns = _fit_columns(columns, content_width)
        separator = _separator_text(len(columns), content_width)
        display_rows = [{column: row.get(column, "") for column in columns} for row in rows]
        widths = _column_widths(
            columns,
            display_rows,
            content_width,
            separator=separator,
            status_column=self.status_column,
        )

        unicode = profile.supports_unicode and not style.has("plain")
        header = _header_row(columns, widths, self.alignments, separator)
        data_lines = [
            _data_row(
                row,
                columns,
                widths,
                self.alignments,
                separator=separator,
                status_column=self.status_column,
            )
            for row in display_rows
        ]
        if bordered:
            lines = _with_border(header, data_lines, unicode=unicode)
        else:
            lines = [header, _separator(widths, separator, unicode=unicode), *data_lines]
        return Document.from_lines(lines).render(profile=profile, theme=self.theme)

    def __str__(self) -> str:
        return Table(
            self.rows,
            self.selected_columns,
            self.alignments,
            self.max_width_value,
            self.status_column,
            self.style_value,
        ).render()


def _column_widths(
    columns: tuple[str, ...],
    rows: list[dict[str, object]],
    content_width: int,
    *,
    separator: str,
    status_column: str | None,
) -> dict[str, int]:
    separator_width = measure_width(separator) * max(0, len(columns) - 1)
    available = max(len(columns), content_width - separator_width)
    widths = {
        column: min(
            MAX_COLUMN_WIDTH,
            max(
                1,
                measure_width(column),
                *(
                    measure_width(
                        label_for_status(row[column])
                        if column == status_column
                        else _cell_text(row[column])
                    )
                    for row in rows
                ),
            ),
        )
        for column in columns
    }

    while sum(widths.values()) > available:
        widest = max(widths, key=lambda column: widths[column])
        if widths[widest] <= 1:
            break
        widths[widest] -= 1
    return widths


def _fit_columns(columns: tuple[str, ...], content_width: int) -> tuple[str, ...]:
    if not columns:
        return columns
    if len(columns) <= content_width:
        return columns
    return columns[: max(1, content_width)]


def _separator_text(column_count: int, content_width: int) -> str:
    if column_count <= 1:
        return ""
    if column_count + 2 * (column_count - 1) <= content_width:
        return "  "
    if column_count + (column_count - 1) <= content_width:
        return " "
    return ""


def _header_row(
    values: tuple[str, ...],
    widths: dict[str, int],
    alignments: dict[str, str],
    separator: str,
) -> Line:
    return _join_segments(
        [
            Segment(_format_cell(value, widths[value], alignments.get(value, "left")), "bold")
            for value in values
        ],
        separator,
    )


def _separator(widths: dict[str, int], separator: str, *, unicode: bool) -> Line:
    dash = "─" if unicode else "-"
    return _join_segments([Segment(dash * width, "muted") for width in widths.values()], separator)


def _data_row(
    row: dict[str, object],
    columns: tuple[str, ...],
    widths: dict[str, int],
    alignments: dict[str, str],
    *,
    separator: str,
    status_column: str | None,
) -> Line:
    segments: list[Segment] = []
    for column in columns:
        raw = _cell_text(row[column])
        display = label_for_status(raw) if column == status_column else raw
        text = _format_cell(display, widths[column], alignments.get(column, "left"))
        variant = variant_for_status(raw) if column == status_column else None
        cell_style = f"{variant} bold" if variant in {"success", "warning", "error"} else variant
        segments.append(Segment(text, cell_style))
    return _join_segments(segments, separator)


def _join_segments(segments: list[Segment], separator: str) -> Line:
    joined: list[Segment] = []
    for index, segment in enumerate(segments):
        if index:
            joined.append(Segment(separator))
        joined.append(segment)
    return Line(tuple(joined))


def _with_border(header: Line, data_lines: list[Line], *, unicode: bool) -> list[Line]:
    all_rows = [header, *data_lines]
    width = max((line.width for line in all_rows), default=0)
    if unicode:
        top_l, top_r, mid_l, mid_r, bot_l, bot_r, horiz, vert = (
            "┌",
            "┐",
            "├",
            "┤",
            "└",
            "┘",
            "─",
            "│",
        )
    else:
        top_l, top_r, mid_l, mid_r, bot_l, bot_r, horiz, vert = (
            "+",
            "+",
            "+",
            "+",
            "+",
            "+",
            "-",
            "|",
        )
    top = Line((Segment(top_l + horiz * (width + 2) + top_r, "muted"),))
    divider = Line((Segment(mid_l + horiz * (width + 2) + mid_r, "muted"),))
    bottom = Line((Segment(bot_l + horiz * (width + 2) + bot_r, "muted"),))

    def frame(line: Line) -> Line:
        return Line(
            (
                Segment(f"{vert} ", "muted"),
                *line.segments,
                Segment(" " * max(0, width - line.width) + f" {vert}", "muted"),
            )
        )

    return [top, frame(header), divider, *(frame(row) for row in data_lines), bottom]


def _format_cell(value: str, width: int, align: str) -> str:
    value = truncate_width(value, width)
    if align == "right":
        return " " * max(0, width - measure_width(value)) + value
    if align == "center":
        padding = max(0, width - measure_width(value))
        left = padding // 2
        return " " * left + value + " " * (padding - left)
    return pad_right(value, width)


def _cell_text(value: object) -> str:
    return sanitize_text(value).replace("\n", " ")


def _normalize_row(row: object) -> dict[str, Any]:
    if is_dataclass(row) and not isinstance(row, type):
        return dict(asdict(row))
    if isinstance(row, Mapping):
        return {sanitize_line(key): value for key, value in row.items()}
    if isinstance(row, tuple):
        return {str(index): value for index, value in enumerate(row)}
    raise TypeError(f"Unsupported table row type: {type(row).__name__}")
