#!/usr/bin/env python3
"""amd-fix-20261128: the runtron runs of delphi-3b35, one line per run.

Words: tron = the inference program under test. runtron = its command-line tool. TPS = decode tokens per second per
user: here the mean over the users of runtron's "average tok/s" lines (its mean rate over the generated tokens).
TTFT = time to first token, the mean over the users. A run is complete when every user has its rate line.

Usage: rt-summary.py <results folder of delphi-3b35> <prefix of the run names, e.g. gs-> [--json FILE]
For the runs of the glibc scan (gs-<cell>__<build>__amx<mode>__s<setting>) it also prints, per cell, the rate of
every setting in percent of the mean of the cell, and the span.
"""
import collections
import glob
import json
import os
import re
import statistics
import sys


def parse(path):
    tps, ttft, users = [], [], None
    env = ""
    for line in open(path, errors="replace"):
        m = re.search(r"Generating (\d+) response tokens with (\d+) context took ([\d.]+) s at ([\d.]+) average tok/s", line)
        if m:
            tps.append(float(m.group(4)))
        m = re.search(r"saw ([\d.]+) s TTFT", line)
        if m:
            ttft.append(float(m.group(1)))
    return {"run": os.path.basename(path)[:-4], "users_done": len(tps), "tps": statistics.fmean(tps) if tps else None,
            "ttft": statistics.fmean(ttft) if ttft else None}


def main():
    res, prefix = sys.argv[1], sys.argv[2]
    want = {}
    for block in open(os.path.join(res, "rt-results.txt"), errors="replace").read().split("### ")[1:]:
        m = re.match(r"run=(\S+) model=\S+ users=(\d+) .*?armenv=\[(.*?)\] ", block)
        if m:
            load = re.search(r"load: socket0_busy=(\S+) socket1_busy=(\S+) our_app_cores_busy=(\S+)", block)
            want[m.group(1)] = {"users": int(m.group(2)), "env": m.group(3), "load": load.groups() if load else None}
    rows = []
    for f in sorted(glob.glob(os.path.join(res, "rt", prefix + "*.log"))):
        r = parse(f)
        w = want.get(r["run"], {})
        r["users"], r["env"], r["load"] = w.get("users"), w.get("env", ""), w.get("load")
        r["complete"] = r["users"] is not None and r["users_done"] == r["users"]
        rows.append(r)
    print("%-44s %6s %10s %9s  %s" % ("run", "users", "TPS", "TTFT s", "load before the run (socket 0, socket 1, our CPUs)"))
    for r in rows:
        print("%-44s %2s/%-3s %10s %9s  %s%s" % (r["run"], r["users_done"], r["users"], "%.3f" % r["tps"] if r["tps"] else "-",
                                                 "%.2f" % r["ttft"] if r["ttft"] else "-", " ".join(r["load"]) if r["load"] else "-",
                                                 "" if r["complete"] else "   NOT COMPLETE"))
    groups = collections.defaultdict(list)
    for r in rows:
        m = re.match(r"gs-(\w+)__(\w+)__amx(on|off)__s(\d+)(r2)?$", r["run"])
        if m and r["complete"]:
            groups[m.group(1, 2, 3)].append((int(m.group(4)), bool(m.group(5)), r["tps"], r["ttft"]))
    out = {"runs": rows, "scans": {}}
    for key, pts in sorted(groups.items()):
        mean = statistics.fmean(p[2] for p in pts)
        first = {s: t for s, rep, t, _ in pts if not rep}
        rep = [t for s, r2, t, _ in pts if r2]
        print("\ncell %s, build %s, AMX %s: %d runs, mean %.3f TPS, span %.2f %% of the mean (%.3f to %.3f TPS)" % (
            key[0], key[1], key[2], len(pts), mean, 100 * (max(p[2] for p in pts) - min(p[2] for p in pts)) / mean,
            min(p[2] for p in pts), max(p[2] for p in pts)))
        for s in sorted(first):
            print("   glibc setting %5d: %8.3f TPS (%+.2f %% of the mean)" % (s, first[s], 100 * (first[s] / mean - 1)))
        if rep and 512 in first:
            print("   the default setting once more: %.3f TPS (%+.2f %% against its first run)" % (rep[0], 100 * (rep[0] / first[512] - 1)))
        out["scans"]["%s-%s-amx%s" % key] = {"mean": mean, "points": {str(s): t for s, t in sorted(first.items())},
                                             "repeat_512": rep[0] if rep else None, "ttft": {str(s): t for s, r2, _, t in pts if not r2}}
    if "--json" in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
