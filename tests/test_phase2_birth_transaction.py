"""Fault-injection and atomic rollback tests for BirthTransaction.

Scientific basis: energy conservation in an evolutionary simulation requires
multi-step birth debits (parent cost, offspring endowment, extra debits, and
selfing top-up) to execute as a single atomic unit. Partial debits or ad-hoc
reversal credits introduce synthetic ledger entries and can abort a generation
when a parent cannot fund a selfing top-up. Snapshotting and restoring
detached ATPAccount state guarantees exact pre-birth invariants on any
shortfall or injected fault.

Post-run analysis: a passing suite confirms atomic rollback on extra-debit
shortfalls and injected credit faults, zero reversal-credit artifacts, and
non-aborting selfing shortfalls; any failure indicates a partial-debit or
transaction-boundary regression.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from codontrace.atp_ledger import WorldATPLedger
from codontrace.energy import ATPAccount
from codontrace.errors import ConfigurationError
from codontrace.genesis.atp import BirthTransaction, GenesisATPState
from codontrace.genesis.host_parasite_life_plugin import (
    ClosedLoopHPLifeConfig,
    apply_selfing_birth_endowment,
)
from codontrace.genesis.organism import GenesisOrganism
from codontrace.genesis.population import (
    PopulationConfigs,
    PopulationState,
    ReproductionConfig,
    _apply_parent_reproduction_costs,
    step_population,
)
from codontrace.world import World2D


def test_extra_debit_failure_rolls_back_atomically_without_reversal_entries() -> None:
    parent = GenesisOrganism.from_bits("p1", "111", initial_runtime_atp=10.0, position=(1, 1))
    repro = ReproductionConfig(
        enabled=True,
        min_runtime_atp=1.0,
        parent_atp_cost=2.0,
        offspring_atp_fraction=0.5,
    )
    before_balance = parent.atp_state.runtime_available
    before_entries = tuple(parent.atp_state.runtime.ledger)

    ledger_ids, offspring_atp, reason = _apply_parent_reproduction_costs(
        parent,
        repro,
        birth_tick=1,
        extra_debits=((50.0, "111", "outcross_runtime_cost"),),
    )

    assert ledger_ids == []
    assert offspring_atp == 0.0
    assert reason == "outcross_runtime_cost"
    assert parent.atp_state.runtime_available == before_balance
    assert tuple(parent.atp_state.runtime.ledger) == before_entries
    assert all(e.reason != "extra_birth_debit_reversal" for e in parent.atp_state.runtime.ledger)


def test_selfing_endowment_fault_injection_rolls_back_both_accounts(monkeypatch: pytest.MonkeyPatch) -> None:
    parent = GenesisOrganism.from_bits("p1", "000", initial_runtime_atp=12.0, position=(1, 1))
    child = GenesisOrganism.from_bits("c1", "000", initial_runtime_atp=2.0, position=(1, 2))
    config = ClosedLoopHPLifeConfig(
        enabled=True,
        outcross_enabled=True,
        selfing_birth_atp_endowment=5.0,
    )
    parent_before = parent.atp_state.runtime_available
    parent_ledger_before = tuple(parent.atp_state.runtime.ledger)
    child_before = child.atp_state.runtime_available
    child_ledger_before = tuple(child.atp_state.runtime.ledger)

    def _boom(*args: Any, **kwargs: Any) -> int:
        raise RuntimeError("injected credit failure")

    monkeypatch.setattr(GenesisATPState, "credit_runtime", _boom)
    with pytest.raises(RuntimeError, match="injected credit failure"):
        apply_selfing_birth_endowment(child, parent=parent, config=config, tick=3)

    assert parent.atp_state.runtime_available == parent_before
    assert tuple(parent.atp_state.runtime.ledger) == parent_ledger_before
    assert child.atp_state.runtime_available == child_before
    assert tuple(child.atp_state.runtime.ledger) == child_ledger_before


def test_selfing_shortfall_rolls_back_without_aborting_generation() -> None:
    parent = GenesisOrganism.from_bits("p1", "111", initial_runtime_atp=6.0, position=(1, 1))
    base = PopulationConfigs()
    configs = replace(
        base,
        reproduction=replace(
            base.reproduction,
            enabled=True,
            min_runtime_atp=1.0,
            parent_atp_cost=1.0,
            offspring_atp_fraction=0.4,
            max_population=10,
        ),
        closed_loop_hp_life=ClosedLoopHPLifeConfig(
            enabled=True,
            outcross_enabled=True,
            selfing_birth_atp_endowment=25.0,
        ),
    )
    state = PopulationState(0, 0, (parent,), (), ())
    result = step_population(state, World2D(3, 3), configs, seed=11)

    assert result.births == 0
    assert result.blocked_reproduction >= 1
    assert len(result.population.organisms) == 1
    surviving_parent = result.population.organisms[0]
    assert all(
        entry.reason not in ("parent_reproduction_cost", "offspring_runtime_atp_transfer", "selfing_parent_transfer")
        for entry in surviving_parent.atp_state.runtime.ledger
    )


def test_birth_transaction_rejects_observed_account() -> None:
    ledger = WorldATPLedger()
    account = ATPAccount(10.0)
    ledger.attach("a", account, tick=0, funded_from="source:genesis")
    with pytest.raises(ConfigurationError, match="detached population accounts"):
        BirthTransaction(account)
