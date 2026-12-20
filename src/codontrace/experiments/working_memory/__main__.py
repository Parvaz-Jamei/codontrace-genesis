"""Run predeclared two-bit recall plans or verify their reports."""

import argparse
import sys
from dataclasses import asdict
from pathlib import Path

from codontrace.experiments._xor_io import read_report, write_report
from codontrace.experiments.working_memory.design import PANELS, Plan
from codontrace.experiments.working_memory.export import write_csv
from codontrace.experiments.working_memory.study import run, verify
from codontrace.genesis.canonical import canonical_digest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("plan")
    create.add_argument("--seeds", type=int, nargs="+", required=True)
    create.add_argument("--delay", type=int, default=1)
    create.add_argument("--episodes", type=int, default=3)
    create.add_argument("--panel", choices=PANELS, default="stratified")
    create.add_argument("--noise-permille", type=int, default=0)
    create.add_argument("--prize", type=int, default=4)
    create.add_argument("--out", type=Path, required=True)
    execute = commands.add_parser("run")
    execute.add_argument("plan", type=Path)
    execute.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("check")
    check.add_argument("report", type=Path)
    check.add_argument("--plan", type=Path, required=True)
    check.add_argument("--csv", type=Path)
    a = parser.parse_args()
    try:
        if a.command == "plan":
            plan = Plan(tuple(a.seeds), a.delay, a.episodes, a.panel, a.noise_permille, a.prize)
            config = {**asdict(plan), "seeds": a.seeds}
            write_report(a.out, dict(schema="wm_polarity_plan_v1", config=config, digest=canonical_digest(config)))
            sys.stdout.write(canonical_digest(config) + "\n")
            return
        saved = read_report(a.plan)
        cfg = saved["config"]
        if (
            saved.get("schema") != "wm_polarity_plan_v1"
            or not isinstance(cfg, dict)
            or not isinstance(cfg.get("seeds"), list)
            or saved["digest"] != canonical_digest(cfg)
        ):
            raise ValueError("plan digest mismatch")
        plan = Plan(**{**cfg, "seeds": tuple(cfg["seeds"])})
        if cfg != {**asdict(plan), "seeds": list(plan.seeds)}:
            raise ValueError("incomplete plan")
        if a.command == "run":
            report = run(plan)
            write_report(a.out, report)
        else:
            report = read_report(a.report)
            if report["plan_digest"] != saved["digest"]:
                raise ValueError("different plan")
            verify(report)
            if a.csv is not None:
                write_csv(a.csv, report)
        sys.stdout.write(report["digest"] + "\n")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
