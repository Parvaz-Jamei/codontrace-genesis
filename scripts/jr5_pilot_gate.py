"""Compute the JR5 realised-w pilot gate from a finished run, after checking the commitment.

This is the only official path that writes a readable gate decision
(``result.json``). The runner writes only a SHA-256 commitment of the
withheld per-seed fit records. Standard output carries the live-safe
summary: whether a decision was written, whether it passed, and the
commitment digest. It does not print the interval.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--run", type=Path, required=True, help="finished pilot output directory")
    p.add_argument("--out", type=Path, default=None, help="optional copy of result.json")
    p.add_argument("--code-head", default=None, help="checkout sha recorded in the output, if given")
    args = p.parse_args(argv)
    from codontrace.campaigns.jr5_realised_w_pilot import write_pilot_gate
    from codontrace.errors import ConfigurationError

    try:
        summary = write_pilot_gate(args.run, root=args.root)
    except (ConfigurationError, OSError, ValueError) as exc:
        sys.stderr.write(f"gate refused: {exc}\n")
        return 2
    result_path = args.run / "result.json"
    if args.out is not None and result_path.is_file():
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(result_path.read_bytes())
    excluded = extinct = 0
    cap_exceeded = False
    if result_path.is_file():
        cell = json.loads(result_path.read_text(encoding="utf-8")).get("cell") or {}
        excluded = len(cell.get("excluded_seeds") or [])
        extinct = len(cell.get("extinct_seeds") or [])
        cap_exceeded = bool(cell.get("exclusion_cap_exceeded"))
    sys.stdout.write(
        json.dumps(
            {
                "decision_written": summary.get("decision_written"),
                "pilot_passed": summary.get("pilot_passed") is True,
                "populations_lost": summary.get("populations_lost", 0),
                "excluded": excluded,
                "extinct": extinct,
                "cap_exceeded": cap_exceeded,
                "commitment": summary.get("commitment"),
                "code_head": args.code_head,
                "result": str(result_path) if summary.get("decision_written") else None,
            }
        )
        + "\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
