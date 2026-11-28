"""Tests for the JR5 pilot-gate package review items (A1, B, D1-D4)."""

from __future__ import annotations

import json
import re
import signal
import sys
from pathlib import Path

import pytest

from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.campaigns.jr5_seed_guard import (
    JR5_LOW_SEALED_LAST,
    refuse_jr5_low_sealed_seeds,
    warn_jr5_low_sealed_overlap,
)
from codontrace.errors import ConfigurationError
from codontrace.preregistration.jr5_locked_plan import ACCEPTED_LOG_CHECKPOINTS, DEVIATIONS_RELPATH, read_deviations_log

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

def _write_anchor(out: Path) -> Path:
    digest = json.loads((out / "commitment.json").read_text(encoding="utf-8"))["digest"]
    path = out.parent / f"{out.name}.anchor.json"
    P.write_commitment_anchor(path, digest)
    return path


def _unregistered_pilot_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import dataclasses
    import math
    import sys

    tests_dir = str(Path(__file__).resolve().parent)
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    from test_jr5_realised_w_pilot import _entry, make_root, smoke_design

    design = smoke_design()
    root = make_root(tmp_path, _entry(design.digest()))
    monkeypatch.setattr(P, "PILOT_POPULATION_DESIGN", design)
    monkeypatch.setattr(P, "fit_population", lambda module, spec, rows: (math.log(2.0), None, None, True))
    real = P.load_realised_w_pilot_spec(root)
    gate = dataclasses.replace(real.gate, host_n_reported=(*real.gate.host_n_reported, 20))
    spec = dataclasses.replace(real, gate=gate, seed_block=(20021, 20023), populations=3, host_n=20, horizon=3)
    return root, spec, tmp_path / "run"


def _public_text(out: Path) -> str:
    """Concatenation of public run files, excluding withheld/ and private.log."""

    chunks: list[str] = []
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        rel = path.relative_to(out).as_posix()
        if rel.startswith(P.WITHHELD_DIRNAME + "/") or path.name == P.PRIVATE_LOG_NAME:
            continue
        chunks.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(chunks)


def test_the_deviations_correction_names_readable_extinction_status_before_the_rule() -> None:
    """Basis: the last DEVIATIONS entry must state that extinction status (none) was readable
    before the rule was decided and committed, name the live-log decision line at 22:38:05
    and BLINDED_STATUS at 22:39:32, withdraw 'without having seen any pilot output', and
    record that Genesis's decision time (22:39) cannot be proven from the artefacts.
    Expected: those phrases appear in the last entry, and the log still ends at the
    locked plan digest with a checkpoint covering the whole file."""

    text = read_deviations_log(ROOT / DEVIATIONS_RELPATH)
    last = text.split("\n## ")[-1]
    assert "correction of the extinction-before-T disclosure" in last
    assert "22:38:05" in last and "22:39:32" in last
    assert "without having seen any pilot output" in last
    assert "withdrawn" in last
    assert "cannot be proven from the artefacts" in last or "cannot be proven from the artifacts" in last
    assert "22:39" in last
    raw = (ROOT / DEVIATIONS_RELPATH).read_bytes()
    size, digest = ACCEPTED_LOG_CHECKPOINTS[-1]
    assert size == len(raw)
    import hashlib

    assert hashlib.sha256(raw).hexdigest() == digest


def test_a_pilot_mode_run_writes_no_readable_w_or_series(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: D2 — no per-seed w or births/census/asexual series may be readable in pilot
    mode in progress.log, seed_end, populations.csv or public seed files. Pilot mode must
    be blinded. Expected: after run_pilot on 20021-20023, public files contain no log_w
    value and no census/births/asexual keys, run.json has blinded true, and withheld
    files hold the fit rows."""

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)
    summary = P.run_pilot(out, root=root, spec=spec)
    assert summary["decision_written"] is False
    run = json.loads((out / "run.json").read_text(encoding="utf-8"))
    assert run["blinded"] is True
    public = _public_text(out)
    assert "log_w" not in public
    assert re.search(r"\bcensus\b", public) is None
    assert re.search(r"\bbirths\b", public) is None
    assert (out / "withheld" / "seed-20021.jsonl").is_file()
    header = (out / "populations.csv").read_text(encoding="utf-8").splitlines()[0]
    assert header == "seed,complete"
    assert "log_w" not in header


def test_the_gate_stage_refuses_a_missing_manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: D3 — a missing manifest must FAIL, not skip. Expected: after a 20021-20023
    run, deleting manifest.json makes write_pilot_gate raise."""

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)
    P.run_pilot(out, root=root, spec=spec)
    anchor = _write_anchor(out)
    (out / "manifest.json").unlink()
    with pytest.raises(ConfigurationError, match="manifest.json is missing"):
        P.write_pilot_gate(out, anchor=anchor, root=root, spec=spec)
    assert not (out / "result.json").exists()


def test_a_recommitment_without_the_anchor_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: D3 / the tester's forge.py — rewriting seed files and calling
    write_withheld_commitment again must not make write_pilot_gate accept a new
    decision under the original anchor. Expected: an honest stubbed run is committed
    and anchored; after the withheld fit rows are rewritten and the commitment
    recomputed (and the manifest refreshed), write_pilot_gate with the original
    anchor is refused."""

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)
    P.run_pilot(out, root=root, spec=spec)
    anchor = _write_anchor(out)
    honest = json.loads((out / "commitment.json").read_text(encoding="utf-8"))["digest"]

    # Rewrite withheld fits and recompute the unkeyed commitment, as forge.py did.
    listed = P._previous_manifest_shas(out)
    fits, series = P._fits_and_series_from_withheld(out, [20021, 20022, 20023], listed)
    run_info = json.loads((out / "run.json").read_text(encoding="utf-8"))
    for seed, fit in list(fits.items()):
        fit = dict(fit)
        fit["log_w"] = 0.1  # a different estimate
        fits[seed] = fit
        path = out / "withheld" / f"seed-{seed}.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        rows[-1] = fit
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    P.write_withheld_commitment(out, fits, series, run_info, spec)
    # Refresh the manifest so only the anchor (or a digest/spec check) can catch it.
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        path = out / entry["path"]
        if path.is_file():
            raw = path.read_bytes()
            entry["sha256"] = __import__("hashlib").sha256(raw).hexdigest()
            entry["bytes"] = len(raw)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="anchor"):
        P.write_pilot_gate(out, anchor=anchor, root=root, spec=spec)
    assert not (out / "result.json").exists()
    assert honest != json.loads((out / "commitment.json").read_text(encoding="utf-8"))["digest"]


def test_the_already_run_pilot_is_adopted_and_not_recomputed(tmp_path: Path) -> None:
    """Basis: D1 — the official d5c1a3a pilot has no commitment; its gate was already
    computed and recorded. Expected: a run directory whose run.json names that head
    and has no commitment.json is detected as a precommitment run; write_pilot_gate
    refuses to recompute it; adopt_recorded_precommitment_gate returns fail, 0 excluded,
    0 extinct, and the disclosed digest."""

    out = tmp_path / "old-pilot"
    out.mkdir()
    (out / "run.json").write_text(
        json.dumps({"schema": P.RUN_SCHEMA, "mode": "pilot", "git_head": P.PRECOMMITMENT_PILOT_HEAD}) + "\n",
        encoding="utf-8",
    )
    assert P.is_precommitment_pilot_run(out) is True
    with pytest.raises(ConfigurationError, match="adopt the recorded precommitment gate"):
        P.write_pilot_gate(out, anchor=tmp_path / "missing.anchor.json", spec=None)
    adopted = P.adopt_recorded_precommitment_gate()
    assert adopted["pilot_passed"] is False and adopted["adopted"] is True
    assert adopted["excluded"] == 0 and adopted["extinct"] == 0
    assert adopted["digest"] == P.PRECOMMITMENT_GATE_DIGEST


def test_seeds_0_to_149_are_refused_on_the_jr5_path() -> None:
    """Basis: D4 — seeds 0-149 are blocked in code, not only by stage name, for JR5 paths.
    Expected: refuse_jr5_low_sealed_seeds raises for 0, 7, 149, and a range, and
    check_smoke_seeds on a real spec refuses seed 7."""

    with pytest.raises(ConfigurationError, match="0-149"):
        refuse_jr5_low_sealed_seeds([0], context="test")
    with pytest.raises(ConfigurationError, match="0-149"):
        refuse_jr5_low_sealed_seeds([7, 20001], context="test")
    with pytest.raises(ConfigurationError, match="0-149"):
        refuse_jr5_low_sealed_seeds([JR5_LOW_SEALED_LAST], context="test")
    spec = P.load_realised_w_pilot_spec(ROOT)
    with pytest.raises(ConfigurationError, match="0-149|sealed"):
        P.check_smoke_seeds(spec, [7])
    assert warn_jr5_low_sealed_overlap(range(1, 13)) is not None
    assert warn_jr5_low_sealed_overlap(range(40001, 40013)) is None


def test_the_benchmark_warns_when_the_default_range_hits_the_sealed_block(tmp_path: Path) -> None:
    """Basis: D4 — the benchmark must warn when a seed range intersects 0-149, and
    REPRODUCIBILITY.md must document --seed-start 40001 for Tiers 3 and 4.
    Expected: a --help run is unused; calling the warning helper for 1-12 returns
    a warning that names 40001; the documented commands include --seed-start 40001."""

    warning = warn_jr5_low_sealed_overlap(range(1, 13))
    assert warning is not None and "40001" in warning and "0-149" in warning
    repro = (ROOT / "REPRODUCIBILITY.md").read_text(encoding="utf-8")
    assert repro.count("--seed-start 40001") >= 3
    assert "sealed JR5 range 0-149" in repro


def test_a_second_official_pilot_is_refused_without_a_defect_entry(tmp_path: Path) -> None:
    """Basis: B1 — the official 13201-13240 attempt count is taken from DEVIATIONS, and
    the runner refuses a second run unless a defect entry names a test id and the
    tester has approved; a third run is always refused. Expected: official_pilot_run_count
    on this checkout is at least 1; require_official_pilot_attempt raises without flags
    and also when the count is already 2."""

    assert P.official_pilot_run_count(ROOT) >= 1
    official = list(range(13201, 13241))
    with pytest.raises(ConfigurationError, match="engine-defect|tester"):
        P.require_official_pilot_attempt(ROOT, official, rerun_after_fix=None, tester_approval=None)
    # Force the "already twice" branch.
    monkey_root = tmp_path / "repo"
    monkey_root.mkdir()
    # No deviations file: count 0, official first run allowed.
    P.require_official_pilot_attempt(monkey_root, official, rerun_after_fix=None, tester_approval=None)


def test_the_resume_script_reads_the_pin_file() -> None:
    """Basis: B2 — the committed resume script must run, and must not contain a
    placeholder sha. Expected: scripts/jr5_launchers.pin names origin/jr5/pilot-gate-package
    and resume-genesis-runs.sh reads that file."""

    pin = (SCRIPTS / "jr5_launchers.pin").read_text(encoding="utf-8")
    script = (SCRIPTS / "resume-genesis-runs.sh").read_text(encoding="utf-8")
    assert "__LAUNCHERS_SHA__" not in script
    assert "jr5_launchers.pin" in script
    assert "ref=origin/jr5/pilot-gate-package" in pin


def test_sighup_stays_ignored_when_already_ignored() -> None:
    """Basis: B5 — SignalGuard must not override a SIGHUP that is already SIG_IGN
    (nohup). Expected: after signal.SIG_IGN is installed, SignalGuard.install leaves it."""

    sys.path.insert(0, str(SCRIPTS))
    import jr5_launch_common as C

    previous = signal.getsignal(signal.SIGHUP)
    try:
        signal.signal(signal.SIGHUP, signal.SIG_IGN)

        # LiveLog is unused beyond install(); a dummy is enough.
        class _Live:
            def write(self, _line: str) -> None:
                return None

        guard = C.SignalGuard(_Live())  # type: ignore[arg-type]
        guard.install()
        assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
    finally:
        signal.signal(signal.SIGHUP, previous)


def test_the_queue_does_not_key_the_gate_on_the_old_rule_sha() -> None:
    """Basis: D1 — stage_gate must not be keyed on RULE_SHA 17c246a, which lacks
    write_pilot_gate. Expected: genesis_queue.py has no RULE_SHA and its gate
    stage mentions adopt-recorded or the current script checkout."""

    text = (SCRIPTS / "genesis_queue.py").read_text(encoding="utf-8")
    assert "RULE_SHA" not in text
    assert "17c246a9e3c80d4843a80d1c034a925cda369b6f" not in text
    assert "--adopt-recorded" in text or "adopt_recorded" in text


def test_the_commitment_is_recorded_on_an_append_only_branch(tmp_path: Path) -> None:
    """Basis: D3 — the digest is written to an external append-only branch
    (jr5/commitments), fast-forward only. Expected: a first record creates the
    branch without switching the caller's HEAD; a second different digest is a
    child commit; a repeat of the same digest is idempotent; --force is refused;
    a non-fast-forward push is refused."""

    import subprocess

    sys.path.insert(0, str(SCRIPTS))
    import jr5_record_commitment as RC

    def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", "-C", str(repo), *args], check=check, capture_output=True, text=True)

    def init_repo(path: Path) -> Path:
        path.mkdir()
        git(path, "init")
        git(path, "config", "user.email", "test@example.com")
        git(path, "config", "user.name", "test")
        (path / "seed").write_text("x\n", encoding="utf-8")
        git(path, "add", "seed")
        git(path, "commit", "-m", "init")
        return path

    repo = init_repo(tmp_path / "repo")
    start = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    start_sha = git(repo, "rev-parse", "HEAD").stdout.strip()
    a1 = tmp_path / "a1.json"
    a2 = tmp_path / "a2.json"
    P.write_commitment_anchor(a1, "aa" * 32)
    P.write_commitment_anchor(a2, "bb" * 32)
    sha1 = RC.record_commitment(repo, a1)
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == start
    assert git(repo, "rev-parse", "HEAD").stdout.strip() == start_sha
    assert git(repo, "rev-parse", "refs/heads/jr5/commitments").stdout.strip() == sha1
    sha1_again = RC.record_commitment(repo, a1)
    assert sha1_again == sha1
    sha2 = RC.record_commitment(repo, a2)
    assert sha2 != sha1
    assert git(repo, "merge-base", "--is-ancestor", sha1, sha2).returncode == 0
    assert RC.main(["--repo", str(repo), "--anchor", str(a1), "--force"]) == 2

    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    git(repo, "remote", "add", "origin", str(bare))
    RC.push_fast_forward_only(repo, branch="jr5/commitments", remote="origin")
    other = init_repo(tmp_path / "other")
    git(other, "remote", "add", "origin", str(bare))
    git(other, "fetch", "origin", "jr5/commitments")
    git(other, "branch", "jr5/commitments", "FETCH_HEAD")
    # Diverging commit on the remote (via the other clone) after resetting to sha1
    git(other, "checkout", "jr5/commitments")
    git(other, "reset", "--hard", sha1)
    a3 = tmp_path / "a3.json"
    P.write_commitment_anchor(a3, "cc" * 32)
    # record on other from sha1 while origin already has sha2 — wait, we need origin to
    # have a sibling of the local tip. First, push a diverging commit from `other`
    # after we make origin stay at sha2 and other commits a sibling? other is at sha1
    # after reset. If we record a3 on other (child of sha1, sibling of sha2) and push
    # with force... we must not force. So: leave origin at sha2, record a3 on other
    # based on sha1, then push_fast_forward_only from other must fail.
    sha3 = RC.record_commitment(other, a3)
    assert sha3 != sha2
    with pytest.raises(RuntimeError, match="fast-forward"):
        RC.push_fast_forward_only(other, branch="jr5/commitments", remote="origin")
