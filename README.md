# Glowpy

A small Python library for making everyday ops and automation scripts easier to read.

I built this because I kept writing the same glue scripts — deploys, backups, data checks, CI helpers — where plain `print()` turns into a wall of text, but pulling in a full terminal framework felt like overkill. Glowpy has zero runtime dependencies, treats all user text as plain literals (so brackets or logs never get parsed as markup), and drops cleanly to plain text when output is piped or run in CI.

<p align="center">
  <img src="docs/assets/demo_release.gif" width="460" alt="Interactive release preflight demo" />
</p>

## In action

All recordings below come from real scripts running real workloads (AST inspection, SQLite ETL, `.tar.gz` backup verification, and dirty HTTP log triage):

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Codebase X-Ray</strong><br/>
      <sub><code>badge</code> · <code>panel (rounded)</code> · <code>tree</code> · <code>table</code> · <code>info</code></sub><br/><br/>
      <img src="docs/assets/demo_xray.gif" width="420" alt="Codebase X-Ray demo" />
    </td>
    <td align="center" width="50%">
      <strong>CSV → SQLite ETL</strong><br/>
      <sub><code>progress</code> · <code>spinner</code> · <code>kv</code> · <code>status_table</code> · <code>timeline</code></sub><br/><br/>
      <img src="docs/assets/demo_etl.gif" width="420" alt="CSV to SQLite ETL demo" />
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Backup &amp; Restore Check</strong><br/>
      <sub><code>progress</code> · <code>spinner</code> · <code>status_table</code> · <code>command_result</code></sub><br/><br/>
      <img src="docs/assets/demo_backup.gif" width="420" alt="Backup and restore verification demo" />
    </td>
    <td align="center" width="50%">
      <strong>Log Triage (TTY vs <code>NO_COLOR</code>)</strong><br/>
      <sub><code>logging.Handler</code> · <code>error(block=True)</code> · literal text</sub><br/><br/>
      <img src="docs/assets/demo_triage.gif" width="420" alt="HTTP log triage TTY vs pipe demo" />
    </td>
  </tr>
</table>

See [docs/EXAMPLES.md](docs/EXAMPLES.md) for notes on each recording.

## Install

```bash
uv add glowpy-cli
```

Requires Python 3.10+. No third-party runtime dependencies. The package is published as `glowpy-cli` on PyPI and imported as `glowpy` in Python.

## Quick look

Most scripts only need a handful of building blocks:

- `kv` and `status_table` for facts and check tables
- `checklist`, `tasks`, and `timeline` for step-by-step progress
- `command_result` for showing captured subprocess output
- `progress` and `spinner` for long loops
- `result`, `report`, and `page` for tying everything into a summary

```python
import glowpy as glow

print(
    glow.page(
        glow.kv(
            {
                "pipeline": "snowflake-dev-deploy",
                "run": "20260601.3",
                "agent": "Azure Pipelines 45",
            },
            title="Agent",
        ),
        glow.checklist(
            "Job setup",
            [
                ("Checkout repository", "done", "sparse checkout, main"),
                ("Install deploy tools", "done", "schemachange 3.2.1"),
                ("Run schemachange", "running", "47 pending changes"),
                ("Publish report", "pending"),
            ],
        ),
        glow.status_table(
            [
                {"object": "raw tables", "count": 2, "status": "ok"},
                {"object": "streams", "count": 2, "status": "ok"},
                {"object": "task monitor", "count": 1, "status": "warning"},
            ],
            columns=["object", "count", "status"],
            numeric=["count"],
        ),
        glow.command_result(
            "snowsql -q SHOW TASKS LIKE '%ETL%'",
            exit_code=0,
            duration="0.4s",
            stdout="DAILY_ORDERS_ETL\nCUSTOMER_SYNC",
        ),
        glow.timeline(
            "Deployment timeline",
            [
                {"time": "00:02", "label": "Apply raw tables", "status": "done"},
                {"time": "00:09", "label": "Create ETL tasks", "status": "done"},
                {"time": "00:14", "label": "Validate warning state", "status": "warning"},
            ],
        ),
        glow.result("Job succeeded with warnings", status="warning")
        .detail("47 Snowflake changes applied")
        .suggest("review Azure warning annotations")
        .action("publish deployment_report.md"),
        title="Snowflake DEV Deployment",
    ).render()
)
```

If you want a quicker shorthand for a standard summary, `report()` wires the common sections together:

```python
summary = glow.report(
    "Deploy",
    facts={"service": "billing-api", "env": "prod"},
    checks=[
        glow.task("Build image", "done"),
        glow.task("Run migrations", "warning", "manual review required"),
    ],
    commands=[
        glow.command_result("kubectl rollout status deploy/billing-api", exit_code=0),
    ],
    outcome=glow.result("Deploy completed with warnings", status="warning"),
)
```

For quick one-off status lines (`warning` and `error` go to `stderr`, `info` and `success` go to `stdout`):

```python
glow.success("Deploy completed")
glow.warning("Canary needs observation", detail="queue depth is rising", block=True)
glow.error("Migration failed", detail="database timeout")
glow.info("3 files changed")
```

The full public API is listed in [docs/API.md](docs/API.md).

## Safe fallback in pipes, logs, and CI

User strings are always literal — something like `[red]literal[/red]` or a raw log line with stray ANSI escapes is never interpreted as markup or allowed to mess up the terminal.

Before rendering, Glowpy checks the output stream and environment:

- Interactive TTY with color support -> ANSI color + Unicode
- `NO_COLOR`, `CLICOLOR=0`, `TERM=dumb`, CI, or non-TTY pipes -> plain text without escape codes
- Non-UTF8 streams, `LC_ALL=C`, or legacy Windows consoles -> ASCII borders and symbols

## When to use something else

If you need Markdown rendering, syntax highlighting, rich tracebacks, or complex layouts, use [Rich](https://github.com/Textualize/rich). If you are building an interactive terminal app, use [Textual](https://github.com/Textualize/textual).

Glowpy is intentionally much smaller: just clean status output for scripts, with zero dependencies and predictable plain-text fallback. See [docs/DESIGN.md](docs/DESIGN.md) for the scope notes.

## Examples

You can run any of the examples directly with `uv`:

```bash
uv run python examples/repo_health_check.py
uv run python examples/showcase.py
uv run python examples/recipes/github_actions_failure.py
uv run python examples/recipes/postgres_backup_restore.py
uv run python examples/recipes/incident_handoff.py
uv run python examples/recipes/arch_workstation_install.py
```

`repo_health_check.py` runs against the local git repository with live `progress`, `spinner`, and `subprocess` output. The scripts under `examples/recipes/` load JSON fixtures shaped like real tool output so you can see how full reports look when pasted into CI logs or Slack.

## Testing scripts that use Glowpy

`glowpy.runtime.testing.capture` gives you a plain `Console` backed by `StringIO` buffers:

```python
from glowpy.runtime.testing import capture


def test_output():
    with capture() as (console, stdout, stderr):
        console.success("Saved")

    assert stdout.getvalue() == "SUCCESS: Saved\n"
    assert stderr.getvalue() == ""
```

`normalize_snapshot()` is also available if you do snapshot testing and want to strip ANSI codes and normalize line endings.

## Development

The project uses `uv` for local dev and checks:

```bash
uv sync --extra dev
uv run pytest
uv run ruff check --no-cache .
uv run pyright
uv run python scripts/check_snippets.py
uv run python scripts/run_tests_stdlib.py
uv run python scripts/check_import_cost.py
uv run python scripts/check_release.py
```

See [docs/RELEASE.md](docs/RELEASE.md) for the release steps.
