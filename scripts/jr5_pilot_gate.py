"""Compute the JR5 realised-w pilot gate from a finished run, after checking the commitment.

This is the only official path that writes a readable gate decision
(``result.json``) for a run that has a withheld-fit commitment. The runner
writes only the commitment. The analysis specification is loaded from the
pinned checkout of the gate code, not from ``--root``. The commitment digest
must match an external anchor (a file written at commit time, and compared
here). A missing manifest is a failure.

The already-finished official pilot at head d5c1a3a has no commitment. Its
gate was computed and recorded (868ec96 DEVIATIONS entry,
``jr5_realised_w_pilot_gate_recompute:b4c4b16a…``). For that run, pass
``--adopt-recorded`` and the path of the recorded gate (or omit the path to
adopt the disclosed outcome only). Do not recompute a different decision.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("--root", type=Path, default=None, help="unused for the specification; kept for wrappers")
    p.add_argument("--run", type=Path, required=True, help="finished pilot output directory")
    p.add_argument("--out", type=Path, default=None, help="optional copy of result.json or the adopted record")
    p.add_argument("--code-head", default=None, help="checkout sha recorded in the output, if given")
    p.add_argument("--anchor", type=Path, default=None, help="external commitment anchor (required unless adopting)")
    p.add_argument(
        "--adopt-recorded",
        action="store_true",
        help="adopt the recorded precommitment gate; do not recompute",
    )
    p.add_argument(
        "--recorded-gate",
        type=Path,
        default=None,
        help="optional recorded gate file to authenticate when adopting",
    )
    p.add_argument("--commitments-repo", type=Path, default=None)
    p.add_argument("--commitments-remote", default=None)
    p.add_argument("--commitments-branch", default="jr5/commitments")
    args = p.parse_args(argv)
    from codontrace.campaigns.jr5_realised_w_pilot import (
        adopt_recorded_precommitment_gate,
        is_precommitment_pilot_run,
        write_pilot_gate,
    )
    from codontrace.errors import ConfigurationError

    try:
        if args.adopt_recorded:
            if (args.run / "commitment.json").is_file():
                raise ConfigurationError("--adopt-recorded is refused on a run that has a commitment.")
            summary = adopt_recorded_precommitment_gate(args.recorded_gate)
        elif is_precommitment_pilot_run(args.run):
            summary = adopt_recorded_precommitment_gate(args.recorded_gate)
        else:
            summary = None
        if summary is not None:
            if args.out is not None:
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_bytes(json.dumps(summary, indent=1, sort_keys=True).encode("utf-8") + b"\n")
            sys.stdout.write(
                json.dumps(
                    {
                        "decision_written": True,
                        "pilot_passed": False,
                        "populations_lost": 0,
                        "excluded": summary["excluded"],
                        "extinct": summary["extinct"],
                        "cap_exceeded": summary["cap_exceeded"],
                        "commitment": None,
                        "adopted": True,
                        "digest": summary["digest"],
                        "code_head": args.code_head,
                        "result": str(args.out) if args.out is not None else None,
                    }
                )
                + "\n"
            )
            return 0
        if args.anchor is None:
            raise ConfigurationError("an external commitment anchor is required; the gate fails.")
        summary = write_pilot_gate(
            args.run,
            anchor=args.anchor,
            root=args.root,
            commitments_repo=args.commitments_repo,
            commitments_remote=args.commitments_remote,
            commitments_branch=args.commitments_branch,
        )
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
