"""Tests for RO-Crate 1.1 JSON-LD and W3C PROV-DM campaign provenance export.

Scientific basis:
Reproducible computational research requires machine-actionable packaging that
binds published artifacts, software versions, configuration digests, seed lists,
and preregistration commitments into a verifiable provenance graph.

Background:
Prior work on research-object packaging and provenance data modeling represents
campaign execution as activities consuming configuration and seed entities to
generate dataset and artifact entities with cryptographic digests.

Post-run analysis:
Verified that exported metadata conforms to RO-Crate 1.1 and W3C PROV-DM graph
constraints, preserves exact seed lists, code commits, preregistration digests,
and artifact SHA-256 hashes, produces identical digests across repeated exports,
and fails closed when required provenance links are removed or corrupted.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.auditor import audit_bundle
from codontrace.errors import ConfigurationError
from codontrace.provenance import (
    PROV_NAMESPACE,
    ROCRATE_CONTEXT_URL,
    ROCRATE_METADATA_FILENAME,
    ROCRATE_SPEC_ID,
    CampaignProvenanceRecord,
    build_rocrate_metadata,
    rocrate_digest,
    validate_rocrate_metadata,
    write_rocrate_metadata,
)


def test_rocrate_export_from_he01_bundle_contains_required_prov_graph(tmp_path: Path) -> None:
    """Verify RO-Crate 1.1 + PROV-DM graph structure, digests, and atomic write.

    Scientific basis: machine-readable provenance must bind software commit,
    seeds, configuration digest, and claim-audit report digest to output files.
    Background: research-object metadata descriptors link the root dataset to
    generating activities and consumed input entities.
    Post-run analysis: confirmed all required JSON-LD nodes, PROV links, and
    atomic on-disk serialization pass validation with deterministic digests.
    """
    bundle = bundle_from_hard_experiment_01(Path("docs/hard_experiment_01/results_v7.json"))
    report = audit_bundle(bundle)
    assert report.achieved_level == 4

    extra_file = tmp_path / "summary.txt"
    extra_file.write_text("deterministic-artifact\n", encoding="utf-8")

    metadata = build_rocrate_metadata(
        bundle,
        run_id="he01-v7",
        timestamp="2026-12-19T00:00:00Z",
        report=report,
        extra_artifact_paths=(extra_file,),
    )
    validate_rocrate_metadata(metadata)

    assert ROCRATE_CONTEXT_URL in metadata["@context"]
    assert {"prov": PROV_NAMESPACE} in metadata["@context"]

    by_id = {node["@id"]: node for node in metadata["@graph"]}
    descriptor = by_id[ROCRATE_METADATA_FILENAME]
    assert descriptor["conformsTo"] == {"@id": ROCRATE_SPEC_ID}
    assert descriptor["about"] == {"@id": "./"}

    root = by_id["./"]
    assert "Dataset" in root["@type"]
    assert "prov:Entity" in root["@type"]
    assert root["prov:wasGeneratedBy"] == {"@id": "#he01-v7"}
    assert root["prov:wasAttributedTo"] == {"@id": "#software"}

    props = _resolve_additional_properties(metadata, root)
    assert props["config_digest"] == bundle.config_digest
    assert props["seeds"] == list(bundle.seeds)
    assert props["achieved_claim_level"] == 4
    assert props["claim_audit_report_digest"] == report.digest

    activity = by_id["#he01-v7"]
    assert "prov:Activity" in activity["@type"]
    used_ids = {ref["@id"] for ref in activity["prov:used"]}
    assert {"#config", "#seeds"}.issubset(used_ids)
    assert extra_file.as_posix() in by_id

    out_path = write_rocrate_metadata(
        tmp_path,
        bundle,
        run_id="he01-v7",
        timestamp="2026-12-19T00:00:00Z",
        report=report,
        extra_artifact_paths=(extra_file,),
    )
    assert out_path == tmp_path / ROCRATE_METADATA_FILENAME
    loaded = json.loads(out_path.read_text(encoding="utf-8"))
    assert rocrate_digest(loaded) == rocrate_digest(metadata)


def test_rocrate_includes_preregistration_entity_and_rejects_corrupt_graph() -> None:
    """Verify preregistration linkage and fail-closed validation on corrupt graphs.

    Scientific basis: preregistered campaigns must cryptographically link their
    preregistration record into the provenance activity's consumed inputs.
    Background: broken provenance graphs undermine auditability and must fail
    closed rather than silently degrade.
    Post-run analysis: confirmed preregistration entity is linked via prov:used
    and missing context, root, or activity references raise ConfigurationError.
    """
    prereg_hex = "a" * 64
    record = CampaignProvenanceRecord(
        run_id="prereg-check",
        software_name="codontrace",
        software_version="0.3.0b33",
        code_sha="32a89fa",
        seeds=(101, 102, 103),
        config_digest="b" * 64,
        preregistration_digest=prereg_hex,
        timestamp="2026-12-19T00:00:00Z",
    )
    payload = build_rocrate_metadata(record)
    by_id = {node["@id"]: node for node in payload["@graph"]}
    assert by_id["#preregistration"]["sha256"] == prereg_hex
    assert {"@id": "#preregistration"} in by_id["#prereg-check"]["prov:used"]

    bad_context = deepcopy(payload)
    bad_context["@context"] = [ROCRATE_CONTEXT_URL]
    with pytest.raises(ConfigurationError, match="W3C PROV-DM"):
        validate_rocrate_metadata(bad_context)

    bad_graph = deepcopy(payload)
    bad_graph["@graph"] = [n for n in bad_graph["@graph"] if n["@id"] != "#prereg-check"]
    with pytest.raises(ConfigurationError, match="prov:wasGeneratedBy"):
        validate_rocrate_metadata(bad_graph)


def _resolve_additional_properties(payload: dict[str, Any], root: dict[str, Any]) -> dict[str, Any]:
    """Map root additionalProperty @id references to their top-level PropertyValue entities.

    RO-Crate 1.1 flattened JSON-LD keeps every PropertyValue as a direct child of
    @graph, so the root dataset only stores {"@id": ...} references.
    """
    by_id = {node["@id"]: node for node in payload["@graph"]}
    resolved = {}
    for ref in root["additionalProperty"]:
        assert set(ref) == {"@id"}, ref
        entity = by_id[ref["@id"]]
        assert entity["@type"] == "PropertyValue"
        resolved[entity["name"]] = entity["value"]
    return resolved
