"""RO-Crate 1.1 JSON-LD and W3C PROV-DM metadata exporter.

Exports deterministic, machine-readable campaign provenance binding a run
record, seed list, configuration digest, preregistration digest, software
commit, and artifact SHA-256 hashes without external runtime dependencies.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from codontrace.claimgate.auditor import ClaimAuditReport
from codontrace.claimgate.schema import ClaimgateArtifact, ClaimgateBundle, parse_claimgate_bundle
from codontrace.errors import ConfigurationError

ROCRATE_CONTEXT_URL = "https://w3id.org/ro/crate/1.1/context"
ROCRATE_SPEC_ID = "https://w3id.org/ro/crate/1.1"
PROV_NAMESPACE = "http://www.w3.org/ns/prov#"
ROCRATE_METADATA_FILENAME = "ro-crate-metadata.json"
DEFAULT_LICENSE = "AGPL-3.0-or-later"


@dataclass(frozen=True, slots=True)
class CampaignProvenanceRecord:
    """Minimal self-contained provenance record for a simulation campaign."""

    run_id: str
    software_name: str
    software_version: str
    code_sha: str
    seeds: tuple[int, ...]
    config_digest: str
    artifacts: tuple[ClaimgateArtifact, ...] = ()
    preregistration_digest: str | None = None
    timestamp: str | None = None
    license_id: str = DEFAULT_LICENSE
    bundle_digest: str | None = None
    report_digest: str | None = None
    achieved_level: int | None = None

    def digest(self) -> str:
        """Stable SHA-256 digest of the provenance record contents."""
        from codontrace.genesis.canonical import canonical_digest

        return canonical_digest(
            {
                "run_id": self.run_id,
                "software_name": self.software_name,
                "software_version": self.software_version,
                "code_sha": self.code_sha,
                "seeds": list(self.seeds),
                "config_digest": self.config_digest,
                "artifacts": [item.to_dict() for item in self.artifacts],
                "preregistration_digest": self.preregistration_digest,
                "timestamp": self.timestamp,
                "license_id": self.license_id,
                "bundle_digest": self.bundle_digest,
                "report_digest": self.report_digest,
                "achieved_level": self.achieved_level,
            }
        )

    def __post_init__(self) -> None:
        if not isinstance(self.run_id, str) or not self.run_id.strip():
            raise ConfigurationError("run_id must be a non-empty string.")
        if not isinstance(self.software_name, str) or not self.software_name.strip():
            raise ConfigurationError("software_name must be a non-empty string.")
        if not isinstance(self.software_version, str) or not self.software_version.strip():
            raise ConfigurationError("software_version must be a non-empty string.")
        if not isinstance(self.code_sha, str):
            raise ConfigurationError("code_sha must be a string.")
        if not isinstance(self.config_digest, str) or not self.config_digest.strip():
            raise ConfigurationError("config_digest must be a non-empty string.")
        if not self.seeds or any(type(s) is not int for s in self.seeds):
            raise ConfigurationError("seeds must be a non-empty tuple of integers.")
        if len(set(self.seeds)) != len(self.seeds):
            raise ConfigurationError("seeds must be unique.")

    @classmethod
    def from_bundle(
        cls,
        bundle: Mapping[str, Any] | ClaimgateBundle,
        *,
        run_id: str = "campaign-run",
        timestamp: str | None = None,
        report: ClaimAuditReport | None = None,
        license_id: str = DEFAULT_LICENSE,
    ) -> CampaignProvenanceRecord:
        parsed = parse_claimgate_bundle(bundle)
        return cls(
            run_id=run_id,
            software_name=parsed.software.name,
            software_version=parsed.software.version,
            code_sha=parsed.software.commit,
            seeds=parsed.seeds,
            config_digest=parsed.config_digest,
            artifacts=parsed.artifacts,
            preregistration_digest=parsed.preregistration_digest,
            timestamp=timestamp,
            license_id=license_id,
            bundle_digest=parsed.digest(),
            report_digest=report.digest if report is not None else None,
            achieved_level=report.achieved_level if report is not None else None,
        )


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_rocrate_metadata(
    source: CampaignProvenanceRecord | ClaimgateBundle | Mapping[str, Any],
    *,
    name: str | None = None,
    description: str = "Deterministic simulation campaign provenance crate.",
    run_id: str = "campaign-run",
    timestamp: str | None = None,
    report: ClaimAuditReport | None = None,
    extra_artifact_paths: Sequence[Path] = (),
) -> dict[str, Any]:
    """Build a deterministic RO-Crate 1.1 JSON-LD document with W3C PROV-DM nodes."""

    if isinstance(source, CampaignProvenanceRecord):
        record = source
    else:
        record = CampaignProvenanceRecord.from_bundle(
            source,
            run_id=run_id,
            timestamp=timestamp,
            report=report,
        )

    artifacts_by_path: dict[str, str] = {}
    for item in record.artifacts:
        artifacts_by_path[item.path] = item.sha256
    for file_path in extra_artifact_paths:
        if not file_path.is_file():
            raise ConfigurationError(f"artifact path does not exist: {file_path}")
        artifacts_by_path[file_path.as_posix()] = _sha256_file(file_path)

    activity_id = f"#{record.run_id}"
    software_id = "#software"
    config_id = "#config"
    prereg_id = "#preregistration"
    seeds_id = "#seeds"

    used_refs: list[dict[str, str]] = [{"@id": config_id}, {"@id": seeds_id}]
    if record.preregistration_digest:
        used_refs.append({"@id": prereg_id})

    artifact_nodes: list[dict[str, Any]] = []
    has_part_refs: list[dict[str, str]] = []
    for art_path in sorted(artifacts_by_path):
        has_part_refs.append({"@id": art_path})
        artifact_nodes.append(
            {
                "@id": art_path,
                "@type": ["File", "prov:Entity"],
                "name": Path(art_path).name or art_path,
                "sha256": artifacts_by_path[art_path],
                "prov:wasGeneratedBy": {"@id": activity_id},
            }
        )

    # RO-Crate 1.1 requires flattened JSON-LD: every entity is a direct child of
    # @graph, and references use {"@id": ...} (spec sections "RO-Crate
    # Structure" and appendix "RO-Crate JSON-LD"). Each additionalProperty
    # PropertyValue is therefore a top-level contextual entity with a stable
    # local @id derived from the root dataset and the property name.
    property_nodes: list[dict[str, Any]] = []
    property_refs: list[dict[str, str]] = []

    def _add_root_property(name: str, value: Any) -> None:
        node_id = f"#root-{name}"
        property_nodes.append(
            {
                "@id": node_id,
                "@type": "PropertyValue",
                "name": name,
                "value": value,
            }
        )
        property_refs.append({"@id": node_id})

    _add_root_property("code_sha", record.code_sha)
    _add_root_property("config_digest", record.config_digest)
    _add_root_property("seeds", list(record.seeds))
    if record.preregistration_digest:
        _add_root_property("preregistration_digest", record.preregistration_digest)
    if record.report_digest is not None:
        _add_root_property("claim_audit_report_digest", record.report_digest)
    if record.achieved_level is not None:
        _add_root_property("achieved_claim_level", record.achieved_level)

    root_dataset: dict[str, Any] = {
        "@id": "./",
        "@type": ["Dataset", "prov:Entity"],
        "name": name or f"Campaign {record.run_id}",
        "description": description,
        "license": record.license_id,
        "hasPart": has_part_refs,
        "prov:wasGeneratedBy": {"@id": activity_id},
        "prov:wasAttributedTo": {"@id": software_id},
        "identifier": record.bundle_digest or record.config_digest,
        "additionalProperty": property_refs,
    }
    if record.timestamp:
        root_dataset["datePublished"] = record.timestamp

    activity_node: dict[str, Any] = {
        "@id": activity_id,
        "@type": ["CreateAction", "prov:Activity"],
        "name": f"Execution of {record.run_id}",
        "instrument": {"@id": software_id},
        "prov:wasAssociatedWith": {"@id": software_id},
        "prov:used": used_refs,
        "result": [{"@id": "./"}, *has_part_refs],
    }
    if record.timestamp:
        activity_node["endTime"] = record.timestamp

    software_node: dict[str, Any] = {
        "@id": software_id,
        "@type": ["SoftwareApplication", "prov:SoftwareAgent"],
        "name": record.software_name,
        "version": record.software_version,
        "softwareVersion": record.software_version,
        "identifier": record.code_sha,
    }

    config_node: dict[str, Any] = {
        "@id": config_id,
        "@type": ["PropertyValue", "prov:Entity"],
        "name": "configuration",
        "sha256": record.config_digest,
    }

    seeds_node: dict[str, Any] = {
        "@id": seeds_id,
        "@type": ["PropertyValue", "prov:Entity"],
        "name": "seeds",
        "value": list(record.seeds),
    }

    graph: list[dict[str, Any]] = [
        {
            "@id": ROCRATE_METADATA_FILENAME,
            "@type": "CreativeWork",
            "conformsTo": {"@id": ROCRATE_SPEC_ID},
            "about": {"@id": "./"},
        },
        root_dataset,
        activity_node,
        software_node,
        config_node,
        seeds_node,
        *property_nodes,
    ]
    if record.preregistration_digest:
        graph.append(
            {
                "@id": prereg_id,
                "@type": ["CreativeWork", "prov:Entity"],
                "name": "preregistration",
                "sha256": record.preregistration_digest,
            }
        )
    graph.extend(artifact_nodes)

    payload: dict[str, Any] = {
        "@context": [
            ROCRATE_CONTEXT_URL,
            {"prov": PROV_NAMESPACE},
        ],
        "@graph": graph,
    }
    validate_rocrate_metadata(payload)
    return payload


def validate_rocrate_metadata(payload: Mapping[str, Any]) -> None:
    """Validate required RO-Crate 1.1 and W3C PROV-DM nodes and links."""

    if not isinstance(payload, Mapping):
        raise ConfigurationError("RO-Crate metadata must be a mapping.")
    context = payload.get("@context")
    if isinstance(context, str):
        has_rocrate = context == ROCRATE_CONTEXT_URL
        has_prov = False
    elif isinstance(context, Sequence) and not isinstance(context, (str, bytes)):
        has_rocrate = ROCRATE_CONTEXT_URL in context
        has_prov = any(
            isinstance(item, Mapping) and item.get("prov") == PROV_NAMESPACE
            for item in context
        )
    else:
        has_rocrate = False
        has_prov = False
    if not has_rocrate or not has_prov:
        raise ConfigurationError("RO-Crate @context must declare RO-Crate 1.1 and W3C PROV-DM.")

    graph = payload.get("@graph")
    if not isinstance(graph, Sequence) or isinstance(graph, (str, bytes)) or not graph:
        raise ConfigurationError("RO-Crate @graph must be a non-empty list.")

    by_id: dict[str, Mapping[str, Any]] = {}
    for node in graph:
        if not isinstance(node, Mapping) or not isinstance(node.get("@id"), str):
            raise ConfigurationError("every @graph node must be a mapping with string @id.")
        node_id = node["@id"]
        if node_id in by_id:
            raise ConfigurationError(f"duplicate @id in RO-Crate @graph: {node_id}")
        by_id[node_id] = node

    descriptor = by_id.get(ROCRATE_METADATA_FILENAME)
    if descriptor is None or descriptor.get("about") != {"@id": "./"}:
        raise ConfigurationError("RO-Crate metadata descriptor missing or not pointing to './'.")
    if descriptor.get("conformsTo") != {"@id": ROCRATE_SPEC_ID}:
        raise ConfigurationError("RO-Crate metadata descriptor must conform to RO-Crate 1.1.")

    root = by_id.get("./")
    if root is None:
        raise ConfigurationError("RO-Crate root dataset './' is missing.")
    root_types = root.get("@type")
    if not isinstance(root_types, list) or "Dataset" not in root_types or "prov:Entity" not in root_types:
        raise ConfigurationError("root dataset must declare Dataset and prov:Entity types.")

    gen_ref = root.get("prov:wasGeneratedBy")
    if not isinstance(gen_ref, Mapping) or gen_ref.get("@id") not in by_id:
        raise ConfigurationError("root dataset prov:wasGeneratedBy must reference an activity in @graph.")
    activity = by_id[str(gen_ref["@id"])]
    act_types = activity.get("@type")
    if not isinstance(act_types, list) or "prov:Activity" not in act_types:
        raise ConfigurationError("generating node must declare prov:Activity.")
    used = activity.get("prov:used")
    if not isinstance(used, list) or not used:
        raise ConfigurationError("activity must declare prov:used entities.")
    for ref in used:
        if not isinstance(ref, Mapping) or ref.get("@id") not in by_id:
            raise ConfigurationError("activity prov:used reference missing from @graph.")


def rocrate_digest(payload: Mapping[str, Any]) -> str:
    """Return deterministic SHA-256 digest of a validated RO-Crate metadata dict."""

    validate_rocrate_metadata(payload)
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def write_rocrate_metadata(
    output_dir: Path,
    source: CampaignProvenanceRecord | ClaimgateBundle | Mapping[str, Any],
    *,
    name: str | None = None,
    description: str = "Deterministic simulation campaign provenance crate.",
    run_id: str = "campaign-run",
    timestamp: str | None = None,
    report: ClaimAuditReport | None = None,
    extra_artifact_paths: Sequence[Path] = (),
) -> Path:
    """Atomically write ro-crate-metadata.json into output_dir."""

    payload = build_rocrate_metadata(
        source,
        name=name,
        description=description,
        run_id=run_id,
        timestamp=timestamp,
        report=report,
        extra_artifact_paths=extra_artifact_paths,
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / ROCRATE_METADATA_FILENAME
    tmp = output_dir / f".{ROCRATE_METADATA_FILENAME}.tmp.{os.getpid()}"
    serialized = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    tmp.write_text(serialized, encoding="utf-8")
    os.replace(tmp, target)
    return target


# The provenance record carries digest references for export only; it is not a
# replay body, so it is registered as a non-replay-critical digest class.
def _register_digest_contracts() -> None:
    from codontrace.genesis.replay_integrity import register_noncritical_digest_class

    register_noncritical_digest_class(CampaignProvenanceRecord)


_register_digest_contracts()
