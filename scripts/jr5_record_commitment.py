"""CLI for recording a JR5 withheld-fit commitment on jr5/commitments (FF only)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("--repo", type=Path, required=True, help="git checkout that can fetch and push the branch")
    p.add_argument("--remote", default="origin")
    p.add_argument("--branch", default="jr5/commitments")
    p.add_argument("--block", required=True, help="first-last, for example 13201-13240")
    p.add_argument("--attempt", type=int, required=True)
    p.add_argument("--digest", required=True)
    p.add_argument("--pinned-code-sha", required=True)
    p.add_argument("--push", action="store_true", help="required for an official record; a local-only write is refused")
    given = list(argv) if argv is not None else sys.argv[1:]
    if "--force" in given or "--force-with-lease" in given:
        sys.stderr.write("refused: force is not allowed on the commitments branch.\n")
        return 2
    args = p.parse_args(argv)
    if not args.push:
        sys.stderr.write("refused: a local-only record is refused; the official anchor must be pushed.\n")
        return 2
    first, last = args.block.split("-", 1)
    src = str(Path(__file__).resolve().parents[1] / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from codontrace.campaigns.jr5_commitments import record_and_push
    from codontrace.errors import ConfigurationError

    try:
        info = record_and_push(
            args.repo,
            block=(int(first), int(last)),
            attempt=args.attempt,
            digest=args.digest,
            pinned_code_sha=args.pinned_code_sha,
            remote=args.remote,
            branch=args.branch,
        )
    except (ConfigurationError, RuntimeError, OSError, ValueError) as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    sys.stdout.write(json.dumps(info, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
