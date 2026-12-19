"""Run only the console's explicit source-checkout contract test selection."""

from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

FILES: tuple[str, ...] = (
    "test_rq_controlled_benchmark.py",
    "test_rq_parallel_readiness.py",
    "test_rq1_confirmatory_gate.py",
    "test_rq_mechanism_v2_phase5.py",
    "test_rq_bidirectional_timeshift_confirm.py",
    "test_rq_birth_archive_witness.py",
)


def selection(name: str) -> tuple[Path, ...]:
    if name != "all" and name not in FILES:
        raise ValueError("unknown contract test")
    root = Path(__file__).resolve().parents[3]
    paths = tuple(root / "tests" / f for f in (FILES if name == "all" else (name,)))
    if not (root / "src/codontrace/console/contracts.py").is_file() or not all(p.is_file() for p in paths):
        raise ValueError("contract tests require the source checkout")
    return paths


def run(name: str, output: Path, run_id: str) -> int:
    paths = selection(name)
    output.mkdir(parents=True, exist_ok=False)
    report = output / "contracts.xml"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-o",
            "addopts=",
            "-q",
            f"--junitxml={report}",
            *map(str, paths),
        ],
        check=False,
    )
    if result.returncode:
        return result.returncode
    cases = ET.parse(report).findall(".//testcase")
    if not cases or any(c.find(tag) is not None for c in cases for tag in ("error", "failure", "skipped")):
        return 1
    summary = {"track": "CONTRACTS", "passed": len(cases), "scientific_assessment": "UNASSESSED"}
    (output / "execution.json").write_text(
        json.dumps({"runId": run_id, "complete": True, "summary": summary}),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1], Path(sys.argv[2]), sys.argv[3]))
