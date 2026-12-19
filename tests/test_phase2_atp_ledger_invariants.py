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
from fractions import Fraction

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


def _dup_sibling_case(
    order: list[str], living_which: str, amounts: tuple[float, float] = (10.0, 5.0)
) -> tuple[dict[str, Fraction], dict[str, str]]:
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
    kids = {
        "a": GenesisOrganism.from_bits("dup_child", "111", initial_runtime_atp=amounts[0], position=(1, 1)),
        "b": GenesisOrganism.from_bits("dup_child", "111", initial_runtime_atp=amounts[1], position=(1, 1)),
    }
    living = [parent, kids[living_which]]
    parents = {"dup_child": "p1"}
    terminal_accounts = _settlement_atp_accounts([parent, *(kids[k] for k in order)], living, parents)
    for kid in kids.values():
        assert any(v is kid.atp_state.runtime for v in terminal_accounts.values())
    living_accounts: dict[str, object] = {}
    for org in living:
        living_accounts[org.id] = org.atp_state.runtime
        if org.atp_state.learning is not None:
            living_accounts[f"{org.id}/learning"] = org.atp_state.learning
    summaries = ledger.settle_generation(terminal_accounts, living_accounts, parents, [], [], tick=1)  # type: ignore[arg-type]
    summaries["p1"].check_conservation()
    assert verify_ledger_chain(ledger.journal_records()) == ledger.head
    balances = {
        "death_remainder": ledger.balance("sink:death_remainder"),
        "unplaced_offspring": ledger.balance("sink:unplaced_offspring"),
        "agents": ledger.totals()["agents"],
    }
    keys = {kids_name: k for kids_name, kid in kids.items() for k, v in terminal_accounts.items() if v is kid.atp_state.runtime}
    return balances, keys


@pytest.mark.parametrize(
    ("order", "living_which", "culled_atp"),
    [
        (["a", "b"], "a", 5.0),
        (["b", "a"], "a", 5.0),
        (["a", "b"], "b", 10.0),
        (["b", "a"], "b", 10.0),
    ],
)
def test_culled_duplicate_sibling_books_death_remainder_in_either_list_order(
    order: list[str], living_which: str, culled_atp: float
) -> None:
    """A culled duplicate-id sibling is opened from its parent's funds and closed to death.

    Post-run analysis: both [living, culled] and [culled, living] orders must give the
    same keys and book the culled sibling's endowment to sink:death_remainder with
    sink:unplaced_offspring == 0; any other outcome means the settlement keying depends
    on list order or drops a terminal account.
    """

    balances, keys = _dup_sibling_case(order, living_which)
    assert balances["death_remainder"] == culled_atp
    assert balances["unplaced_offspring"] == 0.0
    assert keys[living_which] == "dup_child"
    culled_which = "b" if living_which == "a" else "a"
    assert keys[culled_which] == "dup_child#1"


def test_inherited_hash_suffix_ids_under_capacity_selection_conserve_energy() -> None:
    """Diploid P5 with capacity selection where organism ids inherit an earlier '#1'.

    Post-run analysis: the run must finish every generation without an
    ATPConservationError, keep the ledger chain intact, and leave the clearing account
    at zero; a failure means a living organism whose id already contains '#' was not
    matched to its own terminal account.
    """

    from codontrace.genesis.closed_loop_p5 import ClosedLoopP5Session
    from codontrace.genesis.selection import EvolutionConfig

    session = ClosedLoopP5Session.boot(
        seed=900008,
        diploid_meiosis=True,
        initial_atp=200.0,
        basal_atp_cost=0.0,
        max_population=64,
    )
    session.runner.configs = replace(session.runner.configs, evolution=EvolutionConfig(max_population=24))
    session.run_ticks(40)

    ledger = session.runner.atp_ledger
    assert any("#" in org.id for org in session.runner.population.organisms)
    assert verify_ledger_chain(ledger.journal_records()) == ledger.head
    assert ledger.totals()["clearing"] == 0
