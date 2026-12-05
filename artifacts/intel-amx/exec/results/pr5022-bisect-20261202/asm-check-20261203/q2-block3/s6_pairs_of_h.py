#!/usr/bin/env python3
"""Step 6 of the Q2 check: every pair with arm h (build h = PR 5022 with block 3 taken out) in the stored analysis
files of the revert runs on andoria-07. It only reads the JSON files of the record and prints them as rows.

Unit: percent change of decode perf from the first arm to the second arm. Interval = the 97.5 % confidence interval
of the mean paired difference (as the record defines it). Verdict and "against 0" are the words that the record tool
analyze.py stored.
"""
import json, os
RES = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07"
for f in ("analysis-revert.json", "analysis-revert-copies.json", "analysis-revert-second.json", "analysis-revert-copies2.json"):
    d = json.load(open(os.path.join(RES, f)))
    g = d["cells"]["G"]
    print("== %s: passes %s; limit of the verdict %s %%; not counted: %s" % (f, d["passes"], g.get("limit"), d["not_counted"]))
    print("   keys of the cell: %s" % list(g))
    one = next(iter(g["pairs"].values()))
    print("   keys of a pair: %s" % list(one))
    print("   mean rates (tokens per second): " + ", ".join("%s %s" % (k, json.dumps(v)) for k, v in sorted(g["rates"].items()) if k in ("C", "D", "E", "h", "r", "s")))
    print("   %-6s %8s  %-18s %5s %2s  %-48s %-34s %s" % ("pair", "mean", "interval", "sd", "n", "per pass", "verdict", "against 0"))
    for name, r in g["pairs"].items():
        if "h" in name.split("_") or name in ("C_D", "D_E", "D_r", "D_s", "E_s", "r_s", "E_r", "C_E", "C_r", "C_s"):
            per = r.get("diffs") or r.get("per_pass") or r.get("d") or []
            print("   %-6s %+8.2f  %+.2f to %+.2f     %5.2f %2s  %-48s %-34s %s" % (
                name.replace("_", " to "), r["mean"], r["lo"], r["hi"], r.get("sd", float("nan")), r.get("n", len(per)),
                "  ".join("%+.2f" % x for x in per), r.get("verdict"), r.get("sign")))
