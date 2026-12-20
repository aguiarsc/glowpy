from __future__ import annotations

import glowpy as glow


def test_version_is_current_release() -> None:
    assert glow.__version__ == "2.0.0"


def test_public_api_is_frozen_for_2_0() -> None:
    assert glow.__all__ == [
        "__version__",
        "CapabilityProfile",
        "Console",
        "Log",
        "Style",
        "StyleError",
        "Theme",
        "badge",
        "checklist",
        "command_result",
        "config",
        "confirm",
        "detect_capabilities",
        "error",
        "group",
        "info",
        "input",
        "kv",
        "log",
        "measure_width",
        "panel",
        "page",
        "parse_style",
        "plain_profile",
        "print",
        "progress",
        "report",
        "reset_config",
        "result",
        "sanitize_text",
        "section",
        "spinner",
        "strip_ansi",
        "success",
        "status_table",
        "table",
        "task",
        "tasks",
        "text",
        "timeline",
        "tree",
        "truncate_width",
        "warning",
        "wrap_width",
    ]


def test_public_api_exports_core_surface() -> None:
    for name in [
        "Console",
        "text",
        "success",
        "error",
        "badge",
        "page",
        "panel",
        "table",
        "status_table",
        "tree",
        "progress",
        "spinner",
        "input",
        "confirm",
        "checklist",
        "kv",
        "section",
        "result",
        "command_result",
        "timeline",
        "tree",
        "task",
        "tasks",
        "report",
        "config",
        "reset_config",
    ]:
        assert hasattr(glow, name)


def test_removed_development_aliases_are_not_exported() -> None:
    for name in ["Report", "ErrorReport", "summary", "stepper"]:
        assert not hasattr(glow, name)


def test_component_classes_are_not_part_of_star_api() -> None:
    for name in ["Alert", "Badge", "Panel", "Table", "Timeline", "Tree"]:
        assert name not in glow.__all__


def test_component_classes_are_not_top_level_api() -> None:
    for name in ["Badge", "CommandResult", "InputPrompt", "Panel", "Result", "Table", "Tree"]:
        assert not hasattr(glow, name)
