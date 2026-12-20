# Design Notes

Glowpy started as a small helper for scripts that people actually run in day-to-day work: deploys, database backups, ETL jobs, health checks, and CI summaries.

## Why keep it small

It is tempting for a terminal library to keep growing until it has a markup language, a Markdown renderer, syntax highlighting, traceback formatting, and a layout engine. Rich and Textual already do that very well.

Glowpy tries to stay on the other side of that line:

- **Zero runtime dependencies.** Adding it to a small script shouldn't pull in a tree of packages.
- **Fast import.** Scripts should start quickly, even on Windows.
- **Literal text by default.** Paths, JSON snippets, URLs, and subprocess logs often contain `[brackets]` or stray control characters. Glowpy strips ANSI/OSC/control sequences from user text and never parses inline markup.
- **Color only for meaning.** Structure stays sober (plain borders and text); color is reserved for status (`neutral`, `primary`, `success`, `warning`, `error`, `info`).
- **Predictable outside a nice terminal.** When output goes to a pipe, a log file, `NO_COLOR`, `TERM=dumb`, or CI, it falls back cleanly to plain text. On non-UTF8 streams or `C` locales it falls back to ASCII.
- **Display-width aware.** Wrapping and truncation account for East Asian wide characters and combining marks using Python's `unicodedata`.

## Things intentionally left out

- No inline markup syntax (`[bold red]...[/]`).
- No Markdown rendering, syntax highlighting, or custom traceback printer.
- No nested tables or full-screen TUI dashboards.
- No shell runner (use `subprocess.run` and pass the result to `command_result` or `CommandResult.from_completed_process`).
- No plugin system or big interactive form/prompt framework.
