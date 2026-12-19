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


def _settlement_atp_accounts(
    terminal: Iterable[GenesisOrganism],
    living: Iterable[GenesisOrganism],
    parents: dict[str, str],
) -> dict[str, ATPAccount]:
    """Key terminal ATP accounts for ``settle_generation`` by ledger identity.

    ``terminal`` holds every organism that lived through the generation,
    including newborns later removed by replacement or selection, and its ids
    may repeat. ``living`` is ``next_state.organisms``, whose ids are already
    unique. Organisms are rebuilt between the two lists, so a terminal
    organism is matched to its living self by the identity of its runtime
    ``ATPAccount``, which the rebuild keeps. Every living id is reserved
    before any other key is handed out, so a removed organism never takes a
    living organism's key, whatever the list order. A removed organism keeps
    its own id when that id is free, otherwise it gets the first unused
    ``<id>#<k>``; its parent attribution follows the new key so it is opened
    from its parent's funds and closed to ``sink:death_remainder``.
    """

    terminal_list = list(terminal)
    living_list = list(living)
    living_key_by_account: dict[int, str] = {}
    for org in living_list:
        living_key_by_account[id(org.atp_state.runtime)] = org.id
    used_keys: set[str] = {org.id for org in living_list}
    keys: dict[int, str] = {}
    removed: list[GenesisOrganism] = []
    for org in terminal_list:
        live_key = living_key_by_account.get(id(org.atp_state.runtime))
        if live_key is not None:
            keys[id(org)] = live_key
            if live_key != org.id and org.id in parents:
                parents.setdefault(live_key, parents[org.id])
                parents.setdefault(f"{live_key}/learning", parents[org.id])
        else:
            removed.append(org)

    def content_order(org: GenesisOrganism) -> tuple[str, float, float, int]:
        rt = org.atp_state.runtime
        return (org.id, rt.initial_atp, rt.current_atp, rt.entry_count())

    for org in sorted(removed, key=content_order):
        oid = org.id
        key = oid
        if key in used_keys:
            k = 1
            while f"{oid}#{k}" in used_keys:
                k += 1
            key = f"{oid}#{k}"
        used_keys.add(key)
        keys[id(org)] = key
        if key != oid and oid in parents:
            parents.setdefault(key, parents[oid])
            parents.setdefault(f"{key}/learning", parents[oid])

    accounts: dict[str, ATPAccount] = {}
    for org in terminal_list:
        key = keys[id(org)]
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
