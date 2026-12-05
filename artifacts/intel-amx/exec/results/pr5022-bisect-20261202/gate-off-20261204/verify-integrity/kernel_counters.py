#!/usr/bin/env python3
"""Integrity check of the gate-off runs: what did the kernel count DURING each run?

The run script stores /proc/vmstat counters and the per-CPU interrupt counters before and after the load
(logs/<run>.kernel). The load snapshot of the run record covers only 5 s before and 5 s after the run. This script
prints the difference after minus before for every counted run, so a run with other work on the machine shows.
Also: forced switches of the worker threads (logs/<run>.<engine>.switches). Reads only.
"""
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

RES = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07")
V = Path(__file__).parent
runs = json.loads((V / "runs.json").read_text())
win = json.loads((V / "windows.json").read_text())
passes = (601, 602, 603, 604) if len(sys.argv) < 2 else tuple(int(x) for x in sys.argv[1].split(","))
order = sorted((k for k, r in runs.items() if r["pass"] in passes), key=lambda k: win[k][0])


def read_kernel(run):
    t = (RES / "l2" / "logs" / (run + ".kernel")).read_text(errors="replace")
    parts = re.split(r"^### (before|after) (\S+)\n", t, flags=re.M)
    out = {}
    for i in range(1, len(parts), 3):
        d = {}
        for line in parts[i + 2].splitlines():
            p = line.split()
            if not p:
                continue
            if p[0].endswith(":"):
                nums = [int(x) for x in p[1:] if x.isdigit()]
                d["irq_" + p[0][:-1]] = nums
            elif len(p) == 2 and p[1].lstrip("-").isdigit():
                d[p[0]] = int(p[1])
        out[parts[i]] = (parts[i + 1], d)
    return out


def switches(run):
    tot = {}
    for f in sorted((RES / "l2" / "logs").glob(run + ".*.switches")):
        w = o = 0
        nw = 0
        mx = 0
        for line in f.read_text(errors="replace").splitlines():
            p = line.split()
            m = re.search(r"nonvoluntary_ctxt_switches:?=(\d+)", line)
            if len(p) > 1 and m:
                if p[1].endswith("worker"):
                    w += int(m.group(1))
                    nw += 1
                    mx = max(mx, int(m.group(1)))
                else:
                    o += int(m.group(1))
        tot[f.name.split(".")[-2]] = (w, nw, mx, o)
    return tot


rows = {}
names = set()
for run in order:
    k = read_kernel(run)
    b, a = k["before"][1], k["after"][1]
    d = {}
    for name in b:
        if name.startswith("irq_"):
            if len(a[name]) == len(b[name]):
                d[name] = sum(a[name]) - sum(b[name])
        else:
            d[name] = a[name] - b[name]
    d["_span"] = (k["before"][0], k["after"][0])
    rows[run] = d
    names |= set(x for x in d if not x.startswith("_"))

print("kernel counters: after the load minus before the load, per counted run (in queue order)")
print("span of the two readings of the first run: %s to %s" % rows[order[0]]["_span"])
show = [n for n in sorted(names) if any(rows[r].get(n, 0) != 0 for r in order)]
for n in show:
    vals = [rows[r].get(n, 0) for r in order]
    med = statistics.median(vals)
    mx = max(vals)
    arg = order[vals.index(mx)]
    mn = min(vals)
    print("  %-26s median %12d  min %12d (%s)  max %12d (%s)" % (n, med, mn, order[vals.index(mn)], mx, arg))
print()
cols = ["pgfault", "pgmajfault", "numa_pages_migrated", "pgmigrate_success", "numa_hint_faults", "pgscan_kswapd", "pgsteal_kswapd", "pgscan_direct", "irq_LOC", "irq_RES", "irq_CAL", "irq_TLB", "irq_NMI"]
cols = [c for c in cols if c in names]
print("%-12s %7s " % ("run", "tps") + " ".join("%14s" % c[-14:] for c in cols) + "   forced switches of worker threads: engine 0-2, engine 1-2 (largest thread)")
for run in order:
    sw = switches(run)
    print("%-12s %7.3f " % (run, runs[run]["tps"]) + " ".join("%14d" % rows[run].get(c, 0) for c in cols) + "   " +
          ", ".join("%s %d (%d threads, max %d; other threads %d)" % (e, v[0], v[1], v[2], v[3]) for e, v in sorted(sw.items())))
