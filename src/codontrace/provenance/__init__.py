"""Machine-readable campaign provenance export (RO-Crate 1.1 + W3C PROV-DM)."""

from __future__ import annotations

from codontrace.provenance.rocrate import (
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

__all__ = [
    "PROV_NAMESPACE",
    "ROCRATE_CONTEXT_URL",
    "ROCRATE_METADATA_FILENAME",
    "ROCRATE_SPEC_ID",
    "CampaignProvenanceRecord",
    "build_rocrate_metadata",
    "rocrate_digest",
    "validate_rocrate_metadata",
    "write_rocrate_metadata",
]
