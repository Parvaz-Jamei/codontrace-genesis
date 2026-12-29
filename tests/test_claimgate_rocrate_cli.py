"""Tests for ``python -m codontrace.claimgate audit --export-jsonld``."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from codontrace.claimgate.__main__ import main
from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.auditor import audit_bundle
from codontrace.provenance.rocrate import (
    PROV_NAMESPACE,
    ROCRATE_CONTEXT_URL,
    ROCRATE_METADATA_FILENAME,
    ROCRATE_SPEC_ID,
    build_rocrate_metadata,
    rocrate_digest,
    validate_rocrate_metadata,
)

LEVEL0_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "claimgate" / "level0_software_only.json"
HE01_V7 = Path("docs/hard_experiment_01/results_v7.json")


def test_cli_export_jsonld_writes_valid_deterministic_rocrate(tmp_path: Path, capsys) -> None:
    bundle = bundle_from_hard_experiment_01(HE01_V7)
    bundle_path = tmp_path / "he01_bundle.json"
    bundle_path.write_text(json.dumps(bundle.to_dict(), sort_keys=True), encoding="utf-8")

    out_path = tmp_path / "nested" / "audit_export.jsonld"
    assert main(["audit", str(bundle_path), "--export-jsonld", str(out_path)]) == 0
    stdout_report = json.loads(capsys.readouterr().out)
    expected_report = audit_bundle(bundle)
    assert stdout_report["achieved_level"] == expected_report.achieved_level == 4
    assert stdout_report["digest"] == expected_report.digest

    assert out_path.is_file()
    exported = json.loads(out_path.read_text(encoding="utf-8"))
    validate_rocrate_metadata(exported)
    assert ROCRATE_CONTEXT_URL in exported["@context"]
    assert {"prov": PROV_NAMESPACE} in exported["@context"]

    by_id = {node["@id"]: node for node in exported["@graph"]}
    assert by_id[ROCRATE_METADATA_FILENAME]["conformsTo"] == {"@id": ROCRATE_SPEC_ID}
    root = by_id["./"]
    props = _resolve_additional_properties(exported, root)
    assert props["config_digest"] == bundle.config_digest
    assert props["seeds"] == list(bundle.seeds)
    assert props["achieved_claim_level"] == 4
    assert props["claim_audit_report_digest"] == expected_report.digest
    assert root["prov:wasGeneratedBy"] == {"@id": "#he01_bundle"}

    expected_payload = build_rocrate_metadata(bundle, run_id="he01_bundle", report=expected_report)
    assert rocrate_digest(exported) == rocrate_digest(expected_payload)

    # Repeat export into canonical ro-crate-metadata.json filename via write_rocrate_metadata.
    crate_path = tmp_path / ROCRATE_METADATA_FILENAME
    assert main(["audit", str(bundle_path), "--export-jsonld", str(crate_path)]) == 0
    _ = capsys.readouterr()
    crate_loaded = json.loads(crate_path.read_text(encoding="utf-8"))
    assert rocrate_digest(crate_loaded) == rocrate_digest(exported)


def test_cli_export_jsonld_preserves_preregistration_digest(tmp_path: Path, capsys) -> None:
    prereg_hex = "c" * 64
    payload = {
        "schema": "claimgate_bundle_v1",
        "software": {"name": "codontrace-test", "version": "0.1.0", "commit": "abc1234"},
        "seeds": [1, 2, 3],
        "config_digest": "d" * 64,
        "preregistration_digest": prereg_hex,
        "arms": [],
        "outcomes": [],
        "comparisons": [],
        "replay": {"verified": False, "digests": []},
        "artifacts": [],
        "limitations": ["test_only"],
    }
    bundle_path = tmp_path / "prereg_bundle.json"
    bundle_path.write_text(json.dumps(payload), encoding="utf-8")
    out_path = tmp_path / "out.jsonld"

    assert main(["audit", str(bundle_path), "--export-jsonld", str(out_path)]) == 0
    _ = capsys.readouterr()
    exported = json.loads(out_path.read_text(encoding="utf-8"))
    validate_rocrate_metadata(exported)
    by_id = {node["@id"]: node for node in exported["@graph"]}
    assert by_id["#preregistration"]["sha256"] == prereg_hex
    assert {"@id": "#preregistration"} in by_id["#prereg_bundle"]["prov:used"]


def test_cli_export_jsonld_fails_closed_on_empty_seeds_and_directory(tmp_path: Path, capsys) -> None:
    out_path = tmp_path / "should_not_exist.jsonld"
    assert main(["audit", str(LEVEL0_FIXTURE), "--export-jsonld", str(out_path)]) == 2
    assert "claimgate-audit-error" in capsys.readouterr().err
    assert not out_path.exists()

    bundle = bundle_from_hard_experiment_01(HE01_V7)
    bundle_path = tmp_path / "he01.json"
    bundle_path.write_text(json.dumps(bundle.to_dict()), encoding="utf-8")
    target_dir = tmp_path / "dir_target"
    target_dir.mkdir()
    assert main(["audit", str(bundle_path), "--export-jsonld", str(target_dir)]) == 2
    assert "directory" in capsys.readouterr().err


def test_cli_export_jsonld_sanitizes_unsafe_run_id_fragments(tmp_path: Path, capsys) -> None:
    from codontrace.claimgate.__main__ import _sanitize_run_id

    # Clean stems stay bit-identical.
    assert _sanitize_run_id("claimgate_bundle") == "claimgate_bundle"
    assert _sanitize_run_id("live_01") == "live_01"
    assert _sanitize_run_id("a\x00b\nc") == "a-b-c"
    assert _sanitize_run_id("###   %%") == "campaign-run"

    bundle = bundle_from_hard_experiment_01(HE01_V7)
    unsafe_bundle = tmp_path / "my bundle #1%20test.json"
    unsafe_bundle.write_text(json.dumps(bundle.to_dict()), encoding="utf-8")
    out_path = tmp_path / "unsafe_export.jsonld"
    assert main(["audit", str(unsafe_bundle), "--export-jsonld", str(out_path)]) == 0
    _ = capsys.readouterr()
    exported = json.loads(out_path.read_text(encoding="utf-8"))
    validate_rocrate_metadata(exported)
    by_id = {node["@id"]: node for node in exported["@graph"]}
    assert by_id["./"]["prov:wasGeneratedBy"] == {"@id": "#my-bundle-1-20test"}
    assert "#my-bundle-1-20test" in by_id

    empty_slug_bundle = tmp_path / "### %%.json"
    empty_slug_bundle.write_text(json.dumps(bundle.to_dict()), encoding="utf-8")
    fallback_out = tmp_path / "fallback_export.jsonld"
    assert main(["audit", str(empty_slug_bundle), "--export-jsonld", str(fallback_out)]) == 0
    _ = capsys.readouterr()
    fallback_exported = json.loads(fallback_out.read_text(encoding="utf-8"))
    validate_rocrate_metadata(fallback_exported)
    fallback_by_id = {node["@id"]: node for node in fallback_exported["@graph"]}
    assert fallback_by_id["./"]["prov:wasGeneratedBy"] == {"@id": "#campaign-run"}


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
