#!/usr/bin/env python3
"""Read-out of one kvhello output file.

For every setting (offsets of S, Q, W) it prints the mean over the repetitions of:
  k_ns_row     time of the row loop per row, in ns (all threads together: sum of ticks / sum of rows)
  smv_ns_vis   time of the softmax step plus the V sums per visit, in ns
  tot_ns_vis   time of one whole visit, in ns (prepare + row loop + softmax and V)
  slow15_pct   share of the blocks of 16 rows that took at least 1.5 times the usual block
and the difference of every setting against the reference setting, paired by repetition,
with a 97.5 % confidence interval (Student t, two-sided).

usage: kvhello_report.py FILE [--ref SET_INDEX] [--json OUT]
"""
import json
import math
import sys
from collections import defaultdict

# two-sided 97.5 % points of Student's t (alpha = 0.025, so quantile 0.9875), by degrees of freedom
T9875 = {1: 50.923, 2: 8.860, 3: 5.392, 4: 4.315, 5: 3.810, 6: 3.521, 7: 3.335, 8: 3.206, 9: 3.111,
         10: 3.038, 11: 2.981, 12: 2.934, 13: 2.896, 14: 2.864, 15: 2.837, 16: 2.813, 17: 2.793,
         18: 2.775, 19: 2.759, 20: 2.744, 24: 2.699, 29: 2.659, 39: 2.613, 59: 2.561, 99: 2.526,
         199: 2.502, 10 ** 9: 2.241}


def tq(df):
    for k in sorted(T9875):
        if df <= k:
            return T9875[k]
    return 2.241


def mean_ci(xs):
    n = len(xs)
    m = sum(xs) / n
    if n < 2:
        return m, float("nan"), float("nan")
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return m, sd, tq(n - 1) * sd / math.sqrt(n)


def read(path):
    hz = None
    head = []
    rows = defaultdict(lambda: defaultdict(lambda: [0] * 12))  # rep -> set -> sums
    offs = {}
    for line in open(path):
        if line.startswith("#"):
            head.append(line.rstrip("\n"))
            if "tsc_hz=" in line:
                hz = float(line.split("tsc_hz=")[1].split()[0])
            continue
        if not line.startswith("R "):
            continue
        f = line.split()
        rep, st = int(f[1]), int(f[2])
        offs[st] = (int(f[3]), int(f[4]), int(f[5]))
        visits, pre, k, smv, wall, nblk, s15, s20 = (int(x) for x in f[8:16])
        b = [int(x) for x in f[16:20]]
        a = rows[rep][st]
        for i, v in enumerate([visits, pre, k, smv, wall, nblk, s15, s20] + b):
            a[i] += v
    return hz, head, rows, offs


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    path = args[0]
    ref = int(args[args.index("--ref") + 1]) if "--ref" in args else 0
    out_json = args[args.index("--json") + 1] if "--json" in args else None
    hz, head, rows, offs = read(path)
    ns = 1e9 / hz
    sets = sorted(offs)
    per = {s: defaultdict(list) for s in sets}
    reps = sorted(r for r in rows if all(s in rows[r] for s in sets))
    for r in reps:
        for s in sets:
            visits, pre, k, smv, wall, nblk, s15, s20, b0, b1, b2, b3 = rows[r][s]
            per[s]["k_ns_row"].append(k * ns / (visits * 64))
            per[s]["smv_ns_vis"].append(smv * ns / visits)
            per[s]["tot_ns_vis"].append((pre + k + smv) * ns / visits)
            per[s]["slow15_pct"].append(100.0 * s15 / nblk)
            per[s]["slow20_pct"].append(100.0 * s20 / nblk)
            for i, b in enumerate((b0, b1, b2, b3)):
                per[s]["b%d_ns" % i].append(b * ns / visits)
    for h in head[:3]:
        print(h)
    print("# complete repetitions: %d, reference setting: %d (S,Q,W = %s)" % (len(reps), ref, offs.get(ref)))
    names = ["k_ns_row", "smv_ns_vis", "tot_ns_vis", "slow15_pct"]
    print("%4s %5s %5s %5s | %s" % ("set", "S", "Q", "W", " | ".join("%24s" % n for n in names)))
    result = {"file": path, "tsc_hz": hz, "reps": len(reps), "ref": ref, "settings": []}
    for s in sets:
        cells = []
        entry = {"set": s, "s": offs[s][0], "q": offs[s][1], "w": offs[s][2]}
        for n in names + ["slow20_pct", "b0_ns", "b1_ns", "b2_ns", "b3_ns"]:
            m, sd, ci = mean_ci(per[s][n])
            d = [a - b for a, b in zip(per[s][n], per[ref][n])]
            dm, dsd, dci = mean_ci(d)
            base = sum(per[ref][n]) / len(per[ref][n])
            entry[n] = {"mean": m, "sd": sd, "diff": dm, "diff_ci": dci,
                        "diff_pct": (100.0 * dm / base if base else float("nan")),
                        "diff_ci_pct": (100.0 * dci / base if base else float("nan"))}
            if n in names:
                if n.endswith("pct"):
                    cells.append("%7.2f %+6.2f±%5.2f pt" % (m, dm, dci))
                else:
                    cells.append("%9.2f %+6.2f±%4.2f%%" % (m, entry[n]["diff_pct"], entry[n]["diff_ci_pct"]))
        result["settings"].append(entry)
        print("%4d %5d %5d %5d | %s" % (s, offs[s][0], offs[s][1], offs[s][2], " | ".join("%24s" % c for c in cells)))
    if out_json:
        json.dump(result, open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
