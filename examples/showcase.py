from __future__ import annotations

import json
from io import StringIO
from pathlib import Path
from typing import Any

import glowpy as glow
from glowpy.runtime.console import Console
from glowpy.terminal.capabilities import CapabilityProfile

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "snowflake_deploy.json"


def render(profile: CapabilityProfile | None = None, *, width: int = 96) -> str:
    if profile is not None:
        with glow.config(profile=profile):
            return _render(width)
    return _render(width)


def _render(width: int) -> str:
    deploy = load_deploy(FIXTURE)
    dynamic = _dynamic_output()
    logs = _log_output()
    command_tree = glow.tree(
        "schemachange",
        glow.tree("migrations", glow.tree("V1.0.001__create_raw_tables.sql")),
        glow.tree("migrations", glow.tree("V1.1.002__create_tasks.sql")),
        glow.tree("reports", glow.tree("deployment_report.md")),
    )
    command_table = (
        glow.table(command_rows(deploy))
        .columns(
            "command",
            "exit",
            "duration",
        )
        .align(exit="right", duration="right")
        .style("bordered")
    )
    last_command = deploy["commands"][-1]

    return glow.page(
        glow.badge("AZURE DEVOPS", variant="primary", appearance="outline"),
        glow.group(
            [
                glow.text(f"run #{deploy['run']}", style="primary bold"),
                glow.badge("DEV", variant="info", appearance="subtle"),
                glow.badge("SCHEMACHANGE", variant="neutral", appearance="outline"),
                glow.badge("WARNINGS", variant="warning", appearance="subtle"),
            ],
            separator="  ",
        ),
        glow.kv(agent_rows(deploy), title="Agent"),
        glow.panel(command_text(deploy), title="Command", style="primary"),
        glow.section("Workspace"),
        command_tree,
        command_table,
        glow.command_result(
            last_command["command"],
            exit_code=int(last_command["exit_code"]),
            duration=last_command.get("duration"),
            stdout=last_command.get("stdout"),
            max_lines=2,
        ),
        glow.status_table(
            deploy["resources"],
            columns=["resource", "used", "available", "status"],
        ),
        glow.checklist("Job setup", checklist_items(deploy["setup"])),
        glow.panel(dynamic, title="Runtime primitives", style="neutral"),
        glow.panel(logs, title="Log helper", style="neutral"),
        glow.kv(deploy["target"].items(), title="Deploy target"),
        glow.section("Schemachange deployment"),
        glow.timeline("Change timeline", change_events(deploy)),
        glow.status_table(
            change_rows(deploy),
            columns=["change", "objects", "duration", "status"],
            numeric=["duration"],
            width=96,
        ),
        glow.section("Post deployment validation"),
        glow.status_table(
            deploy["validation"],
            columns=["check", "expected", "actual", "status"],
        ),
        glow.result("Job succeeded with warnings", status="warning")
        .detail("47 Snowflake changes applied in 18.45 seconds")
        .suggest("review Azure warning annotations before promoting DEV to TEST")
        .action("publish deployment_report.md and keep task monitor enabled"),
        title="Snowflake DEV Deployment",
        width=width,
    ).render()


def load_deploy(path: Path) -> dict[str, Any]:
    deploy = json.loads(path.read_text(encoding="utf-8"))
    required = {
        "pipeline",
        "run",
        "agent",
        "machine",
        "branch",
        "target",
        "commands",
        "resources",
        "setup",
        "changes",
        "validation",
    }
    missing = sorted(required - deploy.keys())
    if missing:
        raise ValueError(f"{path.name} missing fields: {', '.join(missing)}")
    return deploy


def agent_rows(deploy: dict[str, Any]) -> list[tuple[str, object]]:
    return [
        ("pipeline", deploy["pipeline"]),
        ("run", deploy["run"]),
        ("agent", deploy["agent"]),
        ("machine", deploy["machine"]),
        ("branch", deploy["branch"]),
    ]


def command_text(deploy: dict[str, Any]) -> str:
    target = deploy["target"]
    return (
        "schemachange --apply\n"
        f"  --account {target['account']}\n"
        f"  --role {target['role']}\n"
        f"  --warehouse {target['warehouse']}\n"
        f"  --change-history-table {target['history']}"
    )


def command_rows(deploy: dict[str, Any]) -> list[dict[str, object]]:
    return [
        {
            "command": command["command"],
            "exit": command["exit_code"],
            "duration": command["duration"],
        }
        for command in deploy["commands"]
    ]


def checklist_items(
    items: list[dict[str, object]],
) -> list[tuple[object, str] | tuple[object, str, object]]:
    steps: list[tuple[object, str] | tuple[object, str, object]] = []
    for item in items:
        if "detail" in item:
            steps.append((item["label"], str(item["status"]), item["detail"]))
        else:
            steps.append((item["label"], str(item["status"])))
    return steps


def change_events(deploy: dict[str, Any]) -> list[dict[str, object]]:
    return [
        {
            "time": change["time"],
            "label": change["label"],
            "status": change["status"],
            "detail": f"{change['objects']}, {change['duration']}",
        }
        for change in deploy["changes"]
    ]


def change_rows(deploy: dict[str, Any]) -> list[dict[str, object]]:
    return [
        {
            "change": change["label"],
            "objects": change["objects"],
            "duration": change["duration"],
            "status": change["status"],
        }
        for change in deploy["changes"]
    ]


def main() -> None:
    print(render())


def _dynamic_output() -> str:
    stream = StringIO()
    console = Console(stdout=stream, profile=glow.plain_profile())
    for _item in console.progress(["raw", "views", "streams"], label="Discover changes"):
        pass
    with console.spinner("Publish deployment report"):
        pass
    return stream.getvalue().strip()


def _log_output() -> str:
    stdout = StringIO()
    stderr = StringIO()
    console = Console(stdout=stdout, stderr=stderr, profile=glow.plain_profile())
    logger = glow.Log(console)
    logger.info("connector ready")
    logger.warning("job completed with warning annotations")
    logger.error("manual review required", exc=RuntimeError("Azure warning state is not clean"))
    return (stdout.getvalue() + stderr.getvalue()).strip()


if __name__ == "__main__":
    main()
