#!/usr/bin/env python3
"""Re-derive the numbers of sections 1.1 and 1.3 of status/debug-amd-regression.md from the data files and check
that each one stands in the document: the nightly rates, the groups of users, the step times, the window
percentiles, the slow windows and the slowest window.

Words: TPS = decode tokens per second per user. Baseline = the nights of 2026-11-12 to 2026-11-25 on andoria-b1a3
(the AMD CI machine). sd = standard deviation over those nights. Fastest and slowest group, gap, window, slow
window: see engine-groups.py.

Inputs: ../data/nights.json (nightly summaries from Talos, written by watch.py) and engine-groups-andoria-b1a3.json
(written by engine-groups.py). The script reads only. It prints every derived value and ends with the list of
values that it did not find in the document (exit code 1 if the list is not empty).

Usage: python3 -B check-doc-numbers.py [path of the document]
"""
import json
import statistics as st
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / "status" / "debug-amd-regression.md"
SERIES = (("ingested_meta_models__muse_glimmer_30b_tp4_tps @ 8", "Muse Glimmer tp4, 8 users"),
          ("llama_3_1_8b_instruct_good_tp2_tps @ 32", "llama-3.1-8b tp2, 32 users"),
          ("llama_3_1_8b_instruct_good_tp2_tps @ 8", "llama-3.1-8b tp2, 8 users"),
          ("mixtral_8x7b_instruct_v0_1_tp2_tps @ 8", "mixtral-8x7b tp2, 8 users"),
          ("llama_3_3_70b_instruct_good_tp2_tps @ 4", "llama-3.3-70b tp2, 4 users"))


def main():
    doc = DOC.read_text()
    missing = []

    def need(text):
        if text not in doc:
            missing.append(text)

    nights = json.loads((HERE.parent / "data" / "nights.json").read_text())
    rows = sorted((r for r in nights.values() if r.get("dut") == "andoria-b1a3"), key=lambda r: r["started"])
    day = lambda r: time.strftime("%Y-%m-%d", time.gmtime(r["started"]))
    base = [r for r in rows if "2026-11-12" <= day(r) <= "2026-11-25"]
    low = [r for r in rows if day(r) in ("2026-11-26", "2026-11-27")]
    print("baseline nights:", len(base), " nights with build y:", len(low))
    for key, label in SERIES:
        b = [r["series"][key]["tps"] for r in base]
        m, sd = st.median(b), st.stdev(b)
        v = [r["series"][key]["tps"] for r in low]
        z = [(x - m) / sd for x in v]
        print("%-28s median %.2f TPS, sd %.2f TPS, nights %.2f and %.2f TPS, change %+.2f %% and %+.2f %%, in sd %+.1f and %+.1f"
              % (label, m, sd, v[0], v[1], 100 * (v[0] / m - 1), 100 * (v[1] / m - 1), z[0], z[1]))
        for text in ("%.2f TPS" % m, "%.2f TPS" % sd, "%.2f TPS" % v[0], "%.2f TPS" % v[1]):
            need(text)
        need(("%+.1f, %+.1f" % (z[0], z[1])).replace("-", "−"))  # the document writes the minus sign U+2212

    groups = json.loads((HERE / "engine-groups-andoria-b1a3.json").read_text())
    b = [r for r in groups if "2026-11-12" <= r["night"] <= "2026-11-25"]
    v = [r for r in groups if r["night"] >= "2026-11-26"]
    for k in ("top", "bottom", "gap"):
        vals = [r["glimmer"][k] for r in b]
        print("Muse Glimmer %-6s baseline %.2f TPS (sd %.2f), nights %s" % (k, st.fmean(vals), st.stdev(vals),
              " and ".join("%.2f TPS" % r["glimmer"][k] for r in v)))
        need("%.2f TPS (%.2f)" % (st.fmean(vals), st.stdev(vals)))
        for r in v:
            need("%.2f TPS" % r["glimmer"][k])
    need("smallest %.2f" % min(r["glimmer"]["gap"] for r in b))
    for name, label in (("glimmer", "Muse Glimmer"), ("llama32", "llama-3.1-8b at 32 users")):
        steps = [st.fmean(1000 / r[name]["mean"] for r in b)] + [1000 / r[name]["mean"] for r in v]
        print("%s step time: baseline %.2f ms, nights %.2f ms and %.2f ms" % (label, *steps))
        for x in steps:
            need("%.2f ms" % x)
    for name, label in (("glimmer", "Muse Glimmer"), ("llama32", "llama-3.1-8b at 32 users")):
        for k, what in (("win_p05", "5th percentile"), ("win_p50", "median"), ("win_p95", "95th percentile")):
            vals = [r[name][k] for r in b]
            print("%s windows, %s: baseline %.2f TPS (%.2f to %.2f), nights %s" % (label, what, st.fmean(vals),
                  min(vals), max(vals), " and ".join("%.2f TPS" % r[name][k] for r in v)))
            need("%.2f TPS (%.2f to %.2f)" % (st.fmean(vals), min(vals), max(vals)))
            for r in v:
                need("%.2f TPS" % r[name][k])
        vals = [100 * r[name]["win_low_share"] for r in b]
        print("%s windows more than 3 %% below the median: baseline %.1f %% (%.1f %% to %.1f %%), nights %s" % (
              label, st.fmean(vals), min(vals), max(vals), " and ".join("%.1f %%" % (100 * r[name]["win_low_share"]) for r in v)))
        need("%.1f %% (%.1f %% to %.1f %%)" % (st.fmean(vals), min(vals), max(vals)))
        for r in v:
            need("%.1f %%" % (100 * r[name]["win_low_share"]))
        # the slowest window: the time of its 16 tokens minus the time of the median window of the same night
        over = lambda r: 16000 / r[name]["win_min"] - 16000 / r[name]["win_p50"]
        vals = [over(r) for r in b]
        print("%s slowest window, time above the median window: baseline %.1f ms (%.1f ms to %.1f ms), nights %s" % (
              label, st.fmean(vals), min(vals), max(vals), " and ".join("%.1f ms" % over(r) for r in v)))
        need("%.1f ms (%.1f ms to %.1f ms)" % (st.fmean(vals), min(vals), max(vals)))
        for r in v:
            need("%.1f ms" % over(r))
    # llama-3.1-8b at 32 users: the count of slow windows and what they take from the mean of all windows
    cut = lambda r: 100 * (r["llama32"]["win_mean_not_low"] / r["llama32"]["win_mean"] - 1)
    for r in v:
        print("llama-3.1-8b at 32 users, %s: %d of %s windows are slow, they lower the mean by %.2f %%" % (
              r["night"], r["llama32"]["win_low_n"], format(r["llama32"]["win_n"], ","), cut(r)))
        need("%d of %s windows" % (r["llama32"]["win_low_n"], format(r["llama32"]["win_n"], ",")))
        need("by %.2f %% on Nov %s" % (cut(r), r["night"][-2:]))
    print("on the baseline nights the slow windows lower the mean by %.2f %% to %.2f %%" % (
          min(map(cut, b)), max(map(cut, b))))
    need("by %.2f %% to %.2f %%" % (min(map(cut, b)), max(map(cut, b))))
    # the earlier low night, 2026-10-24: more slow windows and a longer slowest window
    o = next(r for r in groups if r["night"] == "2026-10-24")["llama32"]
    late = 16000 / o["win_min"] - 16000 / o["win_p50"]
    print("llama-3.1-8b at 32 users, 2026-10-24: %d of %s windows are slow (%.1f %%), the slowest is %.1f ms above "
          "the median window" % (o["win_low_n"], format(o["win_n"], ","), 100 * o["win_low_share"], late))
    need("%d of %s windows of llama-3.1-8b at 32 users were slow (%.1f %%)" % (
         o["win_low_n"], format(o["win_n"], ","), 100 * o["win_low_share"]))
    need("%.1f ms more than the median window" % late)
    print("values not found in the document:", missing if missing else "none")
    sys.exit(1 if missing else 0)


main()
