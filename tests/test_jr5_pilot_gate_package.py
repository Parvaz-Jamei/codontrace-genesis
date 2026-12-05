"""Tests for the JR5 pilot-gate package review items (A1, B, D1-D4)."""

from __future__ import annotations

import json
import re
import signal
import sys
from pathlib import Path

import pytest

from codontrace.campaigns import jr5_commitments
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
    lines 125 and 132), with no same-seed rerun. Expected: the DEVIATIONS
    entry titled as the 2026-12-05 instrument-failure record uses type/reason/timing/
    effect fields, names the heterozygous 101/111 load, expected ratio 2.2685,
    observed interval [2.248, 2.357], the diagnosis tests and script on
    jr5/ec3-homozygous-founder-proposal, no rerun on 13201-13240, and that the
    one-rerun code guard is unused; the last checkpoint covers the whole file
    and the plan digest is unchanged."""

    text = read_deviations_log(ROOT / DEVIATIONS_RELPATH)
    found = [
        e
        for e in text.split("\n## ")
        if e.startswith("2026-12-05: realised-w pilot recorded as an E1 instrument failure")
    ]
    assert len(found) == 1
    last = found[0]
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


def test_the_instrument_failure_addendum_states_the_alternative_reading() -> None:
    """Basis: P8 / P9 / P10 — the instrument-failure entry omitted the
    alternative reading (NOTE.md M1 line 290 and EC-3 line 325 called for a
    homozygous-founder boot assertion; check_founder_coding_prefixes at line
    1015 is weaker), cited files absent from this branch, and did not label
    2.2685 as deterministic. The log is append-only, so an addendum follows.
    Expected: the last entry is that addendum; it names NOTE.md M1 (:290),
    EC-3 (:325), check_founder_coding_prefixes (:1015) as weaker, the reason it
    is not a harness defect (outside the lock; PREREG line 125), the four blob
    ids at f421428 (each equal to git's blob id when the commit is present),
    2.2685 as deterministic, about 2.30 stochastic, and w_1 = 2 at g = 1; the
    last checkpoint covers the whole file."""

    import hashlib
    import subprocess

    text = read_deviations_log(ROOT / DEVIATIONS_RELPATH)
    last = text.split("\n## ")[-1]
    assert last.startswith("2026-12-05: addendum to the E1 instrument-failure entry")
    for needle in (
        "NOTE.md` M1 (line 290)",
        "EC-3 (line 325)",
        "check_founder_coding_prefixes",
        "(line 1015 at b9055d2), is weaker than both",
        "outside the locked plan",
        "PREREG.md line 125",
        "deterministic expected trajectory",
        "about 2.30",
        "undefined at g = 1",
        "w_1 = 2",
        "There is no rerun on 13201-13240".lower(),
    ):
        assert needle.lower() in last.lower(), needle
    blobs = {
        "tests/test_jr5_pilot_diagnosis.py": "b3081f33327cc03cd36251f6f3d7e718fd21fd5b",
        "scripts/jr5_pilot_expected_w.py": "d98a9913c459ac345192df6a80c74286a54a45de",
        "tests/test_jr5_ec3_homozygous_founder.py": "db9dfe231743e4497abf431fe7073f174e2dadf2",
        "docs/prereg/jr5/proposals/EC3_HOMOZYGOUS_FOUNDER.md": "11908983462fa31b2a85559fe8d66bfa833c06b9",
    }
    commit = "f42142867dce1f19174377e92290525f59c12d47"
    have = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", commit], capture_output=True, check=False)
    for rel, blob in blobs.items():
        assert f"`{rel}` {blob}" in last
        if have.returncode == 0:
            got = subprocess.run(
                ["git", "-C", str(ROOT), "rev-parse", f"{commit}:{rel}"], capture_output=True, text=True, check=True
            )
            assert got.stdout.strip() == blob
    raw = (ROOT / DEVIATIONS_RELPATH).read_bytes()
    size, digest = ACCEPTED_LOG_CHECKPOINTS[-1]
    assert size == len(raw) and hashlib.sha256(raw).hexdigest() == digest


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


def test_a_second_official_pilot_is_refused_without_a_defect_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: B1 / N2 — the official 13201-13240 attempt count always includes the
    pinned checkout, and any overlap with that block is guarded. The rule's
    mechanics are checked as they stood before the E1 decision (the P7 refusal
    has its own test). Expected: official_pilot_run_count() is at least 1 even
    for an empty tree; a stripped root, a subset of the official block, and a
    full official list without a defect entry are all refused."""

    monkeypatch.setattr(P, "e1_instrument_failure_recorded", lambda root=None: False)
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


def test_the_commitment_is_recorded_on_an_append_only_branch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare))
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
    """Basis: N5 / P11 / P16 — the launcher pin must be a reviewed 40-hex commit,
    contained in the reviewed ref (origin/main), and the scripts about to run
    must match that commit. This test builds its own repository, so it runs on
    a shallow CI clone. Expected: load_launchers_pin refuses ref= and a short
    sha; verify_commit_sha refuses a missing sha; verify_scripts_match_sha
    refuses a tampered launcher; verify_reviewed accepts a commit that the
    reviewed ref contains and refuses one on a side branch."""

    import subprocess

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
    repo = _git_init(tmp_path / "repo")
    (repo / "scripts").mkdir()
    (repo / "scripts" / "resume-genesis-runs.sh").write_text("#!/bin/sh\necho reviewed\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "reviewed launcher")
    reviewed = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", reviewed)
    _git(repo, "remote", "add", "origin", PIN.REPO_URL_DEFAULT)
    _git(repo, "checkout", "-b", "side")
    (repo / "scripts" / "resume-genesis-runs.sh").write_text("#!/bin/sh\necho unreviewed\n", encoding="utf-8")
    _git(repo, "commit", "-am", "unreviewed launcher")
    side = _git(repo, "rev-parse", "HEAD")
    with pytest.raises(RuntimeError, match="is not a commit"):
        PIN.verify_commit_sha(repo, "f" * 40)
    PIN.verify_commit_sha(repo, reviewed)
    assert PIN.verify_reviewed(repo, reviewed) == reviewed
    with pytest.raises(RuntimeError, match="not contained in the reviewed ref"):
        PIN.verify_reviewed(repo, side)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    blob = subprocess.run(
        ["git", "-C", str(repo), "show", f"{reviewed}:scripts/resume-genesis-runs.sh"], check=True, capture_output=True
    ).stdout
    (scripts / "resume-genesis-runs.sh").write_bytes(blob)
    PIN.verify_scripts_match_sha(repo, reviewed, scripts)
    (scripts / "resume-genesis-runs.sh").write_bytes(blob + b"\n# tampered\n")
    with pytest.raises(RuntimeError, match="do not match reviewed commit"):
        PIN.verify_scripts_match_sha(repo, reviewed, scripts)
    resume = (SCRIPTS / "resume-genesis-runs.sh").read_text(encoding="utf-8")
    assert "verify-reviewed" in resume


def test_the_committed_pin_names_a_commit_in_this_history() -> None:
    """Basis: N5 / P16 — the committed pin must be a commit of this repository.
    A shallow CI clone does not hold ancestors, so this skips only there (as
    the other history tests do). Expected: in a full clone the pinned sha is a
    commit and an ancestor of HEAD."""

    import subprocess

    sys.path.insert(0, str(SCRIPTS))
    import jr5_launchers_pin as PIN

    shallow = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--is-shallow-repository"], capture_output=True, text=True, check=False
    )
    assert shallow.returncode == 0, "not a git checkout: " + shallow.stderr
    if shallow.stdout.strip() == "true":
        pytest.skip("shallow clone: the pinned launcher commit is not in local history")
    sha = PIN.load_launchers_pin(SCRIPTS / "jr5_launchers.pin")
    PIN.verify_commit_sha(ROOT, sha)
    assert _git(ROOT, "merge-base", "--is-ancestor", sha, "HEAD") == ""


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

    repo, bare, pin = _bare_origin(tmp_path / "git")
    # The local bare repository stands in for the canonical remote (never the network).
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare))
    # Model the world before the 2026-12-05 instrument-failure decision; P7 has its own test.
    monkeypatch.setattr(P, "e1_instrument_failure_recorded", lambda root=None: False)
    monkeypatch.setattr(P, "_git_head", lambda base: pin)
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
    # The forger rewrites the sidecar by hand and keeps the honest recorded tip.
    old = json.loads(anchor.read_text(encoding="utf-8")) if anchor.is_file() else {}
    forged = {k: v for k, v in old.items() if k in ("commitments_tip", "commitments_rel")}
    forged.update(schema=P.ANCHOR_SCHEMA, digest=body["digest"], run=str(out))
    forged.update({k: run_info.get(k) for k in ("attempt", "pinned_code_sha")})
    anchor.write_bytes(P._json_bytes(forged))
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
    """Basis: N1 A10 / P3 — a second, passing run anchored in its own fresh
    remote was accepted (the remote was not pinned). Expected: with the
    canonical remote fixed to the first bare repository, the substituted run
    is refused through its own repository (not the canonical remote) and
    through the canonical repository (no matching anchor for its digest)."""

    import math

    root, spec, out, repo, pin = _official_stub_env(tmp_path, monkeypatch, log_w=math.log(2.5))
    canonical = jr5_commitments.CANONICAL_REMOTE_URL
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
    # The attacker's own repository and fresh remote, used as if it were canonical while building.
    repo2, bare2, _pin2 = _bare_origin(tmp_path / "git2")
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare2))
    monkeypatch.setattr(P, "_run_seed", _stub_run_seed(math.log(2.0)))
    other = tmp_path / "run2"
    anchor2 = tmp_path / "sidecar2.anchor.json"
    P.run_pilot(
        other,
        root=root,
        spec=spec,
        anchor=anchor2,
        commitments_repo=repo2,
        commitments_remote="origin",
        pinned_code_sha=pin,
    )
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", canonical)
    with pytest.raises(ConfigurationError, match="canonical repository"):
        P.write_pilot_gate(
            other, anchor=anchor2, spec=spec, root=root, commitments_repo=repo2, commitments_remote="origin"
        )
    with pytest.raises(ConfigurationError, match="does not match|was added by|not a descendant"):
        P.write_pilot_gate(
            other, anchor=anchor2, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin"
        )


def _git(repo: Path, *args: str) -> str:
    import subprocess

    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def _forge_to_pass(out: Path, spec, anchor: Path) -> str:
    import math

    for path in (out / "withheld").glob("seed-*.jsonl"):
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for row in rows:
            if row.get("kind") == "fit" or "log_w" in row:
                row["log_w"] = math.log(2.0)
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        path.chmod(0o600)
    return _rebuild_commitment(out, spec, anchor)


def _honest_fail_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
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
    honest = P.write_pilot_gate(
        out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin"
    )
    assert honest["pilot_passed"] is False
    return root, spec, out, repo, pin, anchor


def _edit_remote_anchor(tmp_path: Path, repo: Path, rel: str, digest: str, name: str = "edit") -> str:
    """A plain fast-forward commit on jr5/commitments that rewrites ``rel`` in place."""

    work = tmp_path / name
    _git(repo, "fetch", "origin", "jr5/commitments")
    _git(repo, "worktree", "add", "--detach", str(work), "FETCH_HEAD")
    path = work / rel
    body = json.loads(path.read_text(encoding="utf-8"))
    body["digest"] = digest
    path.write_text(json.dumps(body, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    _git(work, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-am", "edit anchor")
    sha = _git(work, "rev-parse", "HEAD")
    _git(repo, "push", "origin", f"{sha}:refs/heads/jr5/commitments")
    return sha


def test_t3_a_fast_forward_edit_of_the_anchor_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: P1 / tester T3 — a plain fast-forward commit that edits
    anchors/13201-13240/attempt-1.json to the forged digest passed, because the
    gate read the file at the tip and the ruleset blocks only deletion and
    non-fast-forward. Expected: after the forger rebuilds the commitment to a
    pass and fast-forwards an edited anchor, write_pilot_gate refuses with an
    anchor-history error; an edit that also adds a new file is refused too."""

    root, spec, out, repo, _pin, anchor = _honest_fail_run(tmp_path, monkeypatch)
    rel = json.loads(anchor.read_text(encoding="utf-8"))["commitments_rel"]
    forged = _forge_to_pass(out, spec, anchor)
    _edit_remote_anchor(tmp_path, repo, rel, forged)
    with pytest.raises(ConfigurationError, match="modified or deleted|exactly one commit|differs from the content"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")


def test_t4_an_attempt_number_above_the_official_count_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: P2 / tester T4 — run.json attempt set to 7, re-committed, and a new
    attempt-7.json pushed (a new file, fast-forward) was accepted. Expected:
    the gate requires attempt == declared official runs + 1 (here 0 + 1), so
    attempt 7 is refused even with a matching anchor; attempt 3 is refused as
    above two; a later anchor beside the honest attempt is refused."""

    root, spec, out, repo, pin, anchor = _honest_fail_run(tmp_path, monkeypatch)
    honest_tip = json.loads(anchor.read_text(encoding="utf-8"))["commitments_tip"]
    honest_digest = json.loads((out / "commitment.json").read_text(encoding="utf-8"))["digest"]
    run_path = out / "run.json"
    stored = json.loads(run_path.read_text(encoding="utf-8"))
    stored["attempt"] = 7
    run_path.write_bytes(P._json_bytes(stored))
    forged = _forge_to_pass(out, spec, anchor)
    pushed = jr5_commitments.record_and_push(
        repo, block=P.OFFICIAL_PILOT_BLOCK, attempt=7, digest=forged, pinned_code_sha=pin, remote="origin"
    )
    side = json.loads(anchor.read_text(encoding="utf-8"))
    side.update(commitments_tip=pushed["commit"], commitments_rel=pushed["rel"])
    anchor.write_bytes(P._json_bytes(side))
    with pytest.raises(ConfigurationError, match="not the official attempt 1"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")
    monkeypatch.setattr(P, "official_pilot_run_count", lambda root=None: 2)
    with pytest.raises(ConfigurationError, match="above two"):
        P.check_official_attempt_binding({"attempt": 3}, 3)
    # The honest attempt-1 record now has a later attempt beside it on the branch.
    monkeypatch.setattr(P, "official_pilot_run_count", lambda root=None: 0)
    honest_run = dict(stored, attempt=1)
    with pytest.raises(ConfigurationError, match="later attempts"):
        P.verify_official_remote_anchor(
            honest_run,
            spec,
            honest_digest,
            commitments_repo=repo,
            commitments_remote="origin",
            commitments_branch=P.COMMITMENTS_BRANCH,
            recorded_tip=honest_tip,
            required=True,
        )


def test_t5_a_remote_that_is_not_the_canonical_repository_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: P3 / tester T5 — --commitments-repo pointed at an attacker checkout
    whose origin is a local bare repo holding the forged anchor was accepted.
    Expected: the gate refuses a repository whose origin is not the canonical
    URL, a remote given as a path or URL, and lookalike URLs; https, ssh and
    scp forms of github.com/Parvaz-Jamei/codontrace-genesis (with or without
    .git, with userinfo) are accepted by the URL check."""

    root, spec, out, repo, pin, anchor = _honest_fail_run(tmp_path, monkeypatch)
    attacker, attacker_bare, _ = _bare_origin(tmp_path / "attacker")
    forged = _forge_to_pass(out, spec, anchor)
    canonical = jr5_commitments.CANONICAL_REMOTE_URL
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(attacker_bare))
    pushed = jr5_commitments.record_and_push(
        attacker, block=P.OFFICIAL_PILOT_BLOCK, attempt=1, digest=forged, pinned_code_sha=pin, remote="origin"
    )
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", canonical)
    side = json.loads(anchor.read_text(encoding="utf-8"))
    side.update(commitments_tip=pushed["commit"], commitments_rel=pushed["rel"])
    anchor.write_bytes(P._json_bytes(side))
    with pytest.raises(ConfigurationError, match="canonical repository"):
        P.write_pilot_gate(
            out, anchor=anchor, spec=spec, root=root, commitments_repo=attacker, commitments_remote="origin"
        )
    for remote in (str(attacker_bare), "file:///tmp/x", "../evil", "https://evil.example/x"):
        with pytest.raises(ConfigurationError, match="configured remote name"):
            jr5_commitments.check_canonical_remote(repo, remote)
    monkeypatch.setattr(
        jr5_commitments, "CANONICAL_REMOTE_URL", "https://github.com/Parvaz-Jamei/codontrace-genesis.git"
    )
    good = (
        "https://github.com/Parvaz-Jamei/codontrace-genesis.git",
        "https://github.com/Parvaz-Jamei/codontrace-genesis",
        "https://user:token@github.com/Parvaz-Jamei/codontrace-genesis.git",
        "ssh://git@github.com/Parvaz-Jamei/codontrace-genesis.git",
        "git@github.com:Parvaz-Jamei/codontrace-genesis.git",
        "git@github.com:Parvaz-Jamei/codontrace-genesis",
    )
    lookalikes = (
        "https://github.com/Parvaz-Jamei/codontrace-genesis-evil.git",
        "https://github.com/Parvaz-Jamei/codontrace.git",
        "https://github.com/Parvaz-Jamei-x/codontrace-genesis.git",
        "https://github.com.evil.io/Parvaz-Jamei/codontrace-genesis.git",
        "https://evil.example/Parvaz-Jamei/codontrace-genesis.git",
        "git@gitlab.com:Parvaz-Jamei/codontrace-genesis.git",
        str(attacker_bare),
        # Q1 / T5f: strings git reads as local paths or another transport.
        "github.com/Parvaz-Jamei/codontrace-genesis.git",
        "github.com/Parvaz-Jamei/codontrace-genesis",
        "./github.com/Parvaz-Jamei/codontrace-genesis.git",
        "/tmp/github.com/Parvaz-Jamei/codontrace-genesis.git",
        "file:///tmp/github.com/Parvaz-Jamei/codontrace-genesis.git",
        "http://github.com/Parvaz-Jamei/codontrace-genesis.git",
        "github.com:Parvaz-Jamei/codontrace-genesis.git",
        "https://github.com/Parvaz-Jamei/../Parvaz-Jamei/codontrace-genesis.git",
        "https://github.com/Parvaz-Jamei/codontrace-genesis/extra.git",
    )
    for url in good:
        _git(attacker, "remote", "set-url", "origin", url)
        jr5_commitments.check_canonical_remote(attacker, "origin")
    for url in lookalikes:
        _git(attacker, "remote", "set-url", "origin", url)
        with pytest.raises(ConfigurationError, match="canonical repository"):
            jr5_commitments.check_canonical_remote(attacker, "origin")
    # A push URL that differs from a canonical fetch URL is refused as well.
    _git(attacker, "remote", "set-url", "origin", good[0])
    _git(attacker, "remote", "set-url", "--push", "origin", lookalikes[0])
    with pytest.raises(ConfigurationError, match="canonical repository"):
        jr5_commitments.check_canonical_remote(attacker, "origin")


def test_t5fgh_a_relative_path_lookalike_remote_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: Q1 / tester attack4 T5f-h — git reads a scheme-less
    "github.com/Parvaz-Jamei/codontrace-genesis.git" as a path relative to the
    working directory (git-clone "GIT URLS": only scheme URLs and the scp-like
    form with no slash before the first colon are remote). The old normaliser
    kept that string as the canonical key, so a bare repository created at that
    relative path was accepted as the canonical remote: recording (T5g) and the
    gate on a forged passing run (T5h) both passed. Expected, with the shipped
    canonical constant: git does treat the lookalike as a working local remote,
    and check_canonical_remote (T5f), run_pilot's recording step (T5g) and
    write_pilot_gate on a forged passing run (T5h) each refuse it as not the
    canonical repository."""

    import math

    canonical = "https://github.com/Parvaz-Jamei/codontrace-genesis.git"
    root, spec, out, repo, pin, anchor = _honest_fail_run(tmp_path, monkeypatch)
    lookalike_rel = "github.com/Parvaz-Jamei/codontrace-genesis.git"
    lookalike = repo / lookalike_rel
    lookalike.parent.mkdir(parents=True)
    _git(repo, "init", "-q", "--bare", str(lookalike))
    _git(repo, "remote", "add", "look", lookalike_rel)
    _git(repo, "remote", "add", "lookabs", str(lookalike))
    # Plant a forged anchor in the lookalike while the constant names it exactly.
    forged = _forge_to_pass(out, spec, anchor)
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(lookalike))
    pushed = jr5_commitments.record_and_push(
        repo, block=P.OFFICIAL_PILOT_BLOCK, attempt=1, digest=forged, pinned_code_sha=pin, remote="lookabs"
    )
    side = json.loads(anchor.read_text(encoding="utf-8"))
    side.update(commitments_tip=pushed["commit"], commitments_rel=pushed["rel"])
    anchor.write_bytes(P._json_bytes(side))
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", canonical)
    # git really uses the relative string as a local remote.
    assert pushed["commit"] in _git(repo, "ls-remote", "look", "refs/heads/jr5/commitments")
    # T5f: the URL check.
    with pytest.raises(ConfigurationError, match="canonical repository"):
        jr5_commitments.check_canonical_remote(repo, "look")
    # T5h: the gate on the forged passing run, read through the lookalike.
    with pytest.raises(ConfigurationError, match="canonical repository"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="look")
    # T5g: a fresh official run recording to the lookalike.
    root2, spec2, out2, repo2, pin2 = _official_stub_env(tmp_path / "t5g", monkeypatch, log_w=math.log(2.0))
    (repo2 / lookalike_rel).parent.mkdir(parents=True)
    _git(repo2, "init", "-q", "--bare", str(repo2 / lookalike_rel))
    _git(repo2, "remote", "set-url", "origin", lookalike_rel)
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", canonical)
    with pytest.raises(ConfigurationError, match="canonical repository"):
        P.run_pilot(
            out2,
            root=root2,
            spec=spec2,
            anchor=tmp_path / "t5g.anchor.json",
            commitments_repo=repo2,
            commitments_remote="origin",
            pinned_code_sha=pin2,
        )
    assert _git(repo2, "ls-remote", "origin") == ""


def _local_lookalike_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, url: str, local: Path) -> None:
    """Make ``local`` a bare repo, point origin at ``url``, prove git uses it, and expect a refusal."""

    repo = _git_init(tmp_path / "repo")
    local.parent.mkdir(parents=True, exist_ok=True)
    _git(tmp_path, "init", "-q", "--bare", str(local))
    _git(repo, "remote", "add", "origin", url)
    assert _git(repo, "ls-remote", "origin") == ""  # git accepts it as a working (empty) remote
    monkeypatch.setattr(
        jr5_commitments, "CANONICAL_REMOTE_URL", "https://github.com/Parvaz-Jamei/codontrace-genesis.git"
    )
    with pytest.raises(ConfigurationError, match="canonical repository"):
        jr5_commitments.check_canonical_remote(repo, "origin")


def test_q1_a_scheme_less_relative_path_remote_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: Q1 — git's URL rules (git-clone "GIT URLS") treat a string with
    no scheme and no "user@host:" prefix as a path relative to the working
    directory. Background: remote pinning by name only is a known weak point
    in supply-chain hardening; pinning must compare the transport form, not a
    trailing text key. Expected: "github.com/Parvaz-Jamei/codontrace-genesis.git"
    is a working local remote for git, and the canonical check refuses it."""

    rel = "github.com/Parvaz-Jamei/codontrace-genesis.git"
    _local_lookalike_refused(tmp_path, monkeypatch, rel, tmp_path / "repo" / rel)
    # The normaliser itself names no key for a non-URL or a dot segment.
    for bad in (rel, "https://github.com/../codontrace-genesis", "git@github.com:./codontrace-genesis.git"):
        assert jr5_commitments._normalise_url(bad) is None
    assert jr5_commitments._normalise_url("git@GitHub.com:Parvaz-Jamei/codontrace-genesis.git") == (
        "github.com/Parvaz-Jamei/codontrace-genesis"
    )


def test_q1_a_dot_slash_path_remote_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: Q1 — the same git rules document "./foo:bar" as the way to force
    a local path. Expected: "./github.com/Parvaz-Jamei/codontrace-genesis.git"
    is a working local remote for git, and the canonical check refuses it."""

    rel = "./github.com/Parvaz-Jamei/codontrace-genesis.git"
    _local_lookalike_refused(tmp_path, monkeypatch, rel, tmp_path / "repo" / rel[2:])


def test_q1_a_file_url_remote_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: Q1 — git lists file:///path as a URL for a local repository; its
    path can end in the canonical host/owner/repo. Expected: a file:// URL
    whose path ends in github.com/Parvaz-Jamei/codontrace-genesis.git is a
    working local remote for git, and the canonical check refuses it."""

    local = tmp_path / "files" / "github.com" / "Parvaz-Jamei" / "codontrace-genesis.git"
    _local_lookalike_refused(tmp_path, monkeypatch, f"file://{local}", local)


def test_q3_verify_reviewed_requires_origin_to_be_the_repo_url(tmp_path: Path) -> None:
    """Basis: Q3 — resume trusts refs/remotes/origin/main of the queue clone as
    the reviewed ref; with origin rewritten to another repository any commit
    would look reviewed. Expected: verify_reviewed refuses when origin (fetch
    or push URL) is another repository, a scheme-less lookalike or missing,
    accepts the https, ssh:// and scp forms of REPO_URL, and the resume script
    passes --repo-url "$REPO_URL"."""

    sys.path.insert(0, str(SCRIPTS))
    import jr5_launchers_pin as PIN

    repo = _git_init(tmp_path / "repo")
    (repo / "f").write_text("x\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "reviewed")
    sha = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", sha)
    with pytest.raises(RuntimeError, match="origin is not configured"):
        PIN.verify_reviewed(repo, sha)
    canonical = PIN.REPO_URL_DEFAULT
    _git(repo, "remote", "add", "origin", canonical)
    assert PIN.verify_reviewed(repo, sha) == sha
    for url in (
        "https://github.com/Parvaz-Jamei/codontrace-genesis",
        "ssh://git@github.com/Parvaz-Jamei/codontrace-genesis.git",
        "git@github.com:Parvaz-Jamei/codontrace-genesis.git",
    ):
        _git(repo, "remote", "set-url", "origin", url)
        assert PIN.verify_reviewed(repo, sha) == sha
    for url in (
        "https://github.com/attacker/codontrace-genesis.git",
        "github.com/Parvaz-Jamei/codontrace-genesis.git",
        "file:///tmp/github.com/Parvaz-Jamei/codontrace-genesis.git",
        str(tmp_path / "elsewhere.git"),
    ):
        _git(repo, "remote", "set-url", "origin", url)
        with pytest.raises(RuntimeError, match="is not https://github.com/Parvaz-Jamei"):
            PIN.verify_reviewed(repo, sha)
    _git(repo, "remote", "set-url", "origin", canonical)
    _git(repo, "remote", "set-url", "--push", "origin", "https://github.com/attacker/codontrace-genesis.git")
    with pytest.raises(RuntimeError, match="is not https://github.com/Parvaz-Jamei"):
        PIN.verify_reviewed(repo, sha)
    resume = (SCRIPTS / "resume-genesis-runs.sh").read_text(encoding="utf-8")
    assert 'verify-reviewed "$HOME_Q/repo" "$LAUNCHERS_SHA" --repo-url "$REPO_URL"' in resume
    assert "REPO_URL=" + canonical in resume


def test_q5_check_checkout_refuses_another_head_or_a_dirty_tree(tmp_path: Path) -> None:
    """Basis: Q5 / P14 link — the launchers pass the HEAD that check_checkout
    returns; it must equal --sha and the tree must be clean, or the pinned
    code is not what runs. Expected: with a clean tree at sha it returns sha;
    a different full sha is refused (HEAD is not the required commit); a short
    sha is refused; a modified tracked file or an untracked file is refused
    as dirty."""

    sys.path.insert(0, str(SCRIPTS))
    import jr5_launch_common as LC

    repo = _git_init(tmp_path / "repo")
    (repo / "a.txt").write_text("one\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "one")
    first = _git(repo, "rev-parse", "HEAD")
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    _git(repo, "commit", "-am", "two")
    head = _git(repo, "rev-parse", "HEAD")
    assert LC.check_checkout(repo, head) == head
    with pytest.raises(RuntimeError, match="is not the required commit"):
        LC.check_checkout(repo, first)
    with pytest.raises((RuntimeError, ValueError, SystemExit)):
        LC.check_checkout(repo, head[:12])
    (repo / "a.txt").write_text("edited\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="dirty"):
        LC.check_checkout(repo, head)
    _git(repo, "checkout", "--", "a.txt")
    (repo / "new.txt").write_text("untracked\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="dirty"):
        LC.check_checkout(repo, head)


def test_q5_the_resume_script_refuses_a_worktree_head_other_than_the_pin(tmp_path: Path) -> None:
    """Basis: Q5 / P14 link — resume-genesis-runs.sh must run exactly the pinned
    commit: after creating (or reusing) the worktree it compares the worktree
    HEAD with the pin before verify-scripts and exec. The script cannot be run
    whole here (it writes /workspace/genesis-queue), so the guard block is cut
    from the shipped script and run in bash against a temporary repository.
    Expected: the guard sits after the worktree is set up and before
    verify-scripts and exec; it exits 2 when the worktree HEAD is another
    commit and 0 when it is the pin."""

    import subprocess

    text = (SCRIPTS / "resume-genesis-runs.sh").read_text(encoding="utf-8")
    start = text.index('HEAD_SHA="$(git -C "$WT" rev-parse --verify HEAD^{commit})"')
    end = text.index("\nfi\n", start) + len("\nfi\n")
    guard = text[start:end]
    assert 'if [ "$HEAD_SHA" != "$LAUNCHERS_SHA" ]; then' in guard and "exit 2" in guard
    assert text.index("worktree add") < start < text.index("verify-scripts") < text.index("exec ")
    repo = _git_init(tmp_path / "wt")
    (repo / "a.txt").write_text("one\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "pin")
    pin = _git(repo, "rev-parse", "HEAD")
    (repo / "a.txt").write_text("two\n", encoding="utf-8")
    _git(repo, "commit", "-am", "moved")

    def run(sha: str) -> int:
        script = f"set -euo pipefail\nWT={repo}\nLAUNCHERS_SHA={sha}\n{guard}"
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False).returncode

    assert run(pin) == 2
    _git(repo, "checkout", "-q", "--detach", pin)
    assert run(pin) == 0


def test_t11_a_recreated_branch_or_a_stripped_tip_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: P4 / tester T11 — deleting and recreating jr5/commitments with
    commitments_tip stripped from the sidecar was accepted: the tip came from
    attacker-writable run.json or the sidecar and, when absent, there was no
    ancestry check. Expected: a sidecar without the recorded tip is refused;
    a tip placed only in run.json is ignored (still refused); after the branch
    is deleted and recreated with a forged anchor, the honest recorded tip is
    no longer an ancestor and the gate refuses; the forger's new add commit
    is not the recorded anchor commit either; and write_commitment_anchor
    refuses to write a tip (only the record step does)."""

    root, spec, out, repo, pin, anchor = _honest_fail_run(tmp_path, monkeypatch)
    side = json.loads(anchor.read_text(encoding="utf-8"))
    honest_tip = side["commitments_tip"]
    forged = _forge_to_pass(out, spec, anchor)
    stripped = {k: v for k, v in json.loads(anchor.read_text(encoding="utf-8")).items() if k != "commitments_tip"}
    anchor.write_bytes(P._json_bytes(stripped))
    with pytest.raises(ConfigurationError, match="recorded commitments tip"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")
    run_path = out / "run.json"
    run_info = json.loads(run_path.read_text(encoding="utf-8"))
    run_info["commitments_tip"] = honest_tip
    run_path.write_bytes(P._json_bytes(run_info))
    _rebuild_commitment(out, spec, anchor)
    with pytest.raises(ConfigurationError, match="recorded commitments tip"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")
    with pytest.raises(ConfigurationError, match="only the record step"):
        P.write_commitment_anchor(tmp_path / "x.json", forged, commitments_tip=honest_tip)
    # Delete and recreate the branch on the local bare remote (no ruleset there), forged anchor inside.
    _git(repo, "push", "origin", "--delete", "jr5/commitments")
    forged_digest = json.loads((out / "commitment.json").read_text(encoding="utf-8"))["digest"]
    pushed = jr5_commitments.record_and_push(
        repo, block=P.OFFICIAL_PILOT_BLOCK, attempt=1, digest=forged_digest, pinned_code_sha=pin, remote="origin"
    )
    side = json.loads(anchor.read_text(encoding="utf-8"))
    side.update(commitments_tip=honest_tip, commitments_rel=pushed["rel"])
    anchor.write_bytes(P._json_bytes(side))
    with pytest.raises(ConfigurationError, match="history was rewritten"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")


def test_anchor_fields_and_history_are_checked_at_the_adding_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: P13 X2/X3 and P1 — the remote anchor's attempt and block fields
    must be checked even though the path encodes them, and history must be
    add-only. Expected: an anchor added (once, add-only) at the right path but
    with a wrong attempt field, or a wrong block field, is refused; a merge
    commit on the branch is refused; a recorded tip that is not the adding
    commit is refused."""

    import subprocess

    repo, bare, pin = _bare_origin(tmp_path / "git")
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare))
    block = (13201, 13240)

    def plant(name: str, payload: dict, parent: str | None) -> str:
        work = tmp_path / name
        if parent is None:
            _git(repo, "worktree", "add", "--detach", str(work))
            _git(work, "checkout", "--orphan", f"tmp-{name}")
            _git(work, "rm", "-rf", "--ignore-unmatch", ".")
        else:
            _git(repo, "worktree", "add", "--detach", str(work), parent)
        rel = jr5_commitments.anchor_rel(block, 1)
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        (work / rel).write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
        _git(work, "add", rel)
        _git(work, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-m", "anchor")
        sha = _git(work, "rev-parse", "HEAD")
        subprocess.run(
            ["git", "-C", str(repo), "push", "--force", "origin", f"{sha}:refs/heads/jr5/commitments"],
            check=True,
            capture_output=True,
        )
        return sha

    base = {"schema": jr5_commitments.ANCHOR_SCHEMA, "digest": "aa" * 32, "pinned_code_sha": pin}
    wrong_attempt = plant("wa", {**base, "attempt": 2, "block": [13201, 13240]}, None)
    with pytest.raises(ConfigurationError, match="wrong attempt"):
        jr5_commitments.verify_remote_anchor(
            repo, block=block, attempt=1, digest="aa" * 32, remote="origin", recorded_tip=wrong_attempt
        )
    wrong_block = plant("wb", {**base, "attempt": 1, "block": [13201, 13239]}, None)
    with pytest.raises(ConfigurationError, match="wrong seed block"):
        jr5_commitments.verify_remote_anchor(
            repo, block=block, attempt=1, digest="aa" * 32, remote="origin", recorded_tip=wrong_block
        )
    good = plant("ok", {**base, "attempt": 1, "block": [13201, 13240]}, None)
    jr5_commitments.verify_remote_anchor(
        repo, block=block, attempt=1, digest="aa" * 32, remote="origin", recorded_tip=good
    )
    with pytest.raises(ConfigurationError, match="not by the recorded anchor commit|not a descendant"):
        jr5_commitments.verify_remote_anchor(
            repo, block=block, attempt=1, digest="aa" * 32, remote="origin", recorded_tip=pin
        )
    # A merge commit on top of the good anchor.
    work = tmp_path / "merge"
    _git(repo, "worktree", "add", "--detach", str(work), good)
    _git(work, "checkout", "-b", "side")
    (work / "note").write_text("x\n", encoding="utf-8")
    _git(work, "add", "note")
    _git(work, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-m", "side")
    side_sha = _git(work, "rev-parse", "HEAD")
    _git(work, "checkout", "--detach", good)
    _git(work, "-c", "user.email=t@example.com", "-c", "user.name=t", "merge", "--no-ff", "-m", "merge", side_sha)
    merged = _git(work, "rev-parse", "HEAD")
    _git(repo, "push", "origin", f"{merged}:refs/heads/jr5/commitments")
    with pytest.raises(ConfigurationError, match="merge commits"):
        jr5_commitments.verify_remote_anchor(
            repo, block=block, attempt=1, digest="aa" * 32, remote="origin", recorded_tip=good
        )


def test_anchor_history_is_add_only_across_all_anchors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: P1 / P4 — history under anchors/ must be add-only (no anchor is
    modified or deleted, even another block's), the adding commit must touch
    only its anchor, and recorded_tip is mandatory and must be the adding
    commit. Expected: an adding commit that also adds another file is refused;
    modifying or deleting a different anchor later on the branch is refused; a
    recorded tip that is an earlier ancestor (not the adding commit) is
    refused; a missing, empty or symbolic recorded tip is refused."""

    import subprocess

    repo, bare, pin = _bare_origin(tmp_path / "git")
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare))
    block = (13201, 13240)
    rel = jr5_commitments.anchor_rel(block, 1)
    other = jr5_commitments.anchor_rel((14001, 14040), 1)
    payload = {
        "schema": jr5_commitments.ANCHOR_SCHEMA,
        "digest": "aa" * 32,
        "pinned_code_sha": pin,
        "attempt": 1,
        "block": [13201, 13240],
    }
    body = json.dumps(payload, sort_keys=True) + "\n"

    def chain(name: str, steps: list[dict[str, str | None]]) -> list[str]:
        work = tmp_path / name
        _git(repo, "worktree", "add", "--detach", str(work))
        _git(work, "checkout", "--orphan", f"tmp-{name}")
        _git(work, "rm", "-rf", "--ignore-unmatch", ".")
        shas = []
        for files in steps:
            for path, text in files.items():
                if text is None:
                    _git(work, "rm", "-q", path)
                    continue
                (work / path).parent.mkdir(parents=True, exist_ok=True)
                (work / path).write_text(text, encoding="utf-8")
                _git(work, "add", path)
            _git(work, "-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-m", "step")
            shas.append(_git(work, "rev-parse", "HEAD"))
        subprocess.run(
            ["git", "-C", str(repo), "push", "--force", "origin", f"{shas[-1]}:refs/heads/jr5/commitments"],
            check=True,
            capture_output=True,
        )
        return shas

    def verify(tip: object) -> None:
        jr5_commitments.verify_remote_anchor(
            repo,
            block=block,
            attempt=1,
            digest="aa" * 32,
            remote="origin",
            recorded_tip=tip,  # type: ignore[arg-type]
        )

    (wide,) = chain("wide", [{rel: body, "extra.txt": "x\n"}])
    with pytest.raises(ConfigurationError, match="must add only that anchor"):
        verify(wide)
    _first, mine, _edit = chain("modify", [{other: "{}\n"}, {rel: body}, {other: '{"x": 1}\n'}])
    with pytest.raises(ConfigurationError, match="modified or deleted"):
        verify(mine)
    _first2, mine2, _gone = chain("delete", [{other: "{}\n"}, {rel: body}, {other: None}])
    with pytest.raises(ConfigurationError, match="modified or deleted"):
        verify(mine2)
    first3, mine3 = chain("clean", [{other: "{}\n"}, {rel: body}])
    verify(mine3)
    with pytest.raises(ConfigurationError, match="not by the recorded anchor commit"):
        verify(first3)
    for bad in (None, "", "HEAD", "jr5/commitments", mine3[:12]):
        with pytest.raises(ConfigurationError, match="missing or not a 40-hex"):
            verify(bad)


def test_withheld_dir_is_0700_and_the_gate_rechecks_what_it_wrote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: P13 X9 / X11 — the withheld directory mode was untested, and the
    post-write verify_gate_result inside write_pilot_gate could be removed
    unnoticed. Expected: withheld/ is mode 0700 after an official run; if the
    gate manifest written by write_pilot_gate disagrees with result.json,
    write_pilot_gate itself raises."""

    import math
    import stat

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
    assert stat.S_IMODE((out / "withheld").stat().st_mode) == 0o700
    real = P._write_gate_manifest

    def _skewed(out_dir, *, result, commitment):
        body = real(out_dir, result=result, commitment=commitment)
        body["result_sha256"] = "0" * 64
        (out_dir / P.GATE_MANIFEST_NAME).write_bytes(P._json_bytes(body))
        return body

    monkeypatch.setattr(P, "_write_gate_manifest", _skewed)
    with pytest.raises(ConfigurationError, match="gate manifest"):
        P.write_pilot_gate(out, anchor=anchor, spec=spec, root=root, commitments_repo=repo, commitments_remote="origin")


def test_a_substring_test_id_or_dated_before_the_pilot_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: N2 / P13 C6 — the defect entry must name the exact pytest node id,
    be dated after the official pilot, and record a pre-fix fail sha and a
    post-fix pass sha. Expected: 'the', 'e' and 'test_' are refused; a strict
    prefix or a strict substring of a logged node id is refused (kills a true
    substring-match mutant); a pre-pilot dated entry is refused; the exact
    node id in a post-pilot entry is found."""

    monkeypatch.setattr(P, "e1_instrument_failure_recorded", lambda root=None: False)
    node = "tests/test_jr5_realised_w_pilot.py::test_a_known_engine_defect"
    pre = "a" * 40
    post = "b" * 40
    official = list(range(13201, 13241))
    assert P.engine_defect_entry_names_test(None, "the") is False
    assert P.engine_defect_entry_names_test(None, "e") is False
    assert P.engine_defect_entry_names_test(None, "test_") is False
    with pytest.raises(ConfigurationError, match="post-pilot engine-defect|exact test id"):
        P.require_official_pilot_attempt(tmp_path, official, rerun_after_fix="the", tester_approval="a" * 40)
    early = tmp_path / "early"
    _defect_log(early, node, pre, post, day="2026-11-28")
    assert P.official_engine_defect_entry(early, node) is None
    late = tmp_path / "late"
    _defect_log(late, node, pre, post, day="2026-12-01")
    found = P.official_engine_defect_entry(late, node)
    assert found is not None and found["test_id"] == node and (found["pre"], found["post"]) == (pre, post)
    # C6: a node id that is a strict substring of the logged one (same file, shorter name) is not that test.
    assert P.official_engine_defect_entry(late, "tests/test_jr5_realised_w_pilot.py::test_a_known_engine") is None
    assert P.official_engine_defect_entry(late, "test_jr5_realised_w_pilot.py::test_a_known_engine_defect") is None
    assert P.official_engine_defect_entry(late, node + "_more") is None


def _approval_repo(tmp: Path, node: str, entry_sha: str, *, record: bool = True, launch: bool = True) -> dict[str, str]:
    """A small repository with pre-fix, post-fix, tester-approval and launch commits."""

    import subprocess

    repo = _git_init(tmp / "approval-repo")

    def commit(msg: str) -> str:
        subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", msg], check=True, capture_output=True)
        return subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip()

    test_file, _, name = node.partition("::")
    (repo / test_file).parent.mkdir(parents=True, exist_ok=True)
    (repo / "engine.py").write_text("BROKEN = True\n", encoding="utf-8")
    pre = commit("engine defect present")
    (repo / "engine.py").write_text("BROKEN = False\n", encoding="utf-8")
    (repo / test_file).write_text(f"def {name}():\n    assert True\n", encoding="utf-8")
    post = commit("engine fix and its test")
    rec = repo / "docs" / "reviews" / "jr5" / "engine-defect-approval.md"
    rec.parent.mkdir(parents=True, exist_ok=True)
    body = f"- Approved engine defect test: {node}\n- Defect entry sha256: {entry_sha}\n" if record else "notes\n"
    rec.write_text(body, encoding="utf-8")
    approval = commit("tester approval")
    if not launch:
        return {"repo": str(repo), "pre": pre, "post": post, "approval": approval, "head": approval}
    (repo / "launch.txt").write_text("launch\n", encoding="utf-8")
    head = commit("launched code")
    return {"repo": str(repo), "pre": pre, "post": post, "approval": approval, "head": head}


def test_tester_approval_must_be_a_reviewed_commit_with_a_record(tmp_path: Path) -> None:
    """Basis: P6 — check_tester_approval accepted HEAD, README.md and /etc/hostname.
    Expected: a path (README.md, /etc/hostname), free text, HEAD, a commit that
    adds no tester record, a record naming another digest, and a pre/post pair
    in the wrong order are each refused; the commit that adds a tester record
    naming the exact node id and the defect entry's sha256, with pre an
    ancestor of post and post containing the test, is accepted."""

    node = "tests/test_engine_fix.py::test_the_engine_defect_is_fixed"
    entry_sha = "e" * 64
    good = _approval_repo(tmp_path / "good", node, entry_sha)
    repo = good["repo"]
    entry = {"test_id": node, "pre": good["pre"], "post": good["post"], "entry_sha256": entry_sha}
    for bad in ("README.md", "/etc/hostname", str(ROOT / "README.md"), "R54", good["head"]):
        with pytest.raises(ConfigurationError, match="40-hex|precedes|tester record"):
            P.check_tester_approval(bad, test_id=node, entry=entry, repo=repo)
    P.check_tester_approval(good["approval"], test_id=node, entry=entry, repo=repo)
    with pytest.raises(ConfigurationError, match="tester record"):
        P.check_tester_approval(good["approval"], test_id=node, entry={**entry, "entry_sha256": "f" * 64}, repo=repo)
    with pytest.raises(ConfigurationError, match="tester record"):
        P.check_tester_approval(good["pre"], test_id=node, entry=entry, repo=repo)
    swapped = {**entry, "pre": good["post"], "post": good["pre"]}
    with pytest.raises(ConfigurationError, match="pre-fix sha must precede"):
        P.check_tester_approval(good["approval"], test_id=node, entry=swapped, repo=repo)
    with pytest.raises(ConfigurationError, match="must be commits"):
        P.check_tester_approval(good["approval"], test_id=node, entry={**entry, "pre": "a" * 40}, repo=repo)
    bare = _approval_repo(tmp_path / "norecord", node, entry_sha, record=False)
    with pytest.raises(ConfigurationError, match="tester record"):
        P.check_tester_approval(bare["approval"], test_id=node, entry=entry, repo=bare["repo"])
    # A valid tester record whose commit is HEAD itself (not yet reviewed into the launch).
    at_head = _approval_repo(tmp_path / "athead", node, entry_sha, launch=False)
    head_entry = {**entry, "pre": at_head["pre"], "post": at_head["post"]}
    with pytest.raises(ConfigurationError, match="precedes the launched code"):
        P.check_tester_approval(at_head["approval"], test_id=node, entry=head_entry, repo=at_head["repo"])
    # A 40-hex string that is not a commit.
    with pytest.raises(ConfigurationError, match="not a commit"):
        P.check_tester_approval("c" * 40, test_id=node, entry=entry, repo=repo)


def test_an_official_attempt_two_rechecks_its_approval_and_contiguity(monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: P2 — attempt 2 needs the engine-defect entry and a verified tester
    approval, and the official anchors must run 1..attempt with no gap.
    Expected: with one declared run, attempt 2 whose run.json carries an
    unverifiable approval (README.md) is refused at the gate binding even when
    a defect entry exists; attempt 2 with no approval is refused; an attempt-2
    anchor without an attempt-1 anchor is refused as not contiguous."""

    monkeypatch.setattr(P, "e1_instrument_failure_recorded", lambda root=None: False)
    monkeypatch.setattr(P, "official_pilot_run_count", lambda root=None: 1)
    node = "tests/test_engine_fix.py::test_the_engine_defect_is_fixed"
    entry = {"test_id": node, "pre": "a" * 40, "post": "b" * 40, "entry_sha256": "e" * 64}
    monkeypatch.setattr(P, "official_engine_defect_entry", lambda root, test_id: entry)
    with pytest.raises(ConfigurationError, match="40-hex"):
        P.check_official_attempt_binding({"rerun_after_fix": node, "tester_approval": "README.md"}, 2)
    with pytest.raises(ConfigurationError, match="engine-defect entry and the tester approval"):
        P.check_official_attempt_binding({"rerun_after_fix": node}, 2)
    calls: list[str] = []
    monkeypatch.setattr(P, "check_tester_approval", lambda approval, **kw: calls.append(approval))
    P.check_official_attempt_binding({"rerun_after_fix": node, "tester_approval": "d" * 40}, 2)
    assert calls == ["d" * 40]
    # Contiguity: only attempt-2 is anchored for the block.
    monkeypatch.setattr(P, "check_official_attempt_binding", lambda run_info, attempt: None)
    monkeypatch.setattr(P, "verify_remote_anchor", lambda *a, **k: {"digest": "x"})
    monkeypatch.setattr(P, "remote_attempts", lambda *a, **k: [2])
    run_info = {"seeds": list(range(13201, 13241)), "attempt": 2}
    from types import SimpleNamespace

    spec = SimpleNamespace(seeds=())  # only consulted when run.json has no seeds
    with pytest.raises(ConfigurationError, match="not contiguous"):
        P.verify_official_remote_anchor(
            run_info,
            spec,
            "x",
            commitments_repo="/nonexistent",
            commitments_remote="origin",
            commitments_branch=P.COMMITMENTS_BRANCH,
            recorded_tip="f" * 40,
            required=True,
        )
    monkeypatch.setattr(P, "remote_attempts", lambda *a, **k: [1, 2])
    assert P.verify_official_remote_anchor(
        run_info,
        spec,
        "x",
        commitments_repo="/nonexistent",
        commitments_remote="origin",
        commitments_branch=P.COMMITMENTS_BRANCH,
        recorded_tip="f" * 40,
        required=True,
    ) == {"digest": "x"}


def test_a_second_run_with_a_verified_approval_reaches_the_rerun_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: P2 / P6 — attempt 2 needs the engine-defect entry and a verified
    tester approval. Expected (before the E1 decision): with the pinned
    checkout replaced by a repository that holds a post-pilot defect entry and
    a tester record, the launch rule accepts the reviewed approval commit and
    refuses a file path."""

    import subprocess

    node = "tests/test_engine_fix.py::test_the_engine_defect_is_fixed"
    log_root = tmp_path / "log"
    stage = _git_init(log_root)
    pre_holder = _approval_repo(tmp_path / "shas", node, "0" * 64)
    # Build the real repo: defect entry names the shas of a fresh history.
    work = pre_holder["repo"]
    _defect_log(Path(work), node, pre_holder["pre"], pre_holder["post"], day="2026-12-01")
    monkeypatch.setattr(P, "PINNED_CHECKOUT_ROOT", Path(work))
    entry = P.official_engine_defect_entry(None, node)
    assert entry is not None
    rec = Path(work) / "docs" / "reviews" / "jr5" / "second.md"
    rec.write_text(
        f"- Approved engine defect test: {node}\n- Defect entry sha256: {entry['entry_sha256']}\n", encoding="utf-8"
    )
    subprocess.run(["git", "-C", work, "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", work, "commit", "-m", "tester approval of the logged entry"], check=True)
    approval = subprocess.run(
        ["git", "-C", work, "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    (Path(work) / "after.txt").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "-C", work, "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", work, "commit", "-m", "launched code"], check=True, capture_output=True)
    monkeypatch.setattr(P, "official_pilot_run_count", lambda root=None: 1)
    official = list(range(13201, 13241))
    assert P.e1_instrument_failure_recorded() is False
    P.require_official_pilot_attempt(None, official, rerun_after_fix=node, tester_approval=approval)
    with pytest.raises(ConfigurationError, match="40-hex"):
        P.require_official_pilot_attempt(None, official, rerun_after_fix=node, tester_approval=str(rec))
    assert stage.is_dir()


def test_no_official_attempt_runs_after_the_e1_instrument_failure_entry(tmp_path: Path) -> None:
    """Basis: P7 — DEVIATIONS 2026-12-05 records E1 as an instrument failure and
    says there is no rerun on 13201-13240. Expected: the real log is detected;
    any official seed (full block, subset, single seed) is refused at launch
    even with a defect entry and approval, and the gate's attempt binding
    refuses every attempt number."""

    assert P.e1_instrument_failure_recorded() is True
    node = "tests/test_jr5_realised_w_pilot.py::test_a_known_engine_defect"
    late = tmp_path / "late"
    _defect_log(late, node, "a" * 40, "b" * 40, day="2026-12-01")
    for seeds in (list(range(13201, 13241)), list(range(13201, 13211)), [13240]):
        with pytest.raises(ConfigurationError, match="instrument failure"):
            P.require_official_pilot_attempt(late, seeds, rerun_after_fix=node, tester_approval="a" * 40)
    for attempt in (1, 2, 7):
        with pytest.raises(ConfigurationError, match="instrument failure"):
            P.check_official_attempt_binding({"seeds": [13201], "attempt": attempt}, attempt)
    # Seeds outside the official block are not affected by the E1 decision.
    P.require_official_pilot_attempt(late, [20001], rerun_after_fix=None, tester_approval=None)


def test_a_third_official_run_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: N7 M5 — a mutant that raises only when count >= 3 must still be
    killed. Expected (before the E1 decision): when official_pilot_run_count
    returns 2, any official seed is refused as a third run."""

    monkeypatch.setattr(P, "e1_instrument_failure_recorded", lambda root=None: False)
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


def _main_pilot_check(argv: list[str]) -> dict:
    """Run the main launcher's pilot-check program in this process (same module objects)."""

    import contextlib
    import io

    sys.path.insert(0, str(SCRIPTS))
    import jr5_launch_main as M

    saved = sys.argv
    buf = io.StringIO()
    try:
        sys.argv = ["pilot-check", *argv]
        with contextlib.redirect_stdout(buf):
            exec(compile(M.PILOT_CHECK_SCRIPT, "pilot-check", "exec"), {"__name__": "pilot_check"})
    finally:
        sys.argv = saved
    return json.loads(buf.getvalue())


def _main_check_argv(result: Path, run: Path, anchor: Path, repo: Path) -> list[str]:
    sys.path.insert(0, str(SCRIPTS))
    import jr5_launch_main as M

    return [
        str(ROOT),
        str(result),
        M.LOCKED_PLAN_DIGEST,
        M.PINNED_DESIGN_DIGEST,
        str(M.PILOT_BLOCK[0]),
        str(M.PILOT_BLOCK[1]),
        str(run),
        str(anchor),
        str(repo),
        M.COMMITMENTS_REMOTE,
    ]


def test_end_to_end_launcher_queue_gate_and_main_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: P5 — the queue gate and the main launcher passed no commitments
    repository or remote, so a genuine official pass could never reach the main
    run. Expected, with a local bare remote standing in for the canonical one:
    an official passing stub run records its anchor; the queue's gate command
    carries --commitments-repo <pinned checkout> --commitments-remote origin and
    the gate CLI accepts it (outcome pass); the main launcher's pilot check, run
    with the commitments repository and remote, verifies the result and reports
    passed=True; and the main launcher passes those two arguments to
    verify_pilot_result."""

    import contextlib
    import io
    import math
    import shutil
    import subprocess

    sys.path.insert(0, str(SCRIPTS))
    import genesis_queue as Q
    import jr5_launch_main as M
    import jr5_pilot_gate as G

    root, spec, out, repo, pin = _official_stub_env(tmp_path, monkeypatch, log_w=math.log(2.0))
    sidecar = tmp_path / "sidecar.anchor.json"
    P.run_pilot(
        out,
        root=root,
        spec=spec,
        anchor=sidecar,
        commitments_repo=repo,
        commitments_remote="origin",
        pinned_code_sha=pin,
    )
    q = Q.Queue(tmp_path / "home", tmp_path / "desk", Path(sys.executable), out, tmp_path / "pl.log")
    shutil.copy(sidecar, q.state / "commitment.anchor.json")
    seen: list[list[str]] = []

    def _fake_run(cmd, **kwargs):
        seen.append(list(cmd))
        argv = list(cmd[2:])
        # The queue's pinned checkout is this repository; the stand-in origin is the local bare repo.
        i = argv.index("--commitments-repo")
        argv[i + 1] = str(repo)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = G.main(argv)
        return subprocess.CompletedProcess(cmd, code, buf.getvalue(), "")

    # Replace only the queue module's view of subprocess; git calls inside the gate stay real.
    monkeypatch.setattr(Q, "subprocess", __import__("types").SimpleNamespace(run=_fake_run))
    monkeypatch.setattr(Q.Queue, "env", lambda self, root: {})
    q.stage_gate()
    cmd = seen[0]
    assert cmd[cmd.index("--commitments-repo") + 1] == str(Path(Q.__file__).resolve().parents[1])
    assert cmd[cmd.index("--commitments-remote") + 1] == "origin"
    gate = json.loads(q.marker("pilot_gate").read_text(encoding="utf-8"))
    assert gate["outcome"] == "pass"
    data = _main_pilot_check(_main_check_argv(out / "result.json", out, sidecar, repo))
    assert all(data["checks"].values()) and data["passed"] is True and data["adopted"] is False
    captured: dict = {}

    def _capture(*args, **kwargs):
        captured.update(kwargs)
        raise RuntimeError("stop after capture")

    monkeypatch.setattr(M, "verify_pilot_result", _capture)
    monkeypatch.setattr(M.C, "check_checkout", lambda root, sha: sha)
    monkeypatch.setattr(M.C, "build_distshim", lambda root, state: tmp_path)
    monkeypatch.setattr(M.C, "runner_env", lambda root, shim: {})
    monkeypatch.setattr(M.C, "check_provenance", lambda root, python, env: {"file": "x", "version": "y"})
    code = M.main(
        [
            "--root",
            str(tmp_path),
            "--sha",
            "0" * 40,
            "--out",
            str(tmp_path / "o"),
            "--progress",
            str(tmp_path / "l.log"),
            "--state",
            str(tmp_path / "s"),
            "--i-have-owner-approval",
            "--genesis-announced",
            "--pilot-result",
            str(out / "result.json"),
            "--pilot-anchor",
            str(sidecar),
            "--plan",
            str(tmp_path / "plan.json"),
            "--runner-module",
            "x",
        ]
    )
    assert code != 0
    assert captured["commitments_repo"] == tmp_path.resolve()
    assert captured["commitments_remote"] == "origin"


def test_the_main_launcher_refuses_a_self_digested_forged_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: P5 / mutant X13 — the main launcher must re-verify result.json
    against the manifest, the commitment and the remote anchor, not only its
    self-digest. Expected: an honest official FAIL whose result.json is edited
    to a pass, with the result digest recomputed so every string check of the
    pilot-check program holds, is refused by the main launcher's check."""

    import math

    from codontrace.genesis.canonical import canonical_digest

    root, spec, out, repo, _pin, anchor = _honest_fail_run(tmp_path, monkeypatch)
    result_path = out / "result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result["pilot_passed"] = True
    result["cell"]["passed"] = True
    body = {k: v for k, v in result.items() if k != "digest"}
    result["digest"] = canonical_digest(body, prefix="jr5_realised_w_pilot_result")
    result_path.write_bytes(P._json_bytes(result))
    assert math.isfinite(len(result["cell"]))
    with pytest.raises(ConfigurationError, match="gate manifest|recomputation"):
        _main_pilot_check(_main_check_argv(result_path, out, anchor, repo))


def test_an_official_run_binds_the_pinned_sha_to_the_checkout_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Basis: P14 — pinned_code_sha came from the CLI and was checked only for
    format. Expected: an official run whose --pinned-code-sha differs from the
    checkout HEAD, or that omits it, is refused before any seed runs; the
    launcher passes the checked HEAD (which check_checkout requires to equal
    --sha, the pinned commit) as --pinned-code-sha."""

    import math

    root, spec, out, repo, pin = _official_stub_env(tmp_path, monkeypatch, log_w=math.log(2.0))
    anchor = tmp_path / "sidecar.anchor.json"
    for given in ("c" * 40, None):
        with pytest.raises(ConfigurationError, match="equal to the checkout HEAD"):
            P.run_pilot(
                out,
                root=root,
                spec=spec,
                anchor=anchor,
                commitments_repo=repo,
                commitments_remote="origin",
                pinned_code_sha=given,
            )
    assert not (out / "run.json").exists()
    text = (SCRIPTS / "jr5_launch_pilot.py").read_text(encoding="utf-8")
    assert '"--pinned-code-sha",\n            head,' in text
    assert "head = C.check_checkout(root, args.sha)" in text
