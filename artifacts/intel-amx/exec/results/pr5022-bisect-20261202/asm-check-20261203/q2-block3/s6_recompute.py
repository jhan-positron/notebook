#!/usr/bin/env python3
"""Step 6 of the Q2 check, second part: compute the pairs with arm h again from the per-pass mean rates that the
stored analysis files hold, and compare with the stored mean and interval.

Per pass: difference = (rate of the second arm / rate of the first arm - 1) * 100 %.
Interval: mean +- t * sd / sqrt(n), two-sided 97.5 % (t for 0.9875 and n - 1 degrees of freedom: 4.1765 for n = 4,
2.8412 for n = 8; values of the Student t table).
"""
import json, math, os
RES = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07"
T = {4: 4.1765, 8: 2.8412}
for f, pairs in (("analysis-revert.json", ["C_h", "D_h", "C_D"]),
                 ("analysis-revert-second.json", ["C_h", "D_h", "E_h", "C_D"]),
                 ("analysis-revert-copies2.json", ["C_h", "D_h", "r_h", "E_h", "s_h", "C_D"])):
    g = json.load(open(os.path.join(RES, f)))["cells"]["G"]
    print("== " + f)
    for p in pairs:
        a, b = p.split("_")
        passes = sorted(set(g["rates"][a]) & set(g["rates"][b]))
        d = [(g["rates"][b][k] / g["rates"][a][k] - 1) * 100 for k in passes]
        n = len(d); m = sum(d) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1))
        half = T[n] * sd / math.sqrt(n)
        s = g["pairs"][p]
        ok = abs(m - s["mean"]) < 0.005 and abs(m - half - s["lo"]) < 0.01 and abs(m + half - s["hi"]) < 0.01
        print("   %s to %s: computed %+.3f %% (%+.3f to %+.3f), n %d; stored %+.3f (%+.3f to %+.3f), verdict %s -> %s" % (
            a, b, m, m - half, m + half, n, s["mean"], s["lo"], s["hi"], s["verdict"], "agree" if ok else "DIFFER"))
    if f.endswith("copies2.json"):
        print("   mean rate over the passes 505 to 508 (tokens per second): " + ", ".join(
            "%s %.3f" % (k, sum(g["rates"][k].values()) / len(g["rates"][k])) for k in ("C", "D", "r", "E", "s", "h")))
        print("   arm h faster than a copy of the PR build with the whole interval above 0: " + ", ".join(
            "%s: %s (lower end %+.2f)" % (c, "yes" if g["pairs"][c + "_h"]["lo"] > 0 else "no", g["pairs"][c + "_h"]["lo"]) for c in ("D", "r", "E", "s")))
