from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import examples.showcase as showcase
from examples.recipes import github_actions_failure

ROOT = Path(__file__).resolve().parents[1]
RECIPES = ROOT / "examples" / "recipes"
FIXTURES = ROOT / "examples" / "fixtures"


def example_env(*, unicode: bool = False) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    if unicode:
        env["LANG"] = "C.UTF-8"
        env["LC_ALL"] = "C.UTF-8"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        env["WT_SESSION"] = "glowpy-test"
    return env


def test_showcase_runs_without_ansi_in_plain_context() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "examples" / "showcase.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=example_env(unicode=True),
    )
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    assert "Snowflake DEV Deployment" in output
    assert "Schemachange deployment" in output
    assert "47 Snowflake changes applied" in output
    assert "\x1b[" not in output


def test_recipes_are_real_operational_surfaces() -> None:
    scripts = sorted(RECIPES.glob("*.py"))

    assert {script.name for script in scripts} == {
        "arch_workstation_install.py",
        "github_actions_failure.py",
        "incident_handoff.py",
        "postgres_backup_restore.py",
    }

    for script in scripts:
        result = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=example_env(unicode=True),
        )
        output = result.stdout + result.stderr

        assert result.returncode == 0, output
        assert "\x1b[" not in output
        assert "status" in output.lower()
        assert "action" in output.lower() or "next" in output.lower()
        assert len(output.splitlines()) >= 25


def test_recipes_render_fixture_signals() -> None:
    expected = {
        "arch_workstation_install.py": "pacstrap -K /mnt",
        "github_actions_failure.py": "gh run rerun 732901",
        "incident_handoff.py": "07:31",
        "postgres_backup_restore.py": "pgbackrest restore",
    }

    for script_name, signal in expected.items():
        result = subprocess.run(
            [sys.executable, str(RECIPES / script_name)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=example_env(unicode=True),
        )

        assert result.returncode == 0, result.stdout + result.stderr
        assert signal in result.stdout


def test_operational_fixtures_are_present() -> None:
    assert {path.name for path in FIXTURES.glob("*")} == {
        "arch_workstation_install.json",
        "github_actions_failure.txt",
        "github_actions_run.json",
        "incident_handoff.json",
        "postgres_backup.json",
        "snowflake_deploy.json",
    }


def test_repo_health_check_runs_against_current_repo() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "examples" / "repo_health_check.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=ROOT,
        env=example_env(unicode=True),
    )
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    assert "Repo Check: glowpy" in output
    assert "python files" in output
    assert "\x1b[" not in output


def test_fixture_loaders_report_missing_fields(tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("{}", encoding="utf-8")

    for loader in [showcase.load_deploy, github_actions_failure.load_json]:
        try:
            loader(broken)
        except ValueError as exc:
            assert "missing fields" in str(exc)
        else:
            raise AssertionError("expected ValueError")
