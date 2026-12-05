#!/usr/bin/env python3
"""Step 3 of the second computation: compare recompute.json (own numbers, written first) with the analysis file of
the orchestrator, andoria-07/analysis-gateoff.json (written by analyze.py). Every rate, every per-pass difference,
every mean, sd, interval end, verdict and against-0 word is compared. A numeric difference above 0.005 (percentage
points for a pair, tokens per second for a rate) is reported as a difference.

Usage: python3 -I compare.py      (writes compare.txt beside this file)
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MINE = json.loads((HERE / "recompute.json").read_text())
THEIRS = json.loads(Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07/analysis-gateoff.json").read_text())
TOL = 0.005

lines = []
w = lines.append
cell = THEIRS["cells"]["G"]
w("Comparison of recompute.json with analysis-gateoff.json (tolerance %.3f)" % TOL)
w("analysis file: passes %s, cells %s, limit %s, not_counted %s" % (THEIRS["passes"], list(THEIRS["cells"]), cell["limit"], THEIRS["not_counted"]))
diffs = []
worst = 0.0

# rates
for arm in MINE["arms"]:
    for p in MINE["passes"]:
        a, b = MINE["rates"][arm][str(p)], cell["rates"][arm][str(p)]
        worst = max(worst, abs(a - b))
        if abs(a - b) > TOL:
            diffs.append("rate %s pass %d: mine %.6f, analysis file %.6f" % (arm, p, a, b))
if set(cell["rates"]) != set(MINE["arms"]):
    diffs.append("arms differ: mine %s, analysis file %s" % (MINE["arms"], sorted(cell["rates"])))
w("rates: 24 values compared, largest absolute difference %.3g tokens per second" % worst)

# pairs
if set(k.replace("_", ":") for k in cell["pairs"]) != set(MINE["pairs"]):
    diffs.append("pair lists differ: mine %s, analysis file %s" % (sorted(MINE["pairs"]), sorted(cell["pairs"])))
worst_pair = 0.0
w("")
w("pair   mean mine / file      low mine / file       high mine / file      sd mine / file    verdict mine / file | against 0 mine / file")
for pr, m in MINE["pairs"].items():
    t = cell["pairs"][pr.replace(":", "_")]
    for name, a, b in [("mean", m["mean"], t["mean"]), ("sd", m["sd"], t["sd"]), ("low", m["low"], t["lo"]), ("high", m["high"], t["hi"])] \
            + [("difference of pass %d" % p, a, b) for p, a, b in zip(m["passes"], m["per_pass"], t["diffs"])]:
        worst_pair = max(worst_pair, abs(a - b))
        if abs(a - b) > TOL:
            diffs.append("pair %s, %s: mine %+.4f, analysis file %+.4f" % (pr, name, a, b))
    if m["passes"] != t["passes"] or m["n"] != t["n"]:
        diffs.append("pair %s: passes mine %s, analysis file %s" % (pr, m["passes"], t["passes"]))
    if m["verdict"] != t["verdict"]:
        diffs.append("pair %s: verdict mine %r, analysis file %r" % (pr, m["verdict"], t["verdict"]))
    if m["against_zero"] != t["sign"]:
        diffs.append("pair %s: against 0 mine %r, analysis file %r" % (pr, m["against_zero"], t["sign"]))
    two = bool(t.get("two_sided"))
    if two != (pr in ("C:o", "C:p", "C:l", "g:o", "g:p", "o:p")):
        diffs.append("pair %s: judged in both directions in the analysis file: %s" % (pr, two))
    w("%-5s  %+.4f / %+.4f   %+.4f / %+.4f   %+.4f / %+.4f   %.4f / %.4f   %s / %s | %s / %s" % (
        pr.replace(":", ">"), m["mean"], t["mean"], m["low"], t["lo"], m["high"], t["hi"], m["sd"], t["sd"], m["verdict"], t["verdict"],
        m["against_zero"], t["sign"]))
w("")
w("pairs: 14 pairs compared (mean, sd, low, high, 4 per-pass differences, verdict, against 0); largest absolute numeric difference %.3g percentage points" % worst_pair)
w("differences above the tolerance, or in a word: %d" % len(diffs))
for d in diffs:
    w("  " + d)
(HERE / "compare.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
