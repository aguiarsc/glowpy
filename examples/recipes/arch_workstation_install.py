from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import glowpy as glow

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "arch_workstation_install.json"


def main() -> None:
    print(render())


def render(path: Path = FIXTURE) -> str:
    install = load_install(path)
    command = install["command"]
    return glow.page(
        glow.kv(
            [
                ("host", install["host"]),
                ("disk", install["disk"]),
                ("profile", install["profile"]),
                ("kernel", install["kernel"]),
                ("boot", install["boot"]),
            ],
            title="Install target",
        ),
        glow.status_table(
            install["mounts"],
            columns=["mount", "fs", "size", "status"],
        ),
        glow.timeline("Install timeline", install["stages"]),
        glow.command_result(
            command["command"],
            exit_code=int(command["exit_code"]),
            duration=command.get("duration"),
            stdout=command.get("stdout"),
            max_lines=3,
        ),
        glow.result("Manual secure-boot checkpoint", status="warning")
        .detail("sbctl keys are generated but not enrolled in firmware")
        .suggest("do not reboot into production profile until sbctl verify is clean")
        .action("run sbctl enroll-keys --microsoft before final reboot"),
        title="Arch Workstation Install",
        width=100,
    ).render()


def load_install(path: Path) -> dict[str, Any]:
    install = json.loads(path.read_text(encoding="utf-8"))
    required = {"host", "disk", "profile", "kernel", "boot", "mounts", "stages", "command"}
    missing = sorted(required - install.keys())
    if missing:
        raise ValueError(f"{path.name} missing fields: {', '.join(missing)}")
    return install


if __name__ == "__main__":
    main()
