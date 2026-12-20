"""Live repo check example using real subprocess output and filesystem scans.

Run from the repository root:
    uv run python examples/repo_health_check.py
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import glowpy as glow
from glowpy.components.command import CommandResult


def main(root: Path | None = None) -> None:
    repo = (root or Path.cwd()).resolve()
    checks: list[dict[str, object]] = []
    started = time.monotonic()

    py_files = [
        p
        for p in sorted(repo.rglob("*.py"))
        if ".venv" not in p.parts and "__pycache__" not in p.parts and ".git" not in p.parts
    ]

    total_lines = 0
    long_files: list[str] = []
    for path in glow.progress(py_files, label="Scanning Python files"):
        line_count = len(path.read_text(encoding="utf-8", errors="replace").splitlines())
        total_lines += line_count
        if line_count > 300:
            long_files.append(f"{path.relative_to(repo).as_posix()} ({line_count}L)")

    checks.append(
        {
            "check": "python files",
            "value": f"{len(py_files)} files, {total_lines} lines",
            "status": "ok" if py_files else "warning",
        }
    )
    checks.append(
        {
            "check": "large files (>300L)",
            "value": ", ".join(long_files) if long_files else "none",
            "status": "warning" if long_files else "ok",
        }
    )

    with glow.spinner("Checking git status"):
        git_status = subprocess.run(
            ["git", "status", "--short"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )
        git_log = subprocess.run(
            ["git", "log", "-n", "5", "--oneline"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )

    dirty = bool(git_status.stdout.strip())
    checks.append(
        {
            "check": "working tree",
            "value": "uncommitted changes" if dirty else "clean",
            "status": "warning" if dirty else "ok",
        }
    )

    elapsed = f"{time.monotonic() - started:.2f}s"
    has_warnings = any(row["status"] == "warning" for row in checks)
    outcome = (
        glow.result("Repo check finished with notes", status="warning")
        .detail(f"Scanned {len(py_files)} files in {elapsed}")
        .suggest("review items marked WARNING above")
        if has_warnings
        else glow.result("Repo looks clean", status="success").detail(
            f"Scanned {len(py_files)} files in {elapsed}"
        )
    )

    page = glow.page(
        glow.kv(
            {
                "repo": repo.name,
                "python": f"{sys.version_info.major}.{sys.version_info.minor}",
                "elapsed": elapsed,
            },
            title="Environment",
        ),
        glow.status_table(checks, columns=["check", "value", "status"]),
        CommandResult.from_completed_process(
            git_log,
            command="git log -n 5 --oneline",
            max_lines=5,
        ),
        outcome,
        title=f"Repo Check: {repo.name}",
    )
    print(page.render())


if __name__ == "__main__":
    main()
