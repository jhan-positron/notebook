#!/usr/bin/env python3
"""h4_by_cpu.py - the read-out rule of ../hello/kvhello_scan.py for a subset of the worker CPUs.

usage: h4_by_cpu.py --cpus LIST [--by s|q|w] FILE...     (LIST: for example 108,109)
Why: on delphi-3b35 (Intel Xeon 6962P) the worker CPUs 108, 109, 126 and 127 run a visit in about 0.73 times
the time of the other worker CPUs. This script applies the rule to these CPUs alone, and to the other CPUs alone.
Rule (as kvhello_scan.py): per repetition and setting, the visit time in ns per visit over the chosen threads.
The reference is the median setting. A setting is SLOW when the whole 97.5 % interval of its paired difference
against the median setting is above +1.0 % of the median visit time, FAST when it is below -1.0 %.
A visit = the work of kvhello (the small test program that imitates the attention kernel of tron) on one block.
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hello"))
from kvhello_report import mean_ci  # noqa: E402


def scan(path, cpus, by, inside):
    hz = None
    rows = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))  # rep -> set -> visits, ticks, row loop ticks
    offs = {}
    for line in open(path):
        if line.startswith("#"):
            if "tsc_hz=" in line:
                hz = float(line.split("tsc_hz=")[1].split()[0])
            continue
        if not line.startswith("R "):
            continue
        f = line.split()
        if (int(f[7]) in cpus) != inside:
            continue
        rep, st = int(f[1]), int(f[2])
        offs[st] = (int(f[3]), int(f[4]), int(f[5]))
        a = rows[rep][st]
        a[0] += int(f[8])
        a[1] += int(f[9]) + int(f[10]) + int(f[11])
        a[2] += int(f[10])
    if not offs:
        return None
    ns = 1e9 / hz
    sets = sorted(offs)
    reps = sorted(r for r in rows if all(s in rows[r] for s in sets))
    tot = {s: [rows[r][s][1] * ns / rows[r][s][0] for r in reps] for s in sets}
    k = {s: sum(rows[r][s][2] * ns / rows[r][s][0] for r in reps) / len(reps) for s in sets}
    mean = {s: sum(tot[s]) / len(reps) for s in sets}
    order = sorted(sets, key=lambda s: mean[s])
    ref = order[(len(order) - 1) // 2]
    base = mean[ref]
    slow, fast, lo, hi, cis = [], [], 0.0, 0.0, []
    for s in sets:
        m, _, ci = mean_ci([100.0 * (a - b) / base for a, b in zip(tot[s], tot[ref])])
        lo, hi = min(lo, m), max(hi, m)
        if s != ref:
            cis.append(ci)
        if m - ci > 1.0:
            slow.append(offs[s][by])
        if m + ci < -1.0:
            fast.append(offs[s][by])
    return len(reps), len(sets), base, k[ref], lo, hi, sum(cis) / len(cis), slow, fast


def main():
    a = sys.argv[1:]
    cpus = {int(x) for x in a[a.index("--cpus") + 1].split(",")}
    by = "sqw".index(a[a.index("--by") + 1]) if "--by" in a else 2
    files = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--cpus", "--by"))]
    print(f'{"file":26s} {"CPUs":>12s} {"reps":>4s} {"sets":>4s} {"visit ns":>9s} {"rows ns":>8s} {"min %":>6s} {"max %":>6s} {"ci %":>5s}  slow | fast')
    for p in files:
        for inside, name in ((True, ",".join(str(c) for c in sorted(cpus))), (False, "the others")):
            r = scan(p, cpus, by, inside)
            if r is None:
                continue
            reps, sets, base, krow, lo, hi, ci, slow, fast = r
            print(f'{os.path.basename(p)[7:-4]:26s} {name:>12s} {reps:4d} {sets:4d} {base:9.1f} {krow:8.1f} {lo:+6.2f} {hi:+6.2f} {ci:5.2f}  '
                  f'{",".join(map(str, slow)) or "none"} | {",".join(map(str, fast)) or "none"}')


main()
