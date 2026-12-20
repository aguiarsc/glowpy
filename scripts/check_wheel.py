from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    version = _version()
    wheel = ROOT / "dist" / f"glowpy_cli-{version}-py3-none-any.whl"
    sdist = ROOT / "dist" / f"glowpy_cli-{version}.tar.gz"
    if not wheel.exists():
        raise SystemExit(f"missing wheel: {wheel.relative_to(ROOT)}")
    if not sdist.exists():
        raise SystemExit(f"missing sdist: {sdist.relative_to(ROOT)}")

    stale = [
        path.name
        for path in (ROOT / "dist").glob("glowpy_cli-*")
        if path.name not in {wheel.name, sdist.name}
    ]
    if stale:
        raise SystemExit(f"stale dist artifacts: {', '.join(stale)}")

    command = [
        "uv",
        "run",
        "--isolated",
        "--with",
        str(wheel),
        "python",
        "-c",
        (
            "import glowpy; "
            f"assert glowpy.__version__ == '{version}'; "
            "assert glowpy.success is not None; "
            "print(glowpy.__version__)"
        ),
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    print(f"wheel import ok: {result.stdout.strip()}")


def _version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"$', text, flags=re.MULTILINE)
    if not match:
        raise SystemExit("missing pyproject version")
    return match.group(1)


if __name__ == "__main__":
    main()
