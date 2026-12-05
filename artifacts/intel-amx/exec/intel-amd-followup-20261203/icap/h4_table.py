#!/usr/bin/env python3
"""h4_table.py [--by s|q|w] FILE...: one line per kvhello scan file with the visit time of the median setting and
its parts in ns. It uses the reader and the rule of ../hello/kvhello_scan.py (the read-out tool of the record) and
adds the absolute parts, which that tool prints in percent only.
kvhello = the small test program of ../hello that imitates the attention kernel of tron (the inference program
under test). Visit = the work on one block of 64 K rows: prepare part, row loop, softmax step with the V sums.
Median setting = the setting whose mean visit time is the median of all settings of the scan.
Columns: median visit, then its prepare part, row loop and softmax part (ns), the fastest and the slowest setting
in percent of the median visit, the mean half width of the 97.5 % intervals, and the numbers of slow and fast
settings by the rule of the record (whole interval beyond 1.0 %)."""
import os
import sys

H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hello")
sys.path.insert(0, H)
import kvhello_scan as KS  # noqa: E402
from kvhello_report import read  # noqa: E402

a = sys.argv[1:]
by = "sqw".index(a[a.index("--by") + 1]) if "--by" in a else 0
files = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--by")]
print("%-30s %4s %4s %9s %8s %9s %9s %7s %7s %6s %5s %5s  %s" % (
    "file", "reps", "sets", "visit ns", "prep ns", "rows ns", "smax ns", "min %", "max %", "±ci %", "slow", "fast", "offset of the median setting (S:Q:W)"))
for path in files:
    r = KS.scan(path, 1.0, by)
    hz, head, rows, offs = read(path)
    ns = 1e9 / hz
    s0 = r["ref_set"]
    reps = sorted(x for x in rows if all(s in rows[x] for s in offs))
    part = [0.0, 0.0, 0.0]
    for x in reps:
        visits, pre, k, smv = rows[x][s0][:4]
        part[0] += pre * ns / visits
        part[1] += k * ns / visits
        part[2] += smv * ns / visits
    part = [p / len(reps) for p in part]
    print("%-30s %4d %4d %9.1f %8.1f %9.1f %9.1f %+7.2f %+7.2f %6.2f %5d %5d  %s" % (
        os.path.basename(path), r["reps"], r["settings"], r["ref_tot_ns"], part[0], part[1], part[2], r["min_pct"],
        r["max_pct"], r["mean_ci_pct"], len(r["slow"]), len(r["fast"]), ":".join(str(v) for v in offs[s0][:3])))
