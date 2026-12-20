from __future__ import annotations

import atexit
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def clean_generated_artifacts() -> None:
    for path in ROOT.rglob("__pycache__"):
        shutil.rmtree(path, ignore_errors=True)
    for name in [".pytest_cache", ".ruff_cache", ".coverage"]:
        path = ROOT / name
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)


def pytest_sessionfinish(session: object, exitstatus: int) -> None:
    clean_generated_artifacts()


def pytest_unconfigure(config: object) -> None:
    clean_generated_artifacts()


atexit.register(clean_generated_artifacts)
