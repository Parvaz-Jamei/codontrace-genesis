"""Regression cases for issues reproduced after the b35 release."""
import runpy
from pathlib import Path

import pytest

from codontrace.atp_ledger import ATPConservationError, WorldATPLedger
from codontrace.claimgate.power import simulate_power
from codontrace.energy import ATPAccount
from codontrace.errors import ConfigurationError


def test_chamber_owner_survives_generation_boundary() -> None:
    ledger = WorldATPLedger()
    parent = ATPAccount(10.)
    ledger.sync_accounts({"p": parent}, tick=0)
    parent.debit(4., tick=1, agent_id="p", codon="111", action="COPY_SELF",
                 reason="offspring_runtime_atp_transfer")
    ledger.settle_generation({"p": parent}, {}, {}, [], [("p", 4.)], tick=1)
    head = ledger.head
    child = {"c": ATPAccount(4.)}
    with pytest.raises(ATPConservationError, match="chamber"):
        ledger.settle_generation(child, child, {"c": "q"}, [("q", 4.)], [], tick=2)
    assert ledger.head == head and ledger.totals()["reservoir"] == 4
    ledger.settle_generation(child, child, {"c": "p"}, [("p", 4.)], [], tick=2)
    assert ledger.totals()["reservoir"] == 0


def test_empty_population_snapshot_is_funded_once() -> None:
    ledger = WorldATPLedger()
    for _ in range(2):
        ledger.initialize_chamber([("p", 3.5)], tick=0)
    assert ledger.totals()["sources_in"] == 3.5
    with pytest.raises(ATPConservationError):
        ledger.initialize_chamber([("other", 3.5)], tick=0)


@pytest.mark.parametrize("confidence", [0., 1., -1., float("nan"), True])
def test_bad_simulation_confidence(confidence: float) -> None:
    with pytest.raises(ConfigurationError):
        simulate_power(lambda _: True, confidence=confidence)


def test_invalid_simulation_outcome_is_not_a_rejection() -> None:
    with pytest.raises(ConfigurationError, match="boolean"):
        simulate_power(lambda _: "failed", n_sim=1)  # type: ignore[arg-type,return-value]


def test_nk_smoke_writes_update_once() -> None:
    path = Path(__file__).resolve().parents[1] / "scripts/verify_external_pilots.py"
    prepare = runpy.run_path(str(path))["prepare_nk"]
    config = 'DataFile fit_file { filename="fitness.csv"; };\nfit_file.ADD_COLUMN("Fitness","x");'
    result = prepare(config)
    assert prepare(result) == result
    assert result.count("GET_UPDATE()") == 1
    with pytest.raises(ValueError):
        prepare("not the NK example")
