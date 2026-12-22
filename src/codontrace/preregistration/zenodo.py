"""Section 3: Zenodo deposit of a preregistration manifest.

Follows the legacy Zenodo deposit REST API (https://developers.zenodo.org/,
checked 2026-10-21): ``POST /api/deposit/depositions`` creates a draft, files
are ``PUT`` to the draft's ``links.bucket``, and ``POST .../actions/publish``
makes it public with a DOI. Publishing cannot be undone, so :meth:`deposit` and
:meth:`deposit_bundle` only publish when ``publish=True`` is passed. A draft is
*not* external evidence (nobody else can see it); only a published record
yields a :class:`TimestampEvidence`.

InvenioRDM migration note: Zenodo moved to InvenioRDM, where the modern native
workflow initializes draft files with ``POST /api/records/{id}/draft/files``,
streams bytes with ``PUT /api/records/{id}/draft/files/{filename}/content``,
finalizes each file with ``POST /api/records/{id}/draft/files/{filename}/commit``,
and publishes via ``POST /api/records/{id}/draft/actions/publish``. Zenodo
retains ``/api/deposit/depositions`` and ``links.bucket`` as a backward-
compatibility layer, though it has indicated the legacy API will be deprecated
in the future. This client keeps the legacy default to avoid breaking existing
callers and recorded tests.

The token is read by the caller and passed in; it is never logged or stored.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from codontrace.errors import ConfigurationError

from ._network import Transport, require_network, urllib_transport
from .manifest import PlanManifest

__all__ = ["ZenodoBundleDeposit", "ZenodoClient", "ZenodoDeposit"]

PRODUCTION = "https://zenodo.org/api"
SANDBOX = "https://sandbox.zenodo.org/api"


def _validate_remote_filename(name: str) -> str:
    if not isinstance(name, str):
        raise ConfigurationError("Zenodo file name must be a string.")
    cleaned = name.strip()
    if (
        not cleaned
        or cleaned in {".", ".."}
        or "/" in cleaned
        or "\\" in cleaned
        or any(ord(ch) < 32 for ch in cleaned)
    ):
        raise ConfigurationError(f"Zenodo file name must be a safe basename: {name!r}")
    if cleaned != name:
        raise ConfigurationError(f"Zenodo file name must not have leading/trailing whitespace: {name!r}")
    return cleaned


def _normalize_files(files: Sequence[Path] | Mapping[str, bytes]) -> list[tuple[str, bytes]]:
    items: list[tuple[str, bytes]] = []
    seen: set[str] = set()
    if isinstance(files, Mapping):
        if not files:
            raise ConfigurationError("Zenodo bundle deposit requires at least one file.")
        for raw_name, raw_blob in files.items():
            name = _validate_remote_filename(raw_name)
            if not isinstance(raw_blob, bytes):
                raise ConfigurationError(f"Zenodo file payload for {name!r} must be bytes.")
            if name in seen:
                raise ConfigurationError(f"Duplicate Zenodo file name: {name!r}")
            seen.add(name)
            items.append((name, raw_blob))
    elif isinstance(files, Sequence) and not isinstance(files, (str, bytes)):
        if not files:
            raise ConfigurationError("Zenodo bundle deposit requires at least one file.")
        for entry in files:
            if not isinstance(entry, Path):
                raise ConfigurationError(f"Zenodo file entries must be Path objects, got {type(entry).__name__}.")
            if not entry.is_file():
                raise ConfigurationError(f"Zenodo file does not exist: {entry}")
            name = _validate_remote_filename(entry.name)
            if name in seen:
                raise ConfigurationError(f"Duplicate Zenodo file name: {name!r}")
            seen.add(name)
            items.append((name, entry.read_bytes()))
    else:
        raise ConfigurationError("Zenodo files must be a non-empty sequence of Paths or mapping of name -> bytes.")
    items.sort(key=lambda pair: pair[0])
    return items


@dataclass(frozen=True)
class ZenodoDeposit:
    deposition_id: int
    state: str
    submitted: bool
    doi: str | None
    record_url: str | None
    file_checksum_md5: str
    published_at: datetime | None


@dataclass(frozen=True)
class ZenodoBundleDeposit:
    """Result of a generic multi-file Zenodo draft or published deposit."""

    deposition_id: int
    state: str
    submitted: bool
    doi: str | None
    record_url: str | None
    file_checksums_md5: dict[str, str]
    published_at: datetime | None


@dataclass
class ZenodoClient:
    token: str
    base_url: str = SANDBOX
    allow_network: bool = False
    transport: Transport | None = None

    def _require_token(self) -> str:
        if not isinstance(self.token, str) or not self.token.strip():
            raise ConfigurationError("Zenodo token must be a non-empty string.")
        return self.token

    def _normalized_base_url(self) -> str:
        if not isinstance(self.base_url, str) or not self.base_url.strip():
            raise ConfigurationError("Zenodo base_url must be a non-empty string.")
        return self.base_url.strip().rstrip("/")

    def _encode_json_payload(self, payload: Mapping[str, object]) -> bytes:
        try:
            return json.dumps(payload, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ConfigurationError(f"Zenodo JSON payload must be strictly JSON-serializable: {exc}") from exc

    def _call(self, method: str, url: str, body: bytes | None, content_type: str) -> dict[str, object]:
        token = self._require_token()
        transport = self.transport
        if transport is None:
            require_network(self.allow_network, "Zenodo deposit")
            transport = urllib_transport
        headers = {"Authorization": f"Bearer {token}", "Content-Type": content_type}
        resp = transport(method, url, body, headers)
        if resp.status not in (200, 201, 202):
            raise ConfigurationError(f"Zenodo {method} {url.split('?')[0]} answered HTTP {resp.status}")
        try:
            text = resp.body.decode("utf-8")
            data = json.loads(text)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ConfigurationError(
                f"Zenodo {method} {url.split('?')[0]} returned invalid UTF-8 JSON: {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise ConfigurationError("Zenodo answered with a non-object")
        return data

    def _upload_file(self, bucket_url: str, filename: str, blob: bytes) -> str:
        safe_name = _validate_remote_filename(filename)
        encoded_name = quote(safe_name, safe=".-_")
        url = f"{bucket_url.rstrip('/')}/{encoded_name}"
        up = self._call("PUT", url, blob, "application/octet-stream")
        want = "md5:" + hashlib.md5(blob, usedforsecurity=False).hexdigest()
        if up.get("checksum") != want:
            raise ConfigurationError(f"Zenodo stored a different file than was sent: {safe_name}")
        return want

    def _parse_deposit_response(self, final: dict[str, object]) -> tuple[int, str, bool, str | None, str | None, datetime | None]:
        dep_id = final.get("id")
        if isinstance(dep_id, bool) or not isinstance(dep_id, int):
            raise ConfigurationError("Zenodo deposition id missing")
        state_raw = final.get("state")
        if not isinstance(state_raw, str) or not state_raw.strip():
            raise ConfigurationError("Zenodo deposition state missing or invalid")
        submitted = bool(final.get("submitted"))
        stamp = final.get("modified") if submitted else None
        published_at: datetime | None = None
        if stamp is not None:
            if not isinstance(stamp, str) or not stamp.strip():
                raise ConfigurationError("Zenodo modified timestamp must be a non-empty ISO-8601 string")
            try:
                # Python 3.11+ parses RFC 3339 "Z" offsets natively via fromisoformat.
                published_at = datetime.fromisoformat(stamp.strip())
            except ValueError as exc:
                raise ConfigurationError(f"Zenodo modified timestamp is not valid ISO-8601: {stamp!r}") from exc
        return (
            dep_id,
            state_raw,
            submitted,
            str(final["doi"]) if submitted and final.get("doi") else None,
            str(final.get("record_url")) if submitted and final.get("record_url") else None,
            published_at,
        )

    def upload_files(
        self,
        deposition: Mapping[str, object],
        files: Sequence[Path] | Mapping[str, bytes],
    ) -> dict[str, str]:
        """Upload one or more files to an existing draft deposition's bucket with MD5 checks.

        If a file fails mid-batch, raises :class:`ConfigurationError` containing
        ``deposition_id`` and the ``uploaded_files`` already accepted so callers
        can inspect or clean up the orphaned draft without masking the root error.
        Auto-deletion is intentionally omitted to preserve the draft audit trail.
        """
        self._require_token()
        if not isinstance(deposition, Mapping):
            raise ConfigurationError("Zenodo deposition must be a mapping.")
        links = deposition.get("links")
        if not isinstance(links, Mapping) or not isinstance(links.get("bucket"), str) or not links["bucket"].strip():
            raise ConfigurationError("Zenodo draft has no bucket link")
        bucket = str(links["bucket"])
        dep_id_raw = deposition.get("id")
        dep_id = dep_id_raw if isinstance(dep_id_raw, int) and not isinstance(dep_id_raw, bool) else None
        items = _normalize_files(files)
        checksums: dict[str, str] = {}
        uploaded: list[str] = []
        for name, blob in items:
            try:
                checksums[name] = self._upload_file(bucket, name, blob)
            except Exception as exc:
                raise ConfigurationError(
                    f"Zenodo upload failed for {name!r} "
                    f"(deposition_id={dep_id}, uploaded_files={uploaded}): {exc}"
                ) from exc
            uploaded.append(name)
        return checksums

    def deposit_bundle(
        self,
        files: Sequence[Path] | Mapping[str, bytes],
        metadata: Mapping[str, object],
        *,
        publish: bool = False,
    ) -> ZenodoBundleDeposit:
        """Create a draft deposit, upload multiple files with MD5 checks, and publish only if requested."""
        self._require_token()
        if not isinstance(metadata, Mapping) or not metadata:
            raise ConfigurationError("Zenodo metadata must be a non-empty mapping.")
        title = metadata.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ConfigurationError("Zenodo metadata.title must be a non-empty string.")
        items = _normalize_files(files)
        meta_body = self._encode_json_payload({"metadata": dict(metadata)})
        dep = self._call(
            "POST",
            f"{self._normalized_base_url()}/deposit/depositions",
            meta_body,
            "application/json",
        )
        links = dep.get("links")
        if not isinstance(links, Mapping) or not isinstance(links.get("bucket"), str) or not links["bucket"].strip():
            raise ConfigurationError("Zenodo draft has no bucket link")
        if publish and (not isinstance(links.get("publish"), str) or not str(links["publish"]).strip()):
            raise ConfigurationError("Zenodo draft has no publish link")
        checksums = self.upload_files(dep, dict(items))
        final = dep
        if publish:
            final = self._call("POST", str(links["publish"]), None, "application/json")
        dep_id, state, submitted, doi, record_url, published_at = self._parse_deposit_response(final)
        return ZenodoBundleDeposit(
            deposition_id=dep_id,
            state=state,
            submitted=submitted,
            doi=doi,
            record_url=record_url,
            file_checksums_md5=checksums,
            published_at=published_at,
        )

    def deposit(
        self, manifest: PlanManifest, *, title: str, creators: list[dict[str, str]], publish: bool = False
    ) -> ZenodoDeposit:
        self._require_token()
        blob = json.dumps(manifest.to_dict(), indent=2, sort_keys=True, allow_nan=False).encode("utf-8")
        meta = {
            "metadata": {
                "title": title,
                "upload_type": "other",
                "description": f"Preregistration manifest, SHA-256 {manifest.digest}.",
                "creators": creators,
                "access_right": "open",
                "license": "cc-by-4.0",
            }
        }
        dep = self._call(
            "POST",
            f"{self._normalized_base_url()}/deposit/depositions",
            self._encode_json_payload(meta),
            "application/json",
        )
        links = dep.get("links")
        if not isinstance(links, dict) or "bucket" not in links:
            raise ConfigurationError("Zenodo draft has no bucket link")
        want = self._upload_file(str(links["bucket"]), "prereg_manifest.json", blob)
        final = dep
        if publish:
            final = self._call("POST", str(links["publish"]), None, "application/json")
        dep_id, state, submitted, doi, record_url, published_at = self._parse_deposit_response(final)
        return ZenodoDeposit(
            deposition_id=dep_id,
            state=state,
            submitted=submitted,
            doi=doi,
            record_url=record_url,
            file_checksum_md5=want,
            published_at=published_at,
        )
