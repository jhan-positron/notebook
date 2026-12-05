#!/usr/bin/env python3
"""h4_compare.py - side-by-side table of kvhello scan read-outs of two machines.

usage: h4_compare.py INTEL-DIR AMD-DIR NAME.json [NAME.json ...]
Input: read-outs of ../hello/kvhello_scan.py (option --json) with the same file name in both folders. A scan is
matched by the name of its result file. Per scan the table shows, for each machine: the visit time of the median
setting in ns, the fastest and the slowest setting against it in percent, the mean half width of the 97.5 %
interval in percent, the number of SLOW settings (whole interval above +1.0 %), and the correlation with tron's
scan (the file given by --curve: visit time). For the first folder it also shows the correlation with the earlier
scan given by --ref (in the Intel read-outs that is the AMD scan of level 4).
"""
import json
import os
import sys


def load(d, name):
    p = os.path.join(d, name)
    if not os.path.exists(p):
        return {}
    return {os.path.basename(r["file"]): r for r in json.load(open(p))}


def corr(r):
    ref = r.get("ref") or {}
    cur = r.get("curve") or {}
    a = ref.get("corr") if isinstance(ref, dict) else None
    b = cur.get("corr_visit") if isinstance(cur, dict) else None
    return a, b


def side(r, with_ref):
    a, b = corr(r)
    f = lambda v: "     -" if v is None else f"{v:+6.2f}"
    return f'{r["ref_tot_ns"]:9.1f} {r["min_pct"]:+6.2f} {r["max_pct"]:+6.2f} {r["mean_ci_pct"]:5.2f} {len(r["slow"]):4d} {f(b)}' + (f" {f(a)}" if with_ref else "")


def main():
    di, da = sys.argv[1], sys.argv[2]
    for name in sys.argv[3:]:
        a, b = load(di, name), load(da, name)
        print(f"## {name}: Intel folder {di}")
        print(f"##   against AMD folder {da}")
        head = f'{"visit ns":>9s} {"min %":>6s} {"max %":>6s} {"ci %":>5s} {"slow":>4s} {"c.tron":>6s}'
        print(f'{"scan":16s} | Intel: {head} {"c.AMD":>6s} | AMD: {head} | Intel/AMD')
        for f in sorted(a):
            x, y = a[f], b.get(f)
            tag = f[len("ladder-"):-len(".txt")]
            line = f"{tag:16s} |        {side(x, True)} | "
            line += f"     {side(y, False)} | {x['ref_tot_ns'] / y['ref_tot_ns']:.2f}" if y else "     (no scan of this name)"
            print(line)


main()
