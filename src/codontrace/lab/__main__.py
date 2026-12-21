"""Portable experiment plans and full replay."""

import argparse
import sys
from pathlib import Path

from .design import encode, load, preview
from .runner import execute, replay


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("preview", "run", "check"))
    p.add_argument("input", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    try:
        raw = load(a.input.read_text(encoding="utf-8"))
        result = {"preview": preview, "run": execute, "check": replay}[a.action](raw)
        content = encode(result) + "\n"
        if a.out:
            with a.out.open("x", encoding="utf-8") as target:
                target.write(content)
        else:
            sys.stdout.write(content)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
