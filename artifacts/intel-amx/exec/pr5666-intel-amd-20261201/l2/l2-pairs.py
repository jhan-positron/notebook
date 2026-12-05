#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: one pilot comparison of rinzler runs on the Intel machine, with the rule in percent.

Words: tron = the inference program under test. rinzler = its production server. Arm = one rinzler file under
test. Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1). Layer time = the time of one
software-attention layer (a model layer in which the CPU computes the attention) in microseconds (us): the mean of
the timer T4 over these layers, and then the mean over the engines of the run. This is the layer time of the AMD
records (scan-summary.py of the fix work, function run_record), so the numbers of both machines are the same
quantity.

The rule is the rule of pilot-compare.py of the fix work, with the difference of a pair in percent of side B:
  d_i       = (layer time of side A - layer time of side B) / layer time of side B x 100
  interval  = mean +- 2.09 x sd for 4 pairs, mean +- 1.00 x sd for 8 pairs (the 97.5 % interval)
  verdict   "differs" the whole interval is outside +-T, "same" the whole interval is inside +-T, "open" else
  T         in percent (1.17 = the limit 2.6 us of cell G over the layer time 221.82 us of the fast side of gate V1
            on the AMD machine andoria-b1a3)
It also prints the difference in us, the decode rate of the load client, and the reference runs when --refs is given.

Usage: l2-pairs.py --l2 DIR --cell H --first 31001 --arm-a E --arm-b E --T 1.17 [--pairs 4] [--refs "31901 31902 31903"]
           [--name TEXT] [--json FILE]
       Pair i (0 to 3) has the runs <cell>__<arm A>__p<first + 2i> and <cell>__<arm B>__p<first + 2i + 1>.
"""
import importlib.util
import json
import os
import re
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


def opt(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def rate_of(l2, run):
    """Mean decode rate of the capture interval, from the line of the load client in the run record."""
    try:
        text = open(os.path.join(l2, run + ".txt"), errors="replace").read()
    except OSError:
        return None
    m = re.search(r"L2-LOAD COMPLETE: \d+ of \d+ requests, mean ([0-9.]+) TPS", text)
    return float(m.group(1)) if m else None


def interval(d):
    mean, sd = statistics.fmean(d), statistics.stdev(d)
    return mean, sd, mean - FACTOR[len(d)] * sd, mean + FACTOR[len(d)] * sd


def main():
    argv = sys.argv[1:]
    l2, cell, first = opt(argv, "--l2"), opt(argv, "--cell"), int(opt(argv, "--first"))
    arm_a, arm_b, T = opt(argv, "--arm-a"), opt(argv, "--arm-b"), float(opt(argv, "--T"))
    n = int(opt(argv, "--pairs", "4"))
    if n not in FACTOR:
        raise SystemExit("a comparison has 4 or 8 pairs")
    scan = module("scan_summary", "scan-summary.py")
    A, B = [], []
    for i in range(n):
        for side, arm, p in ((A, arm_a, first + 2 * i), (B, arm_b, first + 2 * i + 1)):
            r = scan.run_record(l2, cell, arm, p)
            if r is None or not r["ok"] or r["layer_us"] is None:
                raise SystemExit("run %s__%s__p%d is missing or not complete" % (cell, arm, p))
            r["tps"] = rate_of(l2, r["run"])
            side.append(r)
    print("pilot comparison, cell %s: %s" % (cell, opt(argv, "--name", "")))
    print("  %-4s %-14s %-44s %9s   %-14s %-44s %9s %8s" % ("pair", "run A", "environment A", "layer us", "run B", "environment B", "layer us", "A - B %"))
    env = lambda r: " ".join(x for x in ("glibc=%d" % r["glibc"] if r["glibc"] != 512 else "", "s=%s" % r["s"] if r["s"] is not None else "",
                                          "q=%s" % r["q"] if r["q"] is not None else "") if x) or "default"
    d = [100.0 * (a["layer_us"] - b["layer_us"]) / b["layer_us"] for a, b in zip(A, B)]
    du = [a["layer_us"] - b["layer_us"] for a, b in zip(A, B)]
    for i, (a, b) in enumerate(zip(A, B)):
        print("  %-4d %-14s %-44s %9.2f   %-14s %-44s %9.2f %+8.3f" % (i + 1, a["run"], env(a), a["layer_us"], b["run"], env(b), b["layer_us"], d[i]))
    mean, sd, lo, hi = interval(d)
    mu, sdu, lou, hiu = interval(du)
    if lo > T or hi < -T:
        verdict = "differs, side A is %s" % ("slower" if lo > T else "faster")
    elif -T < lo and hi < T:
        verdict = "same"
    else:
        verdict = "open"
    ma, mb = statistics.fmean(a["layer_us"] for a in A), statistics.fmean(b["layer_us"] for b in B)
    print("  mean of side A %.2f us, of side B %.2f us" % (ma, mb))
    print("  A - B: mean %+.3f %% (sd %.3f, %d pairs, 97.5 %% interval %+.3f %% to %+.3f %%), T = %.2f %%" % (mean, sd, n, lo, hi, T))
    print("  A - B in us: mean %+.2f us (sd %.2f, 97.5 %% interval %+.2f to %+.2f us)" % (mu, sdu, lou, hiu))
    print("  VERDICT: %s" % verdict)
    out = {"cell": cell, "first": first, "arm_a": arm_a, "arm_b": arm_b, "pairs": n, "T_percent": T, "runs_a": A, "runs_b": B,
           "diff_percent": d, "mean_percent": mean, "sd_percent": sd, "lo_percent": lo, "hi_percent": hi,
           "diff_us": du, "mean_us": mu, "lo_us": lou, "hi_us": hiu, "mean_a_us": ma, "mean_b_us": mb, "verdict": verdict}
    if all(r["tps"] for r in A + B):
        dt = [100.0 * (a["tps"] - b["tps"]) / b["tps"] for a, b in zip(A, B)]
        tm, tsd, tlo, thi = interval(dt)
        print("  decode rate of the load client (runs with timers, not a counted rate): A %.3f, B %.3f tokens per second per user, A - B %+.3f %% (%+.3f %% to %+.3f %%)" % (
            statistics.fmean(a["tps"] for a in A), statistics.fmean(b["tps"] for b in B), tm, tlo, thi))
        out["rate"] = {"mean_a": statistics.fmean(a["tps"] for a in A), "mean_b": statistics.fmean(b["tps"] for b in B),
                       "mean_percent": tm, "lo_percent": tlo, "hi_percent": thi}
    if opt(argv, "--refs"):
        refs = {}
        for arm in ("x", "y"):
            vals = []
            for p in opt(argv, "--refs").split():
                r = scan.run_record(l2, cell, arm, int(p))
                if r and r["ok"] and r["layer_us"] is not None:
                    vals.append(r["layer_us"])
            refs[arm] = vals
            if vals:
                print("  reference runs of file %s: %s us, span %.2f us (%.2f %% of their mean)" % (
                    arm, ", ".join("%.2f" % v for v in vals), max(vals) - min(vals), 100 * (max(vals) - min(vals)) / statistics.fmean(vals)))
        out["refs"] = refs
    if opt(argv, "--json"):
        json.dump(out, open(opt(argv, "--json"), "w"), indent=1, default=str)


main()
