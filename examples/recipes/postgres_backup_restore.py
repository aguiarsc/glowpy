from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import glowpy as glow

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "postgres_backup.json"


def main() -> None:
    print(render())


def render(path: Path = FIXTURE) -> str:
    backup = load_backup(path)
    restore = backup["restore_command"]
    return glow.page(
        glow.kv(
            [
                ("cluster", backup["cluster"]),
                ("window", backup["window"]),
                ("repository", backup["repository"]),
                ("encryption", backup["encryption"]),
                ("retention", backup["retention"]),
            ],
            title="Backup policy",
        ),
        glow.status_table(
            artifact_rows(backup),
            columns=["artifact", "size", "elapsed", "status"],
            numeric=["size", "elapsed"],
        ),
        glow.timeline("Verification timeline", backup["verification"]),
        glow.command_result(
            restore["command"],
            exit_code=int(restore["exit_code"]),
            duration=restore.get("duration"),
            stdout=restore.get("stdout"),
            max_lines=3,
        ),
        glow.result("Backup healthy, restore drill aging", status="warning")
        .detail("last full restore validation is 28 days old; policy target is 21 days")
        .suggest("keep backup green but schedule a restore drill this week")
        .action("run restore-drill --cluster prod-eu-payments --target staging"),
        title="Postgres Backup And Restore",
        width=100,
    ).render()


def load_backup(path: Path) -> dict[str, Any]:
    backup = json.loads(path.read_text(encoding="utf-8"))
    required = {
        "cluster",
        "window",
        "repository",
        "encryption",
        "retention",
        "artifacts",
        "verification",
        "restore_command",
    }
    missing = sorted(required - backup.keys())
    if missing:
        raise ValueError(f"{path.name} missing fields: {', '.join(missing)}")
    return backup


def artifact_rows(backup: dict[str, Any]) -> list[dict[str, object]]:
    return [
        {
            "artifact": artifact["name"],
            "size": artifact["size"],
            "elapsed": artifact["elapsed"],
            "status": artifact["status"],
        }
        for artifact in backup["artifacts"]
    ]


if __name__ == "__main__":
    main()
