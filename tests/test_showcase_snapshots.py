from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import examples.showcase as showcase
import glowpy as glow
from glowpy.runtime.testing import normalize_snapshot

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = ROOT / "tests" / "snapshots"


def test_showcase_unicode_snapshot() -> None:
    rendered = showcase.render(glow.plain_profile())

    assert "\x1b[" not in rendered
    assert normalize_snapshot(rendered) == _snapshot("showcase.unicode.txt")


def test_showcase_ascii_snapshot() -> None:
    profile = replace(glow.plain_profile(), unicode_level="ascii")

    assert normalize_snapshot(showcase.render(profile)) == _snapshot("showcase.ascii.txt")


def test_showcase_no_color_snapshot() -> None:
    profile = replace(glow.plain_profile(), no_color=True)

    assert normalize_snapshot(showcase.render(profile)) == _snapshot("showcase.no_color.txt")


def test_showcase_narrow_snapshot() -> None:
    profile = replace(glow.plain_profile(), width=48)

    assert normalize_snapshot(showcase.render(profile, width=48)) == _snapshot(
        "showcase.narrow.txt"
    )


def _snapshot(name: str) -> str:
    return normalize_snapshot((SNAPSHOTS / name).read_text(encoding="utf-8"))
