"""Plan, run and verify a lineage-by-memory experiment."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any

from codontrace.experiments._xor_io import read_report, write_report
from codontrace.experiments.lineage_recall.diagnostic import diagnose
from codontrace.experiments.lineage_recall.protocol import Plan
from codontrace.experiments.lineage_recall.study import freeze, restore, run, verify


def export(data: dict[str, Any], path: Path) -> None:
    rows = []
    for b in data["blocks"]:
        for name, s in sorted(b["summary"].items()):
            row = dict(plan=data["design"]["digest"], seed=b["seed"], arm=name)
            row.update({k: v for k, v in s.items() if k not in ("path", "counts", "by_depth")})
            for depth, fields in sorted(s["by_depth"].items()):
                for key, value in fields.items():
                    row[depth + "_" + key] = value
            rows.append(row)
    with path.open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    p = modes.add_parser("plan")
    p.add_argument("--seeds", type=int, nargs="+", required=True)
    for key, default in (("ticks", 24), ("food", 18), ("masked", 6), ("flipped", 1), ("prize", 0)):
        p.add_argument("--" + key, type=int, default=default)
    p.add_argument("--out", type=Path, required=True)
    r = modes.add_parser("run")
    r.add_argument("plan", type=Path)
    r.add_argument("--out", type=Path, required=True)
    null = modes.add_parser("diagnose")
    null.add_argument("plan", type=Path)
    null.add_argument("--out", type=Path, required=True)
    check = modes.add_parser("check")
    check.add_argument("plan", type=Path)
    check.add_argument("report", type=Path)
    check.add_argument("--csv", type=Path)
    a = parser.parse_args()
    try:
        if a.action == "plan":
            data = freeze(Plan(tuple(a.seeds), a.ticks, a.food, a.masked, a.flipped, a.prize))
            write_report(a.out, data)
        elif a.action == "diagnose":
            data = diagnose(restore(read_report(a.plan)))
            write_report(a.out, data)
        elif a.action == "run":
            data = run(restore(read_report(a.plan)))
            write_report(a.out, data)
        else:
            data = read_report(a.report)
            verify(data, read_report(a.plan))
            if a.csv is not None:
                export(data, a.csv)
        sys.stdout.write(data["digest"] + "\n")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
