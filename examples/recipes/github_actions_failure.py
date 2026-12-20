from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import glowpy as glow

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def main() -> None:
    print(render())


def render(
    run_path: Path = FIXTURES / "github_actions_run.json",
    failure_log_path: Path = FIXTURES / "github_actions_failure.txt",
) -> str:
    run = load_json(run_path)
    failure_log = failure_log_path.read_text(encoding="utf-8")
    retry = run["retry_command"]

    return glow.page(
        glow.kv(
            [
                ("workflow", run["workflow"]),
                ("event", run["event"]),
                ("branch", run["branch"]),
                ("commit", run["commit"]),
                ("attempt", run["attempt"]),
            ],
            title="Run",
        ),
        glow.status_table(
            job_rows(run),
            columns=["job", "duration", "status"],
            numeric=["duration"],
        ),
        glow.kv(failure_rows(run, failure_log), title="Failure analysis"),
        glow.timeline("Fix timeline", timeline_events(run["fixes"])),
        glow.command_result(
            retry["command"],
            exit_code=int(retry["exit_code"]),
            duration=retry.get("duration"),
            stdout=retry.get("stdout"),
        ),
        glow.result("Windows-only snapshot failure", status="warning")
        .detail("Unicode output was valid, but the test harness decoded it as cp1252")
        .suggest("treat subprocess encoding as part of the visual snapshot contract")
        .action("retry CI after encoding patch lands"),
        title="GitHub Actions Failure",
        width=100,
    ).render()


def load_json(path: Path) -> dict[str, Any]:
    run = json.loads(path.read_text(encoding="utf-8"))
    required = {"workflow", "event", "branch", "commit", "attempt", "jobs", "failure", "fixes"}
    missing = sorted(required - run.keys())
    if missing:
        raise ValueError(f"{path.name} missing fields: {', '.join(missing)}")
    return run


def job_rows(run: dict[str, Any]) -> list[dict[str, object]]:
    return [
        {"job": job["name"], "duration": job["duration"], "status": job["status"]}
        for job in run["jobs"]
    ]


def failure_rows(run: dict[str, Any], failure_log: str) -> list[tuple[str, object]]:
    failure = run["failure"]
    first_line = failure_log.splitlines()[0] if failure_log.splitlines() else ""
    return [
        ("failing test", failure["test"]),
        ("exception", failure["exception"]),
        ("platform", failure["platform"]),
        ("root cause", failure["root_cause"]),
        ("log signal", first_line),
    ]


def timeline_events(items: list[dict[str, object]]) -> list[dict[str, object]]:
    return [
        {
            "label": item["label"],
            "status": item["status"],
            "detail": item.get("detail"),
        }
        for item in items
    ]


if __name__ == "__main__":
    main()
