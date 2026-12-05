#!/usr/bin/env python3
"""Design review of the gate-off queue (2026-12-04): what can 4 passes decide?

Words: pass = every arm runs once. Arm = one build with its environment. Paired difference = the decode perf of
the second arm minus that of the first arm inside one pass, in percent of the first arm. sd = standard deviation
of the paired differences of one pair over its passes. Interval = the 97.5 % confidence interval of the mean
paired difference (Student's t; analyze.py of the record). Limit = 0.85 % (half of the nightly loss of 1.7 %).
Verdicts of analyze.py: one-sided "loss" (whole interval below -0.85), "no loss of the nightly size" (whole
interval above -0.85), "open"; two-sided "stable" (whole interval inside -0.85 to +0.85).

Input: the files analysis-*.json of the record (read only). Only pairs that were read over exactly 4 passes of
one queue are used for the sd list (files endpoint, search, fixed, same, revert, revert-copies, revert-copies2).
Output: text on stdout. The simulation draws 4 normal values per trial (seed 5022, 400,000 trials per case).
Usage: python3 -B power-check.py
"""
import json
import math
import random
import statistics
from pathlib import Path

R = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07")
FILES = ["endpoint", "search", "fixed", "same", "revert", "revert-copies", "revert-copies2"]
T4 = 4.1765  # t value of analyze.py for 4 values (97.5 % two-sided)
LIMIT = 0.85

sds, seen = [], set()
rows = []
for name in FILES:
    d = json.loads((R / ("analysis-%s.json" % name)).read_text())["cells"]["G"]
    for key, r in sorted(d["pairs"].items()):
        if r.get("n") != 4:
            continue
        a, b = key.split("_")
        ident = (tuple(sorted((a, b))), tuple(r["passes"]))
        if ident in seen:
            continue
        seen.add(ident)
        sds.append(r["sd"])
        rows.append((name, key, r["mean"], r["sd"], r["hi"] - r["mean"]))
sds.sort()
print("pairs with exactly 4 passes in the record (each pair of arms and pass set once): %d" % len(sds))
q = lambda p: sds[min(len(sds) - 1, int(p * len(sds)))]
print("sd of the 4 paired differences, percent: smallest %.2f, quartile %.2f, median %.2f, third quartile %.2f, 90th percentile %.2f, largest %.2f"
      % (sds[0], q(0.25), statistics.median(sds), q(0.75), q(0.9), sds[-1]))
print("half width of the interval = %.4f * sd / 2: for the median sd %.2f, for the 90th percentile %.2f, for the largest %.2f"
      % (T4, T4 * statistics.median(sds) / 2, T4 * q(0.9) / 2, T4 * sds[-1] / 2))
print("largest sd rows: " + "; ".join("%s %s sd %.2f" % (n, k, s) for n, k, m, s, h in sorted(rows, key=lambda x: -x[3])[:6]))
print()
print("pairs of the reference arm C with an arm at the stack place of the builds g and o (s_pages at byte 4,032):")
for n, k, m, s, h in rows:
    if k in ("C_T", "C_Q", "C_g"):
        print("   %-14s %s: mean %+.2f %%, sd %.2f, interval %+.2f to %+.2f" % (n, k, m, s, m - h, m + h))
print("pairs of two arms at one stack place (same build twice, or two builds):")
for n, k, m, s, h in rows:
    if k in ("D_E", "Q_T", "D_r", "E_s", "D_s", "r_s", "E_r", "U_D", "K_D", "y_D", "x_C", "C_n", "C_W", "C_Z"):
        print("   %-14s %s: mean %+.2f %%, sd %.2f, interval %+.2f to %+.2f" % (n, k, m, s, m - h, m + h))

rng = random.Random(5022)
N = 400000


def sim(true_mean, sd):
    c = {"loss": 0, "open": 0, "noloss": 0, "stable": 0, "below0": 0, "has0": 0}
    for _ in range(N):
        v = [rng.gauss(true_mean, sd) for _ in range(4)]
        m = sum(v) / 4
        s = math.sqrt(sum((x - m) ** 2 for x in v) / 3)
        half = T4 * s / 2
        lo, hi = m - half, m + half
        if hi < -LIMIT:
            c["loss"] += 1
        elif lo > -LIMIT:
            c["noloss"] += 1
        else:
            c["open"] += 1
        if lo > -LIMIT and hi < LIMIT:
            c["stable"] += 1
        if hi < 0:
            c["below0"] += 1
        if lo <= 0 <= hi:
            c["has0"] += 1
    return {k: 100.0 * v / N for k, v in c.items()}


print()
print("simulation: share of 4-pass results in percent, for a true mean difference and a true sd (normal values)")
print("%-10s %-6s | %-8s %-8s %-28s | %-22s | %-16s %-12s" % ("true mean", "sd", '"loss"', '"open"', '"no loss of the nightly size"', 'two-sided "stable"', "whole int. < 0", "contains 0"))
for tm in (0.0, -0.4, -0.85, -1.2, -1.63):
    for sd in (0.12, 0.20, 0.30, 0.38):
        r = sim(tm, sd)
        print("%-10s %-6.2f | %-8.1f %-8.1f %-28.1f | %-22.1f | %-16.1f %-12.1f" % ("%+.2f %%" % tm, sd, r["loss"], r["open"], r["noloss"], r["stable"], r["below0"], r["has0"]))
