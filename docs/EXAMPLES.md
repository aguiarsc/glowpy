# Real-World Examples

All five recordings below were captured directly from real Python scripts doing real work (AST parsing, interactive prompts + `ruff`/release checks, SQLite ingestion, `tarfile`/SHA-256 restore checks, and stdlib `logging` triage).

## 1. Interactive Release Preflight

Shows `input`, `confirm`, `spinner`, Unicode `progress`, `badge`, `checklist`, `timeline`, and `result` running real metadata, import-budget, bytecode, and `ruff` checks.

<img src="assets/demo_release.gif" width="460" alt="Interactive release preflight" />

## 2. Codebase X-Ray (AST Inspector)

Walks `src/glowpy` with Python's `ast` module and `tomllib` to show `group` + `badge` (`filled`, `outline`, `subtle`), a rounded `panel`, a `tree` of subpackages, a bordered numeric `table`, and an inline `info` alert.

<img src="assets/demo_xray.gif" width="460" alt="Codebase X-Ray" />

## 3. CSV to SQLite ETL

Ingests CSV batches into a real SQLite database with `progress`, runs SQL integrity queries inside a `spinner`, highlights batches with rejected rows in `status_table`, and closes with `timeline` and `result`.

<img src="assets/demo_etl.gif" width="460" alt="CSV to SQLite ETL" />

## 4. Backup & Restore Verification

Archives real source files into a `.tar.gz`, verifies SHA-256 checksums and extraction count, and renders real `python -m tarfile -l` output via `CommandResult.from_completed_process`.

<img src="assets/demo_backup.gif" width="460" alt="Backup and restore check" />

## 5. SRE Log Triage & `logging.Handler` (TTY vs Pipe / `NO_COLOR`)

Wires Python's standard `logging` module to `glowpy.integrations.logging.Handler`, parses raw logs containing `[red]db_timeout[/red]` and stray ANSI escapes (`\x1b[31m...`), and compares the same script in a color TTY versus a piped `NO_COLOR=1` ASCII fallback.

<img src="assets/demo_triage.gif" width="460" alt="HTTP log triage TTY vs pipe" />
