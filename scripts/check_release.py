from __future__ import annotations

import re
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    pyproject = _read("pyproject.toml")
    init = _read("src/glowpy/__init__.py")
    lock = _read("uv.lock")

    version = _match(r'^version = "([^"]+)"$', pyproject, "pyproject version")
    init_version = _match(r'^__version__ = "([^"]+)"$', init, "__version__")
    lock_version = _match(
        r'\[\[package\]\]\nname = "glowpy-cli"\nversion = "([^"]+)"',
        lock,
        "uv.lock glowpy-cli version",
    )
    if {version, init_version, lock_version} != {version}:
        raise SystemExit(
            "version mismatch: "
            f"pyproject={version}, __version__={init_version}, uv.lock={lock_version}"
        )

    required = [
        "Development Status :: 5 - Production/Stable",
        "dependencies = []",
    ]
    for text in required:
        if text not in pyproject:
            raise SystemExit(f"missing release marker: {text}")

    for path in ["docs/API.md", "docs/DESIGN.md", "docs/RELEASE.md", "LICENSE"]:
        if not (ROOT / path).exists():
            raise SystemExit(f"missing release file: {path}")

    forbidden = [
        "Development Status :: " + "3 - Alpha",
        "Development Status :: " + "4 - Beta",
        "python -m " + "pip install",
        "pip install " + "-r",
        "python -m " + "venv",
        "virtual" + "env",
        "_default" + "_console",
        "Compatibility " + "Aliases",
        "Compatibility " + "aliases",
    ]
    searchable = "\n".join(
        _read(path)
        for path in [
            "README.md",
            "pyproject.toml",
            "src/glowpy/__init__.py",
            "examples/fixtures/snowflake_deploy.json",
        ]
    )
    for text in forbidden:
        if text in searchable:
            raise SystemExit(f"forbidden release text remains: {text}")

    _check_artifacts(version)

    print(f"release metadata ok: {version}")


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _match(pattern: str, text: str, label: str) -> str:
    match = re.search(pattern, text, flags=re.MULTILINE)
    if not match:
        raise SystemExit(f"missing {label}")
    return match.group(1)


def _check_artifacts(version: str) -> None:
    dist = ROOT / "dist"
    if not dist.exists():
        return

    expected = {
        f"glowpy_cli-{version}.tar.gz",
        f"glowpy_cli-{version}-py3-none-any.whl",
    }
    artifacts = {
        path.name for path in dist.iterdir() if path.is_file() and path.name != ".gitignore"
    }
    if artifacts != expected:
        raise SystemExit(f"dist contains unexpected artifacts: {sorted(artifacts)}")

    forbidden_parts = {
        ".git",
        ".github",
        ".hypothesis",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "build",
        "dist",
    }
    with tarfile.open(dist / f"glowpy_cli-{version}.tar.gz", "r:gz") as archive:
        for member in archive.getnames():
            parts = set(Path(member).parts)
            if parts & forbidden_parts:
                raise SystemExit(f"sdist contains forbidden path: {member}")

    with zipfile.ZipFile(dist / f"glowpy_cli-{version}-py3-none-any.whl") as archive:
        names = archive.namelist()
        if "glowpy/py.typed" not in names:
            raise SystemExit("wheel is missing glowpy/py.typed")
        for name in names:
            parts = set(Path(name).parts)
            if parts & forbidden_parts:
                raise SystemExit(f"wheel contains forbidden path: {name}")


if __name__ == "__main__":
    main()
