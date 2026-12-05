#!/usr/bin/env python3
"""amd-fix-20261128: the counted passes of step S7 on delphi-3b35 (check A11 of the plan
muse-glimmer/status/fix-amd-regression.md): build f (the fixed build) against build m (the base build), with runtron.

Words: tron = the inference program under test. runtron = its command-line tool. AMX = the tile-matrix instructions
of the Intel CPU. Pass = every cell runs once on every build. TPS = decode tokens per second per user: the mean over
the users of runtron's "average tok/s" lines (its mean rate over the generated tokens). TTFT = time to first token,
the mean over the users. Paired difference = the value of the second build minus the value of the first build inside
one pass, in percent of the first build. Interval = the 97.5 % confidence interval of the mean paired difference
(Student's t), as in the decision rule of the plan: a first look after 4 passes, and one more block of 4 passes when
a cell is open. D = the nightly loss of the model (1.7 % for Muse Glimmer, 1.1 % for llama-3.1-8b).

Verdict of the rate: "loss" when the whole interval is below -D/2, "no loss of the nightly size" when it is above
-D/2, "open" otherwise. Reading of the TTFT (check A7): "passes" when the whole interval is below +1.0 %, "fails"
when it is above, "open" otherwise.
A run counts only when every user has its rate line.

Usage: rt-pairs.py <results folder of delphi-3b35> <first pass>-<last pass> [--amx on|off] [--pair m:f] [--json FILE]
Runs: rt/s7-<cell>__<build>__amx<mode>__p<pass>.log, written by queue-3b35-s7.sh.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CELLS = {"glm": {"label": "Muse Glimmer on 4 cards, 8 users, prompt 1024", "users": 8, "D": 1.7},
         "l8b": {"label": "llama-3.1-8b on 4 cards, 32 users, prompt 4096, CPU attention", "users": 32, "D": 1.1}}
TTFT_LIMIT = 1.0   # percent: the band of the nightly watch for the time to first token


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
    res = argv[0]
    lo, hi = (int(v) for v in argv[1].split("-"))
    amx, (first, second) = opt("--amx", "on"), opt("--pair", "m:f").split(":")
    an, rt = module("analyze", "analyze.py"), module("rt_summary", "rt-summary.py")
    out = {"amx": amx, "pair": [first, second], "passes": [lo, hi], "cells": {}}
    print("S7 on delphi-3b35, AMX %s: build %s against build %s, passes %d to %d" % (amx, second, first, lo, hi))
    for cell, c in CELLS.items():
        runs, bad = {first: {}, second: {}}, []
        for b in (first, second):
            for p in range(lo, hi + 1):
                f = os.path.join(res, "rt", "s7-%s__%s__amx%s__p%d.log" % (cell, b, amx, p))
                if not os.path.exists(f):
                    bad.append("%s: no log" % os.path.basename(f))
                    continue
                r = rt.parse(f)
                if r["users_done"] != c["users"] or r["tps"] is None or r["ttft"] is None:
                    bad.append("%s: %d of %d users have a rate line" % (r["run"], r["users_done"], c["users"]))
                    continue
                runs[b][p] = {"tps": r["tps"], "ttft": r["ttft"]}
        tps, ttft = an.paired(runs[first], runs[second], "tps"), an.paired(runs[first], runs[second], "ttft")
        lim = c["D"] / 2
        if "lo" not in tps:
            verdict, a7 = "no interval (fewer than 2 complete passes)", "no interval"
        else:
            verdict = "loss" if tps["hi"] < -lim else "no loss of the nightly size" if tps["lo"] > -lim else "open"
            a7 = "passes" if ttft["hi"] < TTFT_LIMIT else "fails" if ttft["lo"] > TTFT_LIMIT else "open"
        print("\ncell %s (%s), limit -D/2 = -%.2f %%" % (cell, c["label"], lim))
        for b in (first, second):
            print("   build %s: %s" % (b, "  ".join("p%d %.3f TPS, TTFT %.3f s" % (p, v["tps"], v["ttft"]) for p, v in sorted(runs[b].items()))))
        if "lo" in tps:
            print("   decode rate, %s to %s: %s, the interval %s 0  ->  %s" % (first, second, an.fmt(tps), "contains" if tps["lo"] <= 0 <= tps["hi"] else "does not contain", verdict))
            print("   TTFT, %s to %s: %s, the interval %s 0  ->  check A7 %s (limit +%.1f %%)" % (
                first, second, an.fmt(ttft), "contains" if ttft["lo"] <= 0 <= ttft["hi"] else "does not contain", a7, TTFT_LIMIT))
        for b in bad:
            print("   NOT COUNTED: %s" % b)
        out["cells"][cell] = {"label": c["label"], "limit": lim, "runs": runs, "tps": tps, "ttft": ttft, "verdict": verdict, "a7": a7, "not_counted": bad}
    if opt("--json"):
        json.dump(out, open(opt("--json"), "w"), indent=1)


if __name__ == "__main__":
    main()
