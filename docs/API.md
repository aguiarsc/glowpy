# Glowpy 2.0 API

Everything in `glowpy.__all__` is part of the 2.0 public API and covered by tests.

## Top-level helpers

- `text(value, style=None)` — literal text renderable.
- `print(value="", style=None, stderr=False)` — writes one literal line to `stdout` (or `stderr`).
- `success(message, ...)`, `warning(message, ...)`, `error(message, ...)`, `info(message, ...)` — semantic status messages (`warning` and `error` write to `stderr`).
- `badge(label, variant=None, appearance="filled")` — compact label (`filled`, `subtle`, or `outline`).
- `panel(content, title=None, style=None, padding=1)` — bordered box around content.
- `group(items, separator="\n")` — joins renderables or plain values.
- `page(*items, title=None, width=None)` — composes multiple blocks into a single report view.
- `table(rows)` — renders dicts, tuples, or dataclasses as a table.
- `status_table(rows, columns=None, status="status", numeric=None, width=None)` — bordered table with semantic status labels and per-cell color.
- `checklist(title, items)` — renders a list of `(label, status[, detail])` tuples.
- `task(label, status="pending", detail=None)` — creates a single workflow step.
- `tasks(title, items)` — renders `task(...)` items or tuples.
- `timeline(title, events)` — renders timestamped or ordered events.
- `tree(label, *children)` — renders a simple nested tree.
- `kv(values, title=None)` — aligned `key : value` block.
- `section(title, style="primary bold")` — horizontal section divider.
- `result(title, status="success")` — final outcome box with `.detail()`, `.suggest()`, and `.action()`.
- `command_result(command, exit_code=..., ...)` — formats captured subprocess output (`stdout`/`stderr`, exit code, duration).
- `report(title, facts=None, checks=None, commands=None, outcome=None, width=None)` — shorthand for building a common `page(...)` report.
- `progress(items=None, total=None, label="Working")` — simple progress bar for loops or context managers.
- `spinner(label)` — minimal spinner in interactive terminals; single summary line in non-TTY.
- `input(message, default=None)` and `confirm(message, default=False)` — small prompt helpers.
- `config(...)` and `reset_config()` — context-local configuration (`theme`, `profile`, `stdout`, `stderr`).

## Lower-level types and integrations

- `Console`, `Log`, `CapabilityProfile`, `Style`, `StyleError`, and `Theme` are exported at top level for custom wiring.
- `CommandResult.from_completed_process(process, ...)` accepts a `subprocess.CompletedProcess`-like object and renders its `args`, `returncode`, `stdout`, and `stderr` without running anything itself.
- `glowpy.integrations.logging.Handler` routes Python `logging` records through a `Console` (`DEBUG`/`INFO` to `stdout`, `WARNING`/`ERROR` to `stderr`).
- `Console.alert(level, message, ...)` returns the underlying `Alert` renderable behind `success`/`warning`/`error`/`info`.

Component classes can still be imported from `glowpy.components.*` for typing, though the top-level factory functions are the main interface.

## Text safety and output behavior

- **Literal text:** Glowpy does not parse markup. ANSI, OSC, carriage returns, and control characters are stripped from user strings across static components, `progress`/`spinner`, and prompts.
- **Color & TTY detection:** Non-TTY streams, CI (`CI`, `GITHUB_ACTIONS`, `GITLAB_CI`, `TF_BUILD`), `TERM=dumb`, `NO_COLOR`, and `CLICOLOR=0` produce plain output with no ANSI escapes. `FORCE_COLOR` / `CLICOLOR_FORCE` can opt back into ANSI unless `NO_COLOR` or `CLICOLOR=0` is set.
- **Unicode fallback:** Legacy Windows consoles, `C`/`POSIX` locales, and non-UTF8 streams automatically fall back to ASCII borders and markers.
- **Line normalization:** Titles, labels, badges, keys, prompts, and table cells are normalized to single lines. Panel bodies and `command_result` `stdout`/`stderr` keep multiple lines and preserve indentation.
