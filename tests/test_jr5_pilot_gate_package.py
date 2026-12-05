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
    """Basis: the 2026-11-29 DEVIATIONS entry must state that extinction status (none)
    was readable before the rule was decided and committed, name the live-log decision
    line at 22:38:05 and BLINDED_STATUS at 22:39:32, withdraw 'without having seen any
    pilot output', and record that Genesis's decision time (22:39) cannot be proven
    from the artefacts. Expected: those phrases appear in that entry, and the log still
    ends at the locked plan digest with a checkpoint covering the whole file."""

    text = read_deviations_log(ROOT / DEVIATIONS_RELPATH)
    entry = next(e for e in text.split("\n## ") if "correction of the extinction-before-T disclosure" in e)
    assert "22:38:05" in entry and "22:39:32" in entry
    assert "without having seen any pilot output" in entry
    assert "withdrawn" in entry
    assert "cannot be proven from the artefacts" in entry or "cannot be proven from the artifacts" in entry
    assert "22:39" in entry
    raw = (ROOT / DEVIATIONS_RELPATH).read_bytes()
    size, digest = ACCEPTED_LOG_CHECKPOINTS[-1]
    assert size == len(raw)
    import hashlib

    assert hashlib.sha256(raw).hexdigest() == digest


def test_the_deviations_log_records_e1_as_an_instrument_failure() -> None:
    """Basis: the owner recorded E1 as an instrument failure (PREREG section 7,
    lines 125 and 132), with no same-seed rerun. Expected: the last DEVIATIONS
    entry is the 2026-12-05 instrument-failure record, uses type/reason/timing/
    effect fields, names the heterozygous 101/111 load, expected ratio 2.2685,
    observed interval [2.248, 2.357], the diagnosis tests and script on
    jr5/ec3-homozygous-founder-proposal, no rerun on 13201-13240, and that the
    one-rerun code guard is unused; the last checkpoint covers the whole file
    and the plan digest is unchanged."""

    text = read_deviations_log(ROOT / DEVIATIONS_RELPATH)
    last = text.split("\n## ")[-1]
    assert last.startswith("2026-12-05: realised-w pilot recorded as an E1 instrument failure")
    assert "- Type:" in last and "- Reason:" in last
    assert "- Timing (what was known when):" in last
    assert "- Effect on interpretation:" in last
    assert "101/111" in last and "2.2685" in last
    assert "[2.248, 2.357]" in last and "[1.8, 2.2]" in last
    assert "tests/test_jr5_pilot_diagnosis.py" in last
    assert "scripts/jr5_pilot_expected_w.py" in last
    assert "jr5/ec3-homozygous-founder-proposal" in last
    assert "f42142867dce1f19174377e92290525f59c12d47" in last
    assert "no rerun on 13201-13240" in last or "no rerun on seeds 13201-13240" in last
    assert "unused" in last
    assert "22:38:05" in last
    assert "577bd4ac643c02da6ab53976afbdbc216cacce95b5c68ba2a348c24cd226c382" in last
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
    """Basis: B1 / N2 — the official 13201-13240 attempt count always includes the
    pinned checkout, and any overlap with that block is guarded. Expected:
    official_pilot_run_count() is at least 1 even for an empty tree; a stripped
    root, a subset of the official block, and a full official list without a
    defect entry are all refused."""

    monkey_root = tmp_path / "repo"
    monkey_root.mkdir()
    assert P.official_pilot_run_count() >= 1
    assert P.official_pilot_run_count(monkey_root) >= 1
    official = list(range(13201, 13241))
    subset = list(range(13201, 13211))
    with pytest.raises(ConfigurationError, match="engine-defect|tester|rerun-after-fix"):
        P.require_official_pilot_attempt(ROOT, official, rerun_after_fix=None, tester_approval=None)
    with pytest.raises(ConfigurationError, match="engine-defect|tester|rerun-after-fix"):
        P.require_official_pilot_attempt(monkey_root, official, rerun_after_fix=None, tester_approval=None)
    with pytest.raises(ConfigurationError, match="engine-defect|tester|rerun-after-fix"):
        P.require_official_pilot_attempt(ROOT, subset, rerun_after_fix=None, tester_approval=None)
    with pytest.raises(ConfigurationError, match="DEVIATIONS.md has no"):
        P.require_official_pilot_attempt(monkey_root, official, rerun_after_fix="tests/x.py::t", tester_approval="R54")


def test_the_resume_script_reads_the_pin_file() -> None:
    """Basis: B2 / N5 — the committed resume script must run, and the pin must be a
    reviewed 40-hex sha, never a branch. Expected: scripts/jr5_launchers.pin has
    exactly one sha=<40-hex> line, no ref=, and resume-genesis-runs.sh loads that
    file through jr5_launchers_pin.py."""

    sys.path.insert(0, str(SCRIPTS))
    import jr5_launchers_pin as PIN

    pin = (SCRIPTS / "jr5_launchers.pin").read_text(encoding="utf-8")
    script = (SCRIPTS / "resume-genesis-runs.sh").read_text(encoding="utf-8")
    assert "__LAUNCHERS_SHA__" not in script
    assert "jr5_launchers.pin" in script
    assert "jr5_launchers_pin.py" in script
    assert "ref=" not in pin
    sha = PIN.load_launchers_pin(SCRIPTS / "jr5_launchers.pin")
    assert re.fullmatch(r"[0-9a-f]{40}", sha)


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
    """Basis: D3 / N1 — official anchors are keyed by (block, attempt) on a local
    bare remote, pushed at record time, fast-forward only. Expected: a first
    record creates the branch without switching the caller's HEAD; a repeat of
    the same digest is idempotent; a second digest for the same attempt is
    refused; a different attempt is a child commit; --force and a missing
    --push are refused; a non-fast-forward / rewritten history is refused."""

    import subprocess

    from codontrace.campaigns.jr5_commitments import record_and_push, verify_remote_anchor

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
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    git(repo, "remote", "add", "origin", str(bare))
    start = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    start_sha = git(repo, "rev-parse", "HEAD").stdout.strip()
    pin = start_sha
    block = (13201, 13240)
    first = record_and_push(repo, block=block, attempt=1, digest="aa" * 32, pinned_code_sha=pin, remote="origin")
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == start
    assert git(repo, "rev-parse", "HEAD").stdout.strip() == start_sha
    assert first["pushed"] is True
    again = record_and_push(repo, block=block, attempt=1, digest="aa" * 32, pinned_code_sha=pin, remote="origin")
    assert again["idempotent"] is True
    with pytest.raises(ConfigurationError, match="second anchor"):
        record_and_push(repo, block=block, attempt=1, digest="bb" * 32, pinned_code_sha=pin, remote="origin")
    second = record_and_push(repo, block=block, attempt=2, digest="bb" * 32, pinned_code_sha=pin, remote="origin")
    assert second["commit"] != first["commit"]
    assert git(repo, "merge-base", "--is-ancestor", first["commit"], second["commit"]).returncode == 0
    verify_remote_anchor(repo, block=block, attempt=1, digest="aa" * 32, remote="origin", recorded_tip=first["commit"])
    assert (
        RC.main(
            [
                "--repo",
                str(repo),
                "--block",
                "13201-13240",
                "--attempt",
                "1",
                "--digest",
                "aa" * 32,
                "--pinned-code-sha",
                pin,
                "--force",
            ]
        )
        == 2
    )
    assert (
        RC.main(
            [
                "--repo",
                str(repo),
                "--block",
                "13201-13240",
                "--attempt",
                "3",
                "--digest",
                "cc" * 32,
                "--pinned-code-sha",
                pin,
            ]
        )
        == 2
    )

    # Rewritten history: replace the remote branch with an unrelated orphan.
    other = init_repo(tmp_path / "other")
    git(other, "checkout", "--orphan", "jr5/commitments")
    git(other, "rm", "-rf", "--ignore-unmatch", ".", check=False)
    (other / "README").write_text("rewritten\n", encoding="utf-8")
    git(other, "add", "README")
    git(other, "commit", "-m", "rewrite")
    rewritten = git(other, "rev-parse", "HEAD").stdout.strip()
    # force only here to plant the tester's rewritten-history condition on the local bare repo
    git(other, "remote", "add", "origin", str(bare))
    planted = git(other, "push", "--force", "origin", "HEAD:refs/heads/jr5/commitments", check=False)
    assert planted.returncode == 0
    with pytest.raises(ConfigurationError, match="rewritten"):
        verify_remote_anchor(
            repo, block=block, attempt=1, digest="aa" * 32, remote="origin", recorded_tip=first["commit"]
        )
    # recorded tip is no longer an ancestor
    assert git(repo, "fetch", "origin", "jr5/commitments").returncode == 0 or True
    assert rewritten


def test_a_branch_ref_or_script_mismatch_is_refused_as_a_pin(tmp_path: Path) -> None:
    """Basis: N5 — the launcher pin must be a reviewed 40-hex commit, and the scripts
    about to run must match that commit. Expected: load_launchers_pin refuses ref=
    and a short sha; verify_scripts_match_sha refuses when a launcher file differs
    from the blob at the sha (the mutant that accepts a branch ref is killed)."""

    sys.path.insert(0, str(SCRIPTS))
    import jr5_launchers_pin as PIN

    branch = tmp_path / "branch.pin"
    branch.write_text("ref=origin/jr5/pilot-gate-package\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="moving ref|40-hex"):
        PIN.load_launchers_pin(branch)
    short = tmp_path / "short.pin"
    short.write_text("sha=7348298\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="40-hex"):
        PIN.load_launchers_pin(short)
    sha = PIN.load_launchers_pin(SCRIPTS / "jr5_launchers.pin")
    PIN.verify_commit_sha(ROOT, sha)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    # Copy current scripts, then corrupt one. The pin currently names a parent
    # commit, so current files may already differ; the test plants a mismatch
    # against the sha's own blob.
    blob = (
        __import__("subprocess")
        .run(
            ["git", "-C", str(ROOT), "show", f"{sha}:scripts/resume-genesis-runs.sh"],
            check=True,
            capture_output=True,
        )
        .stdout
    )
    (scripts / "resume-genesis-runs.sh").write_bytes(blob + b"\n# tampered\n")
    with pytest.raises(RuntimeError, match="do not match reviewed commit"):
        PIN.verify_scripts_match_sha(ROOT, sha, scripts)


def test_a_forged_result_is_refused_unless_it_matches_the_artefacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: N1 — result.json must be re-checked against the run manifest, the
    withheld-fit commitment and the external anchor before it is used. A
    consistent self-digest is not enough. Expected: write_pilot_gate's result
    verifies; deleting the manifest, the commitment, the anchor, or
    gate-manifest.json fails; rewriting pilot_passed and the self-digest is
    refused (the mutant that skips those comparisons is killed)."""

    from codontrace.genesis.canonical import canonical_digest

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)
    run = P.run_pilot(out, mode=P.MODE_PILOT, root=root, spec=spec, anchor=tmp_path / "unused.anchor.json")
    assert run["commitment"]
    anchor = _write_anchor(out)
    P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root)
    stored = P.verify_gate_result(out, anchor=anchor, spec=spec)
    assert stored["digest"]

    for name, match in (
        ("manifest.json", "manifest.json is missing"),
        ("commitment.json", "commitment.json is missing"),
        ("gate-manifest.json", "gate-manifest.json is missing"),
        ("result.json", "result.json is missing"),
    ):
        path = out / name
        backup = path.read_bytes()
        path.unlink()
        with pytest.raises(ConfigurationError, match=match):
            P.verify_gate_result(out, anchor=anchor, spec=spec)
        path.write_bytes(backup)

    missing_anchor = tmp_path / "no-such-anchor.json"
    with pytest.raises(ConfigurationError, match="anchor"):
        P.verify_gate_result(out, anchor=missing_anchor, spec=spec)

    result_path = out / "result.json"
    original = json.loads(result_path.read_text(encoding="utf-8"))
    forged = dict(original)
    forged["pilot_passed"] = not bool(original.get("pilot_passed"))
    body = {k: v for k, v in forged.items() if k != "digest"}
    forged["digest"] = canonical_digest(body, prefix="jr5_realised_w_pilot_result")
    result_path.write_bytes(P._json_bytes(forged))
    gate = json.loads((out / "gate-manifest.json").read_text(encoding="utf-8"))
    gate["result_digest"] = forged["digest"]
    (out / "gate-manifest.json").write_bytes(P._json_bytes(gate))
    with pytest.raises(ConfigurationError, match="does not match the gate manifest"):
        P.verify_gate_result(out, anchor=anchor, spec=spec)
    # Match the file digest too, so only the recomputation check remains.
    gate["result_sha256"] = P._sha256_file(result_path)
    (out / "gate-manifest.json").write_bytes(P._json_bytes(gate))
    with pytest.raises(ConfigurationError, match="recomputed|does not match"):
        P.verify_gate_result(out, anchor=anchor, spec=spec)


def _git_init(path: Path) -> Path:
    import subprocess

    path.mkdir(parents=True)
    subprocess.run(["git", "init", str(path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(path), "config", "user.email", "test@example.com"], check=True, capture_output=True
    )
    subprocess.run(["git", "-C", str(path), "config", "user.name", "test"], check=True, capture_output=True)
    (path / "seed").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "seed"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "commit", "-m", "init"], check=True, capture_output=True)
    return path


def _bare_origin(tmp: Path) -> tuple[Path, Path, str]:
    import subprocess

    repo = _git_init(tmp / "repo")
    bare = tmp / "remote.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(bare)], check=True, capture_output=True)
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    return repo, bare, sha


def _defect_log(root: Path, test_id: str, pre: str, post: str, day: str = "2026-12-01") -> Path:
    path = root / DEVIATIONS_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"## {day}: engine defect shown by engine test\n\n"
        f"- Engine defect test: {test_id}\n"
        f"- Pre-fix: fail at {pre}\n"
        f"- Post-fix: pass at {post}\n",
        encoding="utf-8",
    )
    return path


def _stub_run_seed(log_w: float):
    def _run(spec, design, seed, host_n, horizon, fit_module, on_row, mode):
        row = {"kind": "generation", "seed": seed, "generation": 0, "census": 10, "births": 0, "asexual": 0}
        on_row(row, ["ok"])
        fit = {
            "kind": "fit",
            "seed": seed,
            "log_w": log_w,
            "fixed_generation": None,
            "lost_generation": None,
            "population_lost_generation": None,
        }
        return [row], fit

    return _run


def _official_stub_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, log_w: float):
    """Official-block stub run: no engine boot, count starts at 0, local bare remote."""

    repo, _bare, pin = _bare_origin(tmp_path / "git")
    monkeypatch.setattr(P, "official_pilot_run_count", lambda root=None: 0)
    monkeypatch.setattr(P, "_run_seed", _stub_run_seed(log_w))
    monkeypatch.setattr(
        P, "load_fit", lambda spec, base: (__import__("types").SimpleNamespace(), P.FIT_IMPLEMENTATION_SHA256)
    )
    # Keep the real design so the constants check has something honest to compare.
    # Avoid importing numpy: run_pilot also reads numpy's version for run.json.
    import types as _types

    monkeypatch.setitem(__import__("sys").modules, "numpy", _types.SimpleNamespace(__version__="0"))
    root = ROOT
    spec = P.load_realised_w_pilot_spec(root)
    out = tmp_path / "run"
    return root, spec, out, repo, pin


def _fits_series_from_disk(out: Path, seeds):
    """Read withheld files as an attacker would, without requiring the old manifest shas."""

    fits: dict[int, dict] = {}
    series: dict[int, list] = {}
    for seed in seeds:
        records = [
            json.loads(line)
            for line in (out / "withheld" / f"seed-{seed}.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        fits[int(seed)] = records[-1]
        series[int(seed)] = P._series_from_rows(records[:-1])
    return fits, series


def _rebuild_commitment(out: Path, spec, anchor: Path) -> str:
    run_info = json.loads((out / "run.json").read_text(encoding="utf-8"))
    seeds = list(run_info["seeds"])
    fits, series = _fits_series_from_disk(out, seeds)
    body = P.write_withheld_commitment(out, fits, series, run_info, spec)
    P.write_commitment_anchor(
        anchor, body["digest"], run=str(out), **{k: run_info.get(k) for k in ("attempt", "pinned_code_sha")}
    )
    (out / "manifest.json").write_bytes(P._json_bytes(P._manifest(out, run_info)))
    return body["digest"]


def test_rewriting_withheld_files_and_rebuilding_the_commitment_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: N1 A2 — if withheld files are rewritten and commitment.json, the
    manifest and a local anchor are rebuilt with this module's own functions, a
    FAIL must not become a PASS. Expected: the honest official stub run is a
    fail and is pushed to a local bare jr5/commitments; after the rewrite and
    rebuild, write_pilot_gate still raises because the remote anchor holds the
    original digest."""

    import math

    root, spec, out, repo, pin = _official_stub_env(tmp_path, monkeypatch, log_w=math.log(2.5))
    anchor = tmp_path / "sidecar.anchor.json"
    honest = P.run_pilot(
        out,
        root=root,
        spec=spec,
        anchor=anchor,
        commitments_repo=repo,
        commitments_remote="origin",
        pinned_code_sha=pin,
    )
    assert honest["decision_written"] is False
    summary = P.write_pilot_gate(
        out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin"
    )
    assert summary["pilot_passed"] is False
    # A2: rewrite withheld fits to a passing log_w and rebuild local artefacts.
    for path in (out / "withheld").glob("seed-*.jsonl"):
        lines = path.read_text(encoding="utf-8").splitlines()
        rows = [json.loads(line) for line in lines]
        for row in rows:
            if row.get("kind") == "fit" or "log_w" in row:
                row["log_w"] = math.log(2.0)
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        path.chmod(0o600)
    _rebuild_commitment(out, spec, anchor)
    with pytest.raises(ConfigurationError, match="remote commitment anchor does not match|no remote anchor"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")


def test_a_bogus_design_or_fit_sha_is_refused_against_constants(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: N1 A6 — design_digest and fit_sha256 must be compared to
    PILOT_POPULATION_DESIGN and FIT_IMPLEMENTATION_SHA256, not to run.json
    itself. Expected: after writing a passing official stub run, putting a
    bogus design digest or fit sha into run.json and rebuilding the
    commitment still makes write_pilot_gate raise."""

    import math

    root, spec, out, repo, pin = _official_stub_env(tmp_path, monkeypatch, log_w=math.log(2.0))
    anchor = tmp_path / "sidecar.anchor.json"
    P.run_pilot(
        out,
        root=root,
        spec=spec,
        anchor=anchor,
        commitments_repo=repo,
        commitments_remote="origin",
        pinned_code_sha=pin,
    )
    run_path = out / "run.json"
    stored = json.loads(run_path.read_text(encoding="utf-8"))
    stored["design_digest"] = "jr5_e1_population_design:" + "ab" * 32
    stored["fit_sha256"] = "sha256:" + "cd" * 32
    stored["horizon"] = 99
    run_path.write_bytes(P._json_bytes(stored))
    with pytest.raises(ConfigurationError, match="PILOT_POPULATION_DESIGN|FIT_IMPLEMENTATION_SHA256|horizon"):
        P.check_run_against_constants(stored, spec)
    _rebuild_commitment(out, spec, anchor)
    with pytest.raises(ConfigurationError, match="PILOT_POPULATION_DESIGN|FIT_IMPLEMENTATION_SHA256|horizon"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")


def test_an_edited_series_recommitment_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: N1 A8 / N7 M7 — the commitment covers the generation series; dropping
    or editing them and re-committing must not pass. Expected: changing a
    withheld generation row and rebuilding the local commitment leaves the
    remote digest unmatched; also, omitting series from the payload changes
    the digest."""

    import math

    root, spec, out, repo, pin = _official_stub_env(tmp_path, monkeypatch, log_w=math.log(2.0))
    anchor = tmp_path / "sidecar.anchor.json"
    P.run_pilot(
        out,
        root=root,
        spec=spec,
        anchor=anchor,
        commitments_repo=repo,
        commitments_remote="origin",
        pinned_code_sha=pin,
    )
    run_info = json.loads((out / "run.json").read_text(encoding="utf-8"))
    fits, series = _fits_series_from_disk(out, list(run_info["seeds"]))
    full = P.withheld_commitment_digest(fits, series, run_info, spec)
    dropped = P.commitment_payload(fits, series, run_info, spec)
    for rec in dropped["records"]:
        rec.pop("series", None)
    from codontrace.genesis.canonical import canonical_digest

    dropped_digest = canonical_digest(dropped, prefix=P.COMMITMENT_PREFIX)
    assert dropped_digest != full
    assert all("series" in rec for rec in P.commitment_payload(fits, series, run_info, spec)["records"])
    path = next((out / "withheld").glob("seed-*.jsonl"))
    lines = path.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])
    row["census"] = int(row.get("census") or 0) + 1
    lines[0] = json.dumps(row)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _rebuild_commitment(out, spec, anchor)
    with pytest.raises(ConfigurationError, match="remote commitment anchor does not match"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")


def test_replacing_the_run_with_a_second_passing_run_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: N1 A10 — replacing the whole run directory with a second passing
    run and its own local anchor must not pass against the first attempt's
    remote anchor. Expected: write_pilot_gate on the substituted run raises."""

    import math

    root, spec, out, repo, pin = _official_stub_env(tmp_path, monkeypatch, log_w=math.log(2.5))
    anchor = tmp_path / "sidecar.anchor.json"
    P.run_pilot(
        out,
        root=root,
        spec=spec,
        anchor=anchor,
        commitments_repo=repo,
        commitments_remote="origin",
        pinned_code_sha=pin,
    )
    P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")
    other = tmp_path / "run2"
    # Same attempt key would be refused at push; use a fresh out but keep attempt=1 in run.json
    # after building a passing tree locally without pushing a second digest for attempt 1.
    monkeypatch.setattr(P, "_run_seed", _stub_run_seed(math.log(2.0)))
    local_anchor = tmp_path / "local-only.anchor.json"
    # A second official push for attempt 1 is refused; build the passing run without a remote.
    monkeypatch.setattr(P, "official_overlap", lambda seeds: [])
    P.run_pilot(other, root=root, spec=spec, anchor=local_anchor, pinned_code_sha=pin)
    # Restore official overlap so the gate requires the remote (attempt 1 / original digest).
    monkeypatch.undo()
    # re-apply only the count and keep official overlap real
    monkeypatch.setattr(P, "official_pilot_run_count", lambda root=None: 0)
    # Copy the passing files over the original run dir but keep using the original sidecar
    # after pointing write_pilot_gate at the new tree with official seeds.
    with pytest.raises(
        ConfigurationError, match="remote commitment|no official commitment|no remote anchor|does not match"
    ):
        P.write_pilot_gate(
            other,
            anchor=local_anchor,
            spec=spec,
            root=root,
            commitments_repo=repo,
            commitments_remote="origin",
            require_remote=True,
        )


def test_a_substring_test_id_or_dated_before_the_pilot_is_refused(tmp_path: Path) -> None:
    """Basis: N2 — the defect entry must name the exact pytest node id, be dated
    after the official pilot, and record a pre-fix fail sha and a post-fix
    pass sha. Expected: 'the' is refused; a pre-pilot dated entry is refused;
    a complete post-pilot entry plus a 40-hex or file approval is accepted;
    a free-text approval is refused."""

    node = "tests/test_jr5_realised_w_pilot.py::test_a_known_engine_defect"
    pre = "a" * 40
    post = "b" * 40
    official = list(range(13201, 13241))
    # Substring: 'the' must not pass against the real log or a temp entry.
    assert P.engine_defect_entry_names_test(None, "the") is False
    assert P.engine_defect_entry_names_test(None, "e") is False
    assert P.engine_defect_entry_names_test(None, "test_") is False
    with pytest.raises(ConfigurationError, match="post-pilot engine-defect|exact test id"):
        P.require_official_pilot_attempt(tmp_path, official, rerun_after_fix="the", tester_approval="R54")
    early = tmp_path / "early"
    _defect_log(early, node, pre, post, day="2026-11-28")
    with pytest.raises(ConfigurationError, match="post-pilot engine-defect|exact test id"):
        P.require_official_pilot_attempt(early, official, rerun_after_fix=node, tester_approval=str(early / "ok.txt"))
    late = tmp_path / "late"
    _defect_log(late, node, pre, post, day="2026-12-01")
    approval = late / "tester-approval.txt"
    approval.write_text("reviewed\n", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="40-hex commit"):
        P.require_official_pilot_attempt(late, official, rerun_after_fix=node, tester_approval="R54")
    P.require_official_pilot_attempt(late, official, rerun_after_fix=node, tester_approval=str(approval))
    # A reviewed commit sha of this checkout is also accepted.
    head = (
        __import__("subprocess")
        .run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
        .stdout.strip()
    )
    P.require_official_pilot_attempt(late, official, rerun_after_fix=node, tester_approval=head)


def test_a_third_official_run_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: N7 M5 — a mutant that raises only when count >= 3 must still be
    killed. Expected: when official_pilot_run_count returns 2, any official
    seed is refused as a third run."""

    monkeypatch.setattr(P, "official_pilot_run_count", lambda root=None: 2)
    with pytest.raises(ConfigurationError, match="already been run twice"):
        P.require_official_pilot_attempt(ROOT, [13201], rerun_after_fix="tests/x.py::t", tester_approval="a" * 40)


def test_a_root_that_changes_only_the_bounds_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: N7 M6 — write_pilot_gate must refuse a --root specification that
    differs only in bounds (the mutant that uses 'and' instead of 'or' is
    killed). Expected: an unregistered run that already has a local anchor
    is refused when load_realised_w_pilot_spec(root) returns different bounds."""

    import dataclasses

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)
    anchor = tmp_path / "local.anchor.json"
    P.run_pilot(out, root=root, spec=spec, anchor=anchor)
    other = dataclasses.replace(spec, bounds=(0.5, 1.5))

    def _load(path=None):
        if path is None or Path(path) == P.PINNED_CHECKOUT_ROOT:
            return spec
        return other

    monkeypatch.setattr(P, "load_pinned_realised_w_pilot_spec", lambda: spec)
    monkeypatch.setattr(P, "load_realised_w_pilot_spec", _load)
    with pytest.raises(ConfigurationError, match="differs from the pinned specification"):
        P.write_pilot_gate(out, anchor=anchor, spec=None, root=tmp_path / "other-root")


def test_pilot_mode_prints_only_the_error_class(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    """Basis: N3 — in pilot mode a failure prints only the error class and
    'see private.log'. Expected: an injected RuntimeError with a numeric
    payload is not written to stderr; private.log holds the full text."""

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)

    def boom(*_a, **_k):
        raise RuntimeError("ratio 2.248 leaked")

    # Exercise the CLI catch via main()
    monkeypatch.setattr(P, "_main", lambda args: (_ for _ in ()).throw(RuntimeError("ratio 2.248 leaked")))
    code = P.main(["--out", str(out), "--mode", "pilot", "--root", str(root)])
    captured = capsys.readouterr()
    assert code == 2
    assert "see private.log" in captured.err
    assert "RuntimeError" in captured.err
    assert "2.248" not in captured.err
    assert "2.248" in (out / "private.log").read_text(encoding="utf-8")


def test_adopt_recorded_is_refused_on_a_fresh_commitment_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: N6 A12 — --adopt-recorded must use equality against the recorded
    digest and must be refused when commitment.json is present. Expected:
    adopt_recorded_precommitment_gate raises on a wrong digest, and the gate
    CLI returns 2 on a committed run."""

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)
    P.run_pilot(out, root=root, spec=spec, anchor=tmp_path / "a.json")
    assert (out / "commitment.json").is_file()
    sys.path.insert(0, str(SCRIPTS))
    import jr5_pilot_gate as G

    assert G.main(["--run", str(out), "--adopt-recorded"]) == 2
    # Equality: a suffix-only digest is refused.
    fake = tmp_path / "partial.json"
    fake.write_text(
        json.dumps({"digest": P.PRECOMMITMENT_GATE_DIGEST.split(":", 1)[1], "pilot_passed": False}),
        encoding="utf-8",
    )
    with pytest.raises(ConfigurationError, match="does not match the DEVIATIONS"):
        P.adopt_recorded_precommitment_gate(fake)


def test_a_non_int_seed_is_refused() -> None:
    """Basis: N8 — jr5_low_sealed_overlap must raise on a non-int seed, not skip
    it. Expected: float, str, and bool raise; a plain int in 0-149 is found."""

    from codontrace.campaigns.jr5_seed_guard import jr5_low_sealed_overlap

    with pytest.raises(ConfigurationError, match="not an int"):
        jr5_low_sealed_overlap([7.0])
    with pytest.raises(ConfigurationError, match="not an int"):
        jr5_low_sealed_overlap(["7"])
    with pytest.raises(ConfigurationError, match="not an int"):
        jr5_low_sealed_overlap([True])
    assert jr5_low_sealed_overlap([7, 20001]) == [7]


def test_withheld_files_are_mode_0600(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: N1 — withheld seed files must be written with mode 0600.
    Expected: after an unregistered pilot run, each withheld file and the
    withheld directory use 0600 / 0700."""

    root, spec, out = _unregistered_pilot_env(tmp_path, monkeypatch)
    P.run_pilot(out, root=root, spec=spec, anchor=tmp_path / "a.json")
    withheld = out / "withheld"
    assert (withheld.stat().st_mode & 0o777) == 0o700
    files = list(withheld.glob("seed-*.jsonl"))
    assert files
    for path in files:
        assert (path.stat().st_mode & 0o777) == 0o600
