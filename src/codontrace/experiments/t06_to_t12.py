"""Small REFERENCE assays with explicit controls. T11 delegates to the engine."""
from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

from codontrace.energy import ATPAccount
from codontrace.experiments.models import (
    AssessmentStatus,
    CompletionSummary,
    ExecutionTrack,
    MetricRecord,
    validate_reference_run,
)
from codontrace.rng import RNGManager


class ReferencePilot:
    experiment_id: str
    arms: tuple[str, ...]
    metric: str

    def __init__(self, seed: int, arm: str | None = None, population_size: int = 96,
                 generations: int = 50, track: ExecutionTrack = ExecutionTrack.REFERENCE) -> None:
        validate_reference_run(population_size, generations, track)
        if type(seed) is not int or seed < 0:
            raise ValueError("nonnegative integer seed required")
        self.arm = self.arms[0] if arm is None else arm
        if self.arm not in self.arms:
            raise ValueError(f"{self.experiment_id} requires one of {self.arms}")
        self.seed, self.population_size, self.generations = seed, population_size, generations
        self.track = ExecutionTrack.REFERENCE

    def run(self, on_generation: Callable[[MetricRecord], None] | None = None) -> CompletionSummary:
        # The arm does not enter the seed. Evaluation streams match within each seed pair.
        rng = RNGManager(self.seed, namespace=self.experiment_id)
        state: dict[str, Any] = {}
        total = 0.0
        for g in range(1, self.generations + 1):
            value, details = self.step(g, rng, state)
            total += value
            if on_generation:
                on_generation(MetricRecord(g, g, self.population_size, self.metric, value, {}, details))
        endpoint = total / self.generations
        if self.experiment_id in ("T09", "T10"):
            endpoint = value
        return CompletionSummary(self.experiment_id, self.track, self.seed, self.generations,
                                 self.generations, "COMPLETED", "HORIZON_REACHED",
                                 AssessmentStatus.UNASSESSED, endpoint,
                                 {"arm": self.arm, "metric": self.metric, "last": details,
                                  "independent_seeds": 1, "reference_only": True})

    def step(self, g: int, rng: RNGManager, state: dict[str, Any]) -> tuple[float, dict[str, Any]]:
        raise NotImplementedError


class T06CausalLedgerRunner(ReferencePilot):
    experiment_id = "T06"
    arms = ("TRUE_KNOWLEDGE", "SHUFFLED_LEDGER")
    metric = "held_out_reward_rate"

    def step(self, g: int, rng: RNGManager, state: dict[str, Any]) -> tuple[float, dict[str, Any]]:
        # Paired action interventions on four contexts. Evaluation uses fresh noise.
        optimal = rng.fork("task").randrange(4)
        scores = state.setdefault("scores", [[0, 0] for _ in range(4)])
        train, test = rng.fork(f"train-{g}"), rng.fork(f"test-{g}")
        for context in range(4):
            for action in (0, 1):
                correct = action == ((optimal ^ context) & 1)
                scores[context][action] += int(train.random() < (.8 if correct else .2))
        order = list(range(4))
        if self.arm == "SHUFFLED_LEDGER":
            rng.fork(f"shuffle-{g}").shuffle(order)
        actions = [int(scores[c][1] > scores[c][0]) for c in order]
        wins = 0
        for _ in range(self.population_size):
            c = test.randrange(4)
            wins += test.random() < (.8 if actions[c] == ((optimal ^ c) & 1) else .2)
        return wins / self.population_size, {"ledger": [s[:] for s in scores], "actions": actions, "order": order}


class T07CapsuleTransferRunner(ReferencePilot):
    experiment_id = "T07"
    arms = ("VALID_TRANSFER", "NO_TRANSFER")
    metric = "evaluations_to_criterion"

    def step(self, g: int, rng: RNGManager, state: dict[str, Any]) -> tuple[float, dict[str, Any]]:
        # Donor learns an XOR rule on the lower half. Receiver tests the upper half.
        key = rng.randrange(16)
        training = [(x, x ^ key) for x in range(8)]
        capsule = {"xor": next(k for k in range(16) if all(x ^ k == y for x, y in training))}
        candidates = list(range(16))
        rng.shuffle(candidates)
        if self.arm == "VALID_TRANSFER":
            candidates.remove(capsule["xor"])
            candidates.insert(0, capsule["xor"])
        held_out = tuple(range(8, 16))
        for index, guess in enumerate(candidates[:self.population_size], 1):
            if all((x ^ guess) == (x ^ key) for x in held_out):
                return float(index), {"held_out": 8, "donor_examples": 8, "censored": False, "candidate_sets": index,
                                      "transferred": self.arm == "VALID_TRANSFER"}
        # Restricted time to criterion. A miss consumes the available budget.
        return float(self.population_size), {"held_out": 8, "donor_examples": 8, "censored": True,
                                             "candidate_sets": self.population_size, "transferred": False}


class T08SkillCompressionRunner(ReferencePilot):
    experiment_id = "T08"
    arms = ("ADF_ON", "ADF_OFF")
    metric = "correct_per_budget_atp"

    def step(self, g: int, rng: RNGManager, state: dict[str, Any]) -> tuple[float, dict[str, Any]]:
        # A macro is one dispatch plus two units of work. Primitives need two dispatches.
        budget = 4 * self.population_size
        account = ATPAccount(float(budget))
        macro = self.arm == "ADF_ON"
        cost = 3 if macro else 4
        hits = 0
        while account.current_atp >= cost:
            x = rng.randrange(128, 256)
            if account.debit(cost, tick=g, agent_id="vm", codon="000", action="EXECUTE",
                             reason="reference_instruction_budget") is None:
                raise RuntimeError("unexpected ATP debit failure")
            if macro:
                result = (2 * x + 1) & 255
            else:
                doubled = (x + x) & 255
                result = (doubled + 1) & 255
            hits += result == ((x << 1) | 1) % 256
        return hits / budget, {"correct": hits, "budget": budget, "unspent": account.current_atp,
                               "cost_per_call": cost, "costs_assumed": True}


class T09FunctionalInfoRunner(ReferencePilot):
    experiment_id = "T09"
    arms = ("UNIFORM",)
    metric = "functional_fraction"

    def step(self, g: int, rng: RNGManager, state: dict[str, Any]) -> tuple[float, dict[str, Any]]:
        # Uniform sampling with replacement in the same 256-member space.
        hits = sum(rng.randrange(256).bit_count() >= 7 for _ in range(self.population_size))
        state["hits"] = state.get("hits", 0) + hits
        n = g * self.population_size
        fraction = state["hits"] / n
        return fraction, {"successes": state["hits"], "samples": n, "threshold": 7,
                          "bits": -math.log2(fraction) if fraction else None,
                          "exact_fraction": 9 / 256, "zero_success": not fraction}


class T10EcologicalResilienceRunner(ReferencePilot):
    experiment_id = "T10"
    arms = ("SHOCK", "NO_SHOCK")
    metric = "cumulative_function_loss"

    def step(self, g: int, rng: RNGManager, state: dict[str, Any]) -> tuple[float, dict[str, Any]]:
        shock = 1 + self.generations // 3
        alive = state.get("active", self.population_size)
        if g == shock and self.arm == "SHOCK":
            alive //= 4
        elif g > shock:
            alive += sum(rng.random() < .25 for _ in range(self.population_size - alive))
        state["active"] = alive
        state["area"] = state.get("area", 0.) + (self.population_size - alive) / self.population_size
        return state["area"], {"active": alive, "shock_at": shock, "recovery_probability": .25}


class T11EnduranceRunner:
    """Direct API for the same uninterrupted calibration as the board command."""
    experiment_id = "T11"
    track = ExecutionTrack.ENGINE

    def __init__(self, seed: int, arm: str = "UNINTERRUPTED", population_size: int = 6,
                 generations: int = 4, track: ExecutionTrack = ExecutionTrack.ENGINE) -> None:
        if arm.upper() != "UNINTERRUPTED" or track != self.track:
            raise ValueError("use board_runner.resume for checkpoint continuation")
        self.seed, self.population_size, self.generations = seed, population_size, generations

    def run(self, *, output: Path) -> Path:
        from codontrace.campaigns.board_runner import run_uninterrupted

        return run_uninterrupted(output=output, seed=self.seed, ticks=self.generations,
                                 population=self.population_size)


class T12SwarmControlRunner(ReferencePilot):
    experiment_id = "T12"
    arms = ("MAJORITY", "SINGLE_SENSOR")
    metric = "held_out_delivery_rate"

    def step(self, g: int, rng: RNGManager, state: dict[str, Any]) -> tuple[float, dict[str, Any]]:
        # One resource per trial, two possible depots. Three sensors with independent errors.
        delivered = missing = 0
        for _ in range(self.population_size):
            target = rng.randrange(2)
            votes = []
            for _ in range(3):
                dropout, error = rng.random(), rng.random()
                votes.append(None if dropout < .2 else target ^ int(error < .15))
                missing += dropout < .2
            active = [v for v in (votes if self.arm == "MAJORITY" else votes[:1]) if v is not None]
            balance = 2 * sum(active) - len(active)
            if balance and int(balance > 0) == target:
                delivered += 1
        return delivered / self.population_size, {"delivered": delivered, "missing": missing,
                                                  "episodes": self.population_size, "physical": False}


PILOTS = {cls.experiment_id: cls for cls in (
    T06CausalLedgerRunner, T07CapsuleTransferRunner, T08SkillCompressionRunner,
    T09FunctionalInfoRunner, T10EcologicalResilienceRunner, T12SwarmControlRunner,
)}
