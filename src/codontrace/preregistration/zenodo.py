"""Section 3: Zenodo deposit of a preregistration manifest.

Follows the Zenodo REST API (https://developers.zenodo.org/, checked
2026-10-21): ``POST /api/deposit/depositions`` creates a draft, the manifest is
``PUT`` to the draft's ``links.bucket``, and ``POST .../actions/publish`` makes
it public with a DOI. Publishing cannot be undone, so :meth:`deposit` only
publishes when ``publish=True`` is passed. A draft is *not* external evidence
(nobody else can see it); only a published record yields a
:class:`TimestampEvidence`.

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

    def _call(self, method: str, url: str, body: bytes | None, content_type: str) -> dict[str, object]:
        transport = self.transport
        if transport is None:
            require_network(self.allow_network, "Zenodo deposit")
            transport = urllib_transport
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": content_type}
        resp = transport(method, url, body, headers)
        if resp.status not in (200, 201, 202):
            raise ConfigurationError(f"Zenodo {method} {url.split('?')[0]} answered HTTP {resp.status}")
        data = json.loads(resp.body.decode("utf-8"))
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
        submitted = bool(final.get("submitted"))
        stamp = final.get("modified") if submitted else None
        return (
            dep_id,
            str(final.get("state")),
            submitted,
            str(final["doi"]) if submitted and final.get("doi") else None,
            str(final.get("record_url")) if submitted and final.get("record_url") else None,
            datetime.fromisoformat(str(stamp)) if stamp else None,
        )

    def upload_files(
        self,
        deposition: Mapping[str, object],
        files: Sequence[Path] | Mapping[str, bytes],
    ) -> dict[str, str]:
        """Upload one or more files to an existing draft deposition's bucket with MD5 checks."""
        if not isinstance(deposition, Mapping):
            raise ConfigurationError("Zenodo deposition must be a mapping.")
        links = deposition.get("links")
        if not isinstance(links, Mapping) or not isinstance(links.get("bucket"), str) or not links["bucket"].strip():
            raise ConfigurationError("Zenodo draft has no bucket link")
        bucket = str(links["bucket"])
        items = _normalize_files(files)
        return {name: self._upload_file(bucket, name, blob) for name, blob in items}

    def deposit_bundle(
        self,
        files: Sequence[Path] | Mapping[str, bytes],
        metadata: Mapping[str, object],
        *,
        publish: bool = False,
    ) -> ZenodoBundleDeposit:
        """Create a draft deposit, upload multiple files with MD5 checks, and publish only if requested."""
        if not isinstance(metadata, Mapping) or not metadata:
            raise ConfigurationError("Zenodo metadata must be a non-empty mapping.")
        title = metadata.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ConfigurationError("Zenodo metadata.title must be a non-empty string.")
        items = _normalize_files(files)
        dep = self._call(
            "POST",
            f"{self.base_url}/deposit/depositions",
            json.dumps({"metadata": dict(metadata)}).encode("utf-8"),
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
        blob = json.dumps(manifest.to_dict(), indent=2, sort_keys=True).encode("utf-8")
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
        dep = self._call("POST", f"{self.base_url}/deposit/depositions", json.dumps(meta).encode(), "application/json")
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
