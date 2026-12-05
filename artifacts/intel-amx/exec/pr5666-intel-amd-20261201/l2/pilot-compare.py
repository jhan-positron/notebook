#!/usr/bin/env python3
"""amd-fix-20261128: one pilot comparison (rule 2 of section 4.4 of the plan muse-glimmer/status/fix-amd-regression.md).

Words: tron = the inference program under test. Pilot run = a run with tron's own attention timers
(TRON_ATTN_STATS=1). Layer time = the time of one software-attention layer (a model layer in which the CPU computes
the attention) in microseconds (us): the mean of the timer T4 over these layers, and then the mean over the engines
of the run. T = the limit of the cell: the layer time that equals half of the nightly loss (2.6 us in cell G, 5.3 us
in cell L).

A pilot comparison sets side A against side B by the layer time. It has 4 fresh pairs of pilot runs, and once 4
more when it is open. The script takes the pairs in the given order and computes the differences A - B.
  interval   the 97.5 % interval of the paired differences: mean +- 2.09 x sd for 4 pairs, mean +- 1.00 x sd for 8
             pairs (sd = the standard deviation of the differences, with n - 1)
  verdict    "differs"  the whole interval is outside +-T (A is slower when it lies above +T, faster below -T)
             "same"     the whole interval is inside +-T
             "open"     every other case. After 8 pairs an open comparison stays open.
A run counts only when it is complete (marker .ok, timers of every engine).

--refs "911 912 913" adds the reference runs of the queue (rule 4 of the plan): pilot runs of the nightly files x
and y at their default setting at the start, in the middle and at the end of the queue. If the three runs of one
file span more than T, the queue is noisy, and the verdict of the comparison is not used: the queue runs once more.

Usage: pilot-compare.py --l2 DIR --cell G --T 2.6 --name "both arrays at 512 against both at 2048"
           --a "E:2101 E:2104 E:2105 E:2108" --b "E:2102 E:2103 E:2106 E:2107" [--refs "911 912 913"] [--json FILE]
       (each element is <arm>:<pass>; element i of --a and element i of --b form pair i)
"""
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FACTOR = {4: 2.09, 8: 1.00}


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, cell, T, name = opt("--l2"), opt("--cell"), float(opt("--T")), opt("--name", "")
    scan = module("scan_summary", "scan-summary.py")
    sides = {}
    for side in ("a", "b"):
        rows = []
        for el in opt("--" + side).split():
            arm, p = el.split(":")
            r = scan.run_record(l2, cell, arm, int(p))
            if r is None or not r["ok"]:
                raise SystemExit("run %s__%s__p%s is missing or not complete" % (cell, arm, p))
            rows.append(r)
        sides[side] = rows
    n = len(sides["a"])
    if n != len(sides["b"]) or n not in FACTOR:
        raise SystemExit("a pilot comparison has 4 or 8 pairs (got %d and %d runs)" % (n, len(sides["b"])))
    d = [a["layer_us"] - b["layer_us"] for a, b in zip(sides["a"], sides["b"])]
    mean, sd = statistics.fmean(d), statistics.stdev(d)
    lo, hi = mean - FACTOR[n] * sd, mean + FACTOR[n] * sd
    if lo > T:
        verdict = "differs, side A is slower"
    elif hi < -T:
        verdict = "differs, side A is faster"
    elif -T < lo and hi < T:
        verdict = "same"
    else:
        verdict = "open"
    print("pilot comparison, cell %s: %s" % (cell, name))
    print("  %-6s %-16s %10s   %-16s %10s %10s" % ("pair", "run A", "layer us", "run B", "layer us", "A - B"))
    for i, (a, b) in enumerate(zip(sides["a"], sides["b"])):
        print("  %-6d %-16s %10.2f   %-16s %10.2f %+10.2f" % (i + 1, a["run"], a["layer_us"], b["run"], b["layer_us"], d[i]))
    print("  mean of side A %.2f us, of side B %.2f us" % (statistics.fmean(r["layer_us"] for r in sides["a"]),
                                                         statistics.fmean(r["layer_us"] for r in sides["b"])))
    print("  A - B: mean %+.2f us, sd %.2f us, %d pairs, 97.5 %% interval %+.2f to %+.2f us (it %s 0), T = %.1f us" % (
        mean, sd, n, lo, hi, "contains" if lo <= 0 <= hi else "does not contain", T))
    print("  VERDICT: %s%s" % (verdict, " (4 more pairs run once)" if verdict == "open" and n == 4 else ""))
    refs, noisy = {}, False
    for arm in ("x", "y") if opt("--refs") else ():
        rows = [scan.run_record(l2, cell, arm, int(p)) for p in opt("--refs").split()]
        vals = [r["layer_us"] for r in rows if r and r["ok"]]
        span = max(vals) - min(vals) if len(vals) > 1 else None
        refs[arm] = {"passes": opt("--refs").split(), "layer_us": vals, "span_us": span, "noisy": span is not None and span > T,
                     "complete": len(vals) == len(rows)}
        noisy = noisy or refs[arm]["noisy"]
        print("  reference runs of file %s: %s us, span %s%s%s" % (arm, ", ".join("%.1f" % v for v in vals), "%.1f us" % span if span is not None else "-",
                                                                 "  NOISY (above T)" if refs[arm]["noisy"] else "", "" if refs[arm]["complete"] else "  (not all runs are complete)"))
    js = opt("--json")
    if js:
        json.dump({"cell": cell, "name": name, "T_us": T, "pairs": n, "differences_us": d, "mean_us": mean, "sd_us": sd,
                   "interval_us": [lo, hi], "contains_zero": lo <= 0 <= hi, "verdict": verdict, "refs": refs, "noisy": noisy,
                   "a": [{k: r[k] for k in ("run", "layer_us", "glibc", "s", "q", "busy_before", "foreign_before", "busy_after", "foreign_after")} for r in sides["a"]],
                   "b": [{k: r[k] for k in ("run", "layer_us", "glibc", "s", "q", "busy_before", "foreign_before", "busy_after", "foreign_after")} for r in sides["b"]]},
                  open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
