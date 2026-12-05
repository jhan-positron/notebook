#!/usr/bin/env python3
"""scan_compare.py: compare the scans of the offset of W (pair value against W at 1,088, in %) of several runs.

Scans:
  amd_R    andoria-07 run12, state R: read streams, 6 loaded cache groups (12 lab and 24 stream threads)
  amd_C    andoria-07 run12, state C: copy streams, 4 loaded cache groups (8 lab and 16 stream threads)
  amd_0    andoria-07 kvmini4-run1: 24 lab threads, no stream threads (the first scan of the C program)
  tron     andoria-b1a3 es-G-scan.txt: tron itself, row loop ticks per visit by the offset of the softmax array
  intel_C  delphi-3b35 run7, part J: copy streams, 72 stream threads (if the file exists)
  intel_N  delphi-3b35 run6, part E: non-temporal store streams, 72 stream threads
It prints the values side by side and the Pearson and rank (Spearman) correlation of every pair over the offsets
that both scans have. With --json OUT it writes the values and the correlations.
"""
import json
import os
import re
import sys

R = "/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203"


def from_json(path, prefix):
    if not os.path.exists(path):
        return None
    d = json.load(open(path))
    out = {}
    for s in d["steps"]:
        if s["label"].startswith(prefix) and "d_pct" in s:
            out[s["s_off"]] = (s["d_pct"], s["se"])
    return out


def from_run1(path):
    out, off = {}, None
    for line in open(path):
        m = re.match(r"== kvmini4 scan: W at (\d+) against 1088", line)
        if m:
            off = int(m.group(1))
            continue
        if line.startswith("== "):
            off = None
        m = re.match(r"difference of the visit time: [-+\d.]+ ns = ([-+\d.]+) % \(standard error ([\d.]+) %", line)
        if m and off is not None:
            out[off] = (float(m.group(1)), float(m.group(2)))
    return out


def from_tron(path):
    out = {}
    for line in open(path):
        f = [x.strip() for x in line.split("|")]
        if len(f) >= 8 and f[0].isdigit():
            out[int(f[0])] = (float(f[-1]), 0.0)
    return out


def pearson(x, y):
    n = len(x); mx = sum(x) / n; my = sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x); syy = sum((b - my) ** 2 for b in y)
    return sxy / (sxx * syy) ** 0.5 if sxx > 0 and syy > 0 else float("nan")


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def main():
    scans = {
        "amd_R": from_json(R + "/andoria-07/hello/kvmini4-run12.json", "R: scan"),
        "amd_C": from_json(R + "/andoria-07/hello/kvmini4-run12.json", "C: scan"),
        "amd_0": from_run1(R + "/andoria-07/hello/kvmini4-run1.txt"),
        "tron": from_tron("/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/es-G-scan.txt"),
        "intel_C": from_json(R + "/delphi-3b35/hello/kvmini4-run7.json", "J: scan"),
        "intel_N": from_json(R + "/delphi-3b35/hello/kvmini4-run6.json", "E: scan"),
    }
    scans = {k: v for k, v in scans.items() if v}
    names = list(scans)
    offs = sorted(set().union(*[set(v) for v in scans.values()]))
    print("offset " + " ".join("%10s" % n for n in names))
    for o in offs:
        print("%6d " % o + " ".join(("%+10.2f" % scans[n][o][0]) if o in scans[n] else "%10s" % "-" for n in names))
    print("\nnumber of offsets, lowest and highest value per scan:")
    for n in names:
        v = [x[0] for x in scans[n].values()]
        print("  %-8s %2d offsets, %+.2f to %+.2f" % (n, len(v), min(v), max(v)))
    print("\ncorrelation over the shared offsets (Pearson / rank, number of offsets):")
    corr = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            sh = sorted(set(scans[a]) & set(scans[b]))
            x = [scans[a][o][0] for o in sh]; y = [scans[b][o][0] for o in sh]
            p = pearson(x, y); s = pearson(ranks(x), ranks(y))
            corr["%s~%s" % (a, b)] = {"pearson": p, "rank": s, "n": len(sh)}
            print("  %-8s ~ %-8s  %+.3f / %+.3f  (%d)" % (a, b, p, s, len(sh)))
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        json.dump({"scans": {n: {str(o): v for o, v in s.items()} for n, s in scans.items()}, "correlations": corr},
                  open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
