"""Honest T01–T12 readiness. A class or a config field is not a connection."""

from __future__ import annotations

from typing import Any

SCHEMA_VERSION = 2

STATUSES = (
    "طرح",
    "در حال پیاده‌سازی",
    "نیازمند اتصال",
    "آمادهٔ پایلوت",
    "آمادهٔ کمپین",
)

# Assessment words for a new campaign. They are not aliases of the 29 September ledger.
ASSESSMENT_WORDS = (
    "SUPPORTED_IN_THIS_MODEL",
    "NOT_SUPPORTED",
    "INCONCLUSIVE",
    "INVALID_MEASUREMENT",
    "UNASSESSED",
)

LEDGER_WORDS = (
    "SUPPORTED_IN_MODEL",
    "FALSIFIED_IN_MODEL",
    "INCONCLUSIVE",
    "BLOCKED_MEASUREMENT",
)


def assessments_are_distinct(left: str, right: str) -> bool:
    """Lack of support, uncertainty, and rejection of a prediction are different."""

    return left != right


EXPERIMENTS: tuple[dict[str, Any], ...] = (
    {
        "experiment_id": "T01",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["ecological selection", "quality-diversity archive", "held-out phenotype"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": "repeated-component novelty stays zero, in the math model",
        "measure": "held-out functional-phenotype AUC",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "t01_oee.py is a standalone model. It does not call GenesisEngine. The track is REFERENCE.",
        "owner": "Coder 1",
        "gap": "No engine path consumes a functional phenotype for this question.",
    },
    {
        "experiment_id": "T02",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["demes", "real offspring counts", "Price partition"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "functional cooperation, last 500 generations",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "t02_mls_price.py checks a Price identity on its own arrays. It does not read GenesisEngine births. The track is REFERENCE.",
        "owner": "Coder 1",
        "gap": "The Price partition does not account this experiment's births.",
    },
    {
        "experiment_id": "T03",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["vertical transmission", "collective reproduction", "partner assay"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "mutual-benefit partnership surviving to the horizon",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "t03_mutualism.py is a standalone model. There is no recorded exchange with GenesisEngine. The track is REFERENCE.",
        "owner": "Coder 2",
        "gap": "No recorded exchange between a mutualism submodel and GenesisEngine.",
    },
    {
        "experiment_id": "T04",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["fork", "held-out function", "founder-clustered replay"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "probability of the locked held-out function",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "t04_contingency.py replays its own generator. GenesisEngine.capture_fork is a different path and is not this protocol.",
        "owner": "Coder 3",
        "gap": "A checkpoint is not the historical-contingency experiment.",
    },
    {
        "experiment_id": "T05",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["host-parasite contacts", "time-shift assay"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "paired two-sided temporal contrast",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "t05_red_queen.py is a standalone model. scripts/rq_full_engine_parallel.py is a different protocol. Neither is the locked T05 design.",
        "owner": "Coder 2",
        "gap": "Do not relabel the phase-5 script as T05.",
    },
    {
        "experiment_id": "T06",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["paired action rewards and held-out context decisions"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "held-out success against a matched ablation",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "Reference assay with paired action rewards and held-out context decisions.",
        "owner": "Coder 3",
        "gap": "The original engine protocol remains unvalidated.",
    },
    {
        "experiment_id": "T07",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["XOR donor rule and budgeted receiver search"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "evaluations until the locked criterion",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "Reference assay with XOR donor rule and budgeted receiver search.",
        "owner": "Coder 3",
        "gap": "The original engine protocol remains unvalidated.",
    },
    {
        "experiment_id": "T08",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["arithmetic macro and primitive dispatch under assumed ATP costs"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "held-out success per real ATP",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "Reference assay with arithmetic macro and primitive dispatch under assumed ATP costs.",
        "owner": "Coder 3",
        "gap": "The original engine protocol remains unvalidated.",
    },
    {
        "experiment_id": "T09",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["uniform 8-bit sampling and exact success fraction"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "functional information in one fixed space",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "Reference assay with uniform 8-bit sampling and exact success fraction.",
        "owner": "Coder 4",
        "gap": "The original engine protocol remains unvalidated.",
    },
    {
        "experiment_id": "T10",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["single active-pool shock and stochastic recovery"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "area of the functional drop after the first shock",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "Reference assay with single active-pool shock and stochastic recovery.",
        "owner": "Coder 2",
        "gap": "The original engine protocol remains unvalidated.",
    },
    {
        "experiment_id": "T11",
        "backend": "ENGINE",
        "runner": "scripts/board_long_campaign.py",
        "features": ["life-loop preset", "capture_fork", "from_fork"],
        "runtime_consumer": "GenesisEngine.run_ticks",
        "data_path": "runs/T11/seed_<n>/arm_<arm>/",
        "controls": "checkpoint hash and equal horizon",
        "measure": "state digest after the same tick count, uninterrupted against resume",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "scripts/board_long_campaign.py runs the life-loop and a real resume. T11EnduranceRunner delegates to the same calibration. The 72-hour campaign is not runnable.",
        "owner": "Coder 4",
        "gap": "Board rate is unmeasured. UI pressure, multi-day memory, and a second architecture are not in this pilot.",
        "pilot_command": "python scripts/board_long_campaign.py run --experiment T11 --seed 7 --arm uninterrupted --ticks 4 --population 6 --workers 1 --output <dir>",
        "resume_command": "python scripts/board_long_campaign.py resume --experiment T11 --seed 7 --ticks 4 --population 6 --checkpoint <dir>/runs/T11/seed_7/arm_uninterrupted/checkpoints/mid.bin --output <dir>",
    },
    {
        "experiment_id": "T12",
        "backend": "REFERENCE",
        "runner": "scripts/genesis_long_board_campaign.py",
        "features": ["three simulated sensors and a two-depot choice"],
        "runtime_consumer": None,
        "data_path": None,
        "controls": None,
        "measure": "resources delivered on held-out episodes",
        "analyst": "scripts/board_campaign_analyst.py",
        "status": "آمادهٔ پایلوت",
        "run_enabled": True,
        "evidence": "Reference assay with three simulated sensors and a two-depot choice.",
        "owner": "Coder 4",
        "gap": "The original engine protocol remains unvalidated.",
    },
)


def inventory() -> dict[str, Any]:
    from codontrace.experiments.t06_to_t12 import PILOTS

    rows = []
    for row in EXPERIMENTS:
        item = dict(row)
        number = int(item["experiment_id"][1:])
        pilot = PILOTS.get(item["experiment_id"])
        item["run_enabled"] = number <= 5 or number == 11 or pilot is not None
        if number <= 5 or pilot is not None:
            item["backend"] = "REFERENCE"
            item["status"] = "آمادهٔ پایلوت"
            item["run_scope"] = "REFERENCE_PILOT"
            item["runtime_consumer"] = "codontrace.experiments (standalone reference model)"
            item["analyst"] = "console run artifacts; scientific assessment scoped to the model"
            item["evidence"] = (
                "Implemented standalone REFERENCE runner with live generation telemetry. It does not invoke GenesisEngine."
            )
            item["gap"] = (
                "A registered cross-seed scientific campaign and GenesisEngine adapter are separate from this REFERENCE pilot."
            )
            item["launch_params"] = {
                "scriptName": "genesis_long_board_campaign.py",
                "experiment": item["experiment_id"],
                "track": "REFERENCE",
                "seeds": [42],
                "generations": 50,
                "population": 96,
                "workers": 1,
            }
            if pilot is not None:
                item["evidence"] = row["evidence"]
                item["controls"] = list(pilot.arms[1:])
                item["measure"] = pilot.metric
                item["data_path"] = "metrics.jsonl"
                item["runtime_consumer"] = pilot.__name__
                item["launch_params"]["arm"] = pilot.arms[0]
                item["gap"] = "Synthetic reference assay only. The original engine protocol remains unvalidated."
        elif number == 11:
            item["run_scope"] = "ENGINE_CALIBRATION"
            item["launch_params"] = {
                "scriptName": "board_long_campaign.py",
                "experiment": "T11",
                "ticks": 4,
                "population": 6,
                "workers": 1,
                "seeds": [7],
                "arm": "uninterrupted",
            }
        else:
            item["status"] = "نیازمند اتصال"
            item["run_scope"] = "BLOCKED_IMPLEMENTATION"
            item["launch_params"] = None
        item["schema_version"] = SCHEMA_VERSION
        item["long_campaign_ready"] = item["status"] == "آمادهٔ کمپین"
        rows.append(item)
    return {
        "schema_version": SCHEMA_VERSION,
        "basis_sha": "runtime-capability-registry-v2",
        "program": "docs/campaigns/orange_pi_zero3_long_program.md",
        "board_rate_measured": False,
        "experiments": rows,
    }


def experiment(experiment_id: str) -> dict[str, Any]:
    for row in inventory()["experiments"]:
        if row["experiment_id"] == experiment_id:
            return dict(row)
    msg = f"unknown experiment {experiment_id}"
    raise KeyError(msg)


def render_readiness_markdown() -> str:
    lines = [
        "# T01–T12 readiness",
        "",
        "Basis: runtime-capability-registry-v2. This table is not a result.",
        "run_enabled permits an explicitly scoped pilot, not a validated scientific campaign. T01–T10 and T12 are REFERENCE pilots. T11 is ENGINE calibration.",
        "The Orange Pi rate has not been measured.",
        "",
        "| ID | Backend | Status | Runner | Consumer | Owner | Gap |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in inventory()["experiments"]:
        runner = row["runner"] or "—"
        consumer = row["runtime_consumer"] or "—"
        lines.append(
            f"| {row['experiment_id']} | {row['backend']} | {row['status']} | `{runner}` | {consumer} | {row['owner']} | {row['gap']} |"
        )
    lines.extend(
        [
            "",
            "## Commands that exist",
            "",
            "```bash",
            "python scripts/board_long_campaign.py inventory",
            "python scripts/board_long_campaign.py run --experiment T11 --seed 7 --arm uninterrupted --ticks 4 --population 6 --workers 1 --output <dir>",
            "python scripts/board_long_campaign.py resume --experiment T11 --seed 7 --ticks 4 --population 6 --checkpoint <dir>/runs/T11/seed_7/arm_uninterrupted/checkpoints/mid.bin --output <dir>",
            "python scripts/board_campaign_analyst.py --campaign <dir>",
            "```",
            "",
            "T11's pilot uses `GenesisRuntimeProfile.life_loop_world` and `GenesisEngine.capture_fork` / `from_fork`. It does not answer T01–T10 or T12. It does not measure the board.",
            "",
            "## Board plan",
            "",
            "On the Orange Pi Zero 3, with the RAM and cooling that will actually be used, run the T11 calibration for 60 to 120 minutes and record seconds per generation, RSS, temperature, and throttling. Do not multiply a single-core time by a hoped-for worker count. The long horizon stays locked only after that measurement. This file does not contain that measurement.",
            "",
        ]
    )
    return "\n".join(lines)
