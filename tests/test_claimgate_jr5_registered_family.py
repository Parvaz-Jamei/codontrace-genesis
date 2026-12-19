"""Multiplicity check and the registered JR5 display family.

Basis: when several contrasts are tested together, the chance of at least one
false positive grows with the family size, so a claim that rests on the family
must declare and apply a family-wise or false-discovery adjustment. The
ClaimGate therefore caps a bundle with two or more comparisons at the lowest
public level when any comparison declares no correction.

Background: a preregistered campaign can keep that adjustment in its own
verdict instead of in the displayed table. The JR5 bundle projection writes
the four E2 contrasts as unadjusted display comparisons (``correction``
``none``) and states that the verdict alone applies the registered step-down.
The projection is rebuilt from addressed run records, and the verdict record
is recomputed from the same records, so the auditor can check both instead of
trusting the display label.

Post-run analysis: the verified planted positive reaches level 4 and reports
the registered-family warning. Removing the run records, editing one displayed
p-value, editing an arm size, or editing the verdict outcome each returns the
bundle to the uncorrected cap at level 1 or below. A verified projection whose
verdict is not proved keeps the registered-family label and stays at level 1
or below because the refused claim flag blocks promotion. The exception must hold only for that verified
projection: a bundle that drops the records, edits a displayed value, edits
an arm, or edits the verdict record is no longer the projection and must keep
the uncorrected cap. Otherwise the exception would become a way around the
full-family check.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest

from codontrace.claimgate import audit_bundle
from tests.test_jr5_phase2c_verdict_adapter import bound_bundle, build, positive


def _multiplicity_warnings(report: Any) -> list[str]:
    return [w for w in report.warnings if w.startswith("multiplicity_")]


def test_verified_jr5_projection_keeps_level_four() -> None:
    """The planted valid positive is the verified projection and stays at level 4.

    Expected: level 4 and the registered-family warning, no uncorrected warning.
    """

    report = audit_bundle(bound_bundle(positive()))
    assert report.achieved_level == 4
    assert _multiplicity_warnings(report) == ["multiplicity_registered_verdict_family"]


def test_verified_jr5_projection_without_proof_is_not_marked_uncorrected() -> None:
    """A verified projection whose verdict is not proved is still the registered family.

    The outcome is decided elsewhere (the Red Queen flag stays refused); the
    multiplicity label must not depend on whether the claim is proved.
    Expected: registered-family warning, no uncorrected warning, level at most 1
    because the refused flag blocks promotion.
    """

    ev = build(e2_effect={(200, "high"): 0.0, (50, "high"): 0.0, (200, "low"): 0.0, (50, "low"): 0.0})
    report = audit_bundle(bound_bundle(ev))
    assert _multiplicity_warnings(report) == ["multiplicity_registered_verdict_family"]
    assert report.achieved_level <= 1


def _drop_records(payload: dict[str, Any]) -> None:
    del payload["jr5_evidence"]
    del payload["jr5_verdict"]


def _edit_displayed_p(payload: dict[str, Any]) -> None:
    payload["comparisons"][1]["p"] = 0.5


def _edit_arm(payload: dict[str, Any]) -> None:
    payload["arms"][0]["n"] = 41


def _edit_verdict(payload: dict[str, Any]) -> None:
    payload["jr5_verdict"]["outcome"] = "none"


@pytest.mark.parametrize(
    "mutate",
    [_drop_records, _edit_displayed_p, _edit_arm, _edit_verdict],
    ids=["records_removed", "displayed_p_edited", "arm_edited", "verdict_edited"],
)
def test_unverified_jr5_family_keeps_the_uncorrected_cap(mutate: Any) -> None:
    """Any departure from the verified projection keeps the full-family cap.

    Expected: level at most 1 and the ``multiplicity_uncorrected`` warning.
    """

    payload = deepcopy(bound_bundle(positive()))
    mutate(payload)
    report = audit_bundle(payload)
    assert report.achieved_level <= 1
    assert "multiplicity_uncorrected" in report.warnings
    assert "multiplicity_registered_verdict_family" not in report.warnings
