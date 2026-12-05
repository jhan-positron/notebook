#!/usr/bin/env python3
"""TEST ONLY: a synthetic read-out of the Intel capture with two runs on each side, made from the smoke read-out
of the capture (one run). The values of the second side are the smoke values times random factors near 1: NOT
measurements. It tests the texts and the layout of report/part11.py.
Usage: icap_fake.py SMOKE_JSON OUT_JSON nodiff|differs|oneside"""
import copy, json, random, sys
src, out, mode = sys.argv[1:4]
d = json.load(open(src))
rng = random.Random(11)
run0 = list(d["runs"])[0]
names = {"slow": ["H__E__p95001", "H__E__p95004"], "fast": ["H__E__p95002", "H__E__p95003"]}
if mode == "oneside":
    names["fast"] = []
runs, kmem = {}, {}
for side, ns in names.items():
    for n in ns:
        r = copy.deepcopy(d["runs"][run0])
        r["side"] = side
        r["offsets"] = [[512, 512]] if side == "slow" else [[2304, 2304]]
        runs[n] = r
        kmem[n] = copy.deepcopy(d["kmem"][run0])
d["runs"], d["kmem"] = runs, kmem
words = []
for key, m in d["measures"].items():
    v = m["slow"][0]
    up = 1.6 if (mode == "differs" and key in ("k_not_l1", "ctr_l1_miss")) else 1.0
    m["slow"] = [v * up * (1 + rng.gauss(0, 0.004)) for _ in names["slow"]]
    m["fast"] = [v * (1 + rng.gauss(0, 0.004)) for _ in names["fast"]]
    m["slow_mean"] = sum(m["slow"]) / len(m["slow"])
    m["fast_mean"] = (sum(m["fast"]) / len(m["fast"])) if m["fast"] else None
    if m["fast"]:
        m["ratio"] = (m["slow_mean"] / m["fast_mean"]) if m["fast_mean"] else None
        m["yardstick"] = max(m["rel"] * abs(m["fast_mean"]), m.get("floor") or 0.0)
        m["word"] = "differs, slow higher" if up > 1 else "no difference"
        m["separated"] = up > 1
    else:
        m["word"] = "Insufficient data"
    if m.get("main"):
        words.append((key, m["word"]))
n_main = len(words)
if mode == "oneside":
    d["verdict"] = "Insufficient data for: " + ", ".join(k for k, _ in words)
elif mode == "differs":
    d["verdict"] = "The Intel CPU SHOWS a difference, higher at the slow offset, in: " + ", ".join(k for k, w in words if w.startswith("differs"))
else:
    d["verdict"] = "The Intel CPU shows NO difference between the slow and the fast offset in any of the %d main measures" % n_main
d["rate_rounds_1_3"] = {"slow": 75.41, "fast": (75.47 if names["fast"] else None)}
json.dump(d, open(out, "w"))
print("written:", out, "runs", len(runs), "main measures", n_main)
