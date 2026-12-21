"""Finite identifiability diagnostic independent of evolutionary search."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from codontrace.experiments.adaptive_foraging.io import write_report
from codontrace.experiments.adaptive_foraging.study import seal
from codontrace.experiments.frontiers.composition import SWAP, TARGET, TRAIN, UNSEEN, decode, pair, train_vector, truth


def diagnose() -> dict[str, object]:
    # Record which complete two-gate expressions each of 65536 possible decoders fits.
    matches: list[list[int]] = [[] for _ in range(16)]
    for w in range(65536):
        delta = train_vector(w) ^ TARGET
        flag = sum((int((delta >> (i * 8)) & 255 == 0)) << i for i in range(4))
        matches[flag].append(w)
    rows = []
    for mask in range(16):
        compatible = [decode(w) for k, words in enumerate(matches) if k & mask == mask for w in words]
        tests: list[tuple[int, int, int, int]] = []
        for a, b in TRAIN + SWAP + UNSEEN:
            if (a, b) in TRAIN and mask & (1 << TRAIN.index((a, b))):
                continue
            votes = [0] * 8
            for code in compatible:
                value = pair(code[a], code[b])
                for i in range(8):
                    votes[i] += (value >> i) & 1
            tests.extend((min(n, len(compatible) - n), a, b, i) for i, n in enumerate(votes))
        disagreement, a, b, i = max(tests)
        rows.append(
            dict(
                mask=mask,
                examples=8 * mask.bit_count(),
                consistent=len(compatible),
                ambiguous_rows=sum(item[0] > 0 for item in tests),
                queries=len(tests),
                # Maximizes worst-case elimination with a single binary observation.
                next_query=dict(
                    ops=[a, b],
                    inputs=[i >> 2, (i >> 1) & 1, i & 1],
                    answer=(truth((a, b)) >> i) & 1,
                    guaranteed_eliminations=disagreement,
                )
                if disagreement
                else None,
            )
        )
    return seal(dict(schema="finite_diagnostic_v1", rows=rows, assumption="four shared deterministic binary tables"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    data = diagnose()
    write_report(parser.parse_args().out, data)
    sys.stdout.write(str(data["digest"]) + "\n")


if __name__ == "__main__":
    main()
