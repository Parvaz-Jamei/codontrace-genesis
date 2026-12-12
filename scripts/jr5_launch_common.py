"""Shared pieces of the JR5 run launchers (realised-w pilot and main run).

The launchers are wrappers. They never compute, read or print an estimand.
They check the checkout, start the official runner as a child process, watch
the runner's own progress log and write a separate live status log that is
safe to read during a blind run.

Live log contract (what any reader may see while a run is going):
- timestamp, event name, done/total, current seed, failure count, invariant
  names, elapsed, ETA and ``since_last_event`` (seconds since the runner last
  wrote an official progress event);
- on a failure: ``FAILED reason=<kind>`` with at most the invariant name and
  the generation, or the exception class. Never the error message, never a
  traceback, never a count. The full text goes to the private failure log
  beside the runner output, which is not read during a blind run.

Liveness: the heartbeat carries ``since_last_event``, which comes from the
runner's official log, not from the wrapper's own clock. When no official
event arrives for ``stall_seconds`` the wrapper writes ``FAILED reason=stall``,
stops the runner and exits nonzero.
"""

from __future__ import annotations

import fcntl
import json
import math
import os
import re
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import IO, Any
from zoneinfo import ZoneInfo

AMMAN = ZoneInfo("Asia/Amman")
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
INVARIANT_FAILURE = re.compile(r"invariant (\w+) broke at generation (-?\d+|None)")
EXCEPTION_CLASS = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*)(?::|$)")

# Official runner fields that never reach the live log. The live log copies
# only the event name and the fields named in LIVE_FIELDS, so this list is a
# second check, used by the tests and the self-test.
ESTIMAND_KEYS = frozenset(
    {
        "w",
        "log_w",
        "asexual",
        "census",
        "births",
        "mothers",
        "counts",
        "thinned",
        "converged",
        "fixed_generation",
        "lost_generation",
        "population_lost_generation",
        "ratio_ci90",
        "ratio_ci",
        "pilot_passed",
        "passed",
        "generations",
        "excluded",
        "cap_exceeded",
    }
)


def stamp() -> str:
    return datetime.now(AMMAN).strftime("%Y-%m-%d %H:%M:%S %z")


def format_duration(seconds: float | None) -> str:
    if seconds is None or not math.isfinite(seconds) or seconds < 0:
        return "n/a"
    total = int(round(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def sanitize_failure(error: object) -> str:
    """The live-log form of a runner failure: invariant name and generation, or the exception class.

    The runner's message in an unblinded run can carry counts (census,
    births, per-type counts). Only the invariant name and the generation
    number are kept from an invariant failure; any other message is reduced
    to its exception class. The message itself is never returned.
    """

    text = str(error) if error is not None else ""
    found = INVARIANT_FAILURE.search(text)
    if found:
        return f"invariant={found.group(1)} generation={found.group(2)}"
    cls = EXCEPTION_CLASS.match(text.strip())
    if cls and cls.group(1)[:1].isupper():
        return f"error_class={cls.group(1)}"
    return "error_class=unknown"


def has_non_finite(value: object) -> bool:
    """True when any number nested anywhere in ``value`` is NaN or infinite (names no field)."""

    if isinstance(value, bool):
        return False
    if isinstance(value, float):
        return not math.isfinite(value)
    if isinstance(value, Mapping):
        return any(has_non_finite(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(has_non_finite(v) for v in value)
    return False


def parse_official_line(line: str) -> dict[str, Any] | None:
    """One official progress line as a dict; None for a malformed line.

    The runner writes JSON with ``allow_nan=False``; Python's reader still
    accepts NaN and Infinity, so ``has_non_finite`` is checked by the caller.
    """

    try:
        data = json.loads(line)
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("event"), str):
        return None
    return data


class LiveLog:
    """Append-only live status log; every line is fsynced."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, text: str) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(f"{stamp()} {text}\n")
            fh.flush()
            os.fsync(fh.fileno())


class PrivateLog:
    """Full failure text and tracebacks. Lives beside the runner output, never in the live log."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def write(self, text: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(f"{stamp()} {text}\n")


def require_full_sha(sha: str) -> str:
    if not FULL_SHA.match(sha or ""):
        raise RuntimeError("--sha must be a full 40-hex commit id.")
    return sha


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout


def check_checkout(root: Path, sha: str) -> str:
    """HEAD must equal the full ``sha`` and ``git status --porcelain`` must be empty.

    Ignored files are not listed by ``git status``; that is fine for source,
    which is never ignored in this repository.
    """

    require_full_sha(sha)
    dirty = git(root, "status", "--porcelain")
    if dirty.strip():
        raise RuntimeError(f"worktree {root} is dirty; refuse to run.")
    head = git(root, "rev-parse", "HEAD").strip()
    if head != sha:
        raise RuntimeError(f"HEAD {head} is not the required commit {sha}.")
    return head


def root_version(root: Path) -> str:
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    found = re.search(r'^version = "([^"]+)"', text, re.M)
    if not found:
        raise RuntimeError("no version in pyproject.toml")
    return found.group(1)


def build_distshim(root: Path, shim_base: Path) -> Path:
    """Metadata-only dist-info for the root's own version, so package_version() matches the source.

    A stale shim from another release (or an editable install pointing at
    another worktree) would report a wrong version; this one is rebuilt from
    the root's pyproject every launch.
    """

    version = root_version(root)
    shim = shim_base / f"distshim-{version}"
    info = shim / f"codontrace-{version}.dist-info"
    info.mkdir(parents=True, exist_ok=True)
    (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: codontrace\nVersion: {version}\n", encoding="utf-8")
    return shim


def runner_env(root: Path, shim: Path | None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update(TZ="Asia/Amman", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    parts = [str(root / "src")]
    if shim is not None:
        parts.append(str(shim))
    env["PYTHONPATH"] = ":".join(parts)
    return env


PROVENANCE_SCRIPT = r"""
import json, sys
import codontrace
from codontrace._version import package_version
print(json.dumps({"file": codontrace.__file__, "version": package_version()}))
"""


def check_provenance(root: Path, python: Path, env: Mapping[str, str]) -> dict[str, str]:
    """The child interpreter must import codontrace from ``<root>/src`` with the root's version."""

    result = subprocess.run(
        [str(python), "-c", PROVENANCE_SCRIPT], capture_output=True, text=True, env=dict(env), cwd=str(root)
    )
    if result.returncode != 0:
        raise RuntimeError(f"provenance check failed ({first_error_line_class(result.stderr)})")
    data = json.loads(result.stdout)
    src = (root / "src").resolve()
    imported = Path(data["file"]).resolve()
    if src not in imported.parents:
        raise RuntimeError(f"codontrace imported from {imported}, not from {src}.")
    if data["version"] != root_version(root):
        raise RuntimeError(f"package version {data['version']} is not the root's {root_version(root)}.")
    return {"file": str(imported), "version": str(data["version"])}


class LockBusy(RuntimeError):
    pass


def take_lock(path: Path, *, blocking: bool) -> IO[str]:
    """An exclusive flock on ``path``; non-blocking raises LockBusy when it is held elsewhere."""

    path.parent.mkdir(parents=True, exist_ok=True)
    fh = path.open("a+", encoding="utf-8")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
    except BlockingIOError as exc:
        fh.close()
        raise LockBusy(f"{path} is held by another process") from exc
    fh.seek(0)
    fh.truncate()
    fh.write(f"{os.getpid()}\n")
    fh.flush()
    return fh


def stop_child(proc: subprocess.Popen[bytes] | subprocess.Popen[str], grace: float = 10.0) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


@dataclass
class SignalGuard:
    """SIGTERM/SIGINT/SIGHUP stop every registered child and leave a FAILED line, then exit.

    Without it a default SIGTERM skips ``finally`` blocks: the child keeps
    running after the wrapper (and its locks) are gone.
    """

    live: LiveLog
    children: list[subprocess.Popen[bytes] | subprocess.Popen[str]] = field(default_factory=list)
    fired: int | None = None

    def install(self) -> None:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            if sig == signal.SIGHUP and signal.getsignal(signal.SIGHUP) is signal.SIG_IGN:
                # nohup (or an equivalent) already ignores HUP; do not override it.
                continue
            signal.signal(sig, self._handle)

    def _handle(self, signum: int, _frame: object) -> None:
        self.fired = signum
        for proc in list(self.children):
            stop_child(proc)
        self.live.write(f"FAILED reason=wrapper_signal signal={signal.Signals(signum).name}")
        sys.exit(128 + signum)


@dataclass
class WatchState:
    total: int
    started: float
    done: int = 0
    failures: int = 0
    current_seed: int | None = None
    invariants: str = "none"
    last_event: str | None = None
    last_event_at: float = 0.0
    seed_seconds: list[float] = field(default_factory=list)

    def eta(self) -> float | None:
        if not self.seed_seconds:
            return None
        return (self.total - self.done) * (sum(self.seed_seconds) / len(self.seed_seconds))


LIVE_EVENTS = frozenset(
    {"seed_start", "seed_end", "seed_kept", "seed_rerun_same_seed", "generation", "population_lost", "decision", "done"}
)


def live_status(event: str, state: WatchState, now: float, extra: str = "") -> str:
    seed = "-" if state.current_seed is None else str(state.current_seed)
    since = now - state.last_event_at if state.last_event_at else None
    body = (
        f"{event} done={state.done}/{state.total} current_seed={seed} failures={state.failures} "
        f"invariants={state.invariants} elapsed={format_duration(now - state.started)} "
        f"eta={format_duration(state.eta())} since_last_event={format_duration(since)}"
    )
    return f"{body} {extra}".rstrip()


def apply_event(data: Mapping[str, Any], state: WatchState, now: float) -> str | None:
    """Update ``state`` from one official event; return a failure kind (live-safe) or None."""

    event = str(data["event"])
    state.last_event = event
    state.last_event_at = now
    if has_non_finite(data):
        return "non_finite"
    seed = data.get("seed")
    if isinstance(seed, int) and not isinstance(seed, bool):
        state.current_seed = seed
    checked = data.get("invariants_ok")
    if isinstance(checked, list) and all(isinstance(x, str) for x in checked):
        state.invariants = ",".join(checked) or "none"
    if event in ("seed_end", "seed_kept"):
        state.done += 1
        seconds = data.get("seconds")
        if isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and math.isfinite(seconds):
            state.seed_seconds.append(float(seconds))
    if event == "failed":
        state.failures += 1
        return sanitize_failure(data.get("error"))
    return None


def watch(
    official: Path,
    proc: subprocess.Popen[bytes] | subprocess.Popen[str],
    state: WatchState,
    live: LiveLog,
    private: PrivateLog,
    *,
    heartbeat_seconds: float,
    stall_seconds: float,
    poll_seconds: float = 0.5,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    """Follow the runner's official progress log until the runner exits; return the exit code to use.

    0 only when the runner exited 0 with no failure. A failed event, a
    non-finite value, a malformed line or a stall stops the runner (exit 1,
    or 3 for a stall); a nonzero runner exit is passed on.
    """

    offset = 0
    buffer = ""
    last_live = clock()
    state.last_event_at = clock()
    while True:
        now = clock()
        if official.is_file():
            with official.open("r", encoding="utf-8") as fh:
                fh.seek(offset)
                chunk = fh.read()
                offset = fh.tell()
            buffer += chunk
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if not line.strip():
                    continue
                data = parse_official_line(line)
                if data is None:
                    private.write(f"malformed official line: {line[:2000]}")
                    live.write(live_status("FAILED", state, now, "reason=malformed_official_line"))
                    stop_child(proc)
                    return 1
                failure = apply_event(data, state, now)
                if failure is not None:
                    private.write(f"official failure: {json.dumps(data, default=str)[:20000]}")
                    live.write(live_status("FAILED", state, now, f"reason={failure}"))
                    stop_child(proc)
                    return 1
                if state.last_event in LIVE_EVENTS:
                    live.write(live_status(str(state.last_event), state, now))
                    last_live = now
        code = proc.poll()
        if code is not None and "\n" not in buffer:
            # One last read so lines written just before exit are not lost.
            if official.is_file() and official.stat().st_size > offset:
                continue
            if code != 0:
                live.write(live_status("FAILED", state, now, f"reason=runner_exit_{code}"))
                return code
            return 0
        if now - state.last_event_at > stall_seconds:
            live.write(live_status("FAILED", state, now, f"reason=stall stall_seconds={int(stall_seconds)}"))
            private.write(f"stall: no official event for {now - state.last_event_at:.0f} s; runner stopped")
            stop_child(proc)
            return 3
        if now - last_live >= heartbeat_seconds:
            live.write(live_status("heartbeat", state, now))
            last_live = now
        time.sleep(poll_seconds)


def first_error_line_class(stderr: str) -> str:
    """Exception class from the last non-empty line of captured stderr (live-safe; no message)."""

    lines = [x for x in stderr.splitlines() if x.strip()]
    return sanitize_failure(lines[-1]) if lines else "error_class=none"


def first_error_class(stderr_path: Path) -> str:
    """Exception class from the last traceback line of a stderr file (live-safe; no message)."""

    try:
        lines = [x for x in stderr_path.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
    except OSError:
        return "error_class=unknown"
    return sanitize_failure(lines[-1]) if lines else "error_class=none"


def start_child(cmd: Iterable[str], *, cwd: Path, env: Mapping[str, str], stdio_dir: Path) -> subprocess.Popen[bytes]:
    """Start the runner with stdout and stderr sent to files (never an unread pipe)."""

    stdio_dir.mkdir(parents=True, exist_ok=True)
    out = (stdio_dir / "runner-stdout.log").open("ab")
    err = (stdio_dir / "runner-stderr.log").open("ab")
    try:
        return subprocess.Popen(
            list(cmd), cwd=str(cwd), env=dict(env), stdout=out, stderr=err, stdin=subprocess.DEVNULL
        )
    finally:
        out.close()
        err.close()
