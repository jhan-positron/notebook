#!/usr/bin/env python3
"""Read-out of a kvhello map: several scans of the offset of W, one scan per offset of S.

Every scan is read by the rule of kvhello_scan.py (reference = the median setting of its own scan, slow = whole
97.5 % interval above +LIMIT % of the median visit time). The map prints one line per offset of S and one column
per offset of W. A cell shows the difference to the median setting of its scan in tenths of a percent
(+17 = +1.7 %), followed by S (slow by the rule) or F (fast by the rule).

Below the map: the same values sorted by the distance (W - S) modulo 4,096, as the mean over all scans, and the
mean by the offset of W. These two lists tell whether an effect follows the distance of the two arrays or the
fixed offset of W.

usage: kvhello_map.py FILE... [--limit PCT] [--json OUT]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kvhello_scan import scan  # noqa: E402


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    limit = float(args[args.index("--limit") + 1]) if "--limit" in args else 1.0
    out_json = args[args.index("--json") + 1] if "--json" in args else None
    skip = set()
    for flag in ("--limit", "--json"):
        if flag in args:
            skip.add(args.index(flag))
            skip.add(args.index(flag) + 1)
    files = [a for i, a in enumerate(args) if i not in skip]
    scans = []
    for f in files:
        r = scan(f, limit, 2)
        s_vals = {e["s"] for e in r["rows"]}
        if len(s_vals) != 1:
            print("skip %s: more than one offset of S" % f)
            continue
        r["s"] = s_vals.pop()
        scans.append(r)
    scans.sort(key=lambda r: r["s"])
    ws = sorted({e["w"] for r in scans for e in r["rows"]})
    print("map: rows = offset of S (Q at the same offset), columns = offset of W; values in tenths of a percent of")
    print("the median visit time of the row; S = slow by the rule, F = fast by the rule (limit %.1f %%)" % limit)
    print("%5s %9s %5s | %s" % ("S", "median ns", "±ci %", " ".join("%4d" % (w // 64) for w in ws)))
    print("%5s %9s %5s | %s" % ("", "", "", "(column = offset of W in lines of 64 bytes)"))
    by_dist = {}
    by_w = {}
    for r in scans:
        cells = []
        row = {e["w"]: e for e in r["rows"]}
        for w in ws:
            e = row.get(w)
            if e is None:
                cells.append("   .")
                continue
            mark = "S" if e["slow"] else ("F" if e["fast"] else " ")
            cells.append("%+3.0f%s" % (10.0 * e["tot_pct"], mark))
            by_dist.setdefault((w - r["s"]) % 4096, []).append(e["tot_pct"])
            by_w.setdefault(w, []).append(e["tot_pct"])
        print("%5d %9.1f %5.2f | %s" % (r["s"], r["ref_tot_ns"], r["mean_ci_pct"], " ".join(cells)))
    print()
    print("mean over the %d scans, by the distance (W - S) modulo 4,096 and by the offset of W, in percent:" % len(scans))
    print("%8s %8s %7s %7s | %8s %7s %7s" % ("distance", "mean", "min", "max", "W", "mean", "min..max"))
    dist_rows = []
    for d in sorted(by_dist):
        v = by_dist[d]
        u = by_w.get(d, [])
        dist_rows.append({"distance": d, "mean": sum(v) / len(v), "min": min(v), "max": max(v),
                          "w_mean": (sum(u) / len(u)) if u else None, "w_min": min(u) if u else None,
                          "w_max": max(u) if u else None})
        print("%8d %+8.2f %+7.2f %+7.2f | %8d %+7.2f %+6.2f..%+.2f" % (
            d, sum(v) / len(v), min(v), max(v), d, sum(u) / len(u) if u else 0.0, min(u) if u else 0.0,
            max(u) if u else 0.0))
    # Share of the variance of the map that each of the two simple models explains.
    allv = [(r["s"], e["w"], e["tot_pct"]) for r in scans for e in r["rows"]]
    mean = sum(v for _, _, v in allv) / len(allv)
    tot = sum((v - mean) ** 2 for _, _, v in allv)
    md = {d: sum(v) / len(v) for d, v in by_dist.items()}
    mw = {w: sum(v) / len(v) for w, v in by_w.items()}
    res_d = sum((v - md[(w - s) % 4096]) ** 2 for s, w, v in allv)
    res_w = sum((v - mw[w]) ** 2 for s, w, v in allv)
    res_both = sum((v - md[(w - s) % 4096] - mw[w] + mean) ** 2 for s, w, v in allv)
    print()
    print("share of the variance of the map explained by the distance alone: %.1f %%, by the offset of W alone: %.1f %%,"
          % (100 * (1 - res_d / tot), 100 * (1 - res_w / tot)))
    print("by the sum of both: %.1f %% (a plain sum of the two means, no fit)" % (100 * (1 - res_both / tot)))
    if out_json:
        json.dump({"limit_pct": limit, "w": ws,
                   "scans": [{"s": r["s"], "file": r["file"], "ref_tot_ns": r["ref_tot_ns"],
                              "mean_ci_pct": r["mean_ci_pct"], "slow": r["slow"], "fast": r["fast"],
                              "rows": [{k: e[k] for k in ("w", "tot_pct", "tot_ci_pct", "k_pct", "smv_pct", "pre_pct",
                                                           "slow", "fast", "tot_ns")} for e in r["rows"]]}
                             for r in scans],
                   "by_distance": dist_rows,
                   "explained_pct": {"distance": 100 * (1 - res_d / tot), "w": 100 * (1 - res_w / tot),
                                     "sum": 100 * (1 - res_both / tot)}}, open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
