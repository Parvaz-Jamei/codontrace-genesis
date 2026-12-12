"""JR5 preregistration v2 draft: hash freeze, fresh seed block and the derived values it states.

The v2 draft (docs/prereg/jr5/PREREG_V2.md) replaces the v1 founder genome after the
v1 realised-w pilot gate was recorded as an instrument failure, and moves every JR5 run
to a fresh seed block. These tests freeze the draft by hash (the same record format as
v1 record.json, written by ``python -m codontrace.preregistration hash``), prove the v2
seed block is disjoint from every range in use, check that v1 is untouched, and pin the
derived values the draft states. No engine step and no seed of any block is run.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from codontrace.preregistration import PreregistrationRecord
from codontrace.preregistration.manifest import hash_plan
from tests._jr5_e1_fit import MAX_ITER, TOL, fit_logit

ROOT = Path(__file__).resolve().parents[1]
PREREG_DIR = ROOT / "docs" / "prereg" / "jr5"
V2 = PREREG_DIR / "PREREG_V2.md"
V2_RECORD = PREREG_DIR / "PREREG_V2.record.json"

# Freeze of draft v2-d3. Any edit to a hashed file fails until a reviewed commit writes a new record.
V2_RECORD_DIGEST = "7ff547355ba7cd1a65827766a1304fe473df27a4267543e3d1cfbbd57406d85d"
V2_TEXT_SHA256 = "d5e7b384e182756a94ac1c968682b5e51c434a92a31dff10686e5389c4dd4d3e"
V1_PLAN_DIGEST = "577bd4ac643c02da6ab53976afbdbc216cacce95b5c68ba2a348c24cd226c382"
V1_CONSTANTS_SHA256 = "e27d3d9eae739097b6fa712ba6ae4f12f568c3479197c67db27bef7439fab026"

V2_RANGE = (14000, 14999)
V1_REGISTERED_RANGE = (13000, 13999)
# Unregistered seeds already run for the v1 diagnosis and probes: 20001-20020 (A/A share probes, the
# default-off helper's 20011 and 20013), 20101 (tests/test_jr5_pilot_diagnosis.py DIAG_SEED), 20501 and
# 20502 (census runs in docs/prereg/jr5/notes/NOTE.md, Task B L3).
V1_PROBE_RANGES = ((20001, 20020), (20101, 20101), (20501, 20502))
ENGINE_TEST_SEED_FLOOR = 40000  # tests/test_jr5_phase2b_self_mode.py _h_decay_seed and the 40001+ harmless tests

TABLE_RANGE_RE = re.compile(r"^\| ([^|]+?) \| `(\d+)\u2013(\d+)` \|", re.M)
# Same forms as tests/test_jr5_prereg.py: "a-b", "a\u2013b", "a...b", "a to b", and "seed(s) n".
ANY_RANGE_RE = re.compile(r"(?<![\d.])(\d{1,6})\s*(?:-|\u2013|\u2026|\.\.\.?|\bto\b)\s*(\d{1,6})(?![\d.])")
SINGLE_SEED_RE = re.compile(r"\bseeds?\s+(\d{1,6})(?![\d.])(?!\s*(?:-|\u2013|\u2026|\.\.|to\b)\s*\d)", re.IGNORECASE)


def _constants() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((PREREG_DIR / "jr5_prereg_constants.json").read_text(encoding="utf-8"))
    return data


def _v2_text() -> str:
    return V2.read_text(encoding="utf-8")


def _v2_blocks() -> dict[str, tuple[int, int]]:
    return {name.strip(): (int(lo), int(hi)) for name, lo, hi in TABLE_RANGE_RE.findall(_v2_text())}


def _overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return not (a[1] < b[0] or b[1] < a[0])


def test_v2_record_matches_fresh_file_hashes_and_the_pinned_digest() -> None:
    """Basis: v1 freezes its plan with a manifest of (path, sha256) pairs and a canonical digest over
    them (record.json, ``python -m codontrace.preregistration hash``). v2 uses the same record format.
    Expected: re-hashing every listed file from disk gives the recorded manifest exactly, and its digest
    is the pinned v2-d3 value, so no hashed file has changed since the freeze. Evidence entries (an external
    time-stamp may be added at the lock, PREREG_V2.md section 8 item 1) must attest this same digest."""

    record = PreregistrationRecord.from_json(V2_RECORD.read_text(encoding="utf-8"))
    paths = [path for path, _ in record.manifest.files]
    fresh = hash_plan(paths, root=ROOT, title=record.manifest.title)
    assert fresh.files == record.manifest.files
    assert fresh.digest == record.manifest.digest == V2_RECORD_DIGEST
    assert all(entry.digest == record.manifest.digest for entry in record.evidence)


def test_v2_record_pin_in_code_equals_the_test_pin() -> None:
    """Basis: the run path checks the record against src/codontrace/campaigns/jr5_v2_pin.py and this file
    checks it against V2_RECORD_DIGEST; both are outside the record (no file hashes its own digest).
    Expected: the two pins are equal and neither pin file is hashed by the record."""

    from codontrace.campaigns import jr5_v2_pin

    assert jr5_v2_pin.V2_RECORD_DIGEST == V2_RECORD_DIGEST
    record = PreregistrationRecord.from_json(V2_RECORD.read_text(encoding="utf-8"))
    hashed = {path for path, _ in record.manifest.files}
    assert "src/codontrace/campaigns/jr5_v2_pin.py" not in hashed and "tests/test_jr5_prereg_v2.py" not in hashed


def test_v2_record_hashes_the_draft_v1_and_the_cited_evidence() -> None:
    """Basis: PREREG_V2.md section 8 item 1 names what the freeze covers: the draft, the v1 text and
    constants it inherits, the claim path, the references, the review note whose decisions it carries,
    both proposal files, the v1 power script and the diagnosis script and tests, and (review of 4c310fd,
    L6) the v2 constants, the packaged runtime copy of the v1 constants, the registered fit and the JR5
    code the v2 runs use, and (review of ae35fc0, N3 and N8) the engine files the v2 founder relies on, the v2 code
    tests and their basis and analysis note. tests/test_jr5_prereg_v2.py itself holds the digest, so it cannot be
    hashed; every official run binds the checkout commit instead. With the H runners (jr5_v2_hp and
    jr5_v2_runners), expected: exactly those 32 paths, and the draft text has the pinned sha256."""

    record = PreregistrationRecord.from_json(V2_RECORD.read_text(encoding="utf-8"))
    assert {path for path, _ in record.manifest.files} == {
        "docs/prereg/jr5/PREREG_V2.md",
        "docs/prereg/jr5/PREREG.md",
        "docs/prereg/jr5/jr5_prereg_constants.json",
        "docs/prereg/jr5/RED_QUEEN_CLAIM_PATH.md",
        "docs/prereg/jr5/REFERENCES.md",
        "docs/prereg/jr5/notes/NOTE.md",
        "docs/prereg/jr5/proposals/EC3_HOMOZYGOUS_FOUNDER.md",
        "docs/prereg/jr5/proposals/PREREG_GAPS.md",
        "docs/prereg/jr5/scripts/e1_power_sim.py",
        "scripts/jr5_pilot_expected_w.py",
        "tests/test_jr5_pilot_diagnosis.py",
        "tests/test_jr5_ec3_homozygous_founder.py",
        "docs/prereg/jr5/jr5_prereg_v2_constants.json",
        "src/codontrace/claimgate/data/jr5_prereg_constants.json",
        "tests/_jr5_e1_fit.py",
        "src/codontrace/campaigns/jr5_v2.py",
        "src/codontrace/campaigns/jr5_realised_w_pilot.py",
        "src/codontrace/campaigns/jr5_e1_gate.py",
        "src/codontrace/claimgate/jr5_verdict.py",
        "src/codontrace/claimgate/jr5_v2_e2.py",
        "src/codontrace/genesis/closed_loop_hp_arm01.py",
        "src/codontrace/genesis/birth.py",
        "src/codontrace/genesis/population.py",
        "tests/test_jr5_v2_code.py",
        "docs/prereg/jr5/notes/V2_CODE_TESTS.md",
        "docs/prereg/jr5/DEVIATIONS_V2.md",
        "src/codontrace/campaigns/jr5_v2_lock.py",
        "src/codontrace/campaigns/jr5_v2_chain.py",
        "scripts/jr5_v2_chain.py",
        "src/codontrace/campaigns/jr5_v2_hp.py",
        "src/codontrace/campaigns/jr5_v2_runners.py",
        "src/codontrace/campaigns/jr5_commitments.py",
    }
    assert hashlib.sha256(V2.read_bytes()).hexdigest() == V2_TEXT_SHA256


def test_v1_lock_is_untouched_by_v2() -> None:
    """Basis: the owner decision keeps v1 as the historical record; the draft says PREREG.md, the
    constants, record.json, the plan digest and the constants sha256 are unchanged. Expected: the v1
    record lists no v2 file, its plan digest (all files but DEVIATIONS.md) is still 577bd4ac..., the
    constants file still hashes to e27d3d9e..., and v1 record.json still matches fresh hashes."""

    from codontrace.preregistration.jr5_locked_plan import plan_digest_from_files

    v1 = PreregistrationRecord.from_json((PREREG_DIR / "record.json").read_text(encoding="utf-8"))
    names = {path for path, _ in v1.manifest.files}
    assert not any("PREREG_V2" in name or "/proposals/" in name for name in names)
    assert plan_digest_from_files(v1.manifest.files, v1.manifest.title) == V1_PLAN_DIGEST
    constants = (PREREG_DIR / "jr5_prereg_constants.json").read_bytes()
    assert hashlib.sha256(constants).hexdigest() == V1_CONSTANTS_SHA256
    assert hash_plan([p for p, _ in v1.manifest.files], root=ROOT, title=v1.manifest.title).digest == (
        v1.manifest.digest
    )


def test_v2_seed_table_keeps_the_v1_layout_inside_the_fresh_range() -> None:
    """Basis: PREREG_V2.md section 5 keeps the v1 block layout (60-seed confirmatory vector, 40 E1
    populations per sex ratio, 40 realised-w pilot populations, 30 horizon pilot seeds) and moves it to
    14000-14999. Expected: four table blocks whose sizes equal the v1 constants' block sizes, all inside
    the v2 range and pairwise disjoint."""

    seeds = _constants()["seeds"]
    blocks = _v2_blocks()
    v1_size = {
        "Confirmatory": seeds["confirmatory_block"],
        "E1 calibration": seeds["e1_calibration_block"],
        "Realised-w pilot": seeds["realised_w_pilot_block"],
        "Horizon pilot": seeds["pilot_block"],
    }
    assert set(blocks) == set(v1_size)
    for name, (lo, hi) in blocks.items():
        assert hi - lo == v1_size[name][1] - v1_size[name][0]
        assert V2_RANGE[0] <= lo <= hi <= V2_RANGE[1]
    assert blocks["Confirmatory"][1] - blocks["Confirmatory"][0] + 1 == _constants()["e2"]["seeds_per_cell"] == 60
    gate = _constants()["gate_e1"]
    calib = blocks["E1 calibration"]
    assert calib[1] - calib[0] + 1 == gate["populations_per_cell"] * len(gate["sex_ratios"]) == 80
    values = sorted(blocks.values())
    assert all(a[1] < b[0] for a, b in zip(values, values[1:], strict=False))


def test_v2_seed_blocks_are_disjoint_from_every_range_in_use() -> None:
    """Basis: the owner asked for a fresh, unregistered range disjoint from 0-149, the v1 pilot seeds,
    the 20001-20020 probes and every range registered or sealed. Expected: no v2 block overlaps a v1 JR5
    block, the 13000-13999 range v1 kept for registered JR5 runs, any v1 sealed range, the unregistered
    probe seeds, the engine-test seeds at 40000 and above, or any range or single seed written in any
    other docs/**/*PREREG*.md file (backticked or plain)."""

    seeds = _constants()["seeds"]
    used: list[tuple[tuple[int, int], str]] = [
        (tuple(seeds[k]), k)
        for k in ("confirmatory_block", "e1_calibration_block", "pilot_block", "realised_w_pilot_block")
    ]
    used += [((lo, hi), "sealed") for lo, hi in seeds["sealed_ranges"]]
    used += [(V1_REGISTERED_RANGE, "v1 registered range"), ((ENGINE_TEST_SEED_FLOOR, 10**9), "engine tests")]
    used += [(r, "v1 probes") for r in V1_PROBE_RANGES]
    for doc in sorted((ROOT / "docs").rglob("*PREREG*.md")):
        if doc == V2:
            continue
        text = doc.read_text(encoding="utf-8")
        used += [((int(a), int(b)), str(doc)) for a, b in ANY_RANGE_RE.findall(text) if int(a) <= int(b)]
        used += [((int(a), int(a)), str(doc)) for a in SINGLE_SEED_RE.findall(text)]
    assert len(used) > 100
    for name, block in _v2_blocks().items():
        for other, source in used:
            assert not _overlaps(block, other), (name, block, other, source)
    assert (0, 149) in [tuple(r) for r in seeds["sealed_ranges"]]
    assert not _overlaps(V2_RANGE, V1_REGISTERED_RANGE)


def test_v2_world_size_rule_gives_38_at_n200_and_19_at_n50() -> None:
    """Basis: the pinned v1 design entry fixes world_size = ceil(sqrt((1 + b) N)) with b = 6 (one cell
    for every organism alive in a step) and the runner's room check world_size^2 >= max(3, 1 + b) N.
    Expected: ceil(sqrt(1400)) = 38, the pinned value, and ceil(sqrt(350)) = ceil(18.708) = 19 at N = 50,
    the smallest side that passes the room check there (18^2 = 324 < 350 <= 361)."""

    from codontrace.campaigns.jr5_realised_w_pilot import PILOT_POPULATION_DESIGN

    design = PILOT_POPULATION_DESIGN
    assert design is not None and design.brood_size == 6 and design.soft_k_multiple == 1 + design.brood_size
    side = {n: math.ceil(math.sqrt((1 + design.brood_size) * n)) for n in (200, 50)}
    assert side == {200: 38, 50: 19}
    assert side[200] == design.world_size
    assert (side[50] - 1) ** 2 < 7 * 50 <= side[50] ** 2
    assert "ceil(sqrt((1 + b) x 50)) = ceil(18.71) = 19" in _v2_text()


def _expected_counts(q0: Fraction, m: float, t: int, n: float = 200.0) -> tuple[list[Fraction], np.ndarray]:
    """Noise-free asexual counts under recessive sterility at the executed pair (PREREG_V2.md section 1):
    the sterile allele share among fertile parents' gametes follows q_g = q_{g-1} / (1 + q_{g-1})."""

    q, aa = q0, [Fraction(0)]
    for _ in range(t):
        aa.append(q * q)
        q = q / (1 + q)
    cost = 1 / (1 - Fraction(m).limit_denominator())
    w = [cost / (1 - aa[g - 1]) for g in range(1, t + 1)]
    logit = [math.log(0.2 / 0.8)]
    for value in w:
        logit.append(logit[-1] + math.log(float(value)))
    return w, np.array([n / (1.0 + math.exp(-v)) for v in logit])


@pytest.mark.parametrize(
    ("m", "t", "lo", "hi", "bias_reduced_ratio"), [(0.5, 5, 1.8, 2.2, 1.99608), (0.25, 11, 1.2, 1.4667, 1.33282)]
)
def test_v2_founder_gives_the_cost_of_males_exactly_in_expectation(
    m: float, t: int, lo: float, hi: float, bias_reduced_ratio: float
) -> None:
    """Basis: the v2 founder is 111/111 at codon pair 0 (PREREG_V2.md section 2), so every zygote has
    COPY_SELF at the executed pair, the sterile allele starts at q0 = 0 and host mutation is 0 in the E1
    arm: F_g = 0 for every g and w_g = 1/(1 - m) at every step (2 at m = 0.5, 4/3 at m = 0.25). The
    plain logit MLE fits noise-free logit-linear counts exactly, so its exp(slope) is 1/(1 - m). The
    registered bias-reduced fit shrinks the slope slightly on these non-integer counts; computed with
    tests/_jr5_e1_fit.py it gives 1.99608 (T = 5) and 1.33282 (T = 11), well inside the gate bounds.
    The v1 founder (q0 = 1/2) gives 2.2685 instead (tests/test_jr5_pilot_diagnosis.py). That every
    gamete pairing of two v2 founders keeps COPY_SELF at both executed tokens is checked by
    tests/test_jr5_ec3_homozygous_founder.py."""

    assert "111 111 000 000 000" in _v2_text()
    w, counts = _expected_counts(Fraction(0), m, t)
    assert w == [1 / (1 - Fraction(m).limit_denominator())] * t
    x = np.arange(t + 1.0)
    totals = np.full(t + 1, 200.0)
    plain = math.exp(float(fit_logit(counts, totals, x, bias_reduced=False, tol=TOL, max_iter=MAX_ITER)[1]))
    reduced = math.exp(float(fit_logit(counts, totals, x, bias_reduced=True, tol=TOL, max_iter=MAX_ITER)[1]))
    assert plain == pytest.approx(1 / (1 - m), rel=1e-9)
    assert reduced == pytest.approx(bias_reduced_ratio, abs=5e-5)
    assert lo < reduced < hi


def test_strict_coding_prefix_reading_would_add_a_third_arm_difference() -> None:
    """Basis: PREREG_V2.md section 2 rejects the strict reading of "coding prefix" (codon 4 equal to the
    mating locus) because the locus differs between self and outcross arms, and the registered arms
    differ only in the outcross locus and the mating-type set. Expected: the constants list exactly
    those two differences, the two locus values differ, and other settings are shared."""

    modes = _constants()["host_mating_arm_modes"]["engine_config"]
    assert modes["arm_differences"] == ["outcross_locus", "mating_type_set"]
    assert modes["other_settings_shared"] is True
    assert modes["outcross_locus"]["obligate_self"] != modes["outcross_locus"]["obligate_outcross"]


def test_e2_mutant_is_the_asexual_line_by_the_registered_engine_modes() -> None:
    """Basis: PREREG_V2.md gap 6 derives the E2 mutant from the v1 constants: the invasion arm has no
    self mode, the asexual mode is the only uniparental mode without one, E1 calibrates the all-female
    asexual line, and the intro frequency equals the E1 founder frequency. Expected: those four facts
    hold, and the marker stride 1/0.2 = 5 gives 40 mutants at N = 200 and 10 at N = 50."""

    c = _constants()
    modes = c["host_mating_arm_modes"]
    assert modes["mixed_invasion"]["self_mode"] is None
    assert modes["asexual"]["self_mode"] is None and modes["asexual"]["makes_sons"] is False
    assert modes["obligate_self"]["self_mode"] == "hermaphrodite_selfing_sexes_on"
    assert c["gate_e1"]["founder"] == "all_female_asexual"
    p0 = c["e2"]["intro_frequency"]
    assert p0 == c["gate_e1"]["founder_uniparental_frequency"] == 0.2
    stride = round(1 / p0)
    assert stride == 5
    assert [sum(1 for i in range(n) if i % stride == 0) for n in (200, 50)] == [40, 10]


def test_tenability_figures_stated_for_the_virulence_levels() -> None:
    """Basis: with brood b = 6 and contact rate c = 1 a fully matched outcrossing line keeps
    b (1 - m) e^-c offspring per adult; low virulence kills a matched host with q = 0.25, and the share
    of hosts hit at least once is 1 - e^-1 (PREREG_V2.md gap 3). Expected: 6 x 0.5 x e^-1 = 1.104 and
    6 x 0.75 x e^-1 = 1.655, both >= 1, and 1 - 0.25 (1 - e^-1) = 0.842, as written in the draft."""

    keep = {m: 6 * (1 - m) * math.exp(-1) for m in (0.5, 0.25)}
    assert round(keep[0.5], 2) == 1.10 and round(keep[0.25], 2) == 1.66
    assert min(keep.values()) >= 1
    survival = 1 - 0.25 * (1 - math.exp(-1))
    assert round(survival, 3) == 0.842
    text = _v2_text()
    assert "b (1 - m) e^-1 = 1.10 >= 1" in text and "(1.66 at m = 0.25)" in text
    assert "1 - 0.25 (1 - e^-1) = 0.842" in text


def test_v2_is_a_draft_with_owner_approved_decisions() -> None:
    """Basis: review of 4c310fd, F5, and the owner's approval of section 9 on 2026-12-05 (relayed by the
    coordinating reviewer): section 9 holds OD-V2-1 to OD-V2-3 as approved decisions, and the draft is not
    yet the lock (the tester reviews first). Background: preregistration guidance asks that each decision
    name who made it and when. Expected: status draft v2-d3, not the lock; no owner-decision marker, no
    [OWNER] placeholder, no "provisional" label on any OD; section 9 states the approval date once, defines
    each OD once, lists the thirteen review-note decisions and the four caveats. Post-run analysis:
    docs/prereg/jr5/notes/V2_CODE_TESTS.md."""

    text = _v2_text()
    # The lock commit of 2026-12-12 changed only the status wording of the header.
    assert text.startswith("# JR5 preregistration v2 (locked)")
    assert "Status: LOCKED, the lock commit of v2-d3" in text and "Not yet the lock" not in text
    assert "OWNER DECISION REQUIRED" not in text and "[OWNER]" not in text
    assert "all 10" not in text.lower()
    assert [line for line in text.splitlines() if "provisional" in line.lower()] == [
        line for line in text.splitlines() if "c = 1.0 was provisional until Task B" in line
    ]
    section9 = text.split("## 9. Owner decisions\n", 1)[1]
    assert section9.count("Approved by the owner on 2026-12-05.") == 1
    for od in ("OD-V2-1", "OD-V2-2", "OD-V2-3"):
        assert section9.count(f"- {od}, ") == 1
    assert "all thirteen are confirmed" in section9
    for name in ("OD1 ", "OD2 ", "OD3 ", "OD-A ", "OD-B ", "OD-C ", "OD-B1 ", "OD-B2 ", "OD-B3 ", "k = 1", "P = N"):
        assert name in section9
    assert "c = 1.0" in section9 and "parasite mutation 0.25" in section9
    assert re.findall(r"^  (\d)\. ", section9, re.M) == ["1", "2", "3", "4"]


def test_v2_states_who_chose_the_extinction_rule_and_what_prompted_the_founder_change() -> None:
    """Basis: review of 4c310fd, F2 and F4: the 2026-11-29 correction of the v1 log records that the
    extinction rule was chosen by the coordinating reviewer, not by the owner, and that the gate values were
    readable from 22:38:05, before the rule; the review note is a pre-pilot note outside the v1 lock, and
    the post-pilot diagnosis prompted the change of founder. Expected: no claim that the owner set the rule
    before any output was seen; the prospective-adoption sentence, the 22:38:05 time and the three cited
    v1 entries (lines 96-112, 113-137, 139-171 at 55ba551) are present; the note is never called locked
    except inside the disclosed caveat; and the prompt sentence is present. When the 55ba551 objects are
    available locally, the cited lines carry the three entry headings."""

    import subprocess

    text = _v2_text()
    assert "decided by the owner" not in text and "before any output was seen" not in text
    assert "v2 adopts the rule\n  prospectively" in text or "v2 adopts the rule prospectively" in text
    assert "22:38:05" in text and "55ba551fbe6258c7d4839cb20b41bb51a40fb661" in text
    for cite in ("DEVIATIONS.md:96-112", "`:113-137`", "`:139-171`"):
        assert cite in text
    assert "The change of founder was prompted by this post-pilot diagnosis." in text
    assert "outside the v1 lock" in text
    locked = [line for line in text.splitlines() if "locked" in line.lower()]
    # The lock commit of 2026-12-12 added the locked status to the title.
    assert all(
        '"locked" in the note means' in line
        or line == "# JR5 preregistration v2 (locked): corrected E1 founder design on fresh seeds"
        or line.startswith("Status: LOCKED, the lock commit of v2-d3")
        for line in locked
    )
    show = subprocess.run(
        ["git", "show", "55ba551fbe6258c7d4839cb20b41bb51a40fb661:docs/prereg/jr5/DEVIATIONS.md"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if show.returncode != 0:
        pytest.skip("commit 55ba551 is not in this clone")
    lines = show.stdout.splitlines()
    assert lines[95].startswith("## 2026-11-28") and lines[112].startswith("## 2026-11-29")
    assert lines[138].startswith("## 2026-12-05")


def test_every_path_named_in_the_diagnosis_script_docstring_exists() -> None:
    """Basis: the v2 record hashes scripts/jr5_pilot_expected_w.py as evidence, so a reader follows
    the files its docstring names. The docstring once named docs/jr5_pilot_diagnosis.md, which is not in
    the repository. Expected: every repo path the docstring names exists (the diagnosis test file, the
    proposal file and the registered fit module), the missing file is no longer named, and the first two
    paths are hashed by the record."""

    import ast

    script = ROOT / "scripts" / "jr5_pilot_expected_w.py"
    doc = ast.get_docstring(ast.parse(script.read_text(encoding="utf-8"))) or ""
    named = re.findall(r"\b((?:tests|docs|scripts|src)/[\w./-]+?\.(?:py|md))", doc.replace("\n", " "))
    assert "docs/jr5_pilot_diagnosis.md" not in named
    assert named == [
        "tests/test_jr5_pilot_diagnosis.py",
        "docs/prereg/jr5/proposals/EC3_HOMOZYGOUS_FOUNDER.md",
        "tests/_jr5_e1_fit.py",
        "scripts/jr5_pilot_expected_w.py",  # the usage line names the script itself
    ]
    record = PreregistrationRecord.from_json(V2_RECORD.read_text(encoding="utf-8"))
    hashed = {path for path, _ in record.manifest.files}
    assert all((ROOT / path).is_file() for path in named)
    assert set(named[:2]) <= hashed
