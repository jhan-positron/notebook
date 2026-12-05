#!/usr/bin/env python3
"""Critic check 1: read the stored places and the stored pairs that carry the gate-line chain.
Reads only. Usage: c1_pairs_places.py <andoria-07 folder>"""
import glob, json, os, sys
root = sys.argv[1]
pl = json.load(open(os.path.join(root, "places.json")))
print("== places.json: top-level type", type(pl).__name__)
rows = pl if isinstance(pl, list) else pl.get("arms", pl.get("rows", pl))
def show(k, r):
    keep = {x: r.get(x) for x in ("label", "tls", "frame", "instructions", "setting", "s_byte", "q_byte", "predicted", "measured", "equal_to_prediction") if x in r}
    print("  %s: %s" % (k, json.dumps(keep, sort_keys=True)))
if isinstance(rows, dict):
    for k in ("C", "S", "K", "T", "Q", "U", "D", "V", "W", "Z", "g", "b", "n", "h"):
        if k in rows: show(k, rows[k])
else:
    for r in rows:
        show(r.get("arm", "?"), r)
print()
want = ["C_S", "C_K", "K_D", "S_K", "C_V", "V_K", "C_W", "C_Z", "C_T", "C_Q", "Q_T", "C_U", "U_D", "S_U", "T_U", "C_D", "C_g", "D_g", "C_b", "D_b", "C_n", "D_n", "C_h", "D_h", "E_h"]
for f in sorted(glob.glob(os.path.join(root, "analysis-*.json"))):
    a = json.load(open(f))
    cells = a.get("cells", {})
    pairs = cells.get("G", {}).get("pairs", {})
    print("== %s: passes %s, %d pairs: %s" % (os.path.basename(f), a.get("passes", cells.get("G", {}).get("passes")), len(pairs), " ".join(sorted(pairs))))
    for p in want:
        if p in pairs:
            q = pairs[p]
            print("  %-4s mean %+.2f %%  interval %+.2f to %+.2f  n %s  verdict %s  per pass %s" % (
                p, q.get("mean"), q.get("lo"), q.get("hi"), q.get("n"), q.get("verdict"),
                " ".join("%+.2f" % x for x in q.get("diffs", q.get("per_pass", [])))))
