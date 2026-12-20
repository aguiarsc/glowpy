from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PYTHON_BLOCK = re.compile(r"```python\n(.*?)```", re.DOTALL)


def main() -> None:
    failures: list[str] = []
    paths = [ROOT / "README.md"]
    if DOCS.exists():
        paths.extend(sorted(DOCS.rglob("*.md")))
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for index, block in enumerate(PYTHON_BLOCK.findall(text), start=1):
            try:
                compile(block, f"{path}:{index}", "exec")
            except SyntaxError as exc:
                failures.append(f"{path.relative_to(ROOT)} block {index}: {exc}")
    if failures:
        raise SystemExit("\n".join(failures))
    print("markdown snippets compile")


if __name__ == "__main__":
    main()
