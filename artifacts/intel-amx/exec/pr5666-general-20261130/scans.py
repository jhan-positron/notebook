import json, sys, os
R = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/andoria-11/l2/logs"
def scan(name, arm=None):
    d = json.load(open(os.path.join(R, name)))
    out = {}
    for a, v in d["arms"].items():
        if arm and a != arm: continue
        pts = [(r["point"], r["layer_us"], r.get("s"), r.get("q"), r.get("glibc"), r["ok"]) for r in v["runs"]]
        out[a] = pts
    return d, out
for name in ["s3a-G-both.json", "s3a-G-s.json", "s3a-G-q.json", "s3a-L-s.json",
             "s5scan-G.json", "s5scan-L.json", "s3c-G.json", "s3c-L.json", "iscan-G.json", "iscan-L.json"]:
    d, out = scan(name)
    print("=====", name, "cell", d["cell"], "key", d["key"], "T", d["T_us"], "step", d["step"],
          "missing", d.get("missing"), "noisy", d.get("noisy"), "skipped", d.get("skipped"))
    for a, pts in out.items():
        pts = sorted(pts)
        vals = [p[1] for p in pts]
        lo, hi = min(vals), max(vals)
        print(f"  arm {a}: n={len(pts)} min={lo:.2f} max={hi:.2f} spread={hi-lo:.2f} us ({(hi-lo)/lo*100:.2f} % of min)")
        print("   ", " ".join(f"{p[0]}:{p[1]:.1f}" for p in pts))
    refs = d.get("refs")
    if refs:
        print("  refs:", json.dumps(refs)[:400])
