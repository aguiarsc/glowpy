# Release Checklist

Everything here runs through `uv`.

## Before tagging a release

Run the full local verification pass:

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run python scripts/check_snippets.py
uv run python scripts/run_tests_stdlib.py
uv run python scripts/check_import_cost.py
uv run python scripts/check_release.py
uv build
uv run python scripts/check_release.py
uv run python scripts/check_wheel.py
```

## Quick sanity checks

- CI is green on Linux, macOS, and Windows (Python 3.10–3.14).
- `pyproject.toml`, `src/glowpy/__init__.py`, and `uv.lock` all have the same version.
- `dist/` only contains the sdist and wheel for the version being released, with no caches or local files inside.
- `check_wheel.py` can import `glowpy` cleanly from the built wheel.
- Import time stays under the budget (75 ms on Unix, 125 ms on Windows).
- Publishing goes through PyPI trusted publishing via `.github/workflows/publish.yml`.
