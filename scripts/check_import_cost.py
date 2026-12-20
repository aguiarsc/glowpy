from __future__ import annotations

import os
import platform
import subprocess
import sys

DEFAULT_LIMIT_MS = 75.0
WINDOWS_LIMIT_MS = 125.0


def main() -> None:
    default_limit = WINDOWS_LIMIT_MS if platform.system().lower() == "windows" else DEFAULT_LIMIT_MS
    limit_ms = float(os.environ.get("GLOWPY_IMPORT_LIMIT_MS", default_limit))
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"
    command = [
        sys.executable,
        "-c",
        (
            "import time; "
            "started=time.perf_counter(); "
            "import glowpy; "
            "print((time.perf_counter()-started)*1000)"
        ),
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True, env=env)
    elapsed_ms = float(result.stdout.strip())
    if elapsed_ms > limit_ms:
        raise SystemExit(f"import glowpy took {elapsed_ms:.2f} ms; limit is {limit_ms:.2f} ms")
    print(f"import glowpy: {elapsed_ms:.2f} ms")


if __name__ == "__main__":
    main()
