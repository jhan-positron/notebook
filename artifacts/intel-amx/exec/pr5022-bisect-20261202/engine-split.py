#!/usr/bin/env python3
"""pr5022-bisect-20261202: the paired difference of decode perf per engine, from the stored counted runs.

Words: engine = one rinzler process (the production server of tron, the inference program under test) with 4 FPGA
cards. A run of cell G has 2 engines. Engine 1 (port 13000) has its worker CPUs on CPU socket 0, engine 2 (port
13001) on socket 1 (L2_AFF_TP4 in the settings file). Socket 0 of andoria-07 has one bad memory module (16 GiB
less). Arm = one build with its environment. Pass = every arm runs once. Paired difference = the rate of the
second arm minus the rate of the first arm inside one pass, in percent of the first arm. The rate is the read-out
of the nightly test (generated tokens 896 to 1024), mean over the 4 users of the engine.

The script prints, per pair and per engine, the mean paired difference and the values per pass. It answers one
question: do both sockets show the same change? It makes no verdict; analyze.py does that for the mean of all users.

Usage: engine-split.py <results folder of one host> <first pass>-<last pass> <first arm>:<second arm>[,...]
"""
import json
import statistics
import sys
from pathlib import Path


def per_engine(res, arm, p):
    f = res / "l2" / ("G__%s__p%d.json" % (arm, p))
    if not f.exists() or not f.with_suffix(".ok").exists():
        return None
    return json.loads(f.read_text())["summary"]["per_engine"]


def main():
    res = Path(sys.argv[1])
    a, b = sys.argv[2].split("-")
    for pair in sys.argv[3].split(","):
        first, second = pair.split(":")
        diffs, rates = {}, {}
        for p in range(int(a), int(b) + 1):
            ea, eb = per_engine(res, first, p), per_engine(res, second, p)
            if not ea or not eb:
                continue
            for k in sorted(ea):
                diffs.setdefault(k, []).append((p, 100.0 * (eb[k] / ea[k] - 1.0)))
                rates.setdefault(k, []).append(ea[k])
        print("%s to %s, passes %s:" % (first, second, sys.argv[2]))
        for k, v in sorted(diffs.items()):
            print("   engine %s: mean %+.2f %% over %d passes (%s); mean rate of arm %s %.3f tokens per second"
                  % (k, statistics.fmean(d for _, d in v), len(v), "  ".join("p%d %+.2f" % x for x in v), first, statistics.fmean(rates[k])))


if __name__ == "__main__":
    main()
