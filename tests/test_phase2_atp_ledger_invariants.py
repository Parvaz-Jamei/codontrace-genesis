"""Energy conservation, reason registry, and per-parent invariant tests for WorldATPLedger.

Scientific basis: a closed double-entry energy ledger must classify every
transaction reason explicitly as internal clearing, external source, sink,
or reservoir and fail closed on unknown reasons. Per-parent settlement must
account for every unit leaving a parent into offspring endowments, chamber
reservoirs, explicit sexual two-fold cost sinks, unplaced sinks, refunds,
and bounded rounding with zero silent creation or destruction.

Post-run analysis: a passing suite confirms fail-closed reason classification,
internal clearing treatment of brood refunds, dedicated two-fold-cost sink
booking, duplicate-ID culled-sibling accounting, and exact per-parent energy
conservation; any failure indicates a ledger conservation or classification bug.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from codontrace.atp_ledger import (
    LEDGER_REASON_REGISTRY,
    ATPConservationError,
    LedgerReasonClass,
    ParentSettlementSummary,
    WorldATPLedger,
    classify_ledger_reason,
    verify_ledger_chain,
)
from codontrace.energy import ATPAccount
from codontrace.genesis.birth import SexualRecombinationConfig
from codontrace.genesis.organism import GenesisOrganism
from codontrace.genesis.population import PopulationConfigs, PopulationState, ReproductionConfig, ReproductionMode
from codontrace.genesis.population_runner import PopulationRunner
from codontrace.world import World2D


def test_reason_registry_classifies_known_reasons_and_fails_closed_on_unknown() -> None:
    assert classify_ledger_reason("offspring_runtime_atp_transfer") is LedgerReasonClass.INTERNAL_CLEARING
    assert classify_ledger_reason("brood_child_not_born_refund") is LedgerReasonClass.INTERNAL_CLEARING
    assert classify_ledger_reason("lumen_consumed") is LedgerReasonClass.EXTERNAL_SOURCE
    assert classify_ledger_reason("parent_reproduction_cost") is LedgerReasonClass.SINK
    assert classify_ledger_reason("two_fold_cost_sex") is LedgerReasonClass.SINK
    assert classify_ledger_reason("reservoir_deposit") is LedgerReasonClass.RESERVOIR
    assert "brood_child_not_born_refund" in LEDGER_REASON_REGISTRY
    with pytest.raises(ValueError, match="unregistered ATP ledger reason"):
        classify_ledger_reason("phantom_unregistered_reason")


def test_settle_generation_fails_closed_on_unregistered_reason() -> None:
    ledger = WorldATPLedger()
    parent = ATPAccount(10.0)
    ledger.sync_accounts({"p": parent}, tick=0, open_from="source:genesis")
    parent.debit(1.0, tick=1, agent_id="p", codon="000", action="STEP", reason="made_up_reason")
    with pytest.raises(ValueError, match="unregistered ATP ledger reason"):
        ledger.settle_generation({"p": parent}, {"p": parent}, {}, [], [], tick=1)


def test_brood_child_not_born_refund_is_internal_clearing_not_phantom_source() -> None:
    ledger = WorldATPLedger()
    parent = ATPAccount(10.0)
    ledger.sync_accounts({"p": parent}, tick=0, open_from="source:genesis")
    parent.debit(
        4.0,
        tick=1,
        agent_id="p",
        codon="111",
        action="COPY_SELF",
        reason="offspring_runtime_atp_transfer",
    )
    child = ATPAccount(2.0)
    parent.credit(
        2.0,
        tick=1,
        agent_id="p",
        codon="111",
        action="COPY_SELF",
        reason="brood_child_not_born_refund",
    )
    summaries = ledger.settle_generation(
        {"p": parent, "c1": child},
        {"p": parent, "c1": child},
        {"c1": "p"},
        [],
        [],
        tick=1,
    )

    assert ledger.totals()["sources_in"] == 10.0
    assert ledger.balance("sink:unplaced_offspring") == 0.0
    summary = summaries["p"]
    summary.check_conservation()
    assert summary.unplaced == 0
    assert summary.refunds > 0
    assert summary.offspring_opened > 0
    assert verify_ledger_chain(ledger.journal_records()) == ledger.head


def test_two_fold_cost_sex_does_not_book_to_unplaced_offspring_sink() -> None:
    ledger = WorldATPLedger()
    p1 = ATPAccount(10.0)
    p2 = ATPAccount(10.0)
    ledger.sync_accounts({"p1": p1, "p2": p2}, tick=0, open_from="source:genesis")
    ledger.fund_reservoir(6.0, tick=0)
    child = ATPAccount(3.0)
    summaries = ledger.settle_generation(
        {"p1": p1, "p2": p2, "c1": child},
        {"p1": p1, "p2": p2, "c1": child},
        {"c1": "p1"},
        [("p1", 3.0), ("p2", 3.0)],
        [],
        tick=1,
        two_fold_cost=[("p2", 3.0)],
    )

    assert ledger.balance("sink:unplaced_offspring") == 0.0
    assert ledger.balance("sink:two_fold_cost_sex") == 3.0
    assert summaries["p1"].unplaced == 0
    assert summaries["p2"].unplaced == 0
    assert summaries["p2"].two_fold_cost > 0
    summaries["p1"].check_conservation()
    summaries["p2"].check_conservation()
    assert verify_ledger_chain(ledger.journal_records()) == ledger.head


def test_per_parent_conservation_rejects_cross_parent_subsidy_and_imbalance() -> None:
    ledger = WorldATPLedger()
    parent = ATPAccount(10.0)
    ledger.sync_accounts({"p": parent}, tick=0, open_from="source:genesis")
    parent.debit(
        4.0,
        tick=1,
        agent_id="p",
        codon="111",
        action="COPY_SELF",
        reason="offspring_runtime_atp_transfer",
    )
    ledger.settle_generation({"p": parent}, {}, {}, [], [("p", 4.0)], tick=1)
    head = ledger.head
    brood = {"a": ATPAccount(1.0), "b": ATPAccount(3.0)}
    with pytest.raises(ATPConservationError):
        ledger.settle_generation(brood, brood, {"a": "other", "b": "p"}, [("p", 4.0)], [], tick=2)
    assert ledger.head == head

    bad = ParentSettlementSummary(
        parent_id="p",
        transfers_out=10,
        offspring_opened=5,
        reservoir=0,
        two_fold_cost=0,
        unplaced=0,
        refunds=0,
        rounding=0,
    )
    with pytest.raises(ATPConservationError, match="per-parent ATP conservation violated"):
        bad.check_conservation()


def test_population_runner_opens_offspring_from_parent_funds_and_handles_two_fold_cost() -> None:
    base = PopulationConfigs()
    configs = replace(
        base,
        reproduction=ReproductionConfig(
            enabled=True,
            min_runtime_atp=1.0,
            parent_atp_cost=1.0,
            offspring_atp_fraction=0.5,
            max_population=10,
            reproduction_mode=ReproductionMode.SEXUAL_CROSSOVER,
        ),
        sexual_recombination=SexualRecombinationConfig(
            enabled=True,
            two_fold_cost_sex=True,
        ),
    )
    p1 = GenesisOrganism.from_bits("p1", "111", initial_runtime_atp=20.0, position=(0, 0))
    p2 = GenesisOrganism.from_bits("p2", "111", initial_runtime_atp=20.0, position=(2, 2))
    runner = PopulationRunner(PopulationState(0, 0, (p1, p2), (), ()), World2D(3, 3), configs)
    result = runner.step_generation(seed=23)

    assert result.births == 1
    assert runner.atp_ledger.totals()["sources_in"] == 40.0
    assert runner.atp_ledger.balance("sink:unplaced_offspring") == 0.0
    assert runner.atp_ledger.balance("sink:two_fold_cost_sex") > 0.0

def test_settlement_atp_accounts_preserves_duplicate_id_culled_siblings() -> None:
    from codontrace.genesis.population_runner import _settlement_atp_accounts

    ledger = WorldATPLedger()
    parent = GenesisOrganism.from_bits("p1", "111", initial_runtime_atp=20.0, position=(0, 0))
    ledger.sync_accounts({"p1": parent.atp_state.runtime}, tick=0, open_from="source:genesis")
    parent.atp_state.debit_runtime(
        15.0,
        tick=1,
        organism_id="p1",
        codon="111",
        action="COPY_SELF",
        reason="offspring_runtime_atp_transfer",
    )
    survivor = GenesisOrganism.from_bits("dup_child", "111", initial_runtime_atp=10.0, position=(1, 1))
    culled = GenesisOrganism.from_bits("dup_child", "111", initial_runtime_atp=5.0, position=(1, 1))
    parents = {"dup_child": "p1"}
    terminal_accounts = _settlement_atp_accounts([parent, survivor, culled], [parent, survivor], parents)
    summaries = ledger.settle_generation(
        terminal_accounts,
        {"p1": parent.atp_state.runtime, "dup_child": survivor.atp_state.runtime},
        parents,
        [],
        [],
        tick=1,
    )

    assert ledger.totals()["sources_in"] == 20.0
    assert ledger.balance("sink:death_remainder") == 5.0
    assert ledger.balance("sink:unplaced_offspring") == 0.0
    summaries["p1"].check_conservation()
    assert verify_ledger_chain(ledger.journal_records()) == ledger.head
