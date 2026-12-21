"""One row per paired seed. Never collapse a diagnostic panel into a treatment."""

from __future__ import annotations

import csv
from itertools import zip_longest
from pathlib import Path
from typing import Any


def _recipient(step: dict[str, Any] | None) -> str | None:
    if step is None:
        return None
    return next((uid for uid, e in step["events"].items() if e.get("credit", 0) > 0), None)


def seed_rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for block, delta in zip(report["blocks"], report["contrasts"]["by_seed"], strict=True):
        row = {
            "plan": report["plan_digest"],
            "panel": report["plan"]["panel"],
            "noise_permille": report["plan"]["noise_permille"],
            **delta,
        }
        left, right = [block["worlds"][key]["timeline"] for key in ("1_best", "2_best")]
        pairs = list(zip_longest(left, right))
        row["first_payment_difference_tick"] = next(
            (i for i, (lft, rgt) in enumerate(pairs) if _recipient(lft) != _recipient(rgt)), None
        )
        row["first_ledger_difference_tick"] = next(
            (
                i
                for i, (lft, rgt) in enumerate(pairs)
                if lft is None or rgt is None or lft["ledger_head"] != rgt["ledger_head"]
            ),
            None,
        )
        for key, s in sorted(block["summary"].items()):
            for field in (
                "planned_actors",
                "completed_actors",
                "conditional_accuracy",
                "above_one_bit_completions",
                "variable_rounds",
                "local_winner_changes",
                "subsidy_atp",
                "fees_atp",
                "final_population",
                "extinct",
                "births",
                "mutated_births",
                "first_perfect_clean_census",
                "net_hits_per_episode",
            ):
                row[f"{key}_{field}"] = s[field]
            row[f"{key}_hits"] = s["correct"]["intact"]
        rows.append(row)
    return rows


def write_csv(path: Path, report: dict[str, Any]) -> None:
    rows = seed_rows(report)
    with path.open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
