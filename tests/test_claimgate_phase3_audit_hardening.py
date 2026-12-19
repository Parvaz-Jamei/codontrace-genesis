"""Directional one-sided power and claim-level caps for incomplete or undeclared evidence.

Scientific basis and background:
- A one-sided test puts all of alpha in one tail. Its power therefore depends
  on the sign of the effect: power for ``less`` at effect -d equals power for
  ``greater`` at effect +d, because the noncentral t distribution and the
  normal approximation for two proportions are symmetric under a joint sign
  flip of the test statistic and the noncentrality. An effect pointing away
  from the tested direction gives power below alpha, so a sample-size search
  for it cannot terminate and must fail closed instead.
- Each declared seed is one experimental unit. If a contrasted arm records
  fewer outcome rows than there are declared seeds, some units have no
  recorded outcome, so the comparison rests on an incomplete replicate set.
  This mirrors the existing rule that more rows than seeds are
  pseudoreplicates: both mismatches between rows and seeds weaken the
  evidence, and neither may support the top replicated-effect level.
- A schema v2 bundle carries the preregistered decision verdict. Removing the
  verdict must not grade better than declaring that the verdict failed.
  Legacy v1 bundles never had to declare it, so their grading is unchanged.

Post-run analysis:
- Passing checks confirm exact symmetry between ``less`` and ``greater`` for
  t-test power, minimum detectable effect and sample size, and for two
  proportions with swapped inputs; directional behaviour when the effect has
  the opposite sign; agreement with the auditor's declared power analysis for
  ``alternative="less"``; a level-5 cap at level 4 for contrasted arms with
  fewer rows than seeds; and a level-1 cap for v2 bundles that omit
  ``decision_rule_passed`` while v1 bundles without it keep their grade.
"""

from __future__ import annotations

import json
import math
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from codontrace.claimgate import audit_bundle
from codontrace.claimgate.power import (
    minimum_detectable_effect,
    power_t_test,
    power_two_proportions,
    sample_size_t_test,
    sample_size_two_proportions,
)
from codontrace.errors import ConfigurationError

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "claimgate"


def _complete_level5_payload() -> dict[str, Any]:
    payload = json.loads((FIXTURES / "level2_difference.json").read_text(encoding="utf-8"))
    payload["arms"].append({"name": "off_gate", "role": "mechanism_ablation", "n": 3})
    payload["arms"].append({"name": "shuffled", "role": "negative_control", "n": 3})
    payload["replay"] = {"verified": True, "digests": ["d" * 64]}
    payload["seeds"] = list(range(16))
    payload["arms"][0]["n"] = 16
    for outcome in payload["outcomes"]:
        outcome["values_by_arm"] = {
            k: [v[i % len(v)] for i in range(16)] for k, v in outcome["values_by_arm"].items()
        }
    payload["doi"] = "10.5281/zenodo.99999999"
    return payload


@pytest.mark.parametrize("kind", ["one_sample", "paired", "two_sample"])
@pytest.mark.parametrize("d", [0.2, 0.5, 0.8])
@pytest.mark.parametrize("n", [5, 16, 40])
def test_less_power_is_mirror_of_greater(kind, d, n):
    less = power_t_test(-d, n, kind=kind, alternative="less")
    greater = power_t_test(d, n, kind=kind, alternative="greater")
    assert less == pytest.approx(greater, abs=1e-12)
    # An effect opposite to the tested direction is detected less often than chance.
    assert power_t_test(d, n, kind=kind, alternative="less") < 0.05
    assert power_t_test(-d, n, kind=kind, alternative="greater") < 0.05


def test_less_power_at_zero_effect_equals_alpha():
    assert power_t_test(0.0, 20, alternative="less") == pytest.approx(0.05, abs=1e-9)
    assert power_two_proportions(0.3, 0.3, 50, alternative="less") == pytest.approx(0.05)


def test_less_power_matches_noncentral_t_reference():
    stats = pytest.importorskip("scipy.stats")
    for d, n in ((-0.5, 16), (-0.3, 30), (0.4, 12)):
        ref = stats.nct.cdf(-stats.t.ppf(0.95, n - 1), n - 1, d * math.sqrt(n))
        assert power_t_test(d, n, alternative="less") == pytest.approx(ref, abs=1e-7)


@pytest.mark.parametrize("kind", ["paired", "two_sample"])
def test_less_mde_and_sample_size_match_greater(kind):
    mde_less = minimum_detectable_effect(16, kind=kind, alternative="less")
    mde_greater = minimum_detectable_effect(16, kind=kind, alternative="greater")
    assert mde_less < 0.0 < mde_greater
    assert mde_less == pytest.approx(-mde_greater, abs=1e-9)
    assert power_t_test(mde_less, 16, kind=kind, alternative="less") == pytest.approx(0.8, abs=1e-6)
    assert sample_size_t_test(-0.5, kind=kind, alternative="less") == sample_size_t_test(
        0.5, kind=kind, alternative="greater"
    )
    # One-sided designs need fewer units than two-sided ones for the same magnitude.
    assert sample_size_t_test(-0.5, kind=kind, alternative="less") < sample_size_t_test(0.5, kind=kind)


def test_less_sample_size_rejects_effect_in_wrong_direction():
    with pytest.raises(ConfigurationError):
        sample_size_t_test(0.5, alternative="less")
    with pytest.raises(ConfigurationError):
        sample_size_two_proportions(0.6, 0.4, alternative="less")


def test_two_proportions_less_is_mirror_of_greater():
    assert power_two_proportions(0.4, 0.6, 100, alternative="less") == pytest.approx(
        power_two_proportions(0.6, 0.4, 100, alternative="greater"), abs=1e-12
    )
    assert power_two_proportions(0.4, 0.6, 100, alternative="less") == pytest.approx(0.885468763, abs=1e-8)
    assert sample_size_two_proportions(0.4, 0.6, alternative="less") == sample_size_two_proportions(
        0.6, 0.4, alternative="greater"
    )


def test_auditor_accepts_declared_less_alternative():
    payload = _complete_level5_payload()
    payload["power_analysis"] = {"effect_size": -0.8, "test": "paired", "alternative": "less"}
    less = audit_bundle(payload)
    payload["power_analysis"] = {"effect_size": 0.8, "test": "paired", "alternative": "greater"}
    greater = audit_bundle(payload)
    assert less.achieved_level == greater.achieved_level == 5
    less_note = [w for w in less.warnings if w.startswith("power_analysis:")]
    greater_note = [w for w in greater.warnings if w.startswith("power_analysis:")]
    assert less_note and less_note[0].split("power=")[1].split(",")[0] == greater_note[0].split("power=")[1].split(",")[0]
    assert "min_detectable_effect=-" in less_note[0]


def test_incomplete_seed_rows_cannot_reach_level_5():
    complete = _complete_level5_payload()
    assert audit_bundle(complete).achieved_level == 5
    incomplete = deepcopy(complete)
    for outcome in incomplete["outcomes"]:
        outcome["values_by_arm"] = {k: v[:3] for k, v in outcome["values_by_arm"].items()}
    report = audit_bundle(incomplete)
    assert report.achieved_level == 4
    assert report.missing_for_next == ("complete_seed_rows",)
    assert "incomplete_seed_rows_cap_level_4" in report.warnings
    one_arm_short = deepcopy(complete)
    arm = next(iter(one_arm_short["outcomes"][0]["values_by_arm"]))
    rows = one_arm_short["outcomes"][0]["values_by_arm"]
    rows[arm] = rows[arm][:-1]
    assert audit_bundle(one_arm_short).achieved_level == 4


def test_v2_bundle_without_decision_verdict_is_capped_at_level_1():
    from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
    from codontrace.claimgate.schema import SCHEMA_VERSION_V2

    payload = bundle_from_hard_experiment_01(Path("docs/hard_experiment_01/results_v7.json")).to_dict()
    v1_without = deepcopy(payload)
    v1_without.setdefault("extra", {}).pop("decision_rule_passed", None)
    v1_level = audit_bundle(v1_without).achieved_level

    payload["schema"] = SCHEMA_VERSION_V2
    extra = dict(payload.get("extra") or {})
    extra["negative_controls"] = [
        {"arm": arm["name"], "status": "ok", "p": 0.65, "effect_detected": False}
        for arm in payload["arms"]
        if arm.get("role") == "negative_control"
    ]
    payload["extra"] = extra
    declared = audit_bundle(payload)
    dropped = deepcopy(payload)
    dropped["extra"].pop("decision_rule_passed", None)
    report = audit_bundle(dropped)
    assert declared.achieved_level > 1
    assert report.achieved_level == 1
    assert "decision_rule_not_declared" in report.warnings
    assert "decision_rule_passed" in report.missing_for_next
    # Legacy v1 bundles are not required to declare the verdict.
    v1_again = deepcopy(payload)
    v1_again["schema"] = "claimgate_bundle_v1"
    v1_again["extra"].pop("decision_rule_passed", None)
    assert audit_bundle(v1_again).achieved_level == v1_level
