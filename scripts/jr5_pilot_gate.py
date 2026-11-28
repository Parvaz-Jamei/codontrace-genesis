"""Compute the JR5 realised-w pilot gate from code, from a finished pilot output directory.

Reads only the kept per-seed fit rows (each checked against the runner
manifest's sha256), applies the E1 cell rule through ``pilot_decision`` at
the checkout given by ``--root`` (which carries the extinction-before-T
rule), and writes the full record to ``--out``. Standard output carries only
the live-safe summary: passed or failed, the exclusion counts and whether
the cap was exceeded.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--run", type=Path, required=True, help="finished pilot output directory")
    p.add_argument("--code-head", required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)
    from codontrace.campaigns import jr5_realised_w_pilot as P
    from codontrace.campaigns.jr5_e1_gate import E1Population
    from codontrace.genesis.canonical import canonical_digest

    spec = P.load_realised_w_pilot_spec(args.root)
    manifest = json.loads((args.run / "manifest.json").read_text(encoding="utf-8"))
    listed = {f["path"]: f["sha256"] for f in manifest["files"]}
    fits = {}
    for s in spec.seeds:
        f = args.run / "seeds" / f"seed-{s}.jsonl"
        if hashlib.sha256(f.read_bytes()).hexdigest() != listed.get(f"seeds/seed-{s}.jsonl"):
            sys.stderr.write(f"seed file {s} does not match the runner manifest\n")
            return 2
        fit = json.loads(f.read_text(encoding="utf-8").splitlines()[-1])
        if fit.get("kind") != "fit" or fit.get("seed") != s:
            sys.stderr.write(f"seed file {s} has no fit row\n")
            return 2
        fits[s] = fit
    pops = [
        E1Population(
            seed=s,
            log_w=fits[s]["log_w"],
            fixed_generation=fits[s]["fixed_generation"],
            lost_generation=fits[s]["lost_generation"],
            extinct_generation=fits[s]["population_lost_generation"],
        )
        for s in sorted(fits)
    ]
    cell, passed = P.pilot_decision(spec, pops)
    rec = {
        "schema": "jr5_realised_w_pilot_gate_recompute_v1",
        "code_head": args.code_head,
        "run_body_digest": manifest["body_digest"],
        "cell": cell.to_record(),
        "pilot_passed": passed,
    }
    rec["digest"] = canonical_digest(rec, prefix="jr5_realised_w_pilot_gate_recompute")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    sys.stdout.write(
        json.dumps(
            {
                "pilot_passed": passed,
                "excluded": len(cell.excluded_seeds),
                "extinct": len(cell.extinct_seeds),
                "cap_exceeded": cell.exclusion_cap_exceeded,
                "record": str(args.out),
            }
        )
        + "\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
