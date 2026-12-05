#!/usr/bin/env python3
"""amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-29; the ranges of the instructions per pass
are added to the JSON file and to the table): compare the per-function profiles of two arms (perf-funcs.py), per
forward pass.

Words: arm = one rinzler file under test. Engine = one rinzler process. Forward pass = one decode step of an
engine: every user of the engine gets one token, so an engine makes as many passes per second as its decode rate
per user. Profile = the CPU cycles and instructions of the profiled threads, per function, over the profile
window of a pilot run (l2-run.sh with PERF=<delay>:<seconds>). CPI = cycles per instruction.

For every profile the script takes the decode rate of the same engine in the round that held the profile window
(from the run's JSON file) and turns the sums into cycles per pass and instructions per pass. Then it prints, per
function, the mean of each arm and the difference B minus A. A difference counts as clear here when the ranges of
the single profiles of the two arms do not overlap.

Usage: perf-compare.py --l2 DIR --a RUN... --b RUN... [--round 1] [--seconds 15] [--top N] [--json FILE]
  DIR = the l2 results folder of a host; RUN = a run name such as G__x__p31 (all its engines are used).
  --round counts from 0: the profile window of the pilot runs lies in the second round, which is round 1. The rate
  is the mean over all generated tokens of the requests of that engine in that round.
"""
import glob
import json
import os
import statistics
import sys


def engine_rate(l2, run, engine_index, rnd):
    """Mean decode rate per user of one engine in one round, from the request list of the run."""
    d = json.load(open(os.path.join(l2, run + ".json")))
    reqs = d.get("requests") or d.get("results") or []
    engines = sorted(set(r["engine"] for r in reqs))
    eng = engines[engine_index]
    vals = [r["tps_all_tokens"] for r in reqs if r["engine"] == eng and r["round"] == rnd and r.get("tps_all_tokens")]
    return statistics.fmean(vals)


def load(l2, runs, rnd, seconds):
    out = []
    for run in runs:
        files = sorted(glob.glob(os.path.join(l2, "logs", run + ".*.perf.funcs.json")))
        for k, f in enumerate(files):
            d = json.load(open(f))
            rate = engine_rate(l2, run, k, rnd)
            passes = rate * seconds
            out.append({"file": os.path.basename(f), "rate": rate, "passes": passes,
                        "cycles": d["cycles"] / passes, "instructions": d["instructions"] / passes,
                        "functions": {n: {"cycles": v["cycles"] / passes, "instructions": v["instructions"] / passes}
                                      for n, v in d["functions"].items()}})
    return out


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    def many(name):
        i = argv.index(name) + 1
        j = i
        while j < len(argv) and not argv[j].startswith("--"):
            j += 1
        return argv[i:j]
    l2 = opt("--l2")
    rnd, seconds, top = int(opt("--round", "1")), float(opt("--seconds", "15")), int(opt("--top", "24"))
    a, b = load(l2, many("--a"), rnd, seconds), load(l2, many("--b"), rnd, seconds)
    res = {"a": {}, "b": {}, "functions": []}
    for key, g in (("a", a), ("b", b)):
        res[key] = {"profiles": len(g), "rate": statistics.fmean(p["rate"] for p in g),
                    "mcycles_per_pass": statistics.fmean(p["cycles"] for p in g) / 1e6,
                    "minstr_per_pass": statistics.fmean(p["instructions"] for p in g) / 1e6}
        print("arm %s: %d profiles; rate in the profiled round %.2f TPS (%s); per pass %.1f million cycles (%s), %.1f million instructions" % (
            key.upper(), len(g), res[key]["rate"], " ".join("%.2f" % p["rate"] for p in g), res[key]["mcycles_per_pass"],
            " ".join("%.1f" % (p["cycles"] / 1e6) for p in g), res[key]["minstr_per_pass"]))
    dc = res["b"]["mcycles_per_pass"] - res["a"]["mcycles_per_pass"]
    print("cycles per pass, B - A: %+.2f million (%+.2f %%); rate B against A: %+.2f %%" % (
        dc, 100 * dc / res["a"]["mcycles_per_pass"], 100 * (res["b"]["rate"] / res["a"]["rate"] - 1)))
    names = sorted(set(n for p in a + b for n in p["functions"]))
    rows = []
    for n in names:
        ca = [p["functions"].get(n, {"cycles": 0})["cycles"] / 1e6 for p in a]
        cb = [p["functions"].get(n, {"cycles": 0})["cycles"] / 1e6 for p in b]
        ia = [p["functions"].get(n, {"instructions": 0})["instructions"] / 1e6 for p in a]
        ib = [p["functions"].get(n, {"instructions": 0})["instructions"] / 1e6 for p in b]
        ma, mb = statistics.fmean(ca), statistics.fmean(cb)
        rows.append({"function": n, "a_mcycles": ma, "b_mcycles": mb, "diff": mb - ma,
                     "a_minstr": statistics.fmean(ia), "b_minstr": statistics.fmean(ib),
                     "clear": min(cb) > max(ca) or max(cb) < min(ca), "a_range": [min(ca), max(ca)], "b_range": [min(cb), max(cb)],
                     "a_instr_range": [min(ia), max(ia)], "b_instr_range": [min(ib), max(ib)]})
    rows.sort(key=lambda r: -abs(r["diff"]))
    res["functions"] = rows
    print("%-74s %9s %9s %8s %7s %9s %9s  %-12s %s" % ("function (million cycles per pass)", "A", "B", "B-A", "B-A %", "A instr", "B instr", "ranges apart",
                                                      "range of the instructions per pass, A and B (million)"))
    for r in rows[:top]:
        print("%-74s %9.2f %9.2f %+8.2f %7s %9.2f %9.2f  %-12s %.2f to %.2f, %.2f to %.2f" % (
            r["function"][-74:], r["a_mcycles"], r["b_mcycles"], r["diff"],
            "%+.1f" % (100 * r["diff"] / r["a_mcycles"]) if r["a_mcycles"] > 0 else "new", r["a_minstr"], r["b_minstr"], "yes" if r["clear"] else "no",
            r["a_instr_range"][0], r["a_instr_range"][1], r["b_instr_range"][0], r["b_instr_range"][1]))
    js = opt("--json")
    if js:
        json.dump(res, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
