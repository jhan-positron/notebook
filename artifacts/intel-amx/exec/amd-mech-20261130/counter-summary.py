#!/usr/bin/env python3
"""amd-mech-20261130, step C1: event counts of the worker threads at a slow and at a fast place of the work arrays.

Words: tron = the inference program under test. Run = one start of the engines with one load (l2-run.sh of
exec/amd-fix-20261128). Side A = both work arrays of the attention kernel at offset 512 (slow), side B = both at
offset 2304 (fast), same binary. PMC event = an event that a performance counter of the CPU counts. Work counter =
the event fp_ret_sse_avx_ops.bfloat_mac_flops (bf16 multiply-add operations). Only the dot products of the attention
kernel execute such operations, so its count is the amount of dot-product work in the counting window.

Input: the run list (spec file of queue-extra.sh; the label of a line starts with "c1 <group> <side> r<repeat>"),
and per run the files logs/<run>.<engine>.perfstat that the hook PERFSTAT wrote (perf stat -x,).
Rate of an event = its count divided by the work counter of the same engine and run, times one million.
Per event the script prints the rates of side A and of side B (2 engines per run), the means, the ratio of the
means A/B, and "separated" when every rate of one side lies above every rate of the other side.
A run is left out, and named, when its marker <run>.ok is missing, when an engine has no count file, when an
event was not counted, or when an event was counted for less than 100 % of the window.
The script decides nothing about a cause (README.md, section "Step C1").

Usage: counter-summary.py --l2 DIR --spec FILE [--json FILE]
"""
import collections
import glob
import json
import math
import os
import re
import sys

WORK = "fp_ret_sse_avx_ops.bfloat_mac_flops"
PER_MILLION = 1e6
FULL_WINDOW_PERCENT_100 = 100.0


def read_counts(path):
    """Event -> count of one perf stat file, or a text that says why the file does not count."""
    out = {}
    for line in open(path, errors="replace"):
        q = line.rstrip("\n").split(",")
        if line.startswith("#") or len(q) < 5:
            continue
        name = re.sub(r":u$", "", q[2])
        if not q[0].isdigit():
            return "event %s: %s" % (name, q[0])
        if float(q[4]) != FULL_WINDOW_PERCENT_100:
            return "event %s counted %s %% of the window" % (name, q[4])
        out[name] = int(q[0])
    return out if out else "no event line"


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, spec = opt("--l2"), opt("--spec")
    runs = []
    for line in open(spec):
        if line.startswith("#") or not line.strip():
            continue
        p, cell, arm, rounds, env, hooks, label = line.rstrip("\n").split("|")
        m = re.match(r"c1 (g\d+) ([AB]) r(\d+): (.*)", label)
        runs.append({"run": "%s__%s__p%s" % (cell, arm, p), "group": m.group(1), "side": m.group(2), "repeat": int(m.group(3)), "what": m.group(4)})
    rates = collections.defaultdict(lambda: {"A": [], "B": []})     # event -> side -> [(run, engine, rate)]
    group_of = {}
    work = {"A": [], "B": []}
    left_out, used = [], 0
    for r in runs:
        if not os.path.exists(os.path.join(l2, r["run"] + ".ok")):
            left_out.append("%s (%s %s r%d): no marker of a complete run" % (r["run"], r["group"], r["side"], r["repeat"]))
            continue
        files = sorted(glob.glob(os.path.join(l2, "logs", r["run"] + ".*.perfstat")))
        counts = {os.path.basename(f).split(".")[-2]: read_counts(f) for f in files}
        bad = [("%s: %s" % (e, c)) for e, c in counts.items() if isinstance(c, str) or WORK not in c or c[WORK] == 0]
        if len(files) < 2 or bad:
            left_out.append("%s (%s %s r%d): %s" % (r["run"], r["group"], r["side"], r["repeat"], "; ".join(bad) or "%d count files" % len(files)))
            continue
        used += 1
        for eng, c in counts.items():
            work[r["side"]].append((r["run"], eng, c[WORK]))
            for ev, n in c.items():
                if ev == WORK:
                    continue
                rates[ev][r["side"]].append((r["run"], eng, PER_MILLION * n / c[WORK]))
                group_of[ev] = (r["group"], r["what"])
    print("runs in the list: %d, used: %d, left out: %d" % (len(runs), used, len(left_out)))
    for t in left_out:
        print("   left out: " + t)
    res = {"left_out": left_out, "events": {}}
    if work["A"] and work["B"]:
        ma, mb = (sum(v for _, _, v in work[s]) / len(work[s]) for s in "AB")
        print("work counter per engine and window: side A mean %.4g (%d values), side B mean %.4g (%d values), ratio A/B %.4f" % (
            ma, len(work["A"]), mb, len(work["B"]), ma / mb))
        res["work"] = {"A_mean": ma, "B_mean": mb, "ratio": ma / mb}
    rows = []
    for ev, s in rates.items():
        a, b = [v for _, _, v in s["A"]], [v for _, _, v in s["B"]]
        if not a or not b:
            rows.append((ev, a, b, None, False))
            continue
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        ratio = ma / mb if mb else float("inf")
        rows.append((ev, a, b, ratio, min(a) > max(b) or max(a) < min(b)))
    def order(row):
        ratio = row[3]
        return (not row[4], -abs(math.log(ratio)) if ratio and ratio > 0 and math.isfinite(ratio) else 0.0)
    print("events per million bf16 multiply-add operations; separated events first, largest ratio first")
    print("%-58s %-5s %-44s %-44s %9s  %s" % ("event", "group", "side A (slow): rates", "side B (fast): rates", "A/B", "separated"))
    for ev, a, b, ratio, sep in sorted(rows, key=order):
        fmt = lambda xs: " ".join("%.4g" % x for x in xs)
        print("%-58s %-5s %-44s %-44s %9s  %s" % (ev, group_of[ev][0], fmt(a), fmt(b), "%.3f" % ratio if ratio is not None else "-",
                                                  "yes" if sep else ("no" if ratio is not None else "one side missing")))
        res["events"][ev] = {"group": group_of[ev][0], "A": a, "B": b, "ratio": ratio, "separated": sep}
    js = opt("--json")
    if js:
        json.dump(res, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
