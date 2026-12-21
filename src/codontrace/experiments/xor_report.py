"""Portable offline diagnostic for the delayed-XOR reference experiment."""
from __future__ import annotations

from collections import defaultdict
from html import escape
from statistics import mean
from typing import Any


def render(report: dict[str, Any]) -> str:
    """Render a freshly generated or replay-verified report without external assets."""
    groups: dict[tuple[str, str], list[list[float]]] = defaultdict(list)
    details = []
    for row in report["records"]:
        for strategy in ("mutation", "random"):
            item = row[strategy]
            key = row["design"], strategy
            values = [item["train"]] + [item["held_out"][mode]["accuracy"]
                                      for mode in ("intact", "erase", "sham", "invert")]
            groups[key].append(values)
            cells = "".join(f"<td>{value:.1%}</td>" for value in values)
            details.append(f'<tr><td>{int(row["seed"])}</td><td>{escape(key[0])}</td><td>{strategy}</td>'
                           f'<td><code>{escape(item["final"])}</code></td>{cells}</tr>')
    summaries = []
    for (design, strategy), group in groups.items():
        means = [mean(xs) for xs in zip(*group, strict=True)]
        cells = "".join(f"<td>{v:.2%}</td>" for v in means)
        summaries.append(f"<tr><td>{escape(design)}</td><td>{strategy}</td>{cells}</tr>")
    columns = "<th>Train</th><th>Transfer</th><th>Erase</th><th>Sham</th><th>Invert</th>"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Delayed XOR · CodonTrace</title>
<style>body{{margin:5% auto;padding:0 4%;max-width:970px;background:#f6faf8;color:#112d32;
font:16px/1.6 system-ui}} h1{{font-size:clamp(28px,5vw,46px);margin:.3em 0;line-height:1.2}}
b,summary{{color:#076b62}}summary{{cursor:pointer;font-weight:650}}
section{{overflow:auto}} table{{width:100%;border-collapse:collapse;white-space:nowrap;
font-variant-numeric:tabular-nums}}td,th{{text-align:right;padding:.6em;border-bottom:1px solid #c8dcd9}}
td:first-child,th:first-child{{text-align:left}}th{{background:#163b41;color:white}}
details{{margin:2em 0}}small{{overflow-wrap:anywhere}}</style>
<b>CODONTRACE GENESIS / REFERENCE EXPERIMENT</b><h1>Delayed XOR</h1>
<p>{len(report['records'])//2} paired search seeds · {int(report['evaluations_per_strategy'])} evaluations
per search · one bit of internal state · runtime observation only</p>
<p>Mean accuracy across seeds. Odd-only training uses delays 1 and 3. Mixed training uses
1 and 2. Transfer uses 4, 5, 7 and 12. All conditions use the same four input pairs.</p>
<section><table><thead><tr><th>Training</th><th>Search</th>{columns}</tr></thead>
<tbody>{''.join(summaries)}</tbody></table></section>
<p>Erase sets the bit to zero. Sham copies it unchanged. Invert flips it just before the second
input. The hold-out changes delay, not the underlying truth table. Repeated trials within one
seed are not independent replications.</p>
<details><summary>Inspect all selected controllers</summary><section><table><thead><tr><th>Seed</th>
<th>Training</th><th>Search</th><th>Controller</th>{columns}</tr></thead>
<tbody>{''.join(details)}</tbody></table></section></details>
<small>Report digest · {escape(report['digest'])}</small></html>"""
