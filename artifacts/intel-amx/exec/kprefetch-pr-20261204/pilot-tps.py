#!/usr/bin/env python3
"""kprefetch-pr-20261204: decode rate of the PILOT runs of one cell, for information.

Words: see readout.py. A pilot run has tron's attention timers on (TRON_ATTN_STATS=1) and 1 round, so its decode
rate (summary.tps of the load client, tokens per second per user) is not the measure of the rule. The rule reads
the decode rate from counted runs (4 rounds, no timers). Where no counted run exists (cell L in the window of
2026-12-04/05), this script prints the rates of the pilot runs and the paired differences of the comparisons, in
percent of side B. The interval is the 97.5 % interval of the mean (as in vform-readout.py). It is no verdict.

Usage: pilot-tps.py [L|G] [--json FILE]
"""
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
L2 = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2"
T9875 = {1: 25.452, 2: 6.205, 3: 4.177, 4: 3.495, 5: 3.163, 6: 2.969, 7: 2.841}
PAIRS = [(1, "b@slow", "b@fast", "base build: slow place against fast place"), (2, "f@slow", "f@fast", "fix build: slow place against fast place"),
         (3, "f@slow", "b@slow", "slow place: fix build against base build"), (4, "f@fast", "b@fast", "fast place: fix build against base build"),
         (7, "f@night", "b@night", "place of the nightly package: fix build against base build"),
         (8, "b@night", "b@fast", "base build: place of the nightly package against fast place"),
         (9, "f@night", "f@fast", "fix build: place of the nightly package against fast place")]


def main():
    argv = sys.argv[1:]
    cell = argv[0] if argv and not argv[0].startswith("--") else "L"
    js = argv[argv.index("--json") + 1] if "--json" in argv else None
    plan = json.load(open(os.path.join(os.environ.get("KP_SPECS_DIR", os.path.join(HERE, "specs")), "plan.json")))
    tps = {}
    for r in plan["runs"]:
        if r["cell"] != cell or r["measure"] != "pilot" or r["kind"] == "ref":
            continue
        base = os.path.join(L2, r["run"])
        if not (os.path.exists(base + ".ok") and os.path.exists(base + ".json")):
            continue
        s = json.load(open(base + ".json"))["summary"]
        if s.get("complete") and not s.get("errors"):
            tps[(r["kind"], r["block_pass"])] = s["tps"]
    kinds = sorted({k for k, _ in tps})
    passes = sorted({p for _, p in tps})
    print("=== cell %s, decode rate of the pilot runs (tokens/s per user, timers on, 1 round): for information, no verdict ===" % cell)
    print("  %-8s %s   mean" % ("kind", " ".join("%8s" % ("pass %d" % p) for p in passes)))
    out = {"cell": cell, "kinds": {}, "differences": []}
    for k in kinds:
        vals = [tps[(k, p)] for p in passes if (k, p) in tps]
        out["kinds"][k] = {"values": vals, "mean": statistics.fmean(vals)}
        print("  %-8s %s   %7.3f" % (k, " ".join("%8.3f" % tps[(k, p)] if (k, p) in tps else "%8s" % "-" for p in passes), statistics.fmean(vals)))
    for no, a, b, name in PAIRS:
        ps = [p for p in passes if (a, p) in tps and (b, p) in tps]
        if len(ps) < 2:
            continue
        d = [100.0 * (tps[(a, p)] / tps[(b, p)] - 1.0) for p in ps]
        mean, sd, n = statistics.fmean(d), statistics.stdev(d), len(d)
        half = T9875[n - 1] * sd / math.sqrt(n)
        out["differences"].append({"no": no, "a": a, "b": b, "name": name, "passes": ps, "differences": d, "mean": mean, "sd": sd, "pairs": n,
                                   "lo": mean - half, "hi": mean + half})
        print("  %d. %s: %s %%; mean %+.3f %%, sd %.3f, %d pairs, 97.5 %% interval %+.3f to %+.3f %%" % (
            no, name, " ".join("%+.2f" % x for x in d), mean, sd, n, mean - half, mean + half))
    if js:
        json.dump(out, open(js, "w"), indent=1)
        print("\nwrote " + js)


if __name__ == "__main__":
    main()
