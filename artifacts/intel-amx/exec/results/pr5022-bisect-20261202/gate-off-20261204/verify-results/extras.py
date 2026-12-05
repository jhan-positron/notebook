#!/usr/bin/env python3
"""Extra checks of the second computation (written after recompute.py and compare.py; it changes none of their
files). It reads recompute.json (own numbers of the passes 601 to 604) and, for the earlier passes, the run records
l2/G__<arm>__p<pass>.json (field requests[].tps and requests[].round, own mean) and the arm orders in l2-chain.log.

A. Run G__g__p601 against the other runs of arm g: round by round, and against the runs of arm g of 2026-12-03.
B. Odd rounds (1 and 3) against even rounds (2 and 4): per arm, and the pairs computed from odd rounds only and
   from even rounds only.
C. The two engines: difference of a pair between the engines, per pass.
D. Margin of every verdict: distance of the interval end that decides the verdict from the limit.
E. First counted run of every queue against the other runs of its arm in that queue.
F. Rates of the arms C, D and g in all counted passes of this record.

Usage: python3 -I extras.py     (writes extras.txt and extras.json beside this file)
"""
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07")
M = json.loads((HERE / "recompute.json").read_text())
ARMS, PASSES = M["arms"], M["passes"]
RUNS = M["runs"]
T = {int(k): v for k, v in M["t_values"].items()}
LIMIT = M["limit_percent"]
BOTH = {"C:o", "C:p", "C:l", "g:o", "g:p", "o:p"}
E0, E1 = "127.0.0.1:13000", "127.0.0.1:13001"

lines, out = [], {}
w = lines.append


def mean(v):
    v = list(v)
    return math.fsum(v) / len(v)


def sd(v):
    v = list(v)
    m = mean(v)
    return math.sqrt(math.fsum((x - m) ** 2 for x in v) / (len(v) - 1))


def interval(d):
    m, s = mean(d), sd(d)
    h = T[len(d)] * s / math.sqrt(len(d))
    return m, s, m - h, m + h


def verdict(pair, lo, hi):
    if pair in BOTH:
        return "stable" if lo > -LIMIT and hi < LIMIT else "loss" if hi < -LIMIT else "gain" if lo > LIMIT else "open"
    return "loss" if hi < -LIMIT else "no loss of the nightly size" if lo > -LIMIT else "open"


def zero(lo, hi):
    return "shows a loss" if hi < 0 else "shows a gain" if lo > 0 else "contains 0"


def record_rate(arm, p):
    """Own read of one run record: rate of the run and of its rounds (None when the record or its marker is missing)."""
    f = RES / "l2" / ("G__%s__p%d.json" % (arm, p))
    if not f.exists() or not f.with_suffix(".ok").exists():
        return None
    R = json.loads(f.read_text())["requests"]
    rounds = sorted(set(r["round"] for r in R))
    return {"tps": mean(r["tps"] for r in R), "rounds": [mean(r["tps"] for r in R if r["round"] == k) for k in rounds]}


def run(arm, p):
    return RUNS[arm][str(p)]


# ---------------------------------------------------------------- A
w("A. Run G__g__p601 against the other runs of arm g (tokens per second)")
g = {p: run("g", p)["rounds"] for p in PASSES}
rows = []
for k in range(4):
    others = [g[p][k] for p in PASSES[1:]]
    rows.append({"round": k + 1, "p601": g[601][k], "lowest_of_602_to_604": min(others), "highest_of_602_to_604": max(others),
                 "p601_minus_lowest": g[601][k] - min(others)})
    w("  round %d: pass 601 %.3f; passes 602 to 604 %.3f to %.3f; pass 601 lies %.3f below the lowest" % (
        k + 1, g[601][k], min(others), max(others), min(others) - g[601][k]))
all_others = [v for p in PASSES[1:] for v in g[p]]
w("  every round of pass 601 is lower than the round of the same number in each of the other three runs: %s"
  % all(r["p601_minus_lowest"] < 0 for r in rows))
w("  every round of pass 601 is lower than every round of the other three runs: %s (highest round of pass 601 %.3f, lowest round of the others %.3f)"
  % (max(g[601]) < min(all_others), max(g[601]), min(all_others)))
old = {p: record_rate("g", p) for p in (501, 502, 503, 504)}
w("  arm g on 2026-12-03, passes 501 to 504 (same build, same tree l2-arm-g): " + "  ".join("p%d %.3f" % (p, v["tps"]) for p, v in old.items() if v))
w("  arm g on 2026-12-04: " + "  ".join("p%d %.3f" % (p, run("g", p)["tps"]) for p in PASSES))
old_rates = [v["tps"] for v in old.values() if v]
w("  range of the 4 runs of 2026-12-03: %.3f to %.3f. Run 601 (%.3f) lies inside this range: %s. The runs 602 to 604 (%.3f to %.3f) lie above it: %s"
  % (min(old_rates), max(old_rates), run("g", 601)["tps"], min(old_rates) <= run("g", 601)["tps"] <= max(old_rates),
     min(run("g", p)["tps"] for p in PASSES[1:]), max(run("g", p)["tps"] for p in PASSES[1:]),
     min(run("g", p)["tps"] for p in PASSES[1:]) > max(old_rates)))
out["A"] = {"round_by_round": rows, "g_501_504": {str(p): v for p, v in old.items()}, "g_601_604": {str(p): run("g", p)["tps"] for p in PASSES}}

# ---------------------------------------------------------------- B
w("")
w("B. Odd rounds (1 and 3) against even rounds (2 and 4)")
w("   the records show: in the rounds 1 and 3 every request has 53 cached prompt tokens, in the rounds 2 and 4 the requests have 53 or 54 (field requests[].cached_tokens)")
par = {}
for a in ARMS:
    v = []
    for p in PASSES:
        r = run(a, p)["rounds"]
        v.append(100.0 * (mean([r[1], r[3]]) / mean([r[0], r[2]]) - 1.0))
    par[a] = v
    w("  arm %s: even rounds against odd rounds, per run: %s   mean %+.3f %%" % (a, " ".join("%+.3f" % x for x in v), mean(v)))
out["B_even_against_odd_percent"] = par
odd = {a: {p: mean([run(a, p)["rounds"][0], run(a, p)["rounds"][2]]) for p in PASSES} for a in ARMS}
even = {a: {p: mean([run(a, p)["rounds"][1], run(a, p)["rounds"][3]]) for p in PASSES} for a in ARMS}
out["B_pairs"] = {}
for name, src in (("odd rounds only (1 and 3)", odd), ("even rounds only (2 and 4)", even)):
    w("  pairs from the %s:" % name)
    out["B_pairs"][name] = {}
    for pr in ("C:D", "C:g", "C:o", "C:p", "C:l", "o:p"):
        x, y = pr.split(":")
        d = [100.0 * (src[y][p] / src[x][p] - 1.0) for p in PASSES]
        m, s, lo, hi = interval(d)
        out["B_pairs"][name][pr] = {"per_pass": d, "mean": m, "sd": s, "low": lo, "high": hi, "verdict": verdict(pr, lo, hi), "against_zero": zero(lo, hi)}
        w("    %-5s %s   mean %+.3f  interval %+.3f to %+.3f   %s / %s" % (pr.replace(":", ">"), " ".join("%+.3f" % v for v in d), m, lo, hi, verdict(pr, lo, hi), zero(lo, hi)))

# ---------------------------------------------------------------- C
w("")
w("C. The two engines (13000 = instance 0,2, memory policy node 0; 13001 = instance 1,2, memory policy node 1)")
out["C"] = {}
for pr in ("C:D", "C:g", "C:o", "C:p", "C:l", "o:p"):
    x, y = pr.split(":")
    per = {}
    for e in (E0, E1):
        d = [100.0 * (run(y, p)["engines"][e] / run(x, p)["engines"][e] - 1.0) for p in PASSES]
        per[e] = d
    gap = [a - b for a, b in zip(per[E0], per[E1])]
    m, s, lo, hi = interval(gap)
    r0, r1 = interval(per[E0]), interval(per[E1])
    out["C"][pr] = {"engine_13000": {"per_pass": per[E0], "mean": r0[0], "low": r0[2], "high": r0[3], "verdict": verdict(pr, r0[2], r0[3]), "against_zero": zero(r0[2], r0[3])},
                    "engine_13001": {"per_pass": per[E1], "mean": r1[0], "low": r1[2], "high": r1[3], "verdict": verdict(pr, r1[2], r1[3]), "against_zero": zero(r1[2], r1[3])},
                    "engine_13000_minus_13001": {"per_pass": gap, "mean": m, "low": lo, "high": hi, "against_zero": zero(lo, hi)}}
    w("  %-5s 13000: %+.3f (%+.3f to %+.3f) %s / %s | 13001: %+.3f (%+.3f to %+.3f) %s / %s" % (
        pr.replace(":", ">"), r0[0], r0[2], r0[3], verdict(pr, r0[2], r0[3]), zero(r0[2], r0[3]), r1[0], r1[2], r1[3], verdict(pr, r1[2], r1[3]), zero(r1[2], r1[3])))
    w("        13000 minus 13001 per pass: %s   mean %+.3f points, interval %+.3f to %+.3f (%s)" % (" ".join("%+.3f" % v for v in gap), m, lo, hi,
                                                                                               "contains 0" if lo <= 0 <= hi else "does not contain 0"))

# ---------------------------------------------------------------- D
w("")
w("D. Margin of every verdict: distance of the deciding interval end from the limit of 0.85 % (percentage points)")
out["D"] = {}
for pr, r in M["pairs"].items():
    lo, hi, v = r["low"], r["high"], r["verdict"]
    if v == "loss":
        margin, what = -LIMIT - hi, "upper end %+.4f below the limit -0.85" % hi
    elif v == "no loss of the nightly size":
        margin, what = lo + LIMIT, "lower end %+.4f above the limit -0.85" % lo
    elif v == "stable":
        margin, what = min(lo + LIMIT, LIMIT - hi), "nearer end inside the band -0.85 to +0.85 (ends %+.4f and %+.4f)" % (lo, hi)
    elif v == "gain":
        margin, what = lo - LIMIT, "lower end %+.4f above the limit +0.85" % lo
    else:
        margin, what = float("nan"), "open: the interval %+.4f to %+.4f crosses a limit" % (lo, hi)
    out["D"][pr] = {"verdict": v, "margin_points": None if margin != margin else margin, "what": what}
    w("  %-5s %-28s margin %s   (%s)" % (pr.replace(":", ">"), v, "  -   " if margin != margin else "%.4f" % margin, what))

# ---------------------------------------------------------------- E
w("")
w("E. First counted run of every queue against the other runs of its arm in the same queue (tokens per second)")
orders = {}
for line in (RES / "l2-chain.log").read_text().splitlines():
    m = re.match(r"^\S+ pass (\d+) cell G arm order: (.*)$", line)
    if m:
        orders[int(m.group(1))] = m.group(2).split()
out["E"] = []
for first, last in ((101, 104), (201, 204), (301, 304), (401, 404), (501, 504), (505, 508), (601, 604)):
    arm = orders[first][0]
    rates = {p: record_rate(arm, p) for p in range(first, last + 1)}
    rates = {p: v["tps"] for p, v in rates.items() if v}
    rest = [v for p, v in rates.items() if p != first]
    if first not in rates or not rest:
        w("  queue %d: arm %s: record missing" % (first, arm))
        continue
    d = 100.0 * (rates[first] / mean(rest) - 1.0)
    out["E"].append({"queue_first_pass": first, "arm": arm, "first_run": rates[first], "other_runs": rest, "first_against_mean_of_others_percent": d})
    w("  queue %d to %d: first run arm %s %.3f; its other runs %s; first run against their mean %+.3f %%" % (
        first, last, arm, rates[first], " ".join("%.3f" % v for v in rest), d))

# ---------------------------------------------------------------- F
w("")
w("F. Arms C, D and g in all counted passes of this record (rate of the run, tokens per second)")
out["F"] = {}
for arm in ("C", "D", "g"):
    out["F"][arm] = {}
    for first, last in ((101, 104), (201, 204), (301, 304), (401, 404), (501, 504), (505, 508), (601, 604)):
        v = {p: record_rate(arm, p) for p in range(first, last + 1)}
        v = {p: x["tps"] for p, x in v.items() if x}
        if v:
            out["F"][arm]["%d-%d" % (first, last)] = v
            w("  arm %s passes %d to %d: %s   mean %.3f" % (arm, first, last, " ".join("%.3f" % x for x in v.values()), mean(v.values())))

# ---------------------------------------------------------------- G
w("")
w("G. The five pairs per round number (mean over the 4 passes of the paired difference of that round, percent)")
w("   every round number has its own request set (l2-load.py: prompt seed 1000003 x round + user + seed), equal in every run")
out["G"] = {}
for pr in ("C:D", "C:g", "C:o", "C:p", "C:l"):
    x, y = pr.split(":")
    v = [mean(100.0 * (run(y, p)["rounds"][k] / run(x, p)["rounds"][k] - 1.0) for p in PASSES) for k in range(4)]
    out["G"][pr] = v
    w("  %-5s round 1 %+.3f   round 2 %+.3f   round 3 %+.3f   round 4 %+.3f" % (pr.replace(":", ">"), *v))
w("  mean rate per round number over the 4 runs of an arm (tokens per second):")
out["G_rates"] = {}
for a in ARMS:
    v = [mean(run(a, p)["rounds"][k] for p in PASSES) for k in range(4)]
    out["G_rates"][a] = v
    w("    arm %s: %s" % (a, "  ".join("%.3f" % x for x in v)))

# ---------------------------------------------------------------- H
w("")
w("H. Rate of a request from another field of the record: the 7 window values (field requests[].windows, one value per")
w("   16 generated tokens from token 912 to token 1024). Rate = 7 / sum(1 / window) = 112 tokens over their time.")
w("   The counted rate (field requests[].tps) covers the tokens 896 to 1024.")
win = {}
worst = 0.0
for a in ARMS:
    win[a] = {}
    for p in PASSES:
        R = json.loads((RES / "l2" / ("G__%s__p%d.json" % (a, p))).read_text())["requests"]
        if any(len(r["windows"]) != 7 for r in R):
            w("   run G__%s__p%d: a request has not 7 windows" % (a, p))
        v = [len(r["windows"]) / math.fsum(1.0 / x for x in r["windows"]) for r in R]
        win[a][p] = mean(v)
        worst = max(worst, abs(100.0 * (win[a][p] / run(a, p)["tps"] - 1.0)))
w("   largest difference between the window rate and the counted rate of a run: %.3f %%" % worst)
out["H"] = {"largest_run_difference_percent": worst, "pairs": {}}
for pr in M["pairs"]:
    x, y = pr.split(":")
    d = [100.0 * (win[y][p] / win[x][p] - 1.0) for p in PASSES]
    m, s, lo, hi = interval(d)
    main = M["pairs"][pr]
    out["H"]["pairs"][pr] = {"per_pass": d, "mean": m, "sd": s, "low": lo, "high": hi, "verdict": verdict(pr, lo, hi), "against_zero": zero(lo, hi)}
    w("   %-5s mean %+.3f  interval %+.3f to %+.3f  %s / %s   (counted rate: %+.3f, %+.3f to %+.3f, %s / %s)%s" % (
        pr.replace(":", ">"), m, lo, hi, verdict(pr, lo, hi), zero(lo, hi), main["mean"], main["low"], main["high"], main["verdict"], main["against_zero"],
        "" if (verdict(pr, lo, hi), zero(lo, hi)) == (main["verdict"], main["against_zero"]) else "   <-- word differs"))

(HERE / "extras.json").write_text(json.dumps(out, indent=1))
(HERE / "extras.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
