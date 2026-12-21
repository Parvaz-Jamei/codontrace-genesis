"""Experimental four-bit inherited policies driving food collection through Boolean circuits."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import asdict, replace
from statistics import fmean, stdev
from typing import Any

from codontrace.experiments.frontiers.composition import decode, evaluate
from codontrace.genesis.canonical import canonical_digest

from .ecology import breed, initialize, live
from .habitat import schedule, target
from .policy import STAY, Controller, Decision
from .protocol import ENDOWMENT, STEPS, Adult, Plan, founders, stream

Data = dict[str, Any]
# Training-selected decoder from the compositional panel. The routing program is designed.
TABLES = 30440
ARMS = ("fixed", "learn", "carry", "scrambled", "writeback", "shuffled_edits")
HABITATS = ("stable", "reversal", "alternating")


class Gate(Controller):
    """Use a Boolean mux to route a remembered or innate action to the food lane."""

    def __init__(self, a: Adult, arm: str, prior: tuple[tuple[int, int], ...] = (), tables: int = TABLES):
        super().__init__(a.brain, "learn")
        if arm not in ARMS:
            raise ValueError("unrecognized transfer arm")
        self.arm = arm
        self.prior = dict(prior)
        self.code = decode(tables)
        self.flips = 0
        self.used = 0

    def decide(self, t: int, cue: int) -> Decision:
        # Only the cue, own inherited policy and past feedback are available here.
        innate = evaluate((self.brain.policy,), (0,), (cue >> 1, cue & 1))
        votes = [1, 1]
        votes[innate] += 1
        if cue in self.prior and t < self.window:
            votes[self.prior[cue]] += 1
        if self.arm != "fixed":
            for born, key, value in self.history:
                if cue == key and t - born <= self.window:
                    votes[value] += 1
        choice = innate if votes[0] == votes[1] else int(votes[1] > votes[0])
        total = sum(votes)
        recall = int(total > 3)
        # innate XOR (recall AND (choice XOR innate)). A disabled or altered
        # table changes real behavior, without a separate fitness bonus.
        correction = evaluate(self.code, (2, 0), (choice, innate, recall))
        guess = evaluate(self.code, (2,), (innate, correction))
        action = guess if not recall or 100 * votes[choice] >= self.brain.threshold * total else STAY
        self.flips += int(action != STAY and guess != innate)
        self.used += int(action != STAY and recall)
        return Decision(guess, action, votes[guess], total, bool(recall))

    def cost(self, fee: int) -> int:
        # Matched controller charge for all arms, including the sham.
        return super().cost(fee)

    def learned(self) -> tuple[tuple[int, int], ...]:
        # Only retained, non-expired observations. Tie or no evidence -> no update.
        by_cue: dict[int, list[int]] = {}
        for t, c, v in self.history:
            if STEPS - t <= self.window:
                by_cue.setdefault(c, []).append(v)
        recency = {c: t for t, c, _ in self.history}
        keys = sorted(by_cue, key=lambda c: -recency[c])
        return tuple(
            (k, int(2 * sum(by_cue[k]) > len(by_cue[k]))) for k in keys if 2 * sum(by_cue[k]) != len(by_cue[k])
        )


def imprint(parent: Adult, observed: tuple[tuple[int, int], ...]) -> Adult:
    code = parent.brain.policy
    for cue, value in observed:
        if type(cue) is not int or type(value) is not int or not 0 <= cue <= 3 or value not in (0, 1):
            raise ValueError("invalid imprint")
        code = (code & ~(1 << cue)) | (value << cue)
    return replace(parent, brain=replace(parent.brain, policy=code))


def gamete(parent: Adult, observed: tuple[tuple[int, int], ...], arm: str, permutation: list[int]) -> Adult:
    if arm not in ("writeback", "shuffled_edits"):
        return parent
    edited = imprint(parent, observed)
    if arm == "writeback":
        return edited
    # Matched number of flipped bits *within this donor*, randomized loci.
    mask = edited.brain.policy ^ parent.brain.policy
    shuffled = sum(((mask >> i) & 1) << permutation[i] for i in range(4))
    return replace(parent, brain=replace(parent.brain, policy=parent.brain.policy ^ shuffled))


def cohort(p: Plan, seed: int, habitat: str, arm: str, *, trace: bool = False, tables: int = TABLES) -> Data:
    if seed not in p.seeds or arm not in ARMS or habitat not in HABITATS:
        raise ValueError("unknown coupled design")
    decode(tables)
    pop = founders(p, seed)
    initial = canonical_digest([asdict(a) for a in pop])
    ledger = initialize(pop)
    prior: dict[int, tuple[tuple[int, int], ...]] = {}
    rows = []
    ancestry = []
    total_food = 0
    for g in range(1, p.generations + 1):
        trials = schedule(p, seed, g, "reversal" if habitat == "reversal" else "stable")
        if habitat == "alternating" and g % 2 == 0:
            trials = [replace(t, occupied=1 - t.occupied) for t in trials]
        controls = [Gate(a, arm, prior.get(a.uid, ()), tables) for a in pop]
        lives = [live(a, p, "learn", trials, controller=c) for a, c in zip(pop, controls, strict=True)]
        retained = {a.uid: c.learned() for a, c in zip(pop, controls, strict=True)}
        # Only alters the gamete copy, after all lifetime accounting is complete.
        loci = list(range(4))
        stream(seed, "writeback-permutation", g).shuffle(loci)
        donors = [gamete(a, retained[a.uid], arm, loci) for a in pop]
        new, receipt = breed(donors, lives, p, seed, g, ledger, False)
        before = {a.uid: a.brain.policy for a in pop}
        after = {a.uid: a.brain.policy for a in donors}
        next_prior = {}
        edits = sent = 0
        permutation = list(range(4))
        stream(seed, "prior-permutation", g).shuffle(permutation)
        for child, birth in zip(new, receipt["births"], strict=True):
            pid = birth[1]
            message = retained[pid] if arm in ("carry", "scrambled") else ()
            if arm == "scrambled":
                message = tuple((permutation[c], v) for c, v in message)
            # At most the child's capacity. No state object aliases a parent.
            message = message[: child.brain.slots]
            next_prior[child.uid] = message
            edits += (before[pid] ^ after[pid]).bit_count()
            sent += len(message)
            if trace:
                ancestry.append(
                    dict(
                        g=g,
                        child=child.uid,
                        parent=pid,
                        old=before[pid],
                        observed=[list(pair) for pair in retained[pid]],
                        before_mutation=after[pid],
                        inherited=child.brain.policy,
                        prior=[list(pair) for pair in message],
                    )
                )
        food = sum(life.food for life in lives)
        total_food += food
        rows.append(
            dict(
                g=g,
                parents=len(pop),
                children=len(new),
                roots=len({a.root for a in new}),
                food=food,
                edits=edits,
                sent=sent,
                decisions=sum(life.decisions for life in lives),
                switched=sum(c.flips for c in controls),
                recalled_moves=sum(c.used for c in controls),
                charges=sum(life.memory for life in lives),
                actions=canonical_digest([x.actions for x in lives]),
                environment=canonical_digest([asdict(t) for t in trials]),
                ledger=receipt["head"],
            )
        )
        prior = next_prior
        pop = new
        if not pop:
            break
    totals = ledger.totals()
    if (
        totals["agents"] != ENDOWMENT * len(pop)
        or totals["sources_in"] != ENDOWMENT * p.size + total_food
        or totals["agents"] + totals["sinks_out"] != totals["sources_in"]
        or totals["reservoir"]
        or totals["clearing"]
    ):
        raise ArithmeticError("unbalanced cohort")
    return dict(
        seed=seed,
        arm=arm,
        founders=initial,
        habitat=habitat,
        tables=tables,
        rows=rows,
        ancestry=ancestry,
        extinction=None if pop else len(rows),
        final=len(pop),
        # Common garden with no acquired state. Score both rules, never train on them.
        innate_initial_rule=fmean((4 - (a.brain.policy ^ target(seed)).bit_count()) / 4 for a in pop) if pop else None,
        innate_opposite_rule=fmean((a.brain.policy ^ target(seed)).bit_count() / 4 for a in pop) if pop else None,
        food_per_slot=total_food / (p.size * p.generations),
        totals={k: str(v) for k, v in totals.items()},
    )


def study(p: Plan, habitat: str, *, trace: bool = False, progress: Callable[[int, int], None] | None = None) -> Data:
    if trace and p.size * p.generations * len(p.seeds) > 5000:
        raise ValueError("reduce trace size")
    blocks = []
    for seed in p.seeds:
        block = {a: cohort(p, seed, habitat, a, trace=trace) for a in ARMS}
        if len({r["founders"] for r in block.values()}) != 1:
            raise ArithmeticError("unpaired founders")
        blocks.append(block)
        if progress is not None:
            progress(len(blocks), len(p.seeds))
    comparisons = []
    for a, b in (
        ("learn", "fixed"),
        ("carry", "learn"),
        ("carry", "scrambled"),
        ("writeback", "learn"),
        ("writeback", "shuffled_edits"),
    ):
        diffs = [r[a]["food_per_slot"] - r[b]["food_per_slot"] for r in blocks]
        comparisons.append(
            dict(
                a=a,
                b=b,
                values=diffs,
                mean=fmean(diffs),
                mcse=stdev(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else None,
            )
        )
    report = dict(
        schema="coupled_v1",
        plan={**asdict(p), "seeds": list(p.seeds)},
        habitat=habitat,
        blocks=blocks,
        comparisons=comparisons,
        metric="food_per_scheduled_slot",
        scope="exploratory",
        trace=trace,
        tables=TABLES,
    )
    return {**report, "digest": canonical_digest(report)}
