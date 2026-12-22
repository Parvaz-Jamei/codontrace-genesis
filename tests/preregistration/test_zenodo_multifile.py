"""Offline unit tests for multi-file Zenodo deposit helpers (mocked transport only)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from codontrace.errors import ConfigurationError
from codontrace.preregistration._network import HttpResponse
from codontrace.preregistration.zenodo import ZenodoBundleDeposit, ZenodoClient


def _md5_tag(blob: bytes) -> str:
    return "md5:" + hashlib.md5(blob, usedforsecurity=False).hexdigest()


def _mock_zenodo_server(expected_files: dict[str, bytes], *, corrupt_name: str | None = None):
    base = "https://sandbox.zenodo.org/api"
    draft = {
        "id": 900123,
        "state": "unsubmitted",
        "submitted": False,
        "created": "2026-12-22T00:00:00+00:00",
        "links": {
            "bucket": f"{base}/files/bucket-xyz",
            "publish": f"{base}/deposit/depositions/900123/actions/publish",
        },
    }
    published = {
        **draft,
        "state": "done",
        "submitted": True,
        "doi": "10.5072/zenodo.900123",
        "record_url": "https://sandbox.zenodo.org/records/900123",
        "modified": "2026-12-22T00:05:00+00:00",
    }
    calls: list[tuple[str, str, bytes | None]] = []

    def replay(method: str, url: str, body: bytes | None, headers: dict[str, str]):
        assert headers["Authorization"] == "Bearer test-token"
        calls.append((method, url, body))
        if method == "POST" and url.endswith("/deposit/depositions"):
            return HttpResponse(201, json.dumps(draft).encode("utf-8"), {})
        if method == "PUT" and "/files/bucket-xyz/" in url:
            name = url.rsplit("/", 1)[-1]
            assert body == expected_files[name]
            checksum = "md5:" + ("0" * 32) if name == corrupt_name else _md5_tag(body)
            return HttpResponse(201, json.dumps({"key": name, "checksum": checksum}).encode("utf-8"), {})
        if method == "POST" and url.endswith("/actions/publish"):
            return HttpResponse(202, json.dumps(published).encode("utf-8"), {})
        raise AssertionError(f"unexpected request: {method} {url}")

    return draft, replay, calls


def test_multifile_network_gate_fails_closed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("CODONTRACE_ALLOW_NETWORK", raising=False)
    sample = tmp_path / "artifact.json"
    sample.write_text('{"ok": true}\n', encoding="utf-8")
    client = ZenodoClient(token="test-token")
    with pytest.raises(ConfigurationError, match="allow_network"):
        client.deposit_bundle([sample], {"title": "Multi-file draft"})
    with pytest.raises(ConfigurationError, match="allow_network"):
        client.upload_files({"links": {"bucket": "https://sandbox.zenodo.org/api/files/b"}}, [sample])


def test_deposit_bundle_defaults_to_draft_and_verifies_md5(tmp_path: Path) -> None:
    file_a = tmp_path / "bundle.json"
    file_b = tmp_path / "ro-crate-metadata.json"
    blob_a = b'{"bundle": 1}\n'
    blob_b = b'{"@context": []}\n'
    file_a.write_bytes(blob_a)
    file_b.write_bytes(blob_b)
    expected = {"bundle.json": blob_a, "ro-crate-metadata.json": blob_b}

    _, replay, calls = _mock_zenodo_server(expected)
    deposit = ZenodoClient(token="test-token", transport=replay).deposit_bundle(
        [file_b, file_a],
        {"title": "Campaign bundle", "upload_type": "dataset", "creators": [{"name": "Author, Test"}]},
    )
    assert isinstance(deposit, ZenodoBundleDeposit)
    assert deposit.deposition_id == 900123
    assert deposit.state == "unsubmitted"
    assert deposit.submitted is False
    assert deposit.doi is None
    assert deposit.record_url is None
    assert deposit.published_at is None
    assert deposit.file_checksums_md5 == {
        "bundle.json": _md5_tag(blob_a),
        "ro-crate-metadata.json": _md5_tag(blob_b),
    }
    assert [(m, u.rsplit("/", 1)[-1]) for m, u, _ in calls] == [
        ("POST", "depositions"),
        ("PUT", "bundle.json"),
        ("PUT", "ro-crate-metadata.json"),
    ]
    sent_meta = json.loads((calls[0][2] or b"").decode("utf-8"))
    assert sent_meta["metadata"]["title"] == "Campaign bundle"


def test_deposit_bundle_explicit_publish_and_upload_files_helper() -> None:
    blobs = {"a.bin": b"alpha", "b.bin": b"beta"}
    draft, replay, calls = _mock_zenodo_server(blobs)

    client = ZenodoClient(token="test-token", transport=replay)
    checksums = client.upload_files(draft, blobs)
    assert checksums == {"a.bin": _md5_tag(b"alpha"), "b.bin": _md5_tag(b"beta")}
    assert [m for m, _, _ in calls] == ["PUT", "PUT"]

    _, replay_pub, pub_calls = _mock_zenodo_server(blobs)
    published = ZenodoClient(token="test-token", transport=replay_pub).deposit_bundle(
        blobs,
        {"title": "Published bundle"},
        publish=True,
    )
    assert published.submitted is True
    assert published.doi == "10.5072/zenodo.900123"
    assert published.record_url == "https://sandbox.zenodo.org/records/900123"
    assert published.published_at is not None and published.published_at.tzinfo is not None
    assert [m for m, _, _ in pub_calls] == ["POST", "PUT", "PUT", "POST"]


def test_deposit_bundle_rejects_md5_mismatch_and_invalid_inputs(tmp_path: Path) -> None:
    blobs = {"ok.bin": b"ok", "bad.bin": b"bad"}
    _, replay, _ = _mock_zenodo_server(blobs, corrupt_name="bad.bin")
    with pytest.raises(ConfigurationError, match="bad.bin"):
        ZenodoClient(token="test-token", transport=replay).deposit_bundle(blobs, {"title": "Corrupt check"})

    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    dir_a.mkdir()
    dir_b.mkdir()
    dup_a = dir_a / "same.json"
    dup_b = dir_b / "same.json"
    dup_a.write_bytes(b"1")
    dup_b.write_bytes(b"2")

    calls: list[str] = []

    def fail_if_called(method: str, url: str, body: bytes | None, headers: dict[str, str]):
        calls.append(url)
        raise AssertionError("transport must not be called on invalid input")

    client = ZenodoClient(token="test-token", transport=fail_if_called)
    with pytest.raises(ConfigurationError, match="Duplicate"):
        client.deposit_bundle([dup_a, dup_b], {"title": "Dup"})
    with pytest.raises(ConfigurationError, match="at least one file"):
        client.deposit_bundle([], {"title": "Empty"})
    with pytest.raises(ConfigurationError, match="does not exist"):
        client.deposit_bundle([tmp_path / "missing.json"], {"title": "Missing"})
    with pytest.raises(ConfigurationError, match="safe basename"):
        client.deposit_bundle({"../escape.json": b"x"}, {"title": "Traversal"})
    with pytest.raises(ConfigurationError, match="metadata.title"):
        client.deposit_bundle({"a.bin": b"x"}, {"title": "   "})
    with pytest.raises(ConfigurationError, match="bucket link"):
        client.upload_files({"links": {}}, {"a.bin": b"x"})
    assert calls == []
