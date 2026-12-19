"""Regression tests guarding T06-T10 and T12 ENGINE backend honesty in readiness.

Scientific basis: a readiness inventory is a claim about what was actually
executed. Reporting a reference-track or stub backend as the engine backend
would overstate the evidence, so each experiment must name the backend that
ran it and must not be promoted by relabelling. These checks keep reported
readiness consistent with the executed measurement path.

Post-run analysis: a passing suite confirms that T06-T10 and T12 remain
tagged as ENGINE in definitions, inventory rows, and rendered Markdown
without silent relabelling to REFERENCE; any failure indicates a backend
classification regression that would misrepresent execution evidence.
"""

from __future__ import annotations

from codontrace.campaigns.readiness import (
    EXPERIMENTS,
    experiment,
    inventory,
    render_readiness_markdown,
)

ENGINE_EXPERIMENTS = ("T06", "T07", "T08", "T09", "T10", "T11", "T12")
BLOCKED_ENGINE_EXPERIMENTS = ("T06", "T07", "T08", "T09", "T10", "T12")


def test_t06_to_t10_and_t12_retain_engine_backend_in_definitions() -> None:
    by_id = {row["experiment_id"]: row for row in EXPERIMENTS}
    for eid in ENGINE_EXPERIMENTS:
        assert by_id[eid]["backend"] == "ENGINE", f"{eid} must stay ENGINE, not {by_id[eid]['backend']}"
        assert experiment(eid)["backend"] == "ENGINE"


def test_t06_to_t10_and_t12_never_downgraded_to_reference_in_inventory() -> None:
    rows = {row["experiment_id"]: row for row in inventory()["experiments"]}
    for eid in BLOCKED_ENGINE_EXPERIMENTS:
        row = rows[eid]
        assert row["backend"] == "ENGINE"
        assert row["backend"] != "REFERENCE"
        assert row["run_enabled"] is False
        assert row["run_scope"] == "BLOCKED_IMPLEMENTATION"


def test_readiness_markdown_preserves_engine_labels() -> None:
    markdown = render_readiness_markdown()
    lines_by_id = {}
    for line in markdown.splitlines():
        if line.startswith("| T"):
            parts = [cell.strip() for cell in line.strip("|").split("|")]
            if len(parts) >= 2:
                lines_by_id[parts[0]] = parts[1]
    for eid in ENGINE_EXPERIMENTS:
        assert lines_by_id.get(eid) == "ENGINE"
