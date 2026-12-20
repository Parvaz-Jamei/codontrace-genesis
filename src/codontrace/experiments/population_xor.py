"""Founder-only delayed XOR probe with real runtime debits and paired free control."""

from __future__ import annotations

import argparse
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

from codontrace._version import __version__
from codontrace.engine_runtime import GenesisEngine
from codontrace.errors import ConfigurationError
from codontrace.experiments import delayed_xor as reference
from codontrace.experiments._xor_common import PAIRS, UNITS
from codontrace.experiments._xor_common import encode as _encode
from codontrace.experiments._xor_common import read_outputs as _read
from codontrace.experiments._xor_io import read_report, write_report
from codontrace.genesis.canonical import canonical_digest
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile


def _resolve(controller: str, search: dict[str, Any] | None) -> str:
    if search is None:
        return controller
    if not isinstance(search, dict) or set(search) != {"design", "strategy", "seed", "budget"}:
        raise ConfigurationError("invalid search parameters")
    if search["design"] not in reference.TRAIN or search["strategy"] not in ("mutation", "random"):
        raise ConfigurationError("unknown training design or strategy")
    report = reference.run((search["seed"],), search["budget"])
    row = next(r for r in report["records"] if r["design"] == search["design"])
    return str(row[search["strategy"]]["final"])


def _arm(seed: int, code: str, delay: int, scale: int) -> dict[str, Any]:
    engine = GenesisEngine.from_spec(
        GenesisRuntimeProfile.life_loop_world(seed=seed, population=4, tick_count=delay + 2)
    )
    runner = engine.runner
    ledger = runner.atp_ledger
    founders = sorted(o.id for o in runner.population.organisms)
    active = dict.fromkeys(founders, True)
    memory: dict[str, list[int]] = {}
    outcomes: dict[str, Any] = {}
    timeline = []
    for tick, phase in enumerate(["WRITE"] + ["HOLD"] * delay + ["READ"]):
        runner.settle_atp(close=False)
        actors = {o.id: o for o in runner.population.organisms}
        action = "XOR_" + phase
        sink = "sink:" + action
        start = ledger.balance(sink)
        fee = Fraction(len(PAIRS) * UNITS[phase] * scale, 64)
        events: list[dict[str, Any]] = []
        paid = 0
        for uid in founders:
            if not active[uid]:
                continue
            actor = actors.get(uid)
            if actor is None:
                active[uid] = False
                outcomes[uid] = dict(status="missing", tick=tick)
                continue
            account = actor.atp_state
            before = account.runtime_available
            entry = None
            if fee:
                entry = account.debit_runtime(
                    float(fee), tick=tick, organism_id=uid, codon="XOR", action=action, reason="population_xor_probe"
                )
                if entry is None:
                    active[uid] = False
                    outcomes[uid] = dict(status="unfunded", tick=tick, available=before)
                    continue
                paid += 1
            if phase == "WRITE":
                memory[uid] = [int(code[a]) for a, _ in PAIRS]
            elif phase == "HOLD":
                memory[uid] = [int(code[2 + s]) for s in memory[uid]]
            else:
                outcomes[uid] = dict(status="complete", outputs=_read(code, memory[uid]))
            events.append(
                dict(founder=uid, entry=entry, before=before, after=account.runtime_available, state=memory[uid])
            )
        runner.settle_atp(close=False)
        posted = ledger.balance(sink) - start
        if posted != fee * paid:
            raise RuntimeError("XOR sink does not reconcile with funded operations")
        engine.run_ticks(1)
        timeline.append(
            dict(
                tick=tick,
                phase=phase,
                events=events,
                posted_atp=float(posted),
                ledger_head=ledger.head,
                population_after=len(runner.population.organisms),
            )
        )
    ledger.check()
    completed = [o["outputs"] for o in outcomes.values() if o["status"] == "complete"]
    scores = {}
    for mode in reference.MODES:
        correct = sum(y == a ^ b for result in completed for y, (a, b) in zip(result[mode], PAIRS, strict=True))
        scores[mode] = dict(
            correct=correct,
            accuracy_completed=correct / (4 * len(completed)) if completed else None,
            successes_per_planned_trial=correct / (4 * len(founders)),
        )
    costs = {k: float(ledger.balance("sink:XOR_" + k)) for k in UNITS}
    return dict(
        scale=scale,
        completed=len(completed),
        founders=founders,
        outcomes=outcomes,
        scores=scores,
        timeline=timeline,
        costs_atp=costs,
        total_atp=sum(costs.values()),
        final_ids=sorted(o.id for o in runner.population.organisms),
        ledger_totals_exact={k: str(v) for k, v in ledger.totals().items()},
    )


def run(
    seed: int = 1,
    delay: int = 4,
    scale: int = 1,
    controller: str = reference.REFERENCE,
    search: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Pair on ecology seed. Search is replayed independently of ecology."""
    if type(seed) is not int or not 0 <= seed < 2**31 or type(scale) is not int or not 1 <= scale <= 4096:
        raise ConfigurationError("invalid world seed or cost scale")
    if search is not None and controller != reference.REFERENCE:
        raise ConfigurationError("choose a controller or a search")
    reference.validate_inputs(controller, 0, 0, delay, "intact")
    code = _resolve(controller, search)
    config = dict(seed=seed, delay=delay, scale=scale, controller=controller, search=search)
    free = _arm(seed, code, delay, 0)
    charged = _arm(seed, code, delay, scale)
    report = dict(
        schema="population_xor_v1",
        software=__version__,
        config=config,
        controller=code,
        claim_ceiling="runtime_observation",
        experimental_unit="world_seed",
        readout="paired counterfactuals on the same state",
        inputs=[list(p) for p in PAIRS],
        units_per_lane=UNITS.copy(),
        atp_per_unit=1 / 64,
        free=free,
        charged=charged,
        completion_delta=charged["completed"] - free["completed"],
    )
    return {**report, "digest": canonical_digest(report)}


def verify(report: dict[str, Any]) -> None:
    if not isinstance(report, dict) or report.get("schema") != "population_xor_v1":
        raise ConfigurationError("invalid population XOR report")
    if report.get("digest") != canonical_digest({k: v for k, v in report.items() if k != "digest"}):
        raise ConfigurationError("population XOR digest differs")
    if _encode(report) != _encode(run(**report["config"])):
        raise ConfigurationError("population XOR replay differs")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    dest = p.add_mutually_exclusive_group(required=True)
    dest.add_argument("--out", type=Path)
    dest.add_argument("--check", type=Path)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--delay", type=int, default=4)
    p.add_argument("--scale", type=int, default=1)
    src = p.add_mutually_exclusive_group()
    src.add_argument("--controller", default=reference.REFERENCE)
    src.add_argument("--search-seed", type=int)
    p.add_argument("--budget", type=int, default=64)
    p.add_argument("--design", choices=list(reference.TRAIN), default="mixed")
    p.add_argument("--strategy", choices=["mutation", "random"], default="mutation")
    a = p.parse_args()
    try:
        if a.check:
            data = read_report(a.check)
            verify(data)
        else:
            search = (
                None
                if a.search_seed is None
                else dict(seed=a.search_seed, budget=a.budget, design=a.design, strategy=a.strategy)
            )
            data = run(a.seed, a.delay, a.scale, a.controller, search)
            write_report(a.out, data)
        sys.stdout.write(data["digest"] + "\n")
    except (KeyError, ValueError, TypeError, OSError, ConfigurationError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
