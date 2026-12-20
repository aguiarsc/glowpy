from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import glowpy as glow

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "incident_handoff.json"


def main() -> None:
    print(render())


def render(path: Path = FIXTURE) -> str:
    incident = load_incident(path)
    return glow.page(
        glow.kv(
            [
                ("incident", incident["incident"]),
                ("service", incident["service"]),
                ("severity", incident["severity"]),
                ("commander", incident["commander"]),
                ("started", incident["started"]),
            ],
            title="Incident",
        ),
        glow.status_table(
            incident["signals"],
            columns=["signal", "current", "baseline", "status"],
        ),
        glow.timeline("Runbook timeline", incident["events"]),
        glow.kv(incident["handoff"].items(), title="Handoff"),
        glow.result("Checkout degradation still active", status="error")
        .detail("traffic shift helped but DB pool pressure remains above threshold")
        .suggest("avoid promote/redeploy until leaked session hypothesis is verified")
        .action("rollback if the next five-minute window stays above 2% 5xx"),
        title="Incident Handoff",
        width=100,
    ).render()


def load_incident(path: Path) -> dict[str, Any]:
    incident = json.loads(path.read_text(encoding="utf-8"))
    required = {
        "incident",
        "service",
        "severity",
        "commander",
        "started",
        "signals",
        "events",
        "handoff",
    }
    missing = sorted(required - incident.keys())
    if missing:
        raise ValueError(f"{path.name} missing fields: {', '.join(missing)}")
    return incident


if __name__ == "__main__":
    main()
