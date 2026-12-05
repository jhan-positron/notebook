#!/usr/bin/env python3
"""amd-regress-20261127: event counts of pilot runs with PERFSTAT (l2-run.sh), per forward pass and per arm.

Words: arm = one rinzler file under test. Forward pass = one decode step of an engine. The counts cover the
threads that the run selected (default: the pool workers) over the counting window in the second round of the run.
They are divided by the number of forward passes of the engine in that window (rate of the round x seconds).

Usage: perfstat-summary.py --l2 DIR --passes "41 42" [--cell G] [--arms "x y X Y"] [--seconds 15] [--json FILE]
"""
import collections
import glob
import json
import os
import statistics
import sys


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, passes, cell = opt("--l2"), opt("--passes").split(), opt("--cell", "G")
    arms, seconds = opt("--arms", "x y X Y").split(), float(opt("--seconds", "15"))
    data = collections.defaultdict(lambda: collections.defaultdict(list))
    for p in passes:
        for arm in arms:
            run = "%s__%s__p%s" % (cell, arm, p)
            jf = os.path.join(l2, run + ".json")
            if not os.path.exists(jf):
                continue
            reqs = json.load(open(jf))["requests"]
            engines = sorted(set(r["engine"] for r in reqs))
            for k, f in enumerate(sorted(glob.glob(os.path.join(l2, "logs", run + ".*.perfstat")))):
                rate = statistics.fmean(r["tps_all_tokens"] for r in reqs if r["engine"] == engines[k] and r["round"] == 1)
                for line in open(f):
                    q = line.strip().split(",")
                    if len(q) >= 3 and q[0].replace(".", "").isdigit():
                        data[q[2].replace(":u", " (user)").replace(":k", " (kernel)")][arm].append(float(q[0]) / (seconds * rate))
    out = {}
    print("%-34s" % "event, per forward pass" + "".join("%30s" % ("arm " + a) for a in arms))
    for ev, v in data.items():
        out[ev] = {a: {"mean": statistics.fmean(v[a]), "min": min(v[a]), "max": max(v[a]), "n": len(v[a])} for a in arms if v.get(a)}
        print("%-34s" % ev + "".join("%14.5g (%.4g to %.4g)" % (out[ev][a]["mean"], out[ev][a]["min"], out[ev][a]["max"]) if a in out[ev] else "%30s" % "-" for a in arms))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
