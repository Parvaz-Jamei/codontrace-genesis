"""JR5 verdict: the single evidence-gated path to ``red_queen_proved``.

The verdict is decided from the raw per-seed run records of the JR5
confirmatory campaign, never from summary numbers. Given the records, this
module recomputes every statistic the prereg names (the E1 slope fit and its t
intervals, the paired t tests and paired BCa intervals of E2 and condition (c),
the condition (d) contrasts, the Spearman trend of the load arm and the E4
time-shift intervals) and returns one typed outcome plus the flag.

Rules, all fixed by ``docs/prereg/jr5``:

- The prereg is pinned in code. ``PREREG_RECORD_DIGEST`` is the locked plan
  digest (``hash_plan`` over every ``record.json`` file except
  ``DEVIATIONS.md``; the constant name is kept as a shim for the stable
  gate-record key) and ``PREREG_CONSTANTS_SHA256`` the sha256 of the constants
  file. The constants and record are read from the copies shipped with this
  package; the deviations log is checked separately so a logged deviation does
  not disable the verdict, and it is append-only in code (pinned lock-start
  entry and checkpoints of the accepted log). Changing a locked plan file means a DEVIATIONS entry
  plus a reviewed bump of the plan pin and constants when those change; no
  caller can point the verdict at another prereg folder.
- The run set must equal the prereg grid exactly: every experiment, cell, host
  N and seed once, with unique run ids. Each run record is content-addressed
  (its ``sha256`` is the canonical digest of the rest of the record).
- The sealed-lock digests of PREREG section 9 and the E4 windows and signs of
  the RQ-v2 phase 6 lock are pinned here, not taken from the input.
- No decision is taken from the input. A record that carries
  ``red_queen_proved``, an outcome or an unknown key is refused.
- A non-significant result never rules an alternative out. Only equivalence
  (90% interval strictly inside the margin) or a 95% interval on the opposite
  side does. "Inside" is strict: an interval that touches a bound is not inside.
- The flag is ``True`` only when (a) to (e) all hold and the typed outcome is
  ``rq_consistent``.

Threat model. The checks above guard against analysis errors, hand-edited
summary numbers, records that were edited without being re-addressed, a
swapped or re-hashed prereg, a missing or duplicated run, replay digests that
do not match the sealed locks, and a verdict copied onto an unrelated bundle.
They do not guard against someone who fabricates the raw run records and
their replay digests consistently; only re-running the seeds detects that.
In-process code changes (monkeypatching this module) are out of scope.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from importlib import resources
from typing import Any

from codontrace.errors import ConfigurationError
from codontrace.genesis.canonical import canonical_digest

__all__ = [
    "CLAIM",
    "E4_WINDOW_SIGNS",
    "E4_WINDOW_GENERATIONS",
    "PREREG_CONSTANTS_SHA256",
    "PREREG_RECORD_DIGEST",
    "SEALED_LOCK_DIGESTS",
    "Interval",
    "Jr5Evidence",
    "Jr5Verdict",
    "RunRecord",
    "assert_jr5_red_queen_claim_allowed",
    "evaluate_jr5_verdict",
    "jr5_constants",
    "jr5_bundle_fields",
    "jr5_run_grid",
    "red_queen_exemption_holds",
    "run_record_sha256",
    "verify_jr5_verdict",
]

CLAIM = "red_queen_proved"

# Locked plan digest (hash_plan excluding DEVIATIONS.md). The name
# PREREG_RECORD_DIGEST is kept so evidence/verdict JSON keys stay stable; it is
# not record.json manifest.digest (that digest covers DEVIATIONS.md).
PREREG_RECORD_DIGEST = "577bd4ac643c02da6ab53976afbdbc216cacce95b5c68ba2a348c24cd226c382"
PREREG_CONSTANTS_SHA256 = "e27d3d9eae739097b6fa712ba6ae4f12f568c3479197c67db27bef7439fab026"
_CONSTANTS_RESOURCE = "data/jr5_prereg_constants.json"
_RECORD_RESOURCE = "data/jr5_prereg_record.json"
_DEVIATIONS_RESOURCE = "data/jr5_deviations.md"

# PREREG section 9: every sealed lock reused by JR5, by name, with its digest.
SEALED_LOCK_DIGESTS: Mapping[str, str] = {
    "selfing_hold.design": "762e778bac175b31992fe85572b3ce7057e4727393f23d0622b295ba7a6fd298",
    "selfing_hold.campaign": "73e6a52825f92a595c0676f63f81add87f0bbddb080c657e7f42d9a274aa94e6",
    "mating_ledger.design": "f4475f69032423aa99e86cae9d4e88bc6d1cc2026aadd52f8a89b3eaa32d80dd",
    "mating_ledger.campaign": "72f59eff61ee02905efd075ba08b908c42368bb4079a96eecefc3ad53910f0a5",
    "rq_v2_phase6.summary_sha256": "948413a36d9046448f78de9cfb323207cf42852905d39329d6ba0e46d60b1344",
}

# RQ-v2 phase 6 lock (runs/rq-mechanism-v2/PHASE6_CONFIRM_LOCK.md, Estimand):
# at the horizon with the primary lag,
#   host effect     = I(H now, P past) - I(H past, P past)
#   parasite effect = I(H now, P now)  - I(H now, P past)
# Under cycling hosts resist past parasites (infectivity falls: host effect
# below 0) and parasites track current hosts (infectivity rises: parasite
# effect above 0).
E4_WINDOW_GENERATIONS = (67, 70)
E4_WINDOW_SIGNS: Mapping[str, int] = {"host_effect": -1, "parasite_effect": 1}

_CONDITION_KEYS = ("a", "b", "c", "d", "e")
_E2_TESTS = ("e2_N200_high", "e2_N200_low", "e2_N50_high", "e2_N50_low")
_E2_HIGH = ("e2_N200_high", "e2_N50_high")
_REPLAY_KEYS = frozenset(
    {"expected_digest", "replayed_digest", "one_shot_body_sha256", "resumed_body_sha256", "atp_ledger_residual"}
)
_RUN_KEYS = frozenset({"run_id", "experiment", "cell", "host_n", "seed", "data", "replay", "sha256"})
# Level names the constants give only as counts (PREREG section 4 and the
# E2/E5 text): E2 runs the mixed-invasion residents; E5 crosses the two
# obligate mating systems with fixed or copassaged parasites at two virulences.
_E2_MATING = "mixed_invasion"
_E5_PARASITE = ("fixed", "copassaged")


# ---------------------------------------------------------------- helpers


def _finite(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigurationError(f"{what} must be a number.")
    out = float(value)
    if not math.isfinite(out):
        raise ConfigurationError(f"{what} must be finite.")
    return out


def _int(value: Any, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigurationError(f"{what} must be an integer.")
    return value


def _mapping(value: Any, what: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ConfigurationError(f"{what} must be a mapping.")
    return value


def _seq(value: Any, what: str) -> Sequence[Any]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise ConfigurationError(f"{what} must be a list.")
    return value


def _check_keys(value: Any, allowed: frozenset[str] | set[str], what: str) -> Mapping[str, Any]:
    data = _mapping(value, what)
    if CLAIM in data:
        raise ConfigurationError(f"{what}: a hand-set {CLAIM!r} is refused; the verdict decides it.")
    extra = set(data) - set(allowed)
    if extra:
        raise ConfigurationError(f"{what}: unknown keys {sorted(extra)}.")
    missing = set(allowed) - set(data)
    if missing:
        raise ConfigurationError(f"{what}: missing keys {sorted(missing)}.")
    return data


def _hex64(value: Any, what: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ConfigurationError(f"{what} must be a lowercase sha256 hex digest.")
    return value


# ---------------------------------------------------------------- prereg


_DEVIATIONS_RELPATH = "docs/prereg/jr5/DEVIATIONS.md"
_DIGEST_LINE = re.compile(r"^- Record digest: `([0-9a-f]{64})` -> `([0-9a-f]{64})`$", re.M)
_ENTRY_HEADING = re.compile(r"^## ", re.M)
_APPENDED_TAIL = re.compile(rb"\A\n*(?:## |\Z)")
# Same pins as codontrace.preregistration.jr5_locked_plan (the agreement test
# in tests/test_jr5_phase2c_provenance.py checks they are equal): the lock
# digest and the sha256 of the lock-start entry's text, and checkpoints
# (byte length, sha256) of the accepted log, oldest first.
_LOCK_START_DIGEST = "633aa9c84336e946fc7d8e3e2178acc658caeed791f5a484bbe7d0814264b757"
_LOCK_START_ENTRY_SHA256 = "be3db2e183e371f013ea52cd1581a72f508d4dc035d7213734372f8fe27f2f67"
_ACCEPTED_LOG_CHECKPOINTS: tuple[tuple[int, str], ...] = (
    (5452, "9b4f42ff11605453e3ccd8e546f1965a949f3fa46a42034bb286b4062820146a"),
    (9117, "cf202b488e356206f6a19da7eeded08d43618b802c2f04adf815ff2b1abac98c"),
    (14456, "400623c80a5858c7c71de56bef46d164822d1b614be15492fd3e3da9e3f6e4e9"),
    (16480, "791abdc853ebff43ff7fc257cb52c5be70b75ec81cf332aeffeb3e351705e36c"),
    (19250, "7a042e9b37273d83c5bd40e87b57ee2d9fcd13a65428789c2ce3ad3272e7caa1"),
    (21316, "fdd935b7f10d49b4ce500f7a9485d360f15df1b33c542185c1bd66b0e0c4d6bf"),
    (24557, "98294196f787da5b1d7a5c6516d33f2e6cdaa86ef7c7ba3480f469cd320f9217"),
    (27394, "7907dd6ad6551c82cf3e5dd3a0df64c5863d77dd06dc436423657c4c92f192cd"),
    (29309, "d54e3414e91492ae012ecbf1db6caf34844e1cceaaf8122c1f00ba38e59ca80d"),
    (33734, "d5b7d2c7dd2334674fdddc6424391963eebdc8fb3883bd64d9601135926054a9"),
    (37916, "15cdab6def2afd80a869d04cace26995b45c581ca99ae9f767d0a496d07da2f7"),
    (41627, "9de23313238d11c84877b3b08a8c03a54851c39aff1e6e2499ca564b1f1e1f6a"),
)


def _deviations_log_entries(text: str) -> list[str]:
    starts = [match.start() for match in _ENTRY_HEADING.finditer(text)]
    if not starts:
        return []
    return [text[a:b] for a, b in zip(starts, [*starts[1:], len(text)], strict=True)]


def _verify_deviations_log(text: str, *, expected_plan_digest: str) -> None:
    """Refuse a log that is not the pinned accepted log plus well-formed appended entries.

    The same rules as ``codontrace.preregistration.jr5_locked_plan``, kept
    inside claimgate (not imported) so genesis cannot reach
    ``codontrace.preregistration`` through the known HP -> claimgate edges:
    the first entry is the pinned lock-start entry, the log starts with every
    pinned checkpoint, text after the last checkpoint is whole entries, each
    entry has exactly one record-digest line at a line start, entries chain,
    and the last names the plan digest.
    """

    if not isinstance(text, str) or not text:
        raise ConfigurationError("DEVIATIONS.md must be non-empty text.")
    entries = _deviations_log_entries(text)
    if not entries:
        raise ConfigurationError("DEVIATIONS.md must contain at least one dated entry.")
    pairs: list[tuple[str, str]] = []
    for entry in entries:
        found = _DIGEST_LINE.findall(entry)
        if len(found) != 1:
            raise ConfigurationError("each DEVIATIONS.md entry must have exactly one record-digest line.")
        pairs.append(found[0])
    if pairs[0][0] != _LOCK_START_DIGEST:
        raise ConfigurationError("DEVIATIONS.md first entry does not start at the lock digest.")
    if hashlib.sha256(entries[0].encode("utf-8")).hexdigest() != _LOCK_START_ENTRY_SHA256:
        raise ConfigurationError("DEVIATIONS.md first entry is not the pinned lock-start entry.")
    raw = text.encode("utf-8")
    for size, digest in _ACCEPTED_LOG_CHECKPOINTS:
        if len(raw) < size or hashlib.sha256(raw[:size]).hexdigest() != digest:
            raise ConfigurationError(
                "DEVIATIONS.md does not start with the accepted log; an accepted entry was edited or removed."
            )
    if _ACCEPTED_LOG_CHECKPOINTS and not _APPENDED_TAIL.match(raw[_ACCEPTED_LOG_CHECKPOINTS[-1][0] :]):
        raise ConfigurationError("DEVIATIONS.md text after the accepted log must be whole appended entries.")
    for (_, new), (old, _) in zip(pairs, pairs[1:], strict=False):
        if old != new:
            raise ConfigurationError("DEVIATIONS.md digest lines do not chain.")
    if pairs[-1][1] != expected_plan_digest:
        raise ConfigurationError("DEVIATIONS.md last entry does not name the locked plan digest.")


def jr5_constants() -> dict[str, Any]:
    """The pinned prereg constants, parsed from the bytes that were hashed.

    The three files are read from the installed package. A missing or
    unreadable resource is a ConfigurationError, so every caller (the
    verdict, its verification and the auditor's exemption) refuses instead
    of failing with an OS error.
    """

    package = resources.files("codontrace.claimgate")
    try:
        record_raw = package.joinpath(_RECORD_RESOURCE).read_bytes()
        raw = package.joinpath(_CONSTANTS_RESOURCE).read_bytes()
        # Bytes decoded with no newline translation, as the preregistration
        # copy reads the repository log, so both checks see the same text.
        deviations_text = package.joinpath(_DEVIATIONS_RESOURCE).read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise ConfigurationError(f"JR5 prereg resources are not readable from the installed package: {exc}") from exc
    return _verified_constants(raw, record_raw, deviations_text=deviations_text)


def _verified_constants(raw: bytes, record_raw: bytes, *, deviations_text: str) -> dict[str, Any]:
    """Verify the locked plan digest and parse only the constants bytes that were hashed.

    Plan pin = canonical digest of the manifest with DEVIATIONS.md removed.
    The deviations log is checked separately; the packaged log bytes must match
    the hash listed in the packaged record. Uses ``canonical_digest`` (genesis
    leaf) rather than importing ``codontrace.preregistration``.
    """

    try:
        record = _mapping(json.loads(record_raw), "prereg record")
        manifest = _mapping(record.get("manifest"), "prereg manifest")
        files = _seq(manifest.get("files"), "prereg manifest files")
        pairs: list[tuple[str, str]] = []
        for pair in files:
            if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(v, str) for v in pair):
                raise ConfigurationError("prereg manifest files must be path/digest pairs.")
            pairs.append((pair[0], pair[1]))
        if len({path for path, _ in pairs}) != len(pairs):
            raise ConfigurationError("prereg manifest repeats a path.")
        title = manifest.get("title")
        if not isinstance(title, str):
            raise ConfigurationError("prereg manifest title must be a string.")
        if sum(1 for path, _ in pairs if path == _DEVIATIONS_RELPATH) != 1:
            raise ConfigurationError("JR5 record must list DEVIATIONS.md exactly once among the plan files.")
        locked = [(path, sha) for path, sha in pairs if path != _DEVIATIONS_RELPATH]
        if not locked:
            raise ConfigurationError("JR5 plan has no locked files.")
        full_digest = canonical_digest(
            {
                "schema": "codontrace_prereg_manifest_v1",
                "title": title,
                "files": [{"path": path, "sha256": sha} for path, sha in pairs],
            }
        )
        plan_digest = canonical_digest(
            {
                "schema": "codontrace_prereg_manifest_v1",
                "title": title,
                "files": [{"path": path, "sha256": sha} for path, sha in locked],
            }
        )
        if manifest.get("digest") != full_digest:
            raise ConfigurationError("JR5 prereg manifest content does not match its declared digest.")
        if plan_digest != PREREG_RECORD_DIGEST:
            raise ConfigurationError("JR5 prereg plan digest does not match the code-pinned digest.")
        _verify_deviations_log(deviations_text, expected_plan_digest=plan_digest)
        listed = [sha for path, sha in pairs if path == _DEVIATIONS_RELPATH]
        if listed != [hashlib.sha256(deviations_text.encode("utf-8")).hexdigest()]:
            raise ConfigurationError("packaged DEVIATIONS.md does not match the record.json entry.")
        actual = hashlib.sha256(raw).hexdigest()
        entries = [sha for path, sha in pairs if path == "docs/prereg/jr5/jr5_prereg_constants.json"]
        if entries != [actual] or actual != PREREG_CONSTANTS_SHA256:
            raise ConfigurationError("JR5 prereg constants do not match the pinned sha256.")
        constants = _mapping(json.loads(raw), "prereg constants")
    except ConfigurationError:
        raise
    except (ValueError, UnicodeError) as exc:
        raise ConfigurationError("JR5 prereg resources must contain valid JSON.") from exc
    if CLAIM not in constants.get("gated_claim_flags", {}):
        raise ConfigurationError(f"JR5 prereg does not gate {CLAIM!r}.")
    return dict(constants)


def _inclusive(block: Sequence[Any]) -> tuple[int, ...]:
    lo, hi = int(block[0]), int(block[1])
    return tuple(range(lo, hi + 1))


Cell = tuple[tuple[str, Any], ...]
RunKey = tuple[str, Cell, int, int]


def _cell(**levels: Any) -> Cell:
    return tuple(sorted(levels.items()))


def jr5_run_grid(constants: Mapping[str, Any] | None = None) -> frozenset[RunKey]:
    """Every (experiment, cell, host N, seed) the prereg grid registers."""

    k = jr5_constants() if constants is None else constants
    g = k["gate_e1"]
    confirm = _inclusive(k["seeds"]["confirmatory_block"])
    alt = k["alternative_arms"]
    keys: set[RunKey] = set()
    for ratio in g["sex_ratios"]:
        for n in g["host_n_reported"]:
            for s in _inclusive(g["seed_split"][str(ratio)]):
                keys.add(("e1", _cell(sex_ratio=float(ratio)), int(n), s))
    cells: dict[str, list[Cell]] = {
        "e2": [_cell(mating=_E2_MATING, parasite=p) for p in k["parasite_arms"]],
        "e5": [
            _cell(mating=m, parasite=p, virulence=v)
            for m in ("obligate_outcross", "obligate_self")
            for p in _E5_PARASITE
            for v in ("low", "high")
        ],
        "mutation_load": [
            _cell(mutation=float(mu), mating=m)
            for mu in alt["mutation_load"]["host_mutation_grid"]
            for m in alt["mutation_load"]["mating"]
        ],
        "sex_ratio_0.25": [_cell(parasite=p) for p in alt["sex_ratio_0.25"]["parasite"]],
    }
    for name in ("uniform_tax", "recombination_off", "migration_on"):
        cells[name] = [_cell(virulence=v) for v in alt[name]["virulence"]]
    host_ns = [int(n) for n in k["e2"]["host_n"]]
    for exp, exp_cells in cells.items():
        for c in exp_cells:
            for n in host_ns:
                for s in confirm:
                    keys.add((exp, c, n, s))
    # The grid in the constants fixes the size of every experiment.
    for exp, dims in k["grid"].items():
        expected = math.prod(int(v) for v in dims.values())
        got = sum(1 for key in keys if key[0] == exp)
        if got != expected:
            raise ConfigurationError(f"JR5 grid for {exp} has {got} runs, prereg says {expected}.")
    if len(keys) != int(k["budget"]["runs_total"]):
        raise ConfigurationError("JR5 run grid does not match budget.runs_total.")
    return frozenset(keys)


# ---------------------------------------------------------------- inputs


@dataclass(frozen=True)
class Interval:
    """An interval [lo, hi]; :meth:`inside` is strict at both ends."""

    lo: float
    hi: float

    def inside(self, low: float, high: float) -> bool:
        return low < self.lo and self.hi < high

    def side(self, point: float = 0.0) -> int:
        """+1 if the interval is entirely above ``point``, -1 if below, else 0."""

        if self.lo > point:
            return 1
        if self.hi < point:
            return -1
        return 0


def run_record_sha256(record: Mapping[str, Any]) -> str:
    """Content address of a run record: canonical digest of all but ``sha256``."""

    return canonical_digest({k: v for k, v in record.items() if k != "sha256"})


@dataclass(frozen=True)
class RunRecord:
    """One raw per-seed run record, content-addressed by ``sha256``."""

    run_id: str
    key: RunKey
    data: Mapping[str, Any]
    replay: Mapping[str, Any]
    sha256: str
    raw: Mapping[str, Any]

    @classmethod
    def from_dict(cls, data: Any) -> RunRecord:
        d = _check_keys(data, _RUN_KEYS, "run")
        run_id = d["run_id"]
        if not isinstance(run_id, str) or not run_id:
            raise ConfigurationError("run.run_id must be a non-empty string.")
        exp = d["experiment"]
        if not isinstance(exp, str):
            raise ConfigurationError("run.experiment must be a string.")
        cell_map = _mapping(d["cell"], "run.cell")
        for level, value in cell_map.items():
            if not isinstance(level, str) or isinstance(value, bool) or not isinstance(value, (str, int, float)):
                raise ConfigurationError("run.cell levels must be strings or numbers, not booleans or containers.")
            if isinstance(value, (int, float)):
                _finite(value, f"run.cell.{level}")
        cell = tuple(
            sorted(
                (str(f), float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v)
                for f, v in cell_map.items()
            )
        )
        replay = _check_keys(d["replay"], _REPLAY_KEYS, f"run {run_id} replay")
        for name in _REPLAY_KEYS - {"atp_ledger_residual"}:
            _hex64(replay[name], f"run {run_id} replay.{name}")
        _finite(replay["atp_ledger_residual"], f"run {run_id} atp_ledger_residual")
        sha = _hex64(d["sha256"], f"run {run_id} sha256")
        if sha != run_record_sha256(d):
            raise ConfigurationError(f"run {run_id}: sha256 does not address its content.")
        key: RunKey = (exp, cell, _int(d["host_n"], "run.host_n"), _int(d["seed"], "run.seed"))
        fields = {"e1": {"uniparental_counts"}, "e2": {"terminal_uniparental_frequency"},
                  "uniform_tax": {"terminal_uniparental_frequency"}, "mutation_load": {"log_terminal_fitness"}}
        allowed = set(fields.get(exp, set()))
        if exp == "e2" and cell_map.get("parasite") == "copassaged_high" and key[2] == 200:
            allowed.update({"e4", "e4_window"})
        payload = _check_keys(d["data"], allowed, f"run {run_id} data")
        return cls(run_id, key, payload, replay, sha, d)

    def passes_replay(self, max_residual: float) -> bool:
        r = self.replay
        return (
            r["expected_digest"] == r["replayed_digest"]
            and r["one_shot_body_sha256"] == r["resumed_body_sha256"]
            and abs(float(r["atp_ledger_residual"])) <= max_residual
        )


@dataclass(frozen=True)
class Jr5Evidence:
    """Raw JR5 evidence: the run records, the sealed-lock replays, the E1 gate record."""

    prereg_record_digest: str
    runs: tuple[RunRecord, ...]
    sealed_locks: Mapping[str, str]
    e1_gate_record: Mapping[str, Any]

    _KEYS = frozenset({"prereg_record_digest", "runs", "sealed_locks", "e1_gate_record"})

    @classmethod
    def from_dict(cls, data: Any) -> Jr5Evidence:
        d = _check_keys(data, cls._KEYS, "evidence")
        if d["prereg_record_digest"] != PREREG_RECORD_DIGEST:
            raise ConfigurationError("evidence names a prereg record other than the pinned JR5 record.")
        locks = _check_keys(d["sealed_locks"], set(SEALED_LOCK_DIGESTS), "sealed_locks")
        for name, value in locks.items():
            _hex64(value, f"sealed lock {name}")
        runs = tuple(RunRecord.from_dict(r) for r in _seq(d["runs"], "runs"))
        ids = [r.run_id for r in runs]
        if len(set(ids)) != len(ids):
            raise ConfigurationError("run ids must be unique.")
        keys = [r.key for r in runs]
        if len(set(keys)) != len(keys):
            raise ConfigurationError("a grid cell and seed appear in more than one run.")
        grid = jr5_run_grid()
        if set(keys) != grid:
            missing, extra = len(grid - set(keys)), len(set(keys) - grid)
            raise ConfigurationError(f"run set must equal the prereg grid ({missing} missing, {extra} not registered).")
        return cls(PREREG_RECORD_DIGEST, runs, dict(locks), _mapping(d["e1_gate_record"], "e1_gate_record"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "prereg_record_digest": self.prereg_record_digest,
            "runs": [dict(r.raw) for r in sorted(self.runs, key=lambda r: r.run_id)],
            "sealed_locks": dict(sorted(self.sealed_locks.items())),
            "e1_gate_record": dict(self.e1_gate_record),
        }

    def digest(self) -> str:
        return canonical_digest(self.to_dict(), prefix="jr5-evidence")

    def seeds(self) -> tuple[int, ...]:
        return tuple(sorted({r.key[3] for r in self.runs}))


# ---------------------------------------------------------------- statistics


_SQRT_BITS = 2 * 53 + 3


def _sqrt_of_fraction(value: Fraction) -> float:
    """Correctly rounded float square root of a non-negative Fraction.

    Same construction as statistical_protocol._sqrt_of_fraction: the integer
    root of the scaled value, rounded to odd with more than twice the float
    precision, then one correctly rounded int / int division. A root beyond
    the float range is inf, as in statistical_protocol.
    """

    num, den = value.numerator, value.denominator
    if num == 0:
        return 0.0
    q = (num.bit_length() - den.bit_length() - _SQRT_BITS) // 2
    if q >= 0:
        root = math.isqrt(num // (den << 2 * q))
        root |= root * root * (den << 2 * q) != num
        try:
            return float(root << q)
        except OverflowError:
            # Beyond the float range: the IEEE result of the rounding is inf.
            return math.inf
    root = math.isqrt((num << -2 * q) // den)
    root |= root * root * den != num << -2 * q
    return root / (1 << -q)


def _moments(values: Sequence[float]) -> tuple[float, float, Fraction | None, Fraction | None]:
    """(mean, sd, exact mean, exact variance); the exact pair is None when the float moments hold.

    Same rule as statistical_protocol._mean_sd_df, expression for expression
    (squares as (v - mean) * (v - mean): float ``** 2`` goes through the C
    library pow, which can differ from the correctly rounded product in the
    last bit). A non-finite value, or a sample whose mean or variance is
    not a finite float, is refused with ConfigurationError, as in that
    function. An exactly constant sample has mean ``values[0]`` and spread
    0. Otherwise the two-pass float moments are kept when (sum(x) - n *
    mean)^2 / n, the excess of the sum of squares about the float mean
    over the one about the exact mean, is below the rounding of the float
    sum of squares; when it is not (a sample a few ulps wide), the mean
    and variance are exact Fractions of the float values. The one step of
    that function not repeated here is its ``_require_numeric_sequence``
    type check; the adapter's inputs are already floats taken from the
    record, so it has no effect on any value.
    """

    n = len(values)
    if n < 2:
        raise ConfigurationError("a t procedure needs at least 2 values.")
    if any(not math.isfinite(v) for v in values):
        raise ConfigurationError("values must be finite.")
    first = values[0]
    if all(v == first for v in values):
        # Exactly constant: mean ``first`` and spread 0, as in
        # statistical_protocol._mean_sd_df; fsum / n can be one ulp off.
        return first, 0.0, None, None
    try:
        mean = math.fsum(values) / n
        squares = math.fsum((v - mean) * (v - mean) for v in values)
    except OverflowError as exc:
        raise ConfigurationError("values are too large for a finite mean and variance.") from exc
    if not (math.isfinite(mean) and math.isfinite(squares / (n - 1))):
        raise ConfigurationError("values are too large for a finite mean and variance.")
    exact = [Fraction(v) for v in values]
    total = sum(exact, Fraction(0))
    residual = total - n * Fraction(mean)
    if squares > 0.0 and float(Fraction(squares) - residual * residual / n) == squares:
        return mean, math.sqrt(squares / (n - 1)), None, None
    exact_mean = total / n
    exact_var = sum(((v - exact_mean) * (v - exact_mean) for v in exact), Fraction(0)) / (n - 1)
    return float(exact_mean), _sqrt_of_fraction(exact_var), exact_mean, exact_var


def _mean_sd(values: Sequence[float]) -> tuple[float, float]:
    mean, sd, _exact_mean, _exact_var = _moments(values)
    return mean, sd


def _end(mean: float, exact_mean: Fraction | None, offset: float, bounds: Sequence[float]) -> float:
    """Interval end mean + offset, as statistical_protocol._shifted.

    With exact moments the exact end is rounded toward the mean, so a strict
    comparison with any float bound equals the comparison with the exact
    end (the two ends cross when the exact interval holds no float). With
    float moments the nearest float is kept unless it lands on one of
    ``bounds`` while the unrounded end lies inside; then it is the adjacent
    float on the inside.
    """

    end = (Fraction(mean) if exact_mean is None else exact_mean) + Fraction(offset)
    rounded = mean + offset if exact_mean is None else float(end)
    if exact_mean is None and rounded not in bounds:
        return rounded
    if offset < 0.0 and Fraction(rounded) < end:
        return math.nextafter(rounded, math.inf)
    if offset > 0.0 and Fraction(rounded) > end:
        return math.nextafter(rounded, -math.inf)
    return rounded


def _t_interval(values: Sequence[float], level: float, bounds: Sequence[float] = ()) -> Interval:
    """Student t interval for the E2 to E4 calls; ``bounds`` are the points its ends are compared with strictly.

    The quantile is power.t_ppf, the one paired with power.t_cdf in those
    calls. E1 does not use this function: its intervals are the gate's own
    (one_sample_tost's ci_low / ci_high and one_sample_t_interval), see _e1.
    """

    from codontrace.claimgate.power import t_ppf

    mean, sd, exact_mean, _exact_var = _moments(values)
    q = t_ppf(0.5 + level / 2.0, len(values) - 1)
    half = q * sd / math.sqrt(len(values))
    return Interval(_end(mean, exact_mean, -half, bounds), _end(mean, exact_mean, half, bounds))


@dataclass(frozen=True)
class _Paired:
    """A paired contrast (first minus second) over the seeds of the block."""

    deltas: tuple[float, ...]
    bootstrap_seed: int
    resamples: int

    @property
    def estimate(self) -> float:
        # The centre of ci(): equal to fsum / n unless the sample is constant
        # or only a few ulps wide.
        return _mean_sd(self.deltas)[0]

    def p_two_sided(self) -> float:
        from codontrace.claimgate.power import t_cdf

        n = len(self.deltas)
        mean, sd, exact_mean, exact_var = _moments(self.deltas)
        if exact_mean is not None and exact_var is not None:
            # t rounded once from the exact mean and exact var / n.
            t = math.copysign(_sqrt_of_fraction(exact_mean * exact_mean * n / exact_var), exact_mean)
        elif sd == 0.0:
            return 1.0 if mean == 0.0 else 0.0
        else:
            t = mean / (sd / math.sqrt(n))
        return min(1.0, 2.0 * t_cdf(-abs(t), n - 1))

    def ci(self, level: float) -> Interval:
        return _t_interval(self.deltas, level)

    def bca(self, level: float) -> Interval:
        from codontrace.genesis.statistical_protocol import bootstrap_ci_paired

        lo, hi = bootstrap_ci_paired(
            self.deltas, method="bca", resamples=self.resamples, seed=self.bootstrap_seed, confidence=level
        )
        return Interval(lo, hi)


def _ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for t in range(i, j + 1):
            ranks[order[t]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


def _spearman_greater(x: Sequence[float], y: Sequence[float]) -> tuple[float, float]:
    """Spearman rho (average ranks) and its one-sided p for rho > 0 (t approximation, n - 2 df)."""

    from codontrace.claimgate.power import t_cdf

    rx, ry = _ranks(x), _ranks(y)
    mx, my = math.fsum(rx) / len(rx), math.fsum(ry) / len(ry)
    sxy = math.fsum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    sxx = math.fsum((a - mx) * (a - mx) for a in rx)
    syy = math.fsum((b - my) * (b - my) for b in ry)
    if sxx == 0.0 or syy == 0.0:
        return 0.0, 1.0
    rho = sxy / math.sqrt(sxx * syy)
    df = len(x) - 2
    if rho >= 1.0:
        return 1.0, 0.0
    if rho <= -1.0:
        return -1.0, 1.0
    t = rho * math.sqrt(df / (1.0 - rho * rho))
    return rho, t_cdf(-t, df)


def _firth_logit_slope(counts: Sequence[int], n: int, fit: Mapping[str, Any]) -> float:
    """Bias-reduced binomial logit fit of counts on generation 0..T; returns the slope.

    Maximises the log likelihood plus half the log determinant of the Fisher
    information, by Newton steps on the modified score with the Fisher
    information as the step matrix (gate_e1.fit in the prereg constants).
    """

    tol, max_iter = float(fit["tol"]), int(fit["max_iter"])
    b0, b1 = (float(v) for v in fit["start"])
    xs = [float(t) for t in range(len(counts))]
    for _ in range(max_iter):
        eta = [b0 + b1 * x for x in xs]
        if not all(math.isfinite(v) for v in eta):
            raise ConfigurationError("E1 fit: non-finite linear predictor.")
        ps = [1.0 / (1.0 + math.exp(-v)) if v >= 0 else math.exp(v) / (1.0 + math.exp(v)) for v in eta]
        ws = [n * p * (1.0 - p) for p in ps]
        i00 = math.fsum(ws)
        i01 = math.fsum(w * x for w, x in zip(ws, xs, strict=True))
        i11 = math.fsum(w * x * x for w, x in zip(ws, xs, strict=True))
        det = i00 * i11 - i01 * i01
        if det <= 0.0:
            raise ConfigurationError("E1 fit: singular information matrix.")
        v00, v01, v11 = i11 / det, -i01 / det, i00 / det
        u0 = u1 = 0.0
        for k, p, w, x in zip(counts, ps, ws, xs, strict=True):
            hat = w * (v00 + 2.0 * v01 * x + v11 * x * x)
            r = (k - n * p) + hat * (0.5 - p)
            u0 += r
            u1 += r * x
        s0, s1 = v00 * u0 + v01 * u1, v01 * u0 + v11 * u1
        b0, b1 = b0 + s0, b1 + s1
        if max(abs(s0), abs(s1)) < tol:
            return b1
    raise ConfigurationError("E1 fit did not converge.")


# ---------------------------------------------------------------- decisions


@dataclass(frozen=True)
class _TestCall:
    significant: bool
    direction: int
    agree: bool


def _call(t_rejects: bool, estimate: float, bca: Interval) -> _TestCall:
    """Significant only when the t test and the BCa interval both reject in the same direction."""

    t_dir = (1 if estimate > 0 else -1 if estimate < 0 else 0) if t_rejects else 0
    b_dir = bca.side(0.0)
    if t_dir == 0 and b_dir == 0:
        return _TestCall(False, 0, True)
    if t_dir == b_dir:
        return _TestCall(True, t_dir, True)
    return _TestCall(False, 0, False)


def _holm_calls(e2: Mapping[str, _Paired], k: Mapping[str, Any]) -> dict[str, _TestCall]:
    """Holm step-down over the four E2 tests; the BCa level follows each test's step."""

    mult = k["multiplicity"]
    family = list(mult["primary_family"])
    if sorted(family) != sorted(_E2_TESTS):
        raise ConfigurationError("E2 family in the prereg does not match the verdict code.")
    alpha = float(mult["family_alpha"])
    levels = [float(x) for x in k["e2"]["bootstrap"]["ci_level_by_holm_step"]]
    p = {name: e2[name].p_two_sided() for name in family}
    order = sorted(family, key=lambda name: (p[name], name))
    calls: dict[str, _TestCall] = {}
    still_rejecting = True
    m = len(order)
    for step, name in enumerate(order):
        t_rejects = still_rejecting and p[name] < alpha / (m - step)
        if not t_rejects:
            still_rejecting = False
        calls[name] = _call(t_rejects, e2[name].estimate, e2[name].bca(levels[step]))
    return calls


def _one_sided_lower_call(c: _Paired, alpha: float, level: float) -> _TestCall:
    """Condition (c): one-sided t that the contrast is below 0, with the 95% BCa check."""

    p2 = c.p_two_sided()
    p_lower = p2 / 2.0 if c.estimate < 0 else 1.0 - p2 / 2.0
    return _call(p_lower < alpha, c.estimate, c.bca(level))


def _ruled_out(c: _Paired, margin: float, effect_sign: int, eq_level: float, opp_level: float) -> bool:
    """Equivalence (interval strictly inside +-margin) or an interval opposite the effect."""

    if c.ci(eq_level).inside(-margin, margin):
        return True
    return effect_sign != 0 and c.ci(opp_level).side(0.0) == -effect_sign


@dataclass(frozen=True)
class Jr5Verdict:
    """The verdict. ``conditions`` holds (a) to (e) as decided here."""

    outcome: str
    red_queen_proved: bool
    conditions: Mapping[str, bool]
    evidence_digest: str
    prereg_record_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "outcome": self.outcome,
            CLAIM: self.red_queen_proved,
            "conditions": {key: bool(self.conditions[key]) for key in _CONDITION_KEYS},
            "evidence_digest": self.evidence_digest,
            "prereg_record_digest": self.prereg_record_digest,
        }


class _Values:
    """Per-seed values read from the run records, keyed by cell and host N."""

    def __init__(self, ev: Jr5Evidence) -> None:
        self._by: dict[tuple[str, Cell, int], dict[int, RunRecord]] = {}
        for r in ev.runs:
            exp, cell, n, seed = r.key
            self._by.setdefault((exp, cell, n), {})[seed] = r

    def runs(self, exp: str, n: int, **levels: Any) -> dict[int, RunRecord]:
        return self._by[(exp, _cell(**levels), n)]

    def number(
        self, exp: str, n: int, field: str, lo: float | None = None, hi: float | None = None, **levels: Any
    ) -> dict[int, float]:
        out: dict[int, float] = {}
        for seed, r in self.runs(exp, n, **levels).items():
            v = _finite(r.data.get(field), f"run {r.run_id} data.{field}")
            if (lo is not None and v < lo) or (hi is not None and v > hi):
                raise ConfigurationError(f"run {r.run_id} data.{field} is out of range.")
            out[seed] = v
        return out


def _paired(a: Mapping[int, float], b: Mapping[int, float], boot: Mapping[str, Any]) -> _Paired:
    seeds = sorted(a)
    if sorted(b) != seeds:
        raise ConfigurationError("paired arms do not share the seed block.")
    return _Paired(tuple(a[s] - b[s] for s in seeds), int(boot["seed"]), int(boot["resamples"]))


def _log_bounds(g: Mapping[str, Any], ratio: Any) -> tuple[float, float]:
    """Log of the registered ratio bounds for ``ratio``, as written in the constants file.

    The gate (jr5_e1_gate.E1GateSpec.ratio_bounds) takes log of the same file
    numbers, so both copies test against identical floats.
    """

    lo, hi = (math.log(float(x)) for x in g["equivalence_bounds"][str(ratio)])
    return lo, hi


def _e1(values: _Values, k: Mapping[str, Any]) -> tuple[bool, bool, list[dict[str, Any]]]:
    """Return (every gated N = 200 cell passes the TOST and the null check, any E1 cell breaches the cap)."""

    g = k["gate_e1"]
    cap = float(g["exclusion_cap_fraction"])
    early = int(g["early_fixation_generation"])
    log_null = math.log(float(g["must_exclude"]))
    gated_pass = True
    breach = False
    cells = []
    for ratio in g["sex_ratios"]:
        gens = int(g["generations"][str(ratio)])
        lo, hi = _log_bounds(g, ratio)
        for n in g["host_n_reported"]:
            n = int(n)
            log_w: list[float] = []
            excluded_seeds = []
            fixed_seeds = []
            lost_seeds = []
            runs = values.runs("e1", n, sex_ratio=float(ratio))
            for seed in sorted(runs):
                r = runs[seed]
                counts = _seq(r.data.get("uniparental_counts"), f"run {r.run_id} uniparental_counts")
                if len(counts) != gens + 1:
                    raise ConfigurationError(f"run {r.run_id}: E1 needs counts for generations 0 to {gens}.")
                cs = [_int(c, f"run {r.run_id} count") for c in counts]
                if any(c < 0 or c > n for c in cs):
                    raise ConfigurationError(f"run {r.run_id}: counts must lie in [0, {n}].")
                fixed = next((t for t, c in enumerate(cs) if c == n), None)
                if fixed is not None:
                    fixed_seeds.append(seed)
                if 0 in cs:
                    lost_seeds.append(seed)
                if fixed is not None and 0 in cs:
                    raise ConfigurationError(f"run {r.run_id}: a population cannot fix and be lost.")
                if fixed is not None and fixed < early:
                    excluded_seeds.append(seed)
                    continue
                log_w.append(_firth_logit_slope(cs, n, g["fit"]))
            exceeded = len(excluded_seeds) > cap * len(runs)
            breach = breach or exceeded
            ci90 = ci95 = tost = None
            if len(log_w) >= 2:
                # Both intervals come from the gate's functions, so every
                # float in the cell is the gate's: ci90 is the TOST record's
                # (1 - 2 alpha) interval (half-width q * se, se = sd /
                # sqrt(n)), ci95 is one_sample_t_interval at the exclusion
                # level. Recomputing them here (q * sd / sqrt(n), or a
                # different square) can differ by an ulp and flip the sign
                # of an end that sits at the null.
                tost = _tost_record(log_w, lo, hi, float(g["alpha"]))
                ci90 = Interval(float(tost["ci_low"]), float(tost["ci_high"]))
                ci95 = _gate_t_interval(log_w, float(g["must_exclude_ci_level"]))
            # The E1 decision is the gate's: both one-sided p-values below
            # alpha (statistical_protocol.one_sample_tost, the student_t_sf
            # rule), not this interval inside the bounds. The two rules agree
            # mathematically but not in floats: a quantile and a tail
            # threshold each sit tens to hundreds of ulps from the exact t
            # (see _check_e1_tost_consistency), so a separate interval rule
            # could refuse a record the gate wrote correctly or follow a
            # different decision. ci90 is report-only (ratio_ci).
            equivalent = tost is not None and tost["equivalent"] is True
            # campaigns.jr5_e1_gate.E1CellResult.excludes_null, verbatim.
            excludes = ci95 is not None and (ci95.lo > log_null or ci95.hi < log_null)
            passed = equivalent and excludes and not exceeded
            gated = n == int(g["host_n_gate"])
            if gated:
                gated_pass = gated_pass and passed
            cells.append(
                {
                    "sex_ratio": float(ratio),
                    "host_n": n,
                    "gated": gated,
                    "n_total": len(runs),
                    "n_used": len(log_w),
                    "seeds": sorted(runs),
                    "excluded_seeds": excluded_seeds,
                    "fixed_seeds": fixed_seeds,
                    "lost_seeds": lost_seeds,
                    "exclusion_cap_exceeded": exceeded,
                    "log_bounds": [lo, hi],
                    "ratio_bounds": list(g["equivalence_bounds"][str(ratio)]),
                    "ratio_ci": None if ci90 is None else [_ratio_end(ci90.lo), _ratio_end(ci90.hi)],
                    "ratio_ci95": None if ci95 is None else [_ratio_end(ci95.lo), _ratio_end(ci95.hi)],
                    "exclusion_interval_log": None if ci95 is None else [ci95.lo, ci95.hi],
                    "equivalent": equivalent,
                    "excludes_null": excludes,
                    "passed": passed,
                    "tost": tost,
                }
            )
    return gated_pass, breach, cells


def _ratio_end(log_value: float) -> float:
    """A ratio-scale report end: statistical_protocol.ratio_scale_end, as in the gate.

    An end above about 709.78 on the log scale is refused with
    ConfigurationError in both copies, with the same message.
    """

    from codontrace.genesis.statistical_protocol import ratio_scale_end

    return ratio_scale_end(log_value)


def _gate_t_interval(values: Sequence[float], level: float) -> Interval:
    """The gate's exclusion interval: statistical_protocol.one_sample_t_interval."""

    from codontrace.genesis.statistical_protocol import one_sample_t_interval

    low, high = one_sample_t_interval(values, level)
    return Interval(low, high)


def _tost_record(values: Sequence[float], lo: float, hi: float, alpha: float) -> dict[str, Any]:
    """Same record as ``OneSampleTOSTResult.to_record``, including zero-spread t encoding."""

    from codontrace.genesis.statistical_protocol import one_sample_tost

    return one_sample_tost(values, lo, hi, alpha=alpha).to_record()


def _same_analysis(actual: Any, expected: Any) -> bool:
    """Exact provenance and decisions; tolerate only floating evaluation roundoff."""
    if isinstance(expected, dict):
        return isinstance(actual, Mapping) and set(actual) == set(expected) and all(
            _same_analysis(actual[key], value) for key, value in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(
            _same_analysis(a, e) for a, e in zip(actual, expected, strict=True))
    if isinstance(expected, float):
        return not isinstance(actual, bool) and isinstance(actual, (int, float)) and math.isclose(
            actual, expected, rel_tol=1e-9, abs_tol=1e-11)
    return type(actual) is type(expected) and actual == expected


def _check_e1_tost_consistency(cell: Mapping[str, Any], what: str) -> None:
    """Refuse a cell whose decisions do not follow from its own TOST record.

    The gate (campaigns.jr5_e1_gate.E1CellResult) defines ``equivalent`` as
    "a TOST was run and it rejected both one-sided nulls" and ``passed`` as
    ``equivalent and excludes_null and not exclusion_cap_exceeded``. A cell
    that says otherwise was not written by the gate, whatever its digest, so
    it is refused before it is compared with the recomputation.

    The gate's p-rule is the registered rule, not an exact one: the smallest
    float t with student_t_sf(t, df) < 0.05 is 102 ulp below (df 38) to 73
    ulp above (df 39) the exact 0.95 quantile at the E1 dfs 31 to 39
    (60-digit reference). That leaves a band |dt| * se wide in the mean,
    about 2 to 3 ulp of a mean near log 1.8 at se 0.012, where the gate's
    decision differs from the exact one. Both copies take the gate's
    decision there, so they never disagree with each other; the band is an
    accuracy limit of student_t_sf, documented in statistical_protocol.
    """

    tost = cell.get("tost")
    equivalent = isinstance(tost, Mapping) and tost.get("equivalent") is True
    if tost is not None and not (isinstance(tost, Mapping) and isinstance(tost.get("equivalent"), bool)):
        raise ConfigurationError(f"{what} has a TOST record without a boolean decision.")
    if cell.get("equivalent") is not equivalent:
        raise ConfigurationError(f"{what}: equivalent does not follow its TOST record.")
    excludes, capped = cell.get("excludes_null"), cell.get("exclusion_cap_exceeded")
    if not (isinstance(excludes, bool) and isinstance(capped, bool)):
        raise ConfigurationError(f"{what} needs boolean excludes_null and exclusion_cap_exceeded.")
    if cell.get("passed") is not (equivalent and excludes and not capped):
        raise ConfigurationError(f"{what}: passed does not follow equivalent, excludes_null and the cap.")


def _check_e1_gate_record(rec: Mapping[str, Any], gated_pass: bool, instrument_failure: bool,
                          cells: list[dict[str, Any]], k: Mapping[str, Any]) -> None:
    """Verify the complete v3 provenance and recomputed per-cell record."""
    _check_keys(rec, {"schema", "constants_sha256", "prereg_manifest_digest", "spec", "cells",
                      "passed", "instrument_failure", "digest"}, "E1 gate record")
    if rec["schema"] != "jr5_e1_gate_v3":
        raise ConfigurationError("E1 gate record must use schema jr5_e1_gate_v3.")
    if rec["constants_sha256"] != PREREG_CONSTANTS_SHA256:
        raise ConfigurationError("E1 gate record has a missing or wrong constants_sha256.")
    if rec["prereg_manifest_digest"] != PREREG_RECORD_DIGEST:
        raise ConfigurationError("E1 gate record has the wrong prereg manifest digest.")
    g = k["gate_e1"]
    spec_keys = ("test", "alpha", "ci_level", "relative_margin", "must_exclude", "must_exclude_ci_level",
                 "exclusion_cap_fraction", "early_fixation_generation", "host_n_gate", "populations_per_cell",
                 "sex_ratios", "host_n_reported", "seed_split")
    expected_spec = {key: g[key] for key in spec_keys}
    expected_spec.update(constants_sha256=PREREG_CONSTANTS_SHA256, prereg_manifest_digest=PREREG_RECORD_DIGEST)
    if not _same_analysis(rec["spec"], expected_spec) or dict(rec["spec"]) != expected_spec:
        raise ConfigurationError("E1 gate spec does not match the trusted prereg settings.")
    body = {key: v for key, v in rec.items() if key != "digest"}
    if rec["digest"] != canonical_digest(body):
        raise ConfigurationError("E1 gate record digest does not match its body.")
    actual_cells = _seq(rec["cells"], "E1 gate cells")
    keyed = {}
    for cell in actual_cells:
        c = dict(_mapping(cell, "E1 gate cell"))
        for name in ("excluded_seeds", "fixed_seeds", "lost_seeds"):
            if name in c:
                c[name] = sorted(_int(seed, f"E1 {name}") for seed in _seq(c[name], f"E1 {name}"))
        key = (_finite(c.get("sex_ratio"), "E1 sex ratio"), _int(c.get("host_n"), "E1 host N"))
        _check_e1_tost_consistency(c, f"E1 gate cell m={key[0]}, N={key[1]}")
        if key in keyed:
            raise ConfigurationError("E1 gate cells must be unique.")
        keyed[key] = c
    expected = {(c["sex_ratio"], c["host_n"]): c for c in cells}
    if not _same_analysis(keyed, expected):
        raise ConfigurationError("E1 gate cells disagree with the registered seeds or raw analysis.")
    if rec["passed"] is not gated_pass or rec["instrument_failure"] is not instrument_failure:
        raise ConfigurationError("E1 gate record disagrees with the E1 fit recomputed from the raw records.")


def evaluate_jr5_verdict(evidence: Jr5Evidence | Mapping[str, Any]) -> Jr5Verdict:
    """Decide the JR5 typed outcome and the ``red_queen_proved`` flag from raw records."""

    ev = Jr5Evidence.from_dict(evidence.to_dict() if isinstance(evidence, Jr5Evidence) else evidence)
    k = jr5_constants()
    names = dict(zip(("rq", "load", "div", "none", "inconclusive", "fail"), k["typed_outcomes"], strict=True))
    vals = _Values(ev)
    boot = k["e2"]["bootstrap"]
    big, small = (int(n) for n in k["e2"]["host_n"])

    # (a) cost gate from the raw E1 counts; the cap applies to every E1 cell.
    gated_pass, breach, cells = _e1(vals, k)
    cond_a = gated_pass and not breach
    _check_e1_gate_record(ev.e1_gate_record, gated_pass, not cond_a, cells, k)

    # (e) every grid run replays, and every sealed lock replays to its pinned digest.
    max_res = float(k["validity"]["atp_ledger_max_residual"])
    cond_e = all(r.passes_replay(max_res) for r in ev.runs) and all(
        ev.sealed_locks[name] == digest for name, digest in SEALED_LOCK_DIGESTS.items()
    )

    def freq(exp: str, n: int, **levels: Any) -> dict[int, float]:
        return vals.number(exp, n, "terminal_uniparental_frequency", 0.0, 1.0, **levels)

    def e2(arm: str, n: int) -> dict[int, float]:
        return freq("e2", n, mating=_E2_MATING, parasite=arm)

    # (b) Holm over E2: copassaged minus fixed, by host N and virulence.
    e2_contrasts = {
        f"e2_N{n}_{v}": _paired(e2(f"copassaged_{v}", n), e2(f"fixed_{v}", n), boot)
        for n in (big, small)
        for v in ("high", "low")
    }
    calls = _holm_calls(e2_contrasts, k)
    high = [calls[name] for name in _E2_HIGH]
    cond_b = all(c.significant and c.direction < 0 for c in high)
    e2_any = any(c.significant for c in calls.values())

    # (c) copassaged below fixed and below frozen replay, N = 200 high.
    c_alpha = float(k["multiplicity"]["family_alpha"]) / 2.0
    c_level = float(boot["condition_c_ci_level"])
    co_fixed = e2_contrasts[f"e2_N{big}_high"]
    co_frozen = _paired(e2("copassaged_high", big), e2("frozen_replay_high", big), boot)
    c_fixed = _one_sided_lower_call(co_fixed, c_alpha, c_level)
    c_frozen = _one_sided_lower_call(co_frozen, c_alpha, c_level)
    cond_c = all(c.significant and c.direction < 0 for c in (c_fixed, c_frozen))

    # (d) alternatives; the effect side is the observed E2 N200 high sign.
    d = k["condition_d"]
    eq_level, opp_level = float(d["equivalence_ci_level"]), float(d["opposite_sign_ci_level"])
    d_n = int(d["host_n"])
    effect_sign = high[0].direction
    mus = [float(mu) for mu in k["alternative_arms"]["mutation_load"]["host_mutation_grid"]]
    load_diffs: dict[float, _Paired] = {}
    for mu in mus:
        out = vals.number("mutation_load", d_n, "log_terminal_fitness", mutation=mu, mating="obligate_outcross")
        self_ = vals.number("mutation_load", d_n, "log_terminal_fitness", mutation=mu, mating="obligate_self")
        load_diffs[mu] = _paired(out, self_, boot)
    load_at = load_diffs[max(mus)]
    load_out = _ruled_out(load_at, float(d["margin_log_fitness_ratio"]), 1, eq_level, opp_level)
    freq_margin = float(d["margin_frequency"])
    diversity = _paired(e2("frozen_replay_high", d_n), e2("fixed_high", d_n), boot)
    tax = _paired(freq("uniform_tax", d_n, virulence="high"), e2("fixed_high", d_n), boot)
    windows: list[Interval] = []
    window_ok: list[bool] = []
    co_runs = vals.runs("e2", d_n, mating=_E2_MATING, parasite="copassaged_high")
    for name, sign in sorted(E4_WINDOW_SIGNS.items()):
        per_seed = []
        for seed in sorted(co_runs):
            r = co_runs[seed]
            if not _same_analysis(r.data.get("e4_window"), list(E4_WINDOW_GENERATIONS)):
                raise ConfigurationError(f"run {r.run_id}: E4 must use the registered primary window.")
            e4 = _check_keys(r.data.get("e4"), set(E4_WINDOW_SIGNS), f"run {r.run_id} e4")
            per_seed.append(_finite(e4[name], f"run {r.run_id} e4.{name}"))
        iv = _t_interval(per_seed, opp_level)
        windows.append(iv)
        window_ok.append(iv.side(0.0) == sign)
    windows_ok = any(window_ok)
    windows_any_excl = any(iv.side(0.0) != 0 for iv in windows)
    div_out = _ruled_out(diversity, freq_margin, effect_sign, eq_level, opp_level) and windows_ok
    tax_out = _ruled_out(tax, freq_margin, effect_sign, eq_level, opp_level)
    cond_d = load_out and div_out and tax_out

    conditions = {"a": cond_a, "b": cond_b, "c": cond_c, "d": cond_d, "e": cond_e}

    # Typed outcome, in the prereg order (PREREG section 2).
    if not cond_a or not cond_e:
        outcome = names["fail"]
    elif not all(c.agree for c in (*(calls[n] for n in _E2_TESTS), c_fixed, c_frozen)):
        outcome = names["inconclusive"]
    elif cond_b and tax_out and c_frozen.significant and c_frozen.direction < 0 and windows_any_excl:
        outcome = names["rq"]
    elif cond_b and (co_frozen.ci(eq_level).inside(-freq_margin, freq_margin) or not windows_any_excl):
        outcome = names["div"]
    elif not e2_any and _load_trend(load_at, load_diffs, mus, k, opp_level):
        outcome = names["load"]
    else:
        outcome = names["none"]

    proved = all(conditions.values()) and outcome == names["rq"]
    return Jr5Verdict(outcome, proved, conditions, ev.digest(), PREREG_RECORD_DIGEST)


def _load_trend(
    load_at: _Paired, diffs: Mapping[float, _Paired], mus: Sequence[float], k: Mapping[str, Any], level: float
) -> bool:
    """load_consistent: 95% interval above 0 at the top mutation rate and a rising Spearman trend.

    PREREG section 2 fixes the trend test one-sided at 0.05, which is the
    family alpha of the constants; it is read from there.
    """

    xs = [mu for mu in mus for _ in diffs[mu].deltas]
    ys = [v for mu in mus for v in diffs[mu].deltas]
    rho, p = _spearman_greater(xs, ys)
    alpha = float(k["multiplicity"]["family_alpha"])
    return load_at.ci(level).side(0.0) > 0 and rho > 0 and p < alpha


# ---------------------------------------------------------------- claim path


def verify_jr5_verdict(record: Mapping[str, Any], evidence: Jr5Evidence | Mapping[str, Any]) -> Jr5Verdict:
    """Recompute the verdict from ``evidence`` and require ``record`` to equal it."""

    if not isinstance(record, Mapping):
        raise ConfigurationError("JR5 verdict record must be a mapping.")
    fresh = evaluate_jr5_verdict(evidence)
    if dict(record) != fresh.to_dict():
        raise ConfigurationError("JR5 verdict record does not match its evidence.")
    return fresh


def assert_jr5_red_queen_claim_allowed(record: Mapping[str, Any], evidence: Jr5Evidence | Mapping[str, Any]) -> str:
    """Allow ``red_queen_proved`` only for a verified JR5 verdict with (a) to (e) true."""

    verdict = verify_jr5_verdict(record, evidence)
    if not verdict.red_queen_proved:
        failed = [key for key in _CONDITION_KEYS if not verdict.conditions[key]]
        raise ConfigurationError(f"{CLAIM!r} is not supported by the JR5 verdict ({verdict.outcome}; failed {failed}).")
    return CLAIM


def jr5_bundle_fields(evidence: Jr5Evidence | Mapping[str, Any]) -> dict[str, Any]:
    """Project the addressed run set into the only bundle body eligible for the exemption.

    Arm names address their complete per-seed records; vectors and displayed
    comparisons are reconstructed, not supplied summary statistics. Displayed
    intervals are unadjusted 95% paired intervals; the verdict alone applies
    the registered step-down and resampling decisions.
    """
    ev = Jr5Evidence.from_dict(evidence.to_dict() if isinstance(evidence, Jr5Evidence) else evidence)
    k = jr5_constants()
    return _bundle_fields(ev, k)


def _bundle_fields(ev: Jr5Evidence, k: Mapping[str, Any]) -> dict[str, Any]:
    grouped: dict[tuple[str, Cell, int], list[RunRecord]] = {}
    for run in ev.runs:
        grouped.setdefault(run.key[:3], []).append(run)
    arms = []
    names = {}
    vectors: dict[str, list[float]] = {}
    for key in sorted(grouped, key=repr):
        runs = sorted(grouped[key], key=lambda r: r.key[3])
        name = "jr5-arm:" + canonical_digest([r.sha256 for r in runs])
        names[key] = name
        exp, cell, _n = key
        levels = dict(cell)
        role = "channel_off" if exp == "uniform_tax" else "negative_control" if str(levels.get("parasite", "")).startswith("fixed") else "treatment"
        arms.append({"name": name, "role": role, "n": len(runs)})
        if exp == "e2":
            vectors[name] = [_finite(r.data["terminal_uniparental_frequency"], "bundle frequency") for r in runs]
    values = _Values(ev)
    boot = k["e2"]["bootstrap"]
    comparisons = []
    for n in k["e2"]["host_n"]:
        for virulence in ("high", "low"):
            a_cell = _cell(mating=_E2_MATING, parasite=f"copassaged_{virulence}")
            b_cell = _cell(mating=_E2_MATING, parasite=f"fixed_{virulence}")
            a = values.number("e2", n, "terminal_uniparental_frequency", mating=_E2_MATING, parasite=f"copassaged_{virulence}")
            b = values.number("e2", n, "terminal_uniparental_frequency", mating=_E2_MATING, parasite=f"fixed_{virulence}")
            paired = _paired(a, b, boot)
            interval = paired.ci(0.95)
            comparisons.append({"a": names[("e2", a_cell, n)], "b": names[("e2", b_cell, n)],
                                "effect_size": paired.estimate, "ci_low": interval.lo, "ci_high": interval.hi,
                                "p": paired.p_two_sided(), "test": "paired_t_two_sided", "correction": "none"})
    ordered_runs = sorted(ev.runs, key=lambda r: r.run_id)
    return {
        "config_digest": canonical_digest({"prereg": PREREG_RECORD_DIGEST, "runs": [r.sha256 for r in ordered_runs]}),
        "seeds": list(ev.seeds()), "preregistration_digest": PREREG_RECORD_DIGEST,
        "arms": arms, "outcomes": [{"metric": "terminal_uniparental_frequency", "values_by_arm": vectors}],
        "comparisons": comparisons,
        "replay": {"verified": all(r.passes_replay(float(k["validity"]["atp_ledger_max_residual"])) for r in ev.runs),
                   "digests": [r.replay["replayed_digest"] for r in ordered_runs]},
        "artifacts": [{"path": "jr5_evidence.json", "sha256": ev.digest().split(":", 1)[1]}]
                     + [{"path": f"jr5/runs/{r.run_id}.json", "sha256": r.sha256} for r in ordered_runs],
    }


def red_queen_exemption_holds(bundle: Any) -> bool:
    """The auditor rechecks the verdict and the complete run-addressed bundle projection."""
    extra = getattr(bundle, "extra", None) or {}
    record, evidence = extra.get("jr5_verdict"), extra.get("jr5_evidence")
    if not isinstance(record, Mapping) or not isinstance(evidence, Mapping):
        return False
    try:
        ev = Jr5Evidence.from_dict(evidence)
        assert_jr5_red_queen_claim_allowed(record, ev)
        expected = _bundle_fields(ev, jr5_constants())
        actual = bundle.to_dict()
        return all(actual.get(key) == value for key, value in expected.items())
    except (ConfigurationError, OSError, KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
        return False


# Register public digest fields from this layer, without an engine dependency
# on any campaign-specific class name. Replay body hashes are checked within
# each addressed run envelope rather than separate summary dataclasses.
def _register_digest_contracts() -> None:
    from codontrace.genesis.replay_integrity import register_noncritical_digest_class

    for cls in (Jr5Evidence, Jr5Verdict):
        register_noncritical_digest_class(cls)


_register_digest_contracts()
