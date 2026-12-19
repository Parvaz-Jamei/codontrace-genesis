"""Stateful library wrapper for deterministic GENESIS population stepping."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from codontrace.atp_ledger import WorldATPLedger
from codontrace.energy import ATPAccount
from codontrace.genesis.atp import organism_atp_accounts
from codontrace.genesis.capsule import NexusStigmergyLayer
from codontrace.genesis.organism import GenesisOrganism
from codontrace.genesis.population import (
    GenerationResult,
    PopulationConfigs,
    PopulationState,
    step_population,
)
from codontrace.rng import RNGManager
from codontrace.world import World2D


def _account_sig(org: GenesisOrganism) -> tuple[float, float, int]:
    rt = org.atp_state.runtime
    return (rt.initial_atp, rt.current_atp, rt.entry_count())


def _settlement_atp_accounts(
    terminal: Iterable[GenesisOrganism],
    living: Iterable[GenesisOrganism],
    parents: dict[str, str],
) -> dict[str, ATPAccount]:
    """Build terminal ATPAccount mapping aligned with PopulationState #k ID disambiguation."""

    terminal_list = list(terminal)
    living_list = list(living)
    living_by_base: dict[str, list[GenesisOrganism]] = {}
    for org in living_list:
        base = org.id.split("#", 1)[0]
        living_by_base.setdefault(base, []).append(org)
    id_counts: dict[str, int] = {}
    for org in terminal_list:
        id_counts[org.id] = id_counts.get(org.id, 0) + 1
    accounts: dict[str, ATPAccount] = {}
    claimed_living: set[str] = set()
    for org in terminal_list:
        oid = org.id
        key = oid
        if id_counts[oid] > 1 or oid in accounts:
            matched_key: str | None = None
            sig = _account_sig(org)
            for candidate in living_by_base.get(oid, ()):
                if candidate.id not in claimed_living and _account_sig(candidate) == sig:
                    matched_key = candidate.id
                    claimed_living.add(candidate.id)
                    break
            if matched_key is not None:
                key = matched_key
            elif key in accounts:
                k = 1
                while f"{oid}#{k}" in accounts or f"{oid}#{k}" in claimed_living:
                    k += 1
                key = f"{oid}#{k}"
            if key not in parents and oid in parents:
                parents[key] = parents[oid]
                parents[f"{key}/learning"] = parents[oid]
        accounts[key] = org.atp_state.runtime
        if org.atp_state.learning is not None:
            accounts[f"{key}/learning"] = org.atp_state.learning
    return accounts


@dataclass(slots=True)
class PopulationRunner:
    """Hold PopulationState and step one generation deterministically.

    This is a library object only: no UI, no CLI, no report writing, no threads,
    and no hidden global randomness.
    """

    population: PopulationState
    world: World2D
    configs: PopulationConfigs
    nexus_layer: NexusStigmergyLayer | None = None
    # Closed world ATP ledger (docs/ATP_WORLD_LEDGER.md). Pull mode: every
    # organism ATPAccount entry is booked by id, births are opened from
    # source:birth_endowment, deaths closed to sink:death_remainder, and the
    # invariant is checked every generation. Not part of any digest.
    atp_ledger: WorldATPLedger = field(
        default_factory=lambda: WorldATPLedger("genesis_population"), compare=False, repr=False
    )

    def settle_atp(self, *, close: bool = True) -> str | None:
        """Book every ATP change since the last call; close the tick if asked."""

        tick = int(self.population.generation)
        if not self.atp_ledger.ticks_checked and not self.atp_ledger.open_agents:
            for slot in self.population.birth_chamber.waiting:
                if slot.offspring_runtime_atp > 0.0:
                    self.atp_ledger.fund_reservoir(slot.offspring_runtime_atp, tick=tick)
        mirrors = self.atp_ledger.sync_accounts(
            organism_atp_accounts(self.population.organisms), tick=tick, open_from="source:genesis"
        )
        if close:
            return self.atp_ledger.close_tick(tick, mirrors)
        self.atp_ledger.check(mirrors)
        return None

    def _reissue_atp(self, reason: str, declared: Mapping[str, float]) -> None:
        """Book a declared rebuild of organisms (same ids, new ATP history)
        as explicit ``sink:<reason>`` / ``source:<reason>`` flows; every
        rebuilt balance must equal the boundary's declared snapshot."""

        tick = int(self.population.generation)
        mirrors = self.atp_ledger.reissue_accounts(
            organism_atp_accounts(self.population.organisms), tick=tick, reason=reason, declared=declared)
        self.atp_ledger.check(mirrors)

    def step_generation(
        self, *, seed: int | None = None, rng: RNGManager | None = None
    ) -> GenerationResult:
        """Advance one generation and store the returned PopulationState."""

        if seed is not None and rng is not None:
            msg = "Provide either seed or rng, not both."
            raise ValueError(msg)
        # Changes made between generations (observers, experiment code) are
        # booked under their own entry names before the step runs.
        self.settle_atp(close=False)
        terminal: list[GenesisOrganism] = []
        two_fold_cost: list[tuple[str, float]] = []
        result = step_population(
            self.population,
            self.world,
            self.configs,
            seed=seed,
            rng=rng,
            nexus_layer=self.nexus_layer,
            _settlement=terminal,
            _two_fold_cost_shares=two_fold_cost,
        )
        next_state = result.population
        parents = {row.organism_id: row.parent_id for row in next_state.lineage if row.parent_id is not None}
        parents.update({key + "/learning": owner for key, owner in parents.items()})
        terminal_accounts = _settlement_atp_accounts(terminal, next_state.organisms, parents)
        self.atp_ledger.settle_generation(
            terminal_accounts,
            organism_atp_accounts(next_state.organisms),
            parents,
            ((s.parent_id, s.offspring_runtime_atp) for s in self.population.birth_chamber.waiting),
            ((s.parent_id, s.offspring_runtime_atp) for s in next_state.birth_chamber.waiting),
            tick=next_state.generation,
            two_fold_cost=two_fold_cost,
        )
        self.population = result.population
        self.world = result.world_after
        self.nexus_layer = result.nexus_layer
        return result
