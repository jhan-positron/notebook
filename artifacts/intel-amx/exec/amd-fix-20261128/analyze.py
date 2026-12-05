#!/usr/bin/env python3
"""amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28; the options --two-sided and --ttft-pairs are
added): read the runs of the tests E1 and E2 (level L3) and apply the decision rule of section 4.7
of status/debug-amd-regression.md.

Words: tron = the inference program under test. runtron = its command-line tool. Arm = one build under test:
x (last nightly build with normal rates), a (the commit before tron PR 5022), b (the merge of PR 5022), y (first
nightly build with low rates), z (a second copy of the file of build x, the same-build control). Cell = one model
with one load setting. Pass = every cell runs once on every arm. Engine = one runtron process with its own FPGA
cards. TPS = decode tokens per second per user (runtron's mean rate over the generated tokens). TTFT = time to
first token. Paired difference = the rate of the second arm minus the rate of the first arm inside one pass, in
percent of the first arm. Interval = the 97.5 % confidence interval of the mean paired difference (Student's t):
the rule has two looks, after 4 and after 8 passes, and each look uses 97.5 %. D = the nightly loss of the cell
(1.7 % for Muse Glimmer, 1.1 % for llama-3.1-8b). sd = standard deviation.

Verdicts (section 4.7): cells G, L (and the two Intel settings G8, L32): "loss" when the whole interval is below
-D/2, "no loss of the nightly size" when it is above -D/2, "open" otherwise. Control cell C: "stable" when the
whole interval is between -D/2 and +D/2, "loss" below, "gain" above, "open" otherwise.
A pair "shows a loss" when its whole interval is below 0, and "shows a gain" when it is above 0 (section 5.4).

Usage: python3 -B analyze.py <results folder of one host> <first pass>-<last pass> [--level L2] [--json <file>]
       [--pairs <first>:<second>,...]   (other pairs of arms than the fixed ones of the level)
       [--two-sided <first>:<second>,...]   (added for amd-fix-20261128: these pairs are judged in both directions in
           every cell, like the control cell: "stable" when the whole interval is inside -D/2 to +D/2)
       [--ttft-pairs <first>:<second>,...]  (added for amd-fix-20261128: the paired difference of the time to first
           token in percent of the first arm, with its 97.5 % interval and the reading of check A7 of the fix plan:
           "passes" when the whole interval is below +1.0 %, "fails" when it is above, "open" otherwise)
A run counts only with its marker <run>.ok (written by run-cell.sh) and a complete log of every engine.
With --level L2 the script reads the runs of l2-run.sh: the rinzler executables of the nightly packages, started by
hand. The arms are then packages: x (2026.11.25-73ab1891), y (2026.11.26-d78690db), z (a second copy of x),
u (2026.11.27-d78690db), v (2026.11.28-d78690db). The capital arms X, A, B, Y are the rinzler files of our own
builds of the commits x, a, b, y (build-rinzler-3b35.sh). The rate is the mean rate in the capture interval of the
nightly test (generated tokens 896 to 1024).
"""
import json
import math
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rtlog  # noqa: E402

CELLS = {
    "G": {"label": "G: Muse Glimmer, 2 engines of 4 cards, 4 users each, prompt 1024", "users": 4, "D": 1.7, "kind": "affected"},
    "L": {"label": "L: llama-3.1-8b, 4 engines of 2 cards, 8 users each, prompt 4096", "users": 8, "D": 1.1, "kind": "affected"},
    "L2": {"label": "L2: llama-3.1-8b, 2 engines of 2 cards (one per CPU socket), 8 users each, prompt 4096", "users": 8, "D": 1.1, "kind": "affected"},
    "C": {"label": "C: llama-3.1-8b, 4 engines of 2 cards, 2 users each, prompt 1024 (control)", "users": 2, "D": 1.1, "kind": "control"},
    "G8": {"label": "G8: Muse Glimmer, 1 engine of 4 cards, 8 users, prompt 1024 (Intel setting)", "users": 8, "D": 1.7, "kind": "affected"},
    "L32": {"label": "L32: llama-3.1-8b, 1 engine of 4 cards, 32 users, prompt 4096 (Intel setting)", "users": 32, "D": 1.1, "kind": "affected"},
}
LEN = 1536
PAIRS = (("x", "z", "same-build control: z against x"), ("x", "y", "x to y: all 6 commits"),
         ("x", "a", "x to a: PR 4466, PR 5174, PR 5405"), ("a", "b", "a to b: PR 5022"),
         ("b", "y", "b to y: PR 5430, PR 5651"))
TWO_SIDED, TTFT_PAIRS = set(), set()
TTFT_LIMIT = 1.0    # percent: the band of the nightly watch for the time to first token (check A7 of the fix plan)
RUN_RE = re.compile(r"^(?P<cell>[A-Z0-9]+)__(?P<arm>[a-zA-Z])__p(?P<pass>\d+)$")


def t_cdf(x, df, steps=4000):
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    f = lambda u: c * (1 + u * u / df) ** (-(df + 1) / 2)  # noqa: E731
    h = x / steps
    return 0.5 + (f(0) + f(x) + sum((4 if i % 2 else 2) * f(i * h) for i in range(1, steps))) * h / 3


def t_quantile(p, df):
    lo, hi = 0.0, 200.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < p else (lo, mid)
    return (lo + hi) / 2


T975 = {}


def t975(n):
    """t value of a two-sided 97.5 % interval for n values (4.1765 for 4 values, 2.8412 for 8 values)."""
    if n not in T975:
        T975[n] = t_quantile(1 - 0.025 / 2, n - 1)
    return T975[n]


def load_runs(res, passes):
    runs, bad = {}, []
    for ok in sorted((res / "rt").glob("*.ok")):
        m = RUN_RE.match(ok.stem)
        if not m or int(m.group("pass")) not in passes or m.group("cell") not in CELLS:
            continue
        cell, arm, p = m.group("cell"), m.group("arm"), int(m.group("pass"))
        engines = [rtlog.parse(f) for f in sorted((res / "rt").glob(ok.stem + ".i*.log"))]
        why = [w for e in engines for w in rtlog.problems(e, CELLS[cell]["users"], LEN)]
        if not engines or why:
            bad.append((ok.stem, why or ["no engine log"]))
            continue
        tps = [t for e in engines for t in e["tps"]]
        runs.setdefault(cell, {}).setdefault(arm, {})[p] = {
            "tps": statistics.fmean(tps),
            "engine_tps": {e.get("instance", "?"): statistics.fmean(e["tps"]) for e in engines},
            "ttft": statistics.fmean(t for e in engines for t in e["ttft"]),
            "overlap": rtlog.overlap(engines),
            "users": len(tps),
            "image": sorted(set(v for e in engines for v in e["bitfiles"].values())),
            "version": sorted(set(e.get("version", ("?",))[0] for e in engines)),
            "end": max(max(e["decode_end"]) for e in engines),
        }
    return runs, bad


L2_PAIRS = (("x", "z", "same-build control: z against x (two copies of package x)"),
            ("x", "y", "x to y: package 2026.11.25 to package 2026.11.26"),
            ("y", "u", "y to u: packages of Nov 26 and Nov 27, same commit"),
            ("u", "v", "u to v: packages of Nov 27 and Nov 28, same commit"),
            ("x", "u", "x to u: package 2026.11.25 to package 2026.11.27"),
            ("x", "v", "x to v: package 2026.11.25 to package 2026.11.28"),
            ("X", "Y", "our builds, X to Y: all 6 commits"),
            ("X", "A", "our builds, X to A: PR 4466, PR 5174, PR 5405"),
            ("A", "B", "our builds, A to B: PR 5022"),
            ("B", "Y", "our builds, B to Y: PR 5430, PR 5651"),
            ("X", "P", "our builds, X to P: PR 4466"),
            ("P", "A", "our builds, P to A: PR 5174, PR 5405"),
            ("B", "R", "our builds, B to R: PR 5430"),
            ("R", "Y", "our builds, R to Y: PR 5651"),
            ("x", "X", "commit 73ab1891: nightly file x to our build X"),
            ("y", "Y", "commit d78690db: nightly file y to our build Y"))
L2_CELLS = {
    "G": {"label": "G at level L2: Muse Glimmer, 2 engines of 4 cards, 8 users in total, prompt 1024, nightly read-out", "D": 1.7, "kind": "affected"},
    "L": {"label": "L at level L2: llama-3.1-8b, 4 engines of 2 cards, 32 users in total, prompt 4096, nightly read-out", "D": 1.1, "kind": "affected"},
    "C": {"label": "C at level L2: llama-3.1-8b, 4 engines of 2 cards, 8 users in total, prompt 1024 (control)", "D": 1.1, "kind": "control"},
}


def load_runs_l2(res, passes):
    """Runs of level L2: the files l2/<cell>__<arm>__p<pass>.json of l2-load.py. The rate of a run is the mean over
    its requests of the rate in the capture interval (the read-out of the nightly test)."""
    runs, bad = {}, []
    for ok in sorted((res / "l2").glob("*.ok")):
        m = RUN_RE.match(ok.stem)
        if not m or int(m.group("pass")) not in passes or m.group("cell") not in CELLS:
            continue
        d = json.loads((res / "l2" / (ok.stem + ".json")).read_text())["summary"]
        if not d.get("complete"):
            bad.append((ok.stem, ["the load is not complete"]))
            continue
        runs.setdefault(m.group("cell"), {}).setdefault(m.group("arm"), {})[int(m.group("pass"))] = {
            "tps": d["tps"], "engine_tps": d["per_engine"], "ttft": d["ttft"], "overlap": None, "users": d["users"],
            "image": [], "version": [], "tps_all_tokens": d["tps_all_tokens"]}
    return runs, bad


def paired(first, second, key="tps"):
    """Mean paired difference in percent of the first arm, with its 97.5 % interval."""
    ps = sorted(set(first) & set(second))
    d = [100.0 * (second[p][key] / first[p][key] - 1.0) for p in ps]
    if len(d) < 2:
        return {"passes": ps, "diffs": d, "n": len(d)}
    mean, sd = statistics.fmean(d), statistics.stdev(d)
    half = t975(len(d)) * sd / math.sqrt(len(d))
    return {"passes": ps, "diffs": d, "n": len(d), "mean": mean, "sd": sd, "half": half, "lo": mean - half, "hi": mean + half}


def verdict(cell, r):
    if "lo" not in r:
        return "no interval (fewer than 2 passes)"
    lim = CELLS[cell]["D"] / 2
    if CELLS[cell]["kind"] == "control":
        if r["lo"] > -lim and r["hi"] < lim:
            return "stable"
        if r["hi"] < -lim:
            return "loss"
        if r["lo"] > lim:
            return "gain"
        return "open"
    if r["hi"] < -lim:
        return "loss"
    if r["lo"] > -lim:
        return "no loss of the nightly size"
    return "open"


def sign(r):
    if "lo" not in r:
        return "?"
    return "shows a loss" if r["hi"] < 0 else "shows a gain" if r["lo"] > 0 else "contains 0"


def fmt(r):
    if "lo" not in r:
        return "n=%d, no interval" % r["n"]
    return "%+.2f %% (interval %+.2f %% to %+.2f %%, sd %.2f %%, %d passes)" % (r["mean"], r["lo"], r["hi"], r["sd"], r["n"])


def main():
    global CELLS, PAIRS
    res = Path(sys.argv[1])
    a, b = sys.argv[2].split("-")
    passes = set(range(int(a), int(b) + 1))
    if "--level" in sys.argv and sys.argv[sys.argv.index("--level") + 1] == "L2":
        CELLS, PAIRS = L2_CELLS, L2_PAIRS
        runs, bad = load_runs_l2(res, passes)
    else:
        runs, bad = load_runs(res, passes)
    global TWO_SIDED, TTFT_PAIRS
    for flag, name in (("--two-sided", "TWO_SIDED"), ("--ttft-pairs", "TTFT_PAIRS")):
        if flag in sys.argv:
            globals()[name] = set(tuple(q.split(":")[:2]) for q in sys.argv[sys.argv.index(flag) + 1].split(","))
    if "--pairs" in sys.argv:  # e.g. --pairs x:z,w:v : these pairs replace the pairs of the level
        PAIRS = tuple((q.split(":")[0], q.split(":")[1], "%s to %s" % tuple(q.split(":")[:2]))
                      for q in sys.argv[sys.argv.index("--pairs") + 1].split(","))
    out = {"passes": sorted(passes), "cells": {}, "not_counted": bad}
    print("results folder: %s, passes %s" % (res, sys.argv[2]))
    for name, why in bad:
        print("NOT COUNTED %s: %s" % (name, "; ".join(why)))
    for cell, info in CELLS.items():
        if cell not in runs:
            continue
        arms = runs[cell]
        c = out["cells"][cell] = {"label": info["label"], "limit": info["D"] / 2, "rates": {}, "pairs": {}}
        print("\n== %s" % info["label"])
        print("   limit of the verdict: %s%.2f %%" % ("-" if info["kind"] != "control" else "-/+", info["D"] / 2))
        for arm in [a for a in "xabyzuvwXABYPQR" if a in arms] + sorted(set(arms) - set("xabyzuvwXABYPQR")):
            if arm in arms:
                v = arms[arm]
                c["rates"][arm] = {str(p): v[p]["tps"] for p in sorted(v)}
                print("   arm %s: %s TPS; mean %.3f" % (arm, "  ".join("p%d %.3f" % (p, v[p]["tps"]) for p in sorted(v)),
                                                     statistics.fmean(v[p]["tps"] for p in v)))
        allr = [r for v in arms.values() for r in v.values()]
        ovs = [r["overlap"] for r in allr if r["overlap"] is not None]
        c["min_overlap"] = min(ovs) if ovs else None
        c["images"] = sorted(set(i for r in allr for i in r["image"]))
        print("   runs counted: %d; smallest decode overlap of the engines: %s; FPGA image: %s" % (
            len(allr), "%.3f" % min(ovs) if ovs else "not read at this level", ", ".join(c["images"]) or "see the run records"))
        for first, second, label in PAIRS:
            if first not in arms or second not in arms:
                continue
            r = paired(arms[first], arms[second])
            r["verdict"], r["sign"] = verdict(cell, r), sign(r)
            if (first, second) in TWO_SIDED and "lo" in r:
                lim = info["D"] / 2
                r["verdict"] = ("stable" if r["lo"] > -lim and r["hi"] < lim else "loss" if r["hi"] < -lim else
                                "gain" if r["lo"] > lim else "open")
                r["two_sided"] = True
            c["pairs"]["%s_%s" % (first, second)] = dict(r, label=label)
            print("   %-36s %s: %s; %s" % (label, fmt(r), r["verdict"], r["sign"]))
            if "lo" in r:
                print("   %-36s per pass: %s" % ("", "  ".join("p%d %+.2f" % (p, d) for p, d in zip(r["passes"], r["diffs"]))))
        for first, second in TTFT_PAIRS:
            if first not in arms or second not in arms:
                continue
            t = paired(arms[first], arms[second], "ttft")
            if "lo" in t:
                t["a7"] = "passes" if t["hi"] < TTFT_LIMIT else "fails" if t["lo"] > TTFT_LIMIT else "open"
                c.setdefault("ttft_pairs", {})["%s_%s" % (first, second)] = dict(
                    t, mean_first=statistics.fmean(v["ttft"] for v in arms[first].values()))
                print("   TTFT, %s to %s: %s; mean TTFT of arm %s %.3f s; against the limit of +%.1f %%: %s" % (
                    first, second, fmt(t), first, c["ttft_pairs"]["%s_%s" % (first, second)]["mean_first"], TTFT_LIMIT, t["a7"]))
        if "x" in arms and "y" in arms:
            t = paired(arms["x"], arms["y"], "ttft")
            c["ttft_x_y"] = t
            print("   TTFT, x to y: %s; mean TTFT of arm x %.2f s" % (fmt(t), statistics.fmean(v["ttft"] for v in arms["x"].values())))
            engines = sorted(set(k for v in arms["x"].values() for k in v["engine_tps"]))
            if len(engines) > 1:
                c["engines"] = {}
                for e in engines:
                    fx = {p: {"tps": v["engine_tps"][e]} for p, v in arms["x"].items() if e in v["engine_tps"]}
                    fy = {p: {"tps": v["engine_tps"][e]} for p, v in arms["y"].items() if e in v["engine_tps"]}
                    r = paired(fx, fy)
                    c["engines"][e] = dict(r, mean_x=statistics.fmean(v["tps"] for v in fx.values()),
                                           mean_y=statistics.fmean(v["tps"] for v in fy.values()))
                    print("   engine %s: arm x %.3f TPS, arm y %.3f TPS, x to y %s" % (
                        e, c["engines"][e]["mean_x"], c["engines"][e]["mean_y"], fmt(r)))
                gaps = {}
                for arm in ("x", "y"):
                    g = [max(v["engine_tps"].values()) - min(v["engine_tps"].values()) for v in arms[arm].values()]
                    gaps[arm] = statistics.fmean(g)
                c["gap"] = gaps
                print("   gap between the fastest and the slowest engine: arm x %.3f TPS, arm y %.3f TPS" % (gaps["x"], gaps["y"]))
    # the result of E1 (table "The result of a comparison" of section 4.7)
    cells = out["cells"]
    vg = cells.get("G", {}).get("pairs", {}).get("x_y", {}).get("verdict")
    vl = cells.get("L", {}).get("pairs", {}).get("x_y", {}).get("verdict")
    vc = cells.get("C", {}).get("pairs", {}).get("x_y", {}).get("verdict")
    if vg and vl:
        if vg == "loss" and vl == "loss":
            result = "reproduced"
        elif "loss" in (vg, vl):
            result = "partly reproduced"
        elif vg == vl == "no loss of the nightly size":
            result = "not reproduced"
        else:
            result = "not decided at this look (a cell is open)"
        out["e1"] = {"G": vg, "L": vl, "C": vc, "result": result}
        print("\nE1, build x against build y: cell G \"%s\", cell L \"%s\", cell C \"%s\" -> %s" % (vg, vl, vc, result))
        ctl = [(k, cells[k]["pairs"].get("x_z")) for k in ("G", "L") if k in cells]
        good = all(r and r.get("verdict") == "no loss of the nightly size" and r["lo"] <= 0 <= r["hi"] for _, r in ctl)
        out["control_good"] = good
        print("same-build control (cells G and L: \"no loss of the nightly size\" and both intervals contain 0): %s" % (
            "good" if good else "NOT good"))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
