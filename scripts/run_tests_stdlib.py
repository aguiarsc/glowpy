from __future__ import annotations

import importlib
import inspect
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    failures: list[str] = []
    skipped: list[str] = []
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        try:
            module = importlib.import_module(f"tests.{path.stem}")
        except ModuleNotFoundError as exc:
            skipped.append(f"{path.name} (missing {exc.name})")
            continue
        for name, value in inspect.getmembers(module, inspect.isfunction):
            if not name.startswith("test_"):
                continue
            fixture = _fixture_args(value)
            if fixture is None:
                skipped.append(f"{path.name}::{name}")
                continue
            args, cleanup = fixture
            try:
                value(**args)
            except Exception as exc:
                failures.append(f"{path.name}::{name}: {exc!r}")
            finally:
                for item in cleanup:
                    item.cleanup()
    if failures:
        raise SystemExit("\n".join(failures))
    suffix = f" ({len(skipped)} pytest-fixture tests skipped)" if skipped else ""
    print(f"stdlib test runner passed{suffix}")


FixtureArgs = tuple[dict[str, Any], list[TemporaryDirectory[str]]]


def _fixture_args(value: Callable[..., object]) -> FixtureArgs | None:
    signature = inspect.signature(value)
    args: dict[str, Any] = {}
    cleanup: list[TemporaryDirectory[str]] = []
    for name, parameter in signature.parameters.items():
        has_default = parameter.default is not inspect.Parameter.empty
        if has_default:
            continue
        if name == "tmp_path":
            directory = TemporaryDirectory()
            args[name] = Path(directory.name)
            cleanup.append(directory)
            continue
        return None
    return args, cleanup


if __name__ == "__main__":
    main()
