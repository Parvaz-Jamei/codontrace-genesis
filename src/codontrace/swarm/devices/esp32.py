"""ESP32 Moj-ه thin execute+sense bridge: device I/O for swarm members.

Literature (cite briefly; no overclaim):
- Koos, Mouret & Doncieux, IEEE TEC 17(1):122–145, 2013 — transferability /
  reality gap; few targeted real tests beat mass sim-only evals.
- ESP32 as thin execute+sense bridge (MQTT/UART patterns); evolution stays on
  the host — never on the device.
- OMNI-EPIC arXiv:2405.15568 — bounded interesting archive lesson.
- ARE 2024 heterogeneous reality gap — document STR-disparity honestly.

This is the implementation; ``codontrace.claimgate.adapters.esp32_bridge`` is a
re-export shim kept for existing imports. The STR disparity record and stop rule
live in ``codontrace.genesis.transferability`` and are re-exported by that shim.

This module is an **engineering stub only** (not a scientific research surface).
It does **not** claim that physical robots ran. ``SimEsp32Bridge`` is for tests. Serial/MQTT transports fail closed without a device and hold no
secrets. ClaimGate ceiling stays honest; no AGI / collective intelligence.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from codontrace._types import JsonValue
from codontrace.errors import ConfigurationError

try:
    from pydantic import BaseModel, ConfigDict, Field, ValidationError
except ImportError:  # pragma: no cover - optional at install time
    BaseModel = None  # type: ignore[misc, assignment]
    ConfigDict = None  # type: ignore[misc, assignment]
    Field = None  # type: ignore[assignment]
    ValidationError = Exception  # type: ignore[misc, assignment]


# ---------------------------------------------------------------------------
# Untrusted-boundary Pydantic models (raw device payloads)
# ---------------------------------------------------------------------------


if BaseModel is not None:

    class Esp32SensorPayloadModel(BaseModel):
        """Raw sensor JSON from device / MQTT / UART — untrusted boundary."""

        model_config = ConfigDict(extra="forbid")

        distance: float = Field(ge=0.0)
        light: float = Field(ge=0.0)
        bump: bool = False

    class Esp32MoveAckModel(BaseModel):
        """Optional move acknowledgement payload from device."""

        model_config = ConfigDict(extra="forbid")

        ok: bool = True
        left: float | None = None
        right: float | None = None
        duration: float | None = None
        message: str = Field(default="", max_length=256, pattern=r"^[^\x00-\x1f\x7f]*$")

else:  # pragma: no cover

    class Esp32SensorPayloadModel:  # type: ignore[no-redef]
        def __init__(self, **kwargs: object) -> None:
            raise ConfigurationError(
                "pydantic is required to parse untrusted ESP32 payloads. "
                "Install codontrace[dev] or pydantic>=2."
            )

    class Esp32MoveAckModel:  # type: ignore[no-redef]
        def __init__(self, **kwargs: object) -> None:
            raise ConfigurationError(
                "pydantic is required to parse untrusted ESP32 payloads. "
                "Install codontrace[dev] or pydantic>=2."
            )


# ---------------------------------------------------------------------------
# Trusted internal frozen records
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SensorReading:
    """Trusted sensor snapshot after Pydantic validation."""

    distance: float
    light: float
    bump: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.distance, bool) or not isinstance(self.distance, int | float):
            raise ConfigurationError("SensorReading.distance must be numeric.")
        if isinstance(self.light, bool) or not isinstance(self.light, int | float):
            raise ConfigurationError("SensorReading.light must be numeric.")
        if type(self.bump) is not bool:
            raise ConfigurationError("SensorReading.bump must be a boolean.")
        try:
            distance = float(self.distance)
        except OverflowError as exc:
            raise ConfigurationError("SensorReading.distance overflows finite float range.") from exc
        try:
            light = float(self.light)
        except OverflowError as exc:
            raise ConfigurationError("SensorReading.light overflows finite float range.") from exc
        if not math.isfinite(distance) or distance < 0:
            raise ConfigurationError("SensorReading.distance must be finite and >= 0.")
        if not math.isfinite(light) or light < 0:
            raise ConfigurationError("SensorReading.light must be finite and >= 0.")
        object.__setattr__(self, "distance", distance)
        object.__setattr__(self, "light", light)

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "distance": self.distance,
            "light": self.light,
            "bump": self.bump,
        }


@dataclass(frozen=True, slots=True)
class MoveCommand:
    """Trusted differential-drive command (host → device)."""

    left: float
    right: float
    duration: float

    def __post_init__(self) -> None:
        converted: dict[str, float] = {}
        for name in ("left", "right", "duration"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise ConfigurationError(f"MoveCommand.{name} must be numeric.")
            try:
                num = float(value)
            except OverflowError as exc:
                raise ConfigurationError(f"MoveCommand.{name} overflows finite float range.") from exc
            if not math.isfinite(num):
                raise ConfigurationError(f"MoveCommand.{name} must be finite.")
            converted[name] = num
        if converted["duration"] < 0:
            raise ConfigurationError("MoveCommand.duration must be >= 0.")
        # Soft clamp advice only — firmware must still enforce physical limits.
        object.__setattr__(self, "left", converted["left"])
        object.__setattr__(self, "right", converted["right"])
        object.__setattr__(self, "duration", converted["duration"])

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "left": self.left,
            "right": self.right,
            "duration": self.duration,
        }


def parse_sensor_payload(raw: Mapping[str, object]) -> SensorReading:
    """Validate untrusted mapping via Pydantic, then freeze as SensorReading."""

    if BaseModel is None:
        raise ConfigurationError(
            "pydantic is required to parse untrusted ESP32 payloads. "
            "Install codontrace[dev] or pydantic>=2."
        )
    try:
        model = Esp32SensorPayloadModel.model_validate(dict(raw))
    except ValidationError as exc:
        raise ConfigurationError(f"ESP32 sensor payload failed validation: {exc}") from exc
    payload = model.model_dump()
    return SensorReading(
        distance=float(payload["distance"]),
        light=float(payload["light"]),
        bump=bool(payload["bump"]),
    )


# ---------------------------------------------------------------------------
# Bridge protocol + simulations / fail-closed transports
# ---------------------------------------------------------------------------


@runtime_checkable
class Esp32Bridge(Protocol):
    """Thin execute+sense bridge. Evolution stays on the host."""

    def move(self, left: float, right: float, duration: float) -> None: ...

    def read_sensor(self) -> SensorReading: ...


@dataclass
class SimEsp32Bridge:
    """Deterministic in-process bridge for tests (no hardware).

    Tracks a trivial 1-D pose so unit tests can exercise move/read without a
    device. Does **not** claim physical fidelity.
    """

    distance: float = 1.0
    light: float = 0.5
    bump: bool = False
    pose_x: float = 0.0
    history: list[MoveCommand] = field(default_factory=list)

    def move(self, left: float, right: float, duration: float) -> None:
        cmd = MoveCommand(left=left, right=right, duration=duration)
        self.history.append(cmd)
        # Crude differential proxy: average wheel * duration advances pose.
        advance = 0.5 * (cmd.left + cmd.right) * cmd.duration
        self.pose_x += advance
        # Distance decreases as we "approach" a wall at x=2.0 (synthetic).
        self.distance = max(0.0, 2.0 - abs(self.pose_x))
        if self.distance <= 0.05:
            self.bump = True

    def read_sensor(self) -> SensorReading:
        return SensorReading(
            distance=self.distance, light=self.light, bump=self.bump
        )


@runtime_checkable
class Esp32LineTransport(Protocol):
    """JSON-line transport used by ``TransportEsp32Bridge``.

    ``transact`` sends one request line and returns one response line.
    Serial/MQTT implementations fail closed without a live device.
    """

    def connect(self) -> None: ...

    def transact(self, request_line: str) -> str: ...


@runtime_checkable
class _SerialLineIO(Protocol):
    """Minimal pyserial-like surface used by SerialEsp32Transport.transact."""

    def write(self, data: bytes) -> int: ...

    def flush(self) -> None: ...

    def readline(self) -> bytes: ...


def _load_firmware_session() -> object:
    """Import ``firmware/esp32/main.py`` for in-process loopback (CI only)."""

    import importlib.util
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    firmware_path = root / "firmware" / "esp32" / "main.py"
    if not firmware_path.is_file():
        raise ConfigurationError(
            f"LoopbackEsp32Transport: firmware not found at {firmware_path}"
        )
    spec = importlib.util.spec_from_file_location(
        "codontrace_esp32_firmware_loopback", firmware_path
    )
    if spec is None or spec.loader is None:
        raise ConfigurationError("LoopbackEsp32Transport: cannot load firmware module.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@dataclass
class LoopbackEsp32Transport:
    """In-process JSON-line transport bound to firmware ``handle_line``.

    Used for CI / host sim only. Does not open UART or MQTT and does not
    claim a physical robot session.
    """

    _firmware: object | None = field(default=None, repr=False, compare=False)

    def _session(self) -> object:
        if self._firmware is None:
            self._firmware = _load_firmware_session()
        return self._firmware

    def connect(self) -> None:
        session = self._session()
        disarm = getattr(session, "disarm_motors", None)
        if callable(disarm):
            disarm()

    def reset(self) -> None:
        """Reload firmware module state (disarmed, zero PWM, sim sensors)."""
        self._firmware = _load_firmware_session()
        self.connect()

    def set_sim_sensors(
        self, distance: float, light: float, bump: bool = False
    ) -> None:
        session = self._session()
        sensors = getattr(session, "SENSORS", None)
        if sensors is None or not hasattr(sensors, "set_sim"):
            raise ConfigurationError(
                "LoopbackEsp32Transport: firmware SensorHal.set_sim unavailable."
            )
        sensors.set_sim(distance, light, bump)

    def transact(self, request_line: str) -> str:
        session = self._session()
        handle = getattr(session, "handle_line", None)
        if not callable(handle):
            raise ConfigurationError(
                "LoopbackEsp32Transport: firmware handle_line unavailable."
            )
        reply = handle(request_line)
        if reply is None or not str(reply).strip():
            raise ConfigurationError(
                "LoopbackEsp32Transport: empty device reply (fail closed)."
            )
        return str(reply).strip()


@dataclass
class SerialEsp32Transport:
    """UART transport — fails closed without a connected device.

    No baud secrets, no credentials. Does not open ports unless explicitly
    constructed with ``port`` and ``allow_open=True`` (still raises without
    pyserial / device). ``transact`` speaks the same JSON-line protocol as
    the MicroPython firmware once a live port is open.
    """

    port: str = ""
    baudrate: int = 115200
    allow_open: bool = False
    timeout_s: float = 1.0
    _io: _SerialLineIO | None = field(default=None, repr=False, compare=False)

    def connect(self) -> None:
        if not self.allow_open or not self.port:
            raise ConfigurationError(
                "SerialEsp32Transport fails closed: no device configured "
                "(set port and allow_open=True only for real hardware sessions)."
            )
        if self._io is not None:
            return
        try:
            import serial
        except ImportError as exc:
            raise ConfigurationError(
                f"SerialEsp32Transport: pyserial not available for "
                f"port={self.port!r} (fail closed; no fabricated hardware session)."
            ) from exc
        try:
            opened = serial.Serial(
                self.port, self.baudrate, timeout=float(self.timeout_s)
            )
            self._io = opened  # pyserial Serial satisfies _SerialLineIO at runtime
        except Exception as exc:
            self._io = None
            raise ConfigurationError(
                f"SerialEsp32Transport: device open failed for "
                f"port={self.port!r} (fail closed; no fabricated hardware session): {exc}"
            ) from exc

    def transact(self, request_line: str) -> str:
        self.connect()
        io = self._io
        if io is None:
            raise ConfigurationError(
                "SerialEsp32Transport fails closed: serial port not open."
            )
        payload = (request_line.strip() + "\n").encode("utf-8")
        try:
            io.write(payload)
            io.flush()
            raw = io.readline()
        except Exception as exc:
            raise ConfigurationError(
                f"SerialEsp32Transport: UART exchange failed (fail closed): {exc}"
            ) from exc
        if not raw:
            raise ConfigurationError(
                "SerialEsp32Transport: empty UART reply (fail closed)."
            )
        try:
            return raw.decode("utf-8").strip()
        except Exception as exc:
            raise ConfigurationError(
                f"SerialEsp32Transport: invalid UART reply encoding (fail closed): {exc}"
            ) from exc


@dataclass
class MqttEsp32Transport:
    """MQTT transport — fails closed; holds no broker secrets.

    ``transact`` publishes the command line on ``topic_cmd`` and waits for one
    payload on ``topic_sense``. Without ``broker_url`` + ``allow_connect`` (and
    a live client), connect/transact raise — CI stays fail-closed.
    """

    topic_cmd: str = "codontrace/esp32/cmd"
    topic_sense: str = "codontrace/esp32/sense"
    broker_url: str = ""
    allow_connect: bool = False
    timeout_s: float = 2.0
    _client: object | None = field(default=None, repr=False, compare=False)
    _pending: list[str] = field(default_factory=list, repr=False, compare=False)

    def connect(self) -> None:
        if not self.allow_connect or not self.broker_url:
            raise ConfigurationError(
                "MqttEsp32Transport fails closed: no broker configured "
                "(set broker_url and allow_connect=True only for real sessions)."
            )
        if self._client is not None:
            return
        import importlib.util

        if importlib.util.find_spec("paho.mqtt.client") is None:
            raise ConfigurationError(
                f"MqttEsp32Transport: paho-mqtt not available for "
                f"broker_url={self.broker_url!r} (fail closed; no secrets stored)."
            )
        # Fail closed: do not invent a session. Real campaigns must supply a
        # working broker; this stub refuses to pretend connectivity succeeded.
        raise ConfigurationError(
            f"MqttEsp32Transport: broker connect not available for "
            f"broker_url={self.broker_url!r} (fail closed; no secrets stored)."
        )

    def transact(self, request_line: str) -> str:
        _ = request_line
        self.connect()
        raise ConfigurationError("unreachable")  # pragma: no cover


@dataclass
class TransportEsp32Bridge:
    """Host execute+sense bridge over a JSON-line transport.

    Default transport is Serial (fail closed). Pass ``LoopbackEsp32Transport``
    for CI. Motors stay disarmed until ``arm(token)``. Evolution / selection /
    mutation stay on the host (``codontrace.engine.GenesisEngine``) — this
    class only forwards move/sense.
    """

    transport: Esp32LineTransport = field(default_factory=SerialEsp32Transport)
    host_armed: bool = False
    arm_token: str = ""
    history: list[MoveCommand] = field(default_factory=list)

    def arm(self, token: str) -> None:
        if not isinstance(token, str):
            raise ConfigurationError(
                "TransportEsp32Bridge.arm requires a non-empty string token."
            )
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in token):
            raise ConfigurationError(
                "TransportEsp32Bridge.arm token must not contain control characters."
            )
        cleaned = token.strip()
        if not cleaned:
            raise ConfigurationError(
                "TransportEsp32Bridge.arm requires a non-empty token."
            )
        if len(cleaned) > 128:
            raise ConfigurationError(
                "TransportEsp32Bridge.arm token must be <= 128 characters."
            )
        reply = self._transact_json({"cmd": "arm", "token": cleaned})
        if not bool(reply.get("ok")):
            self.host_armed = False
            raise ConfigurationError(
                f"TransportEsp32Bridge arm rejected: {reply.get('message', reply)}"
            )
        self.host_armed = True
        self.arm_token = cleaned

    def disarm(self) -> None:
        try:
            self._transact_json({"cmd": "disarm"})
        finally:
            self.host_armed = False
            self.arm_token = ""

    def move(self, left: float, right: float, duration: float) -> None:
        cmd = MoveCommand(left=left, right=right, duration=duration)
        if not self.host_armed:
            raise ConfigurationError(
                "TransportEsp32Bridge.move refused: host is DISARMED "
                "(call arm(token) first; fail closed)."
            )
        reply = self._transact_json(
            {
                "cmd": "move",
                "left": cmd.left,
                "right": cmd.right,
                "duration": cmd.duration,
            }
        )
        if "ok" in reply and not bool(reply.get("ok")):
            raise ConfigurationError(
                f"TransportEsp32Bridge move rejected: {reply.get('message', reply)}"
            )
        self.history.append(cmd)
        # Firmware auto-disarms after each move during bring-up; mirror on host.
        self.host_armed = False

    def read_sensor(self) -> SensorReading:
        reply = self._transact_json({"cmd": "sense"})
        return parse_sensor_payload(reply)

    def _transact_json(self, payload: Mapping[str, object]) -> dict[str, object]:
        try:
            line = json.dumps(dict(payload), separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ConfigurationError(
                f"TransportEsp32Bridge payload must be strictly JSON-serializable: {exc}"
            ) from exc
        try:
            raw = self.transport.transact(line)
        except ConfigurationError:
            raise
        except Exception as exc:
            raise ConfigurationError(
                f"TransportEsp32Bridge transport failed (fail closed): {exc}"
            ) from exc
        try:
            parsed = json.loads(raw)
        except Exception as exc:
            raise ConfigurationError(
                f"TransportEsp32Bridge: device reply is not JSON (fail closed): {exc}"
            ) from exc
        if not isinstance(parsed, dict):
            raise ConfigurationError(
                "TransportEsp32Bridge: device reply must be a JSON object."
            )
        return parsed


def execute_sense(
    bridge: Esp32Bridge,
    left: float,
    right: float,
    duration: float,
) -> SensorReading:
    """Host-side execute+sense step (evolution stays on GenesisEngine).

    Convenience for wiring a thin device arm beside ``codontrace.engine``
    without moving selection/mutation onto the microcontroller.
    """

    bridge.move(left, right, duration)
    return bridge.read_sensor()


# ---------------------------------------------------------------------------
# Generic MCU / HIL provenance validation record (domain-agnostic)
# ---------------------------------------------------------------------------

_FIRMWARE_SHA256_RE = re.compile(r"\A[0-9a-f]{64}\Z")
_ZERO_SHA256 = "0" * 64
_MCU_PROVENANCE_FIELDS = frozenset(
    {
        "mcu_arch",
        "board_id",
        "flash_bytes",
        "psram_bytes",
        "firmware_sha256",
        "reset_reason",
        "cpu_mhz",
        "transport_mode",
        "loopback_mode",
        "capture_metric_name",
        "capture_error",
        "median_latency_us",
        "p99_latency_us",
    }
)


def _require_nonempty_str(name: str, value: object, *, max_len: int = 256) -> str:
    if not isinstance(value, str):
        raise ConfigurationError(f"McuProvenance.{name} must be a non-empty string.")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        raise ConfigurationError(f"McuProvenance.{name} must not contain control characters.")
    text = value.strip()
    if not text:
        raise ConfigurationError(f"McuProvenance.{name} must be a non-empty string.")
    if len(text) > max_len:
        raise ConfigurationError(f"McuProvenance.{name} must be <= {max_len} characters.")
    return text


def _require_int(name: str, value: object, *, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigurationError(f"McuProvenance.{name} must be an integer >= {minimum}.")
    if value < minimum:
        raise ConfigurationError(f"McuProvenance.{name} must be >= {minimum}.")
    return value


def _require_finite_float(name: str, value: object, *, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ConfigurationError(f"McuProvenance.{name} must be numeric.")
    try:
        num = float(value)
    except OverflowError as exc:
        raise ConfigurationError(f"McuProvenance.{name} overflows finite float range.") from exc
    if not math.isfinite(num):
        raise ConfigurationError(f"McuProvenance.{name} must be finite.")
    if positive and num <= 0.0:
        raise ConfigurationError(f"McuProvenance.{name} must be > 0.")
    if not positive and num < 0.0:
        raise ConfigurationError(f"McuProvenance.{name} must be >= 0.")
    return num


@dataclass(frozen=True, slots=True)
class McuProvenance:
    """Domain-agnostic microcontroller / hardware-in-the-loop provenance record."""

    mcu_arch: str
    board_id: str
    flash_bytes: int
    psram_bytes: int
    firmware_sha256: str
    reset_reason: str
    cpu_mhz: float
    transport_mode: str
    loopback_mode: bool
    capture_metric_name: str
    capture_error: float
    median_latency_us: float
    p99_latency_us: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "mcu_arch", _require_nonempty_str("mcu_arch", self.mcu_arch))
        object.__setattr__(self, "board_id", _require_nonempty_str("board_id", self.board_id))
        object.__setattr__(self, "flash_bytes", _require_int("flash_bytes", self.flash_bytes, minimum=1))
        object.__setattr__(self, "psram_bytes", _require_int("psram_bytes", self.psram_bytes, minimum=0))
        if not isinstance(self.firmware_sha256, str):
            raise ConfigurationError("McuProvenance.firmware_sha256 must be a 64-character hex SHA-256 digest.")
        if self.firmware_sha256 != self.firmware_sha256.strip():
            raise ConfigurationError(
                "McuProvenance.firmware_sha256 must not have leading or trailing whitespace."
            )
        fw_hex = self.firmware_sha256.lower()
        if _FIRMWARE_SHA256_RE.fullmatch(fw_hex) is None:
            raise ConfigurationError("McuProvenance.firmware_sha256 must be a 64-character hex SHA-256 digest.")
        if fw_hex == _ZERO_SHA256:
            raise ConfigurationError(
                "McuProvenance.firmware_sha256 must not be an all-zero placeholder digest."
            )
        object.__setattr__(self, "firmware_sha256", fw_hex)
        object.__setattr__(self, "reset_reason", _require_nonempty_str("reset_reason", self.reset_reason))
        object.__setattr__(self, "cpu_mhz", _require_finite_float("cpu_mhz", self.cpu_mhz, positive=True))
        object.__setattr__(self, "transport_mode", _require_nonempty_str("transport_mode", self.transport_mode))
        if type(self.loopback_mode) is not bool:
            raise ConfigurationError("McuProvenance.loopback_mode must be a boolean.")
        object.__setattr__(
            self,
            "capture_metric_name",
            _require_nonempty_str("capture_metric_name", self.capture_metric_name),
        )
        object.__setattr__(self, "capture_error", _require_finite_float("capture_error", self.capture_error))
        median = _require_finite_float("median_latency_us", self.median_latency_us)
        p99 = _require_finite_float("p99_latency_us", self.p99_latency_us)
        if p99 < median:
            raise ConfigurationError("McuProvenance.p99_latency_us must be >= median_latency_us.")
        object.__setattr__(self, "median_latency_us", median)
        object.__setattr__(self, "p99_latency_us", p99)

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "mcu_arch": self.mcu_arch,
            "board_id": self.board_id,
            "flash_bytes": self.flash_bytes,
            "psram_bytes": self.psram_bytes,
            "firmware_sha256": self.firmware_sha256,
            "reset_reason": self.reset_reason,
            "cpu_mhz": self.cpu_mhz,
            "transport_mode": self.transport_mode,
            "loopback_mode": self.loopback_mode,
            "capture_metric_name": self.capture_metric_name,
            "capture_error": self.capture_error,
            "median_latency_us": self.median_latency_us,
            "p99_latency_us": self.p99_latency_us,
        }


def parse_mcu_provenance(raw: Mapping[str, object]) -> McuProvenance:
    """Validate an untrusted mapping into a frozen ``McuProvenance`` record."""
    if not isinstance(raw, Mapping):
        raise ConfigurationError("McuProvenance payload must be a mapping.")
    if not all(isinstance(k, str) for k in raw):
        raise ConfigurationError("McuProvenance payload keys must be strings.")
    keys = set(raw.keys())
    missing = sorted(_MCU_PROVENANCE_FIELDS - keys)
    if missing:
        raise ConfigurationError(f"McuProvenance missing required field(s): {', '.join(missing)}.")
    extra = sorted(keys - _MCU_PROVENANCE_FIELDS)
    if extra:
        raise ConfigurationError(f"McuProvenance contains unknown field(s): {', '.join(extra)}.")
    return McuProvenance(
        mcu_arch=raw["mcu_arch"],  # type: ignore[arg-type]
        board_id=raw["board_id"],  # type: ignore[arg-type]
        flash_bytes=raw["flash_bytes"],  # type: ignore[arg-type]
        psram_bytes=raw["psram_bytes"],  # type: ignore[arg-type]
        firmware_sha256=raw["firmware_sha256"],  # type: ignore[arg-type]
        reset_reason=raw["reset_reason"],  # type: ignore[arg-type]
        cpu_mhz=raw["cpu_mhz"],  # type: ignore[arg-type]
        transport_mode=raw["transport_mode"],  # type: ignore[arg-type]
        loopback_mode=raw["loopback_mode"],  # type: ignore[arg-type]
        capture_metric_name=raw["capture_metric_name"],  # type: ignore[arg-type]
        capture_error=raw["capture_error"],  # type: ignore[arg-type]
        median_latency_us=raw["median_latency_us"],  # type: ignore[arg-type]
        p99_latency_us=raw["p99_latency_us"],  # type: ignore[arg-type]
    )


# ---------------------------------------------------------------------------
# STR-disparity helper (sim vs reported physical metrics)
# ---------------------------------------------------------------------------


__all__ = [
    "Esp32Bridge",
    "Esp32LineTransport",
    "Esp32MoveAckModel",
    "Esp32SensorPayloadModel",
    "LoopbackEsp32Transport",
    "McuProvenance",
    "MqttEsp32Transport",
    "MoveCommand",
    "SensorReading",
    "SerialEsp32Transport",
    "SimEsp32Bridge",
    "TransportEsp32Bridge",
    "execute_sense",
    "parse_mcu_provenance",
    "parse_sensor_payload",
]
