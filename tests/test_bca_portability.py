"""Protect HE01 evidence against changes to the interpreter's float reduction."""

from dataclasses import replace
from functools import reduce
from operator import add
from pathlib import Path

from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.auditor import audit_bundle
from codontrace.claimgate.paired_replay import _replay, replay_family
from codontrace.genesis import statistical_protocol as stats

LOCK = Path(__file__).resolve().parents[1] / "docs/hard_experiment_01/results_v7.json"


def test_bca_cancellation():
    values = [1e16, 1.0, -1e16]
    assert stats._bca_mean(values) == 1 / 3
    assert stats._bca_mean(values[::-1]) == 1 / 3


def test_sequential_sum_keeps_lock_but_rejects_small_ci_edit(monkeypatch):
    bundle = bundle_from_hard_experiment_01(LOCK)
    monkeypatch.setattr(stats, "sum", lambda seq, start=0: reduce(add, seq, start), raising=False)
    _replay.cache_clear()
    try:
        assert audit_bundle(bundle).achieved_level == 4
        report = replay_family(bundle)
        assert report["status"] == "consistent"
        for row in report["comparisons"]:
            if row["b"] in ("capsules_off", "capsules_content_null"):
                assert tuple(round(x, 10) for x in row["ci95_bca"]) == (26.0251547719, 35.3150372206)
        edited = replace(
            bundle,
            comparisons=tuple(
                replace(c, ci_low=c.ci_low + 0.004) if c.b == "capsules_off" else c for c in bundle.comparisons
            ),
        )
        assert "replay_bca_mismatch" in replay_family(edited)["errors"]
        assert audit_bundle(edited).achieved_level == 1
    finally:
        _replay.cache_clear()


def test_nonfinite_cannot_form_an_interval():
    import pytest

    from codontrace.errors import ConfigurationError

    for bad in (float("nan"), float("inf"), -float("inf")):
        with pytest.raises(ConfigurationError, match="finite"):
            stats.bootstrap_ci_paired([bad])
