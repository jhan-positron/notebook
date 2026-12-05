#!/usr/bin/env python3
"""Step 6 of the second computation: compare the numbers of the results sub-section of the record (README.md,
sub-section "Gate-off test: results") with recompute.json. Every number of the two tables is compared after rounding
my value to the digits that the record prints. The sentences below the tables are checked by a list of expected
values that this script computes from recompute.json.

Usage: python3 -I readme_check.py [<README file>]     (writes readme_check.txt beside this file)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
README = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/README.md")
M = json.loads((HERE / "recompute.json").read_text())
text = README.read_text()
a = text.index("### Gate-off test: results")
b = text.index("\n## State", a)
sec = text[a:b]
lines, diffs = [], []
w = lines.append
w("Check of %s, sub-section 'Gate-off test: results' (%d characters) against recompute.json" % (README, len(sec)))


def num(s):
    return float(s.replace("−", "-").replace("+", "").replace(",", "").strip())


def r2(v):
    return "%+.2f" % v


# table of the arms
n = 0
for arm, rate in re.findall(r"^\| (\w)(?: \(lower-case L\))? \|.*\| ([\d.]+) \|$", sec, re.M):
    mine = M["rates"][arm]["mean"]
    n += 1
    if "%.3f" % mine != rate:
        diffs.append("mean decode perf of arm %s: record %s, mine %.3f" % (arm, rate, mine))
w("table of the arms: %d rows compared" % n)
if n != 6:
    diffs.append("table of the arms: %d rows found, expected 6" % n)

# table of the pairs
rows = re.findall(r"^\| (\w) to (\w) \| (.*?) \| (\S+) % \| (\S+) to (\S+) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|$", sec, re.M)
w("table of the pairs: %d rows compared" % len(rows))
if len(rows) != 14:
    diffs.append("table of the pairs: %d rows found, expected 14" % len(rows))
for x, y, pred, mean, lo, hi, per, verdict, zero, held in rows:
    m = M["pairs"]["%s:%s" % (x, y)]
    name = "%s to %s" % (x, y)
    for label, rec, mine in (("mean", mean, m["mean"]), ("interval low", lo, m["low"]), ("interval high", hi, m["high"])):
        if r2(num(rec)) != r2(mine):
            diffs.append("%s, %s: record %s, mine %+.4f" % (name, label, rec, mine))
    pp = per.split()
    if len(pp) != 4 or any(r2(num(v)) != r2(d) for v, d in zip(pp, m["per_pass"])):
        diffs.append("%s, per pass: record %s, mine %s" % (name, per, " ".join(r2(d) for d in m["per_pass"])))
    v = verdict.split('"')[1]
    if v != m["verdict"]:
        diffs.append("%s, verdict: record %r, mine %r" % (name, v, m["verdict"]))
    both = "(both directions)" in verdict
    if both != (("%s:%s" % (x, y)) in ("C:o", "C:p", "C:l", "g:o", "g:p", "o:p")):
        diffs.append("%s: the mark '(both directions)' is %s in the record" % (name, both))
    if zero != m["against_zero"]:
        diffs.append("%s, against 0: record %r, mine %r" % (name, zero, m["against_zero"]))
    # prediction held: recompute it from the prediction text
    ok = None
    mm = m["mean"]
    rng = re.search(r"([+−]?[\d.]+) to ([+−]?[\d.]+) %", pred)
    if "inside ±0.9" in pred:
        ok = abs(mm) < 0.9
    elif "inside ±0.85" in pred:
        ok = m["low"] > -0.85 and m["high"] < 0.85 and m["verdict"] == "stable"
    elif rng:
        p1, p2 = sorted((num(rng.group(1)), num(rng.group(2))))
        ok = p1 <= mm <= p2
        if "whole interval below 0" in pred:
            ok = ok and m["high"] < 0 and m["verdict"] in ("loss", "open")
        if pred.startswith('"loss"'):
            ok = ok and m["verdict"] == "loss"
        miss = 0.0 if p1 <= mm <= p2 else (p1 - mm if mm < p1 else mm - p2)
    rec_held = held.startswith("yes")
    if ok is None or ok != rec_held:
        diffs.append("%s, prediction held: record %r, mine %s (prediction %r, mean %+.4f)" % (name, held, ok, pred, mm))
    if not rec_held and rng:
        said = re.search(r"([\d.]+) points", held)
        if not said or "%.2f" % miss != said.group(1):
            diffs.append("%s, size of the miss: record %r, mine %.4f points" % (name, held, miss))

# sentences below the tables: expected values from my numbers
P = M["pairs"]
eng = M["per_engine"]
e0, e1 = eng["127.0.0.1:13000"]["pairs"], eng["127.0.0.1:13001"]["pairs"]
g = M["runs"]["g"]
expect = [
    ("11 of the 14 predictions held", None),
    ("0.04 to 0.18 percentage points", None),
    ("That is %.0f %% and %.0f %% of the loss of the whole PR" % (100 * P["C:o"]["mean"] / P["C:D"]["mean"], 100 * P["C:p"]["mean"] / P["C:D"]["mean"]), None),
    ("C to o −%.2f %% and −%.2f %%" % (-e0["C:o"]["mean"], -e1["C:o"]["mean"]), None),
    ("p −%.2f %% and −%.2f %%" % (-e0["C:p"]["mean"], -e1["C:p"]["mean"]), None),
    ("C to l −%.2f %% and −%.2f %%" % (-e0["C:l"]["mean"], -e1["C:l"]["mean"]), None),
    ("%.3f tokens per second, and its other three runs gave %.3f to %.3f" % (
        g["601"]["tps"], min(g[p]["tps"] for p in ("602", "603", "604")), max(g[p]["tps"] for p in ("602", "603", "604"))), None),
    ("a loss of up to %.2f %%" % -P["C:l"]["low"], None),
    ("differ by +%.2f %% (interval +%.2f to +%.2f %%" % (P["o:p"]["mean"], P["o:p"]["low"], P["o:p"]["high"]), None),
    ("o to l gives +%.2f %% (interval +%.2f to +%.2f %%)" % (P["o:l"]["mean"], P["o:l"]["low"], P["o:l"]["high"]), None),
    ("p to l gives +%.2f %%" % P["p:l"]["mean"], None),
    ("(interval +%.2f to +%.2f %%)" % (P["p:l"]["low"], P["p:l"]["high"]), None),
    ("g to o gives −%.2f %% and g to p gives +%.2f %%" % (-P["g:o"]["mean"], P["g:p"]["mean"]), None),
    ("at most %.2f %%" % M["load_before_busy_all_percent_min_max"][1], None),
    ("%.1f %% of one CPU" % M["load_before_foreign_max"][0], None),
    ("4 passes, 24 runs, 0 repeated attempts", None),
]
flat = re.sub(r"\s+", " ", sec)
found = 0
for s, _ in expect:
    if s in flat:
        found += 1
    else:
        diffs.append("sentence part not found in the record as I compute it: %r" % s)
w("sentence parts computed from my numbers and searched in the sub-section: %d, found %d" % (len(expect), found))
w("C to l, passes below 0: %d of 4" % sum(1 for d in P["C:l"]["per_pass"] if d < 0))
w("o to p, passes above 0: %d of 4" % sum(1 for d in P["o:p"]["per_pass"] if d > 0))
w("")
w("differences: %d" % len(diffs))
for d in diffs:
    w("  " + d)
out = HERE / ("readme_check%s.txt" % ("" if len(sys.argv) < 2 else "-" + README.stem))
out.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
