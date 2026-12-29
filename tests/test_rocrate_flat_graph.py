"""RO-Crate 1.1 flattened @graph checks for the campaign provenance export.

Scientific basis:
RO-Crate 1.1 requires the metadata file to be JSON-LD "in flattened and
compacted form" (RO-Crate 1.1, "RO-Crate Structure"). The appendix "RO-Crate
JSON-LD" states that, because the document is flattened, "all described
entities must be JSON objects as direct children of the @graph element rather
than being nested under another object or array", and that references use an
object whose only key is @id. The "Contextual Entities" section shows
property/value metadata as PropertyValue entities that are separate top-level
objects referenced by @id, and forbids duplicate @id values in @graph.

Background:
Nested entities make a crate harder to index by @id and are rejected by
flat-graph checks used by RO-Crate consumers. Provenance exports are also
hashed, so the @id of each lifted entity must be deterministic.

Post-run analysis:
The exported graph has no nested entity with @type, every local @id
reference resolves to a top-level entity, all six root PropertyValue
entities keep their name and value under deterministic @id values of the
form #root-<property-name>, and two independent builds serialize to
identical JSON with identical digests.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from codontrace.provenance import CampaignProvenanceRecord, build_rocrate_metadata, rocrate_digest


def _nested_objects(value: Any) -> Iterator[dict[str, Any]]:
    """Yield every dict stored below a top-level @graph entity."""
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from _nested_objects(item)
    elif isinstance(value, list):
        for item in value:
            yield from _nested_objects(item)


def _id_references(value: Any) -> Iterator[str]:
    for obj in _nested_objects(value):
        ref = obj.get("@id")
        if isinstance(ref, str) and set(obj) == {"@id"}:
            yield ref


def _full_record() -> CampaignProvenanceRecord:
    return CampaignProvenanceRecord(
        run_id="flat-graph-check",
        software_name="codontrace",
        software_version="0.0.0",
        code_sha="abc1234",
        seeds=(7, 8, 9),
        config_digest="b" * 64,
        preregistration_digest="c" * 64,
        timestamp="2026-12-19T00:00:00Z",
        report_digest="d" * 64,
        achieved_level=3,
    )


def test_rocrate_graph_is_flat_with_resolvable_references() -> None:
    payload = build_rocrate_metadata(_full_record())
    graph = payload["@graph"]
    ids = [node["@id"] for node in graph]
    assert len(ids) == len(set(ids))
    id_set = set(ids)

    for node in graph:
        for key, value in node.items():
            if key.startswith("@"):
                continue
            for nested in _nested_objects(value):
                assert "@type" not in nested, f"nested entity under {node['@id']}.{key}"

    for node in graph:
        for ref in _id_references({k: v for k, v in node.items() if not k.startswith("@")}):
            if "://" in ref:
                # Absolute URIs (e.g. the conformsTo specification URI) may be
                # external; RO-Crate 1.1 only RECOMMENDS describing them locally.
                continue
            assert ref in id_set, f"dangling reference {ref} in {node['@id']}"

    by_id = {node["@id"]: node for node in graph}
    root = by_id["./"]
    expected = {
        "code_sha": "abc1234",
        "config_digest": "b" * 64,
        "seeds": [7, 8, 9],
        "preregistration_digest": "c" * 64,
        "claim_audit_report_digest": "d" * 64,
        "achieved_claim_level": 3,
    }
    refs = root["additionalProperty"]
    assert [ref["@id"] for ref in refs] == [f"#root-{name}" for name in expected]
    for ref in refs:
        entity = by_id[ref["@id"]]
        assert entity["@type"] == "PropertyValue"
        assert expected[entity["name"]] == entity["value"]


def test_rocrate_flat_graph_is_deterministic_across_runs(tmp_path: Path) -> None:
    first = build_rocrate_metadata(_full_record())
    second = build_rocrate_metadata(_full_record())

    def encode(payload: dict[str, Any]) -> str:
        return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True)

    assert encode(first) == encode(second)
    assert rocrate_digest(first) == rocrate_digest(second)
    reloaded = json.loads(encode(first))
    assert [node["@id"] for node in reloaded["@graph"]] == [node["@id"] for node in first["@graph"]]
