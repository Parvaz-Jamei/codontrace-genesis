"""Reconcile one complete individual trace with a panel without replaying the simulation."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

from codontrace.experiments.adaptive_foraging.io import read_report
from codontrace.genesis.canonical import canonical_digest


def require(ok: bool, field: str) -> None:
    if not ok:
        raise ValueError(f"trace mismatch: {field}")


def check(report: dict[str, Any], record: dict[str, Any]) -> int:
    for obj in (report, record):
        require(canonical_digest({k: v for k, v in obj.items() if k != "digest"}) == obj["digest"], "digest")
    require(record["design"] == report["design"], "plan")
    w = record["world"]
    b = next(b for b in report["blocks"] if b["seed"] == w["seed"])
    reference = b["worlds"][w["world"] + "." + w["arm"]]
    require({**w, "trace": None} == reference, "world")
    db = w["trace"]
    require(canonical_digest(db["founders"]) == w["founders"], "founder data")
    roots = {a["uid"]: a["root"] for a in db["founders"]}
    cfg = record["design"]["config"]
    size = cfg["size"]
    require(cfg["metabolic_mutation"] == 0, "audit requires frozen metabolism")
    count = 0
    sources = 64 * size
    for row, raw in zip(w["history"], db["records"], strict=True):
        events = raw["actors"]
        require([a["uid"] for a in events] == list(roots), "cohort")
        require(canonical_digest([a["actions"] for a in events]) == row["action_digest"], "path")
        require(canonical_digest(raw["births"]) == row["birth_digest"], "offspring")
        require(raw["head"] == row["head"], "ledger reference")
        children = Counter(r[1] for r in raw["births"])
        tickets = 0
        for a in events:
            path = a["actions"]
            require(len(path) <= 20 and set(path) <= set(".LR"), "move encoding")
            food = sum(
                cfg["harvest"] for step, t in zip(path, raw["trials"], strict=False) if step == "LR"[t["occupied"]]
            )
            moves = len(path) - path.count(".")
            require(food == a["food"] and moves == a["motion"] and len(path) * 2 == a["maintenance"], "actions")
            budget = 64 + food - moves - len(path) * 2 - a["memory"]
            require(budget == a["energy"] and budget >= children[a["uid"]] * 64, "parent funding")
            tickets += budget // 64
            sources += food
            count += len(path)
        require(tickets == row["tickets"] and min(tickets, size) == len(raw["births"]), "capacity")
        next_roots = {}
        for slot, (uid, parent, root, *_) in enumerate(raw["births"]):
            require(root == roots[parent] and uid == row["generation"] * size + slot, "genealogy")
            next_roots[uid] = root
        roots = next_roots
        require(len(roots) == row["n"] and len(set(roots.values())) == row["roots"], "census")
    require(count == w["summary"]["completed_trials"] and int(w["totals"]["sources_in"]) == sources, "totals")
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    print(check(read_report(args.panel), read_report(args.trace)), "decisions reconciled")


if __name__ == "__main__":
    main()
