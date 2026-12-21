"""Repeated native-genome XOR assay with lineage accounting and reward controls."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from typing import Any

from codontrace._version import __version__
from codontrace.engine_runtime import GenesisEngine
from codontrace.errors import ConfigurationError
from codontrace.experiments import delayed_xor as ref
from codontrace.experiments._xor_common import PAIRS, UNITS
from codontrace.experiments._xor_common import encode as _encode
from codontrace.experiments._xor_common import read_outputs as _read
from codontrace.experiments._xor_io import read_report, write_report
from codontrace.genesis.canonical import canonical_digest
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.rng import RNGManager

ARMS = ("contingent", "permuted_reward", "no_reward", "permuted_code")


def decode(genome: str) -> str:
    """Fixed overlapping loci in the nine-bit life-loop genome."""
    if len(genome) != 9 or set(genome) - {"0", "1"}:
        raise ConfigurationError("requires nine binary life-loop symbols")
    return genome[:8]


def _trait(genome: str, delay: int) -> int:
    return sum(ref.predict(decode(genome), a, b, delay) == (a ^ b) for a, b in PAIRS)


def landscape(delay: int) -> dict[str, Any]:
    """Counterfactual scores over all 512 strings, without ecology or feedback."""
    hits = [_trait(f"{i:09b}", delay) for i in range(512)]
    perfect = [i for i, n in enumerate(hits) if n == 4]
    transferable = sum(_trait(f"{i:09b}", delay + 1) == 4 for i in perfect)
    return dict(
        hit_counts={str(n): hits.count(n) for n in range(5)},
        adjacent_delay=delay + 1,
        perfect_at_both=transferable,
        neutral_directed_edges=sum(n == hits[i ^ (1 << j)] for i, n in enumerate(hits) for j in range(9)),
        directed_edges=512 * 9,
    )


def price(before: dict[str, str], after: dict[str, str], origins: dict[str, str], delay: int) -> dict[str, str] | None:
    """Exact Price identity for a census including retained adults."""
    if set(origins) != set(after) or not set(origins.values()) <= set(before):
        raise ConfigurationError("incomplete or unknown ancestry")
    if not after:
        return None
    scores = {uid: _trait(g, delay) for uid, g in before.items()}
    old = Fraction(sum(scores.values()), 4 * len(before))
    weighted = Fraction(sum(scores[p] for p in origins.values()), 4 * len(after))
    new = Fraction(sum(_trait(g, delay) for g in after.values()), 4 * len(after))
    return dict(
        initial=str(old),
        final=str(new),
        selection=str(weighted - old),
        transmission=str(new - weighted),
        change=str(new - old),
    )


def _assign(values: dict[str, int], arm: str, seed: int, tick: int) -> dict[str, int]:
    if arm == "no_reward":
        return dict.fromkeys(values, 0)
    if arm != "permuted_reward":
        return values.copy()
    amounts = list(values.values())
    RNGManager(seed=seed, namespace=f"xor.reward.{tick}").shuffle(amounts)
    return dict(zip(values, amounts, strict=True))


def _world(seed: int, delay: int, episodes: int, bonus: int, arm: str, panel: str) -> dict[str, Any]:
    spec = GenesisRuntimeProfile.life_loop_world(seed=seed, tick_count=(delay + 2) * episodes, population=4)
    if panel == "calibration":
        spec = replace(spec, genome_bits=(*spec.genome_bits[:2], ref.REFERENCE + "0", "010110010"))
    elif panel == "random":
        rng = RNGManager(seed=seed, namespace="xor.founders.v1")
        spec = replace(spec, genome_bits=tuple(f"{rng.randrange(512):09b}" for _ in range(4)))
    runner = GenesisEngine.from_spec(spec).runner
    ledger = runner.atp_ledger
    trace: list[dict[str, Any]] = []
    founders = {o.id: o.genome.to_compact() for o in runner.population.organisms}
    planned = completed = correct = informative = 0
    for tick in range(spec.tick_count):
        runner.settle_atp(close=False)
        actors = {o.id: o for o in runner.population.organisms}
        if not actors:
            break
        before = {uid: o.genome.to_compact() for uid, o in actors.items()}
        pos = tick % (delay + 2)
        phase = "WRITE" if pos == 0 else "READ" if pos == delay + 1 else "HOLD"
        if pos == 0:
            cohort = sorted(actors)
            planned += 4 * len(cohort)
            donors = cohort.copy()
            if arm == "permuted_code":
                RNGManager(seed=seed, namespace=f"xor.code.{tick}").shuffle(donors)
            source = dict(zip(cohort, donors, strict=True))
            codes = {uid: decode(before[source[uid]]) for uid in cohort}
            state: dict[str, list[int]] = {}
        action = "XOR_" + phase
        cost = Fraction(4 * UNITS[phase], 64)
        start = ledger.balance("sink:" + action)
        pool = ledger.balance("source:XOR_REWARD")
        events: dict[str, Any] = {}
        earned: dict[str, int] = {}
        paid = 0
        for uid in cohort:
            if pos and uid not in state:
                continue
            if uid not in actors:
                events[uid] = dict(status="missing")
                state.pop(uid, None)
                continue
            account = actors[uid].atp_state
            entry = account.debit_runtime(
                float(cost), tick=tick, organism_id=uid, codon="XOR", action=action, reason="population_xor_probe"
            )
            if entry is None:
                events[uid] = dict(status="unfunded")
                state.pop(uid, None)
                continue
            paid += 1
            code = codes[uid]
            if phase == "WRITE":
                state[uid] = [int(code[a]) for a, _ in PAIRS]
            elif phase == "HOLD":
                state[uid] = [int(code[2 + s]) for s in state[uid]]
            events[uid] = dict(entry=entry, code=code, donor=source[uid], state=state[uid])
            if phase == "READ":
                outputs = _read(code, state[uid])
                hits = sum(y == (a ^ b) for y, (a, b) in zip(outputs["intact"], PAIRS, strict=True))
                completed += 4
                correct += hits
                earned[uid] = hits * bonus
                events[uid].update(outputs=outputs, hits=hits)
        informative += int(len(set(earned.values())) > 1)
        assigned = _assign(earned, arm, seed, tick)
        for uid, value in assigned.items():
            events[uid].update(earned=earned[uid], credited=value)
            if value:
                actors[uid].atp_state.credit_runtime(
                    float(value),
                    tick=tick,
                    organism_id=uid,
                    codon="XOR",
                    action="XOR_REWARD",
                    reason="external_xor_subsidy",
                )
        runner.settle_atp(close=False)
        if ledger.balance("sink:" + action) - start != paid * cost or pool - ledger.balance("source:XOR_REWARD") != sum(
            assigned.values()
        ):
            raise RuntimeError("unreconciled XOR transaction")
        runner.step_generation(seed=seed + tick)
        after = {o.id: o.genome.to_compact() for o in runner.population.organisms}
        records = {r.organism_id: r for r in runner.population.lineage}
        origins = {uid: uid for uid in after if uid in before}
        births = []
        for uid in sorted(after.keys() - before.keys()):
            record = records[uid]
            parent = record.parent_id
            if parent is None or parent not in before or record.second_parent_id is not None:
                raise RuntimeError("expected one known genetic parent")
            origins[uid] = parent
            births.append(
                dict(
                    child=uid,
                    parent=parent,
                    genome=after[uid],
                    parent_genome=before[parent],
                    changed_loci=[
                        i
                        for i, (a, b) in enumerate(zip(decode(before[parent]), decode(after[uid]), strict=True))
                        if a != b
                    ],
                )
            )
        trace.append(
            dict(
                tick=tick,
                phase=phase,
                events=events,
                births=births,
                lost=sorted(before.keys() - after.keys()),
                genomes_after=after,
                price=price(before, after, origins, delay),
                ledger_head=ledger.head,
            )
        )
    ledger.check()
    return dict(
        founders=founders,
        trace=trace,
        planned=planned,
        completed=completed,
        correct=correct,
        accuracy_completed=correct / completed if completed else None,
        success_per_planned=correct / planned,
        variable_reward_opportunities=informative,
        censused_births=sum(len(row["births"]) for row in trace),
        reward_atp=int(-ledger.balance("source:XOR_REWARD")),
        cost_atp=float(sum(ledger.balance("sink:XOR_" + k) for k in UNITS)),
        ledger_totals={k: str(v) for k, v in ledger.totals().items()},
    )


def run(seed: int = 1, delay: int = 1, episodes: int = 3, bonus: int = 1, panel: str = "native") -> dict[str, Any]:
    config = dict(seed=seed, delay=delay, episodes=episodes, bonus=bonus)
    for name, lo, hi in (("seed", 0, 2**31 - 1), ("delay", 1, 12), ("episodes", 1, 32), ("bonus", 1, 8)):
        if type(config[name]) is not int or not lo <= config[name] <= hi:
            raise ConfigurationError(f"invalid {name}")
    if panel not in ("native", "calibration", "random"):
        raise ConfigurationError("unknown founder panel")
    arms = {arm: _world(seed, delay, episodes, bonus, arm, panel) for arm in ARMS}
    report = dict(
        schema="inherited_xor_v1",
        software=__version__,
        config={**config, "panel": panel},
        experimental_unit="world_seed",
        claim_ceiling="runtime_observation",
        trait="native first eight bits, balanced intact accuracy",
        landscape=landscape(delay),
        arms=arms,
    )
    return {**report, "digest": canonical_digest(report)}


def verify(report: dict[str, Any]) -> None:
    if not isinstance(report, dict) or report.get("schema") != "inherited_xor_v1":
        raise ConfigurationError("wrong report schema")
    if _encode(report) != _encode(run(**report["config"])):
        raise ConfigurationError("replay mismatch")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    dest = p.add_mutually_exclusive_group(required=True)
    dest.add_argument("--out", type=Path)
    dest.add_argument("--check", type=Path)
    for arg, default in (("seed", 1), ("episodes", 3), ("delay", 1), ("bonus", 1)):
        p.add_argument("--" + arg, type=int, default=default)
    p.add_argument("--panel", choices=("native", "random", "calibration"), default="native")
    a = p.parse_args()
    try:
        if a.check:
            data = read_report(a.check)
            verify(data)
        else:
            data = run(a.seed, a.delay, a.episodes, a.bonus, a.panel)
            write_report(a.out, data)
        sys.stdout.write(data["digest"] + "\n")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
