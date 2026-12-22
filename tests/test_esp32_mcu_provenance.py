"""Tests for generic, domain-agnostic MCU / HIL provenance validation."""

from __future__ import annotations

import math

import pytest

from codontrace.claimgate.adapters import esp32_bridge
from codontrace.errors import ConfigurationError
from codontrace.swarm.devices import esp32
from codontrace.swarm.devices.esp32 import McuProvenance, parse_mcu_provenance


def _valid_payload() -> dict[str, object]:
    return {
        "mcu_arch": "xtensa-lx7",
        "board_id": "esp32s3-devkitc-1",
        "flash_bytes": 16_777_216,
        "psram_bytes": 8_388_608,
        "firmware_sha256": "A" * 64,
        "reset_reason": "power_on",
        "cpu_mhz": 240,
        "transport_mode": "uart",
        "loopback_mode": False,
        "capture_metric_name": "rmse",
        "capture_error": 0.0125,
        "median_latency_us": 42.0,
        "p99_latency_us": 115.5,
    }


def test_mcu_provenance_roundtrip_and_shim_reexport() -> None:
    assert esp32_bridge.McuProvenance is esp32.McuProvenance
    assert esp32_bridge.parse_mcu_provenance is esp32.parse_mcu_provenance

    rec = parse_mcu_provenance(_valid_payload())
    assert isinstance(rec, McuProvenance)
    assert rec.firmware_sha256 == "a" * 64
    assert rec.cpu_mhz == 240.0
    assert rec.loopback_mode is False
    assert parse_mcu_provenance(rec.to_dict()) == rec

    no_psram = {**_valid_payload(), "psram_bytes": 0, "loopback_mode": True}
    assert parse_mcu_provenance(no_psram).psram_bytes == 0


@pytest.mark.parametrize(
    "bad_sha",
    [
        "",
        "placeholder",
        "a" * 63,
        "a" * 65,
        "g" * 64,
        "0" * 64,
        " " + "a" * 64,
        "a" * 64 + " ",
        "a" * 64 + "\n",
        "\t" + "a" * 64,
        "sha256:" + "a" * 64,
        "   ",
        12345,
    ],
)
def test_mcu_provenance_rejects_non_64_hex_firmware_sha256(bad_sha: object) -> None:
    payload = {**_valid_payload(), "firmware_sha256": bad_sha}
    with pytest.raises(ConfigurationError, match="firmware_sha256"):
        parse_mcu_provenance(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("cpu_mhz", math.nan),
        ("cpu_mhz", math.inf),
        ("cpu_mhz", 0.0),
        ("cpu_mhz", -80.0),
        ("cpu_mhz", True),
        ("capture_error", math.nan),
        ("capture_error", math.inf),
        ("capture_error", -0.01),
        ("median_latency_us", math.nan),
        ("median_latency_us", -1.0),
        ("p99_latency_us", math.inf),
        ("p99_latency_us", -1.0),
        ("p99_latency_us", 10.0),
        ("flash_bytes", 0),
        ("flash_bytes", True),
        ("flash_bytes", 1024.5),
        ("psram_bytes", -1),
        ("psram_bytes", False),
        ("loopback_mode", 0),
        ("loopback_mode", "false"),
        ("mcu_arch", "   "),
        ("board_id", ""),
        ("reset_reason", ""),
        ("transport_mode", ""),
        ("capture_metric_name", ""),
    ],
)
def test_mcu_provenance_rejects_invalid_values(field: str, value: object) -> None:
    payload = {**_valid_payload(), field: value}
    with pytest.raises(ConfigurationError):
        parse_mcu_provenance(payload)


def test_mcu_provenance_rejects_missing_and_unknown_fields() -> None:
    missing = _valid_payload()
    del missing["board_id"]
    with pytest.raises(ConfigurationError, match="missing required field"):
        parse_mcu_provenance(missing)

    unknown = {**_valid_payload(), "unexpected_key": 1}
    with pytest.raises(ConfigurationError, match="unknown field"):
        parse_mcu_provenance(unknown)

    with pytest.raises(ConfigurationError, match="mapping"):
        parse_mcu_provenance(["not", "a", "mapping"])  # type: ignore[arg-type]

    non_str_key = {**_valid_payload(), 123: "bad"}
    with pytest.raises(ConfigurationError, match="keys must be strings"):
        parse_mcu_provenance(non_str_key)  # type: ignore[arg-type]
