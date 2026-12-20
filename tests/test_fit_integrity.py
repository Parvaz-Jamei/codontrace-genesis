import json
from pathlib import Path

import pytest

from codontrace.claimgate.adapters._campaign_rows import measurement, summary_errors
from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.adapters.codontrace_he02 import bundle_from_hard_experiment_02
from codontrace.claimgate.paired_replay import replay_family
from codontrace.errors import ConfigurationError
from codontrace.experiments import inherited_xor, xor_audit
from codontrace.experiments._xor_io import read_report, write_report

DOCS = Path(__file__).resolve().parents[1] / "docs"


@pytest.mark.parametrize("bad", [True, False, "0.5", float("inf"), float("nan"), 10**500])
def test_bad_measurement(bad):
    with pytest.raises(ConfigurationError):
        measurement(bad)


@pytest.mark.parametrize("key,value", [("n", 29), ("dropped_pairs", 1), ("mean_delta", -1), ("sd_delta", 0)])
def test_bad_summary(key, value):
    raw = json.loads((DOCS / "hard_experiment_01/results_v7.json").read_text())
    assert not summary_errors(raw)
    raw["paired_contrasts"][0][key] = value
    status = replay_family(bundle_from_hard_experiment_01(raw))
    assert "replay_campaign_summary_mismatch" in status["errors"]


def test_partial_overlay_must_not_erase_a_claim():
    raw = json.loads((DOCS / "hard_experiment_02/results_v1.json").read_text())
    raw["paired_contrasts"][1]["p_raw"] = 0.7
    with pytest.raises(ConfigurationError, match="all-null"):
        bundle_from_hard_experiment_02(raw)


def test_duplicate_json_and_overwrite(tmp_path):
    p = tmp_path / "a.json"
    write_report(p, {"a": 1})
    with pytest.raises(FileExistsError):
        write_report(p, {"a": 2})
    assert read_report(p) == {"a": 1}
    p.write_text('{"x":{"b":1,"b":2}}')
    with pytest.raises(ConfigurationError, match="duplicate"):
        read_report(p)


def test_independent_receipts_and_design(monkeypatch):
    report = inherited_xor.run(seed=2, episodes=1, panel="calibration")
    monkeypatch.setattr(xor_audit, "verify", lambda r: None)
    result = xor_audit.audit([report])
    assert result["calibration_only"]
    with pytest.raises(ConfigurationError, match="duplicate"):
        xor_audit.audit([report, report])
    other = {**report, "config": {**report["config"], "panel": "native", "seed": 3}}
    with pytest.raises(ConfigurationError, match="mixed"):
        xor_audit.audit([report, other])
    report["arms"]["contingent"]["cost_atp"] += 1
    with pytest.raises(ConfigurationError, match="ATP receipts"):
        xor_audit.audit([report])
