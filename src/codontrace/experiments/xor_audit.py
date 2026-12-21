"""Descriptive cross-checks for replayed inherited-XOR worlds, one unit per seed."""

from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

from codontrace.errors import ConfigurationError
from codontrace.experiments import delayed_xor as reference
from codontrace.experiments._xor_common import PAIRS
from codontrace.experiments._xor_io import read_report
from codontrace.experiments.inherited_xor import ARMS, verify


def _require(ok: bool, reason: str) -> None:
    if not ok:
        raise ConfigurationError("XOR audit: " + reason)


def _inspect(arm: str, data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    delay = config["delay"]
    before = data["founders"]
    planned = completed = correct = fees = reward = changed = variation = 0
    code: dict[str, str] = {}
    phases = ["WRITE"] + ["HOLD"] * delay + ["READ"]
    for i, row in enumerate(data["trace"]):
        phase = phases[i % len(phases)]
        _require(row["tick"] == i and row["phase"] == phase, "timeline")
        if phase == "WRITE":
            planned += 4 * len(before)
            code = {}
        earned = []
        paid = []
        for uid, e in row["events"].items():
            if "entry" not in e:
                continue
            fees += 1 if phase == "HOLD" else 2
            if phase == "WRITE":
                code[uid] = before[e["donor"]][:8]
            _require(e["code"] == code[uid], "donor code changed")
            if phase != "READ":
                continue
            for mode in reference.MODES:
                expected = [reference.predict(code[uid], a, b, delay, mode) for a, b in PAIRS]
                _require(e["outputs"][mode] == expected, "reference disagreement")
            hits = sum(x == y for x, y in zip(e["outputs"]["intact"], [0, 1, 1, 0], strict=True))
            _require(e["hits"] == hits and e["earned"] == hits * config["bonus"], "payoff")
            earned.append(e["earned"])
            paid.append(e["credited"])
            correct += hits
            completed += 4
        if arm == "permuted_reward":
            _require(sorted(earned) == sorted(paid), "permutation budget")
            changed += int(earned != paid)
        else:
            _require(paid == ([0] * len(earned) if arm == "no_reward" else earned), "credit allocation")
        variation += int(len(set(earned)) > 1)
        reward += sum(paid)
        after = row["genomes_after"]
        p = row["price"]
        if after:
            _require(
                Fraction(p["selection"]) + Fraction(p["transmission"])
                == Fraction(p["final"]) - Fraction(p["initial"])
                == Fraction(p["change"]),
                "Price identity",
            )
        else:
            _require(p is None, "extinction")
        before = after
    horizon = config["episodes"] * len(phases)
    _require(len(data["trace"]) <= horizon and (not before or len(data["trace"]) == horizon), "truncated world")
    _require(
        (planned, completed, correct, variation)
        == tuple(data[k] for k in ("planned", "completed", "correct", "variable_reward_opportunities")),
        "denominator or score",
    )
    _require(Fraction(fees, 16) == data["cost_atp"] and reward == data["reward_atp"], "ATP receipts")
    t = {k: Fraction(v) for k, v in data["ledger_totals"].items()}
    _require(
        t["clearing"] == 0 and t["sources_in"] == t["sinks_out"] + t["reservoir"] + t["agents"], "world ATP balance"
    )
    return dict(
        extinct=not before,
        final_population=len(before),
        completed=completed,
        planned=planned,
        correct=correct,
        variable_rounds=variation,
        redistributed_rounds=changed if arm == "permuted_reward" else None,
        correct_per_scheduled_episode=correct / config["episodes"],
    )


def audit(reports: list[dict[str, Any]]) -> dict[str, Any]:
    if not reports:
        raise ConfigurationError("empty report set")
    rows = []
    seen: set[int] = set()
    design = None
    for report in reports:
        verify(report)
        config = report["config"]
        seed = config["seed"]
        _require(seed not in seen, "duplicate world seed")
        seen.add(seed)
        options = {k: v for k, v in config.items() if k != "seed"}
        _require(design is None or design == options, "mixed designs")
        design = options
        arms = report["arms"]
        _require(all(arms[a]["founders"] == arms["contingent"]["founders"] for a in ARMS), "unpaired founders")
        checks = {a: _inspect(a, arms[a], config) for a in ARMS}
        rows.append(dict(seed=seed, digest=report["digest"], arms=checks))
    return dict(
        schema="inherited_xor_audit_v1",
        design=design,
        world_seeds=len(rows),
        rows=rows,
        claim_ceiling="runtime_observation",
        calibration_only=reports[0]["config"]["panel"] == "calibration",
        worlds_with_redistribution=sum(r["arms"]["permuted_reward"]["redistributed_rounds"] > 0 for r in rows),
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", type=Path, nargs="+")
    args = p.parse_args()
    try:
        result = audit([read_report(f) for f in args.reports])
    except (ValueError, TypeError, KeyError, OSError) as exc:
        p.error(str(exc))
    sys.stdout.write(json.dumps(result, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
