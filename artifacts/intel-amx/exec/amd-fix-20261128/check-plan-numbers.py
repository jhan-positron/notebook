#!/usr/bin/env python3
"""amd-fix-20261128: recompute the numbers of the fix plan from the stored results, and look for each in the plan.

The plan is muse-glimmer/status/fix-amd-regression.md. It quotes results of the tests of 2026-11-28
(exec/results/amd-regress-20261127) and derives values from them: the offset of the two work arrays of the attention
kernel for every stack position, the fast range and the slow zone of the scan, percent differences, and run times.
This script computes every such value again and checks that the plan holds it in the same form.

Words: tron = the inference program under test. Position = the stack pointer inside the attention kernel, modulo
4096. Offset of an array = its start address modulo 4096 = (position + frame byte of the array) modulo 4096.
Cell G = Muse Glimmer, cell L = llama-3.1-8b with 32 users. x, y = the nightly files of Nov 25 and Nov 26.
X, Y = our builds of the same commits. us = microsecond.

Output: one line per value with "ok" or "MISSING", and at the end the number of values that the plan does not hold.
Exit code 0 when none is missing.

Usage: check-plan-numbers.py [PLAN]
"""
import json
import os
import re
import statistics
import sys

ROOT = "/home/jhan/workspace/intel-AMX"
R = ROOT + "/exec/results/amd-regress-20261127"
PLAN = sys.argv[1] if len(sys.argv) > 1 else ROOT + "/muse-glimmer/status/fix-amd-regression.md"
# frame bytes of the arrays, printed by kernel-listing.py
S_PAGES = {"Gx": 576, "Gy": 1472, "Lx": 2432, "Ly": 2496}
DOT_Q = {"Gx": 5248, "Gy": 9664}
text = re.sub(r"\s+", " ", open(PLAN).read())
missing = []


def num(v):
    """A number in the form of the plan: 1,472 for integers of four digits and more."""
    return "{:,}".format(v) if isinstance(v, int) else v


def expect(label, value):
    ok = re.sub(r"\s+", " ", value) in text
    print("%-7s %-74s %s" % ("ok" if ok else "MISSING", label, value))
    if not ok:
        missing.append(label)


def pct(a, b):
    return 100.0 * (b - a) / a


def interval(p):
    return "%+.2f %% (%+.2f to %+.2f)" % (p["mean"], p["lo"], p["hi"])


def minus(s):
    return s.replace("-", "−")


# --- section 1.1: nightly values and losses ---
nights = json.load(open(ROOT + "/muse-glimmer/pr5022-nightly-watch/data/nights.json"))
rows = sorted((v for v in nights.values() if v.get("dut") == "andoria-b1a3" and v.get("ended")), key=lambda v: v["ended"])
key = {"G": "ingested_meta_models__muse_glimmer_30b_tp4_tps @ 8", "L": "llama_3_1_8b_instruct_good_tp2_tps @ 32",
       "C": "llama_3_1_8b_instruct_good_tp2_tps @ 8"}
ser = [{k: (v["series"].get(s) or {}).get("tps") for k, s in key.items()} | {"ver": (v.get("tron_version") or "").lstrip("v")} for v in rows]
last5 = [r for r in ser if r["ver"][:10] >= "2026.11.24"][-5:]
for r in last5:
    expect("1.1 night %s" % r["ver"], "| %s | %.2f | %.2f | %.2f |" % (r["ver"], r["G"], r["L"], r["C"]))
low = [r for r in ser if "d78690db" in r["ver"]]
expect("1.1 losses of Muse Glimmer against 79.75 TPS", "lost " + ", ".join("%.1f %%" % -pct(79.75, r["G"]) for r in low[:2]) + " and %.1f %%" % -pct(79.75, low[2]["G"]))
expect("1.1 losses of llama-3.1-8b against 29.68 TPS", "lost " + ", ".join("%.1f %%" % -pct(29.68, r["L"]) for r in low[:2]) + " and %.1f %%" % -pct(29.68, low[2]["L"]))
status = json.load(open(ROOT + "/muse-glimmer/pr5022-nightly-watch/status.json"))
for r in status["machines"]["andoria-b1a3"]["rows"]:
    if r["metric"] == "tps" and r["key"] in (key["G"], key["L"]):
        b = r["base"]
        print("        (watch baseline of %s: %d nights, median %.3f TPS, half band %.4f TPS)" % (r["name"], b["n"], b["median"], b["half"]))
        expect("1.1 normal value of %s" % r["name"], "%.2f TPS" % (b["median"] + 1e-9))
        expect("1.1 band of %s" % r["name"], "%.2f to %.2f TPS" % (b["median"] - b["half"], b["median"] + b["half"]))
        expect("1.1 nights of the baseline", "median of the %d nights" % b["n"])

# --- section 2.1: counted comparisons ---
a07 = json.load(open(R + "/andoria-07/analysis-L2-ea-look1.json"))["cells"]
a11 = json.load(open(R + "/andoria-11/analysis-L2-look2.json"))["cells"]
print("        (pairs of the andoria-11 analysis: %s)" % " ".join(sorted(a11["G"]["pairs"])))
expect("2.1 andoria-07 G, x to y", minus(interval(a07["G"]["pairs"]["x_y"])))
expect("2.1 andoria-07 G, X to Y", minus(interval(a07["G"]["pairs"]["X_Y"])))
for c in "GLC":
    expect("2.1 andoria-11 %s, x to y" % c, minus(interval(a11[c]["pairs"]["x_y"])))
    expect("2.1 andoria-11 %s, X to Y" % c, minus(interval(a11[c]["pairs"]["X_Y"])))
    expect("2.1 andoria-11 %s, two copies of x" % c, minus("%+.2f %%" % a11[c]["pairs"]["x_z"]["mean"]))
v = a11["L"]["pairs"]["x_v"]
expect("1.1 andoria-11 L, file x to the file of Nov 28", minus("%+.2f %% against nightly file x in cell L (interval %+.2f %% to %+.2f %%" % (v["mean"], v["lo"], v["hi"])))

# --- section 2.2: attention timers ---
at = json.load(open(R + "/andoria-07/l2/logs/attnstats-G-p57-58.json"))["arms"]
for a in "xyXY":
    lay = at[a]["layers"].values()
    sw = [v["T4_us"] for v in lay if v["fpga_query_passes"] == 0 and v["T4_us"] > 0]
    hw = [v["T4_us"] for v in lay if v["fpga_query_passes"] > 0 and v["T4_us"] > 0]
    print("        arm %s: step %.0f us, software-attention layer %.1f us (%d layers), FPGA-attention layer %.1f us (%d layers), compute %.1f ms, wait %.1f ms" % (
        a, at[a]["T1_us"]["mean"], statistics.fmean(sw), len(sw), statistics.fmean(hw), len(hw), at[a]["compute_us"]["mean"] / 1e3, at[a]["T5_us"]["mean"] / 1e3))
row = lambda f: " | ".join(f(a) for a in "xyXY")   # noqa: E731
expect("2.2 decode step", "| " + row(lambda a: "{:,.0f}".format(at[a]["T1_us"]["mean"])) + " |")
expect("2.2 software-attention layer", "| " + row(lambda a: "%.1f" % statistics.fmean(
    v["T4_us"] for v in at[a]["layers"].values() if v["fpga_query_passes"] == 0 and v["T4_us"] > 0)) + " |")
expect("2.2 FPGA-attention layer", "| " + row(lambda a: "%.1f" % statistics.fmean(
    v["T4_us"] for v in at[a]["layers"].values() if v["fpga_query_passes"] > 0 and v["T4_us"] > 0)) + " |")
expect("2.2 compute", "| " + row(lambda a: "%.1f" % (at[a]["compute_us"]["mean"] / 1e3)) + " |")
expect("2.2 wait", "| " + row(lambda a: "%.1f" % (at[a]["T5_us"]["mean"] / 1e3)) + " |")

# --- section 2.3 and 2.5: the stack position test on andoria-07 ---
tt = json.load(open(R + "/andoria-07/l2/logs/tls-test-G.json"))
tt2 = R + "/andoria-07/l2/logs/tls-test-G-part2.json"
if os.path.exists(tt2):
    have = {r["run"] for r in tt}
    tt += [r for r in json.load(open(tt2)) if r["run"] not in have]
print("        (runs of the stack position test: %d)" % len(tt))
def run(name):
    r = [r for r in tt if r["run"] == name][0]
    return r, r["sp"][0]["mod4096"]
for name, label in (("G__X__p101", "Our build X"), ("G__x__p101", "Nightly file x"), ("G__Y__p101", "Our build Y"), ("G__y__p101", "Nightly file y"),
                    ("G__Y__p104", "Our build Y, moved"), ("G__y__p109", "Nightly file y, moved"), ("G__y__p107", "control")):
    r, sp = run(name)
    expect("2.3 %s (%s)" % (label, name), "| %s | %d | %.1f | %.2f |" % (num(r["spare"]) if r["spare"] != 512 else "512 (default)", sp, r["sw"], r["rate"]))
ok_rule = sum(1 for r in tt if r["sp"] and all(s["mod4096"] == (64 + r["expected_mod4096"]) % 4096 for s in r["sp"]))
expect("2.3 runs in which the measured stack pointer follows the rule: %d of %d" % (ok_rule, len(tt)), "in all %d runs" % ok_rule)
def off(name, arr, lay):
    r, sp = run(name)
    return (sp + arr[lay]) % 4096, r["sw"]
fast_x = [off(n, S_PAGES, "Gx")[1] for n in ("G__x__p101", "G__X__p101", "G__x__p108")]
slow_x = [off(n, S_PAGES, "Gx")[1] for n in ("G__x__p103", "G__X__p105", "G__x__p113")]
fast_y = [off(n, S_PAGES, "Gy")[1] for n in ("G__Y__p101", "G__y__p109", "G__y__p102", "G__y__p112")]
slow_y = [off(n, S_PAGES, "Gy")[1] for n in ("G__y__p101", "G__Y__p104", "G__y__p107")]
print("        offsets: x default s_pages %d dot_q %d; X default %d %d; x moved (p103) %d %d; y default %d; y p109 %d; y p102 %d" % (
    off("G__x__p101", S_PAGES, "Gx")[0], off("G__x__p101", DOT_Q, "Gx")[0], off("G__X__p101", S_PAGES, "Gx")[0], off("G__X__p101", DOT_Q, "Gx")[0],
    off("G__x__p103", S_PAGES, "Gx")[0], off("G__x__p103", DOT_Q, "Gx")[0], off("G__y__p101", S_PAGES, "Gy")[0], off("G__y__p109", S_PAGES, "Gy")[0],
    off("G__y__p102", S_PAGES, "Gy")[0]))
expect("2.5 fast runs of the y files", "%.1f to %.1f" % (min(fast_y), max(fast_y)))
expect("2.5 runs with dot_q alone in the slow zone", "%.1f to %.1f" % (min(slow_x), max(slow_x)))
expect("2.5 runs with both arrays in the slow zone", "%.1f to %.1f" % (min(slow_y), max(slow_y)))
expect("2.5 dot_q alone: slower by", "est. %.1f us slower" % (statistics.fmean(slow_x) - statistics.fmean(fast_x[:2])))
expect("2.5 both arrays: slower by", "est. %.1f us slower" % (statistics.fmean(slow_y) - statistics.fmean(fast_y)))

# --- section 2.4: the scan of cell G ---
scan = json.load(open(R + "/andoria-07/l2/logs/tls-scan-G.json"))
byoff = {(64 + r["expected_mod4096"] + S_PAGES["Gy"]) % 4096: r["sw"] for r in scan}
zone = [byoff[o] for o in (0, 128, 256, 384, 512, 640)]
fast = [byoff[o] for o in range(768, 3585, 128)]
edge = [byoff[o] for o in (3712, 3840, 3968)]
expect("2.4 slow zone", ", ".join("%.1f" % v for v in zone))
expect("2.4 fast range: %d offsets" % len(fast), "768 to 3,584 (%d offsets) | %.1f to %.1f, median %.1f |" % (len(fast), min(fast), max(fast), statistics.median(fast)))
expect("2.4 upper edge", ", ".join("%.1f" % v for v in edge))
expect("2.6 offset 3,968 above the median of the fast range", "%.1f us (%.1f %%)" % (byoff[3968] - statistics.median(fast), 100 * (byoff[3968] - statistics.median(fast)) / statistics.median(fast)))

# --- section 2.6: the counted position test ---
fx = json.load(open(R + "/andoria-07/analysis-L2-fix.json"))["cells"]["G"]
for arm, label in (("x", "| Nightly file x | %.2f |"), ("y", "| Nightly file y | %.2f |"), ("t", "| Nightly file y with the glibc setting 1,152 | %.2f |")):
    expect("2.6 rate of arm %s" % arm, label % statistics.fmean(fx["rates"][arm].values()))
expect("2.6 x to y", minus(interval(fx["pairs"]["x_y"])))
expect("2.6 x to t", minus(interval(fx["pairs"]["x_t"])))
expect("2.6 y to t", "3.22 % (interval +2.90 % to +3.54 %)" if abs(fx["pairs"]["y_t"]["mean"] - 3.22) < 0.005 and abs(fx["pairs"]["y_t"]["lo"] - 2.90) < 0.005
       and abs(fx["pairs"]["y_t"]["hi"] - 3.54) < 0.005 else "y to t differs: %s" % interval(fx["pairs"]["y_t"]))

# --- section 2.7: llama-3.1-8b ---
ls = json.load(open(R + "/andoria-11/l2/logs/tls-scan-L.json"))
lt = json.load(open(R + "/andoria-11/l2/logs/tls-test-L.json"))
ys = {}
for r in ls:
    sp = (256 + r["expected_mod4096"]) % 4096
    if r["arm"] == "y":
        ys[sp] = r["sw"]
        expect("2.7 file y at position %d" % sp, "| %d | %s | %.1f" % (sp, num((sp + S_PAGES["Ly"]) % 4096), r["sw"]))
xs = [r["sw"] for r in ls if r["arm"] == "x"]
expect("2.7 file x", "| 384 | %s | %.1f and %.1f |" % (num((384 + S_PAGES["Lx"]) % 4096), xs[0], xs[1]))
for r in lt:
    sp = r["sp"][0]["mod4096"]
    print("        run %s: position %d, offset of s_pages %d, layer %.1f us, %.2f TPS" % (r["run"], sp, (sp + S_PAGES["Ly"]) % 4096, r["sw"], r["rate"]))
expect("2.7 range over the 8 positions of file y", "est. %.1f %%" % pct(min(ys.values()), max(ys.values())))
expect("2.7 file y at its default against file x", "est. %.1f %% slower" % pct(statistics.fmean(xs), ys[2304]))

# --- section 2.3: the runs behind the position formula ---
g11 = json.load(open(R + "/andoria-11/l2/logs/tls-test-G.json"))
spares = sorted(set(r["spare"] for r in tt))
expect("2.3 runs and settings on andoria-07", "%d runs on andoria-07 with the files x, y, X and Y and %d settings from %s to %s bytes, and %d runs on andoria-11" % (
    len(tt), len(spares), num(spares[0]), num(spares[-1]), len(g11)))
expect("2.3 llama-3.1-8b runs on andoria-11", "%d runs on andoria-11 with the files y and Y only" % len(lt))
ok11 = sum(1 for r in g11 if all(s["mod4096"] == (64 + r["expected_mod4096"]) % 4096 for s in r["sp"])) + \
    sum(1 for r in lt if all(s["mod4096"] == (256 + r["expected_mod4096"]) % 4096 for s in r["sp"]))
print("        (runs on andoria-11 in which the sampled position follows the formula: %d of %d)" % (ok11, len(g11) + len(lt)))
if ok11 != len(g11) + len(lt):
    missing.append("2.3 formula on andoria-11")

# --- section 2.4: the array addresses from memory samples ---
aa = open(ROOT + "/exec/results/amd-fix-20261128/array-address-check.txt").read()
want = {"G__x__p81": (2048, 2624), "G__X__p81": (1344, 1920), "G__y__p81": (512, 512), "G__Y__p81": (3968, 3968),
        "G__y__p82": (3968, 3968), "G__Y__p83": (512, 512), "G__y__p84": (512, 512)}
got, at0, far, few, nworkers = {}, {"s": [], "q": []}, [], [], []
for block in re.split(r"^(?=G__)", aa, flags=re.M):
    m = re.match(r"(G__\w+): .*?(\d+) workers", block)
    if not m:
        continue
    nworkers.append(int(m.group(2)))
    vals = []
    for label, key in (("s_pages", "s"), ("dot_q", "q")):
        line = re.search(label + r" \(.*?\)\s+offset\s+(\d+); workers by forward distance from it in bytes: (.*?); "
                         r"workers with fewer than 20 samples: (\d+)", block)
        dist = {int(d): int(k) for d, k in re.findall(r"(\d+) \((\d+)\)", line.group(2))}
        vals.append(int(line.group(1)))
        at0[key].append(dist[0])
        far.append(max(dist))
        few.append(int(line.group(3)))
    got[m.group(1)] = tuple(vals)
print("        (array offsets from memory samples equal (position + frame byte) modulo 4096 in %d of %d runs)" % (
    sum(1 for k in want if got.get(k) == want[k]), len(want)))
if any(got.get(k) != want[k] for k in want):
    missing.append("2.4 array offsets from memory samples")
expect("2.4 stored runs with memory samples", "%s stored runs of cell G" % {7: "Seven"}.get(len(got), str(len(got))))
expect("2.4 workers with the computed offset of dot_q", "%d to %d of the %d workers" % (min(at0["q"]), max(at0["q"]), nworkers[0]))
expect("2.4 workers with the computed offset of s_pages", "for %d to %d workers" % (min(at0["s"]), max(at0["s"])))
expect("2.4 largest distance of a worker", "64 to %d bytes behind that offset" % max(far))
expect("2.4 workers with too few samples: %d" % sum(few), "every worker has 20 samples or more" if sum(few) == 0 else "SOME WORKERS HAVE TOO FEW SAMPLES")
expect("3.2 distances on the stored runs", "the distances are 0 to %d bytes" % max(far))

# --- section 4.4: the limits of a pilot comparison ---
step_g = at["x"]["T1_us"]["mean"]
step_l = statistics.fmean(r["T1"] for r in ls if r["arm"] == "x")
expect("4.4 limit of cell G", "0.85 %% of the decode step of %s us is %.1f us, over 39 software-attention layers %.2f us, rounded down to %.1f us" % (
    "{:,.0f}".format(step_g), 0.0085 * step_g, 0.0085 * step_g / 39, int(0.0085 * step_g / 39 * 10) / 10))
step_l10 = round(step_l / 10) * 10
expect("4.4 limit of cell L", "0.55 %% of %s us is %.1f us, over 32 layers %.2f us, rounded down to %.1f us" % (
    "{:,.0f}".format(step_l10), 0.0055 * step_l10, 0.0055 * step_l10 / 32, int(0.0055 * step_l10 / 32 * 10) / 10))
print("        (decode step of file x in cell L: %.1f us, written as %d us)" % (step_l, step_l10))

# --- run times, from 56 s per pilot run of cell G, 96 s per pilot run of cell L, 3.2 minutes per counted run ---
G, L, CNT = 56 / 60, 96 / 60, 3.2
expect("S1", "est. %.1f hours" % (((2 + 128 + 6) * L + 3 * 4 * CNT) / 60))
s3 = (19 + 8 + 8 + 16 + 4 * 8 + 6 + 1) * G + (32 + 16 + 2 * 8 + 6 + 1) * L
expect("S3", "est. %.1f hours" % (s3 / 60))
s5 = 16 * (G + L) + 8 * 3 * 4 * CNT + 10 + 4 * G + 4 * L     # scan of M, 8 arms, token runs, 8 runs with a sampler
expect("S5", "est. %.1f hours at most, and est. %.1f hours more" % (s5 / 60, 8 * 3 * 4 * CNT / 60))
expect("S1 second candidate", "est. %.1f hours more for a second candidate" % (3 * 4 * CNT / 60))
print()
print("values that the plan does not hold: %d%s" % (len(missing), "" if not missing else " (" + "; ".join(missing) + ")"))
sys.exit(1 if missing else 0)
