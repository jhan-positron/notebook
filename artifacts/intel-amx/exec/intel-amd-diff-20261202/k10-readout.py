#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of the prefetch test (test 10 of the record README.md of this folder).

Words: tron = the inference program under test. Build Y = the newest probe build of tron with block timers. Block =
16 key tokens in a row inside the dot-product loop. Tick = one count of the CPU clock. Slow block = a block at or
above the limit that the rule of test 2 gives for the runs of setting B0 of the cell (1.5 times the upper edge of
the middle class of the block times). Layer time = the time of one software-attention layer in us.
The request = TRON_PROBE_K_PREFETCH=8 (the loop asks for the K row that it reads 8 key tokens later).
Settings: A0, B0 = the slow offset (512) and the fast offset (2304) without the request. A8, B8 = with it.
Contrasts, each inside one round or pair: D0 = A0 - B0, D8 = A8 - B8, RB = B8 - B0, RA = A8 - A0.
Interval = mean plus and minus f times the sd of the differences (f from the rule tool of test 1).
Words of the design: for the mean block of D0 and D8 "a block difference shows" when the whole interval lies above
zero. For RB and RA "lower with the request" (whole interval below zero), "higher with the request" (above zero),
"not decided" in every other case. The test is exploring.

Usage: k10-readout.py amd <rounds> [--json FILE]
       k10-readout.py intel <pairs> "<cells>" [slowx] [--json FILE]
       k10-readout.py <amd|intel> --logline <run> ...     print the prefetch line of the engine log of each run
       --l2 DIR  read the runs from another folder (for a check of this script on stand-in files)
"""
import datetime
import importlib.util
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("test2_readout", os.path.join(HERE, "test2-readout.py"))
T2 = importlib.util.module_from_spec(spec)
argv, sys.argv = sys.argv, ["test2-readout.py"]
spec.loader.exec_module(T2)
sys.argv = argv
T_AMD_US = 2.6
AMD_PASS = {"A0": (67000, -1), "B0": (67000, 0), "A8": (68000, -1), "B8": (68000, 0)}
INTEL_BASE = {"T": 69000, "X": 70000, "slowx": 71000}


def log_rows(l2, run):
    """The value of the line 'attn_probe: K prefetch N rows ahead' in every engine log of the run, or None."""
    out = []
    logs = os.path.join(l2, "logs")
    for f in sorted(os.listdir(logs)):
        if f.startswith(run + ".") and f.endswith(".log"):
            m = re.search(r"attn_probe: K prefetch (\d+) rows ahead", open(os.path.join(logs, f), errors="replace").read())
            out.append(int(m.group(1)) if m else None)
    return out


def word_block(r):
    return "a block difference shows" if r["lo"] > 0 else "no block difference shows"


def word_sign(r):
    return "whole interval above zero" if r["lo"] > 0 else ("whole interval below zero" if r["hi"] < 0 else "the interval includes zero")


def word_request(r):
    return "lower with the request" if r["hi"] < 0 else ("higher with the request" if r["lo"] > 0 else "not decided")


def contrast(title, x, y, unit, word, fmt="%.2f"):
    d = [a - b for a, b in zip(x, y)]
    r = T2.T1.interval(d)
    r.update(first=x, second=y, d=d, mean_first=statistics.fmean(x), mean_second=statistics.fmean(y), word=word(r))
    print("    %s" % title)
    print("      first  %s" % " ".join(fmt % v for v in x))
    print("      second %s" % " ".join(fmt % v for v in y))
    print("      difference: mean %+.3f, sd %.3f, interval %+.3f to %+.3f %s (factor %.4f, %d): %s" % (
        r["mean"], r["sd"], r["lo"], r["hi"], unit, r["factor"], r["n"], r["word"].upper()))
    return r


def read_settings(l2, cell, passes):
    """passes: setting -> list of passes. Returns setting -> list of runs (dicts of T2.one_run plus the log line)."""
    runs = {}
    for s, ps in passes.items():
        runs[s] = []
        for p in ps:
            x = T2.one_run(l2, cell, "Y", p)
            x["k_prefetch_rows"] = log_rows(l2, x["run"])
            runs[s].append(x)
    return runs


def check_lines(runs):
    ok = True
    for s, xs in runs.items():
        want = 8 if s.endswith("8") else 0
        bad = [x["run"] for x in xs if not x["k_prefetch_rows"] or any(v != want for v in x["k_prefetch_rows"])]
        print("  engine log line \"K prefetch %d rows ahead\" in every run of setting %s: %s" % (
            want, s, "yes" if not bad else "NO, wrong or missing in " + " ".join(bad)))
        ok = ok and not bad
    return ok


def summary(l2, cell, runs, pairs_of):
    """pairs_of: list of (name, first setting, second setting, kind) with kind 'offset' or 'request'."""
    b0 = runs["B0"]
    hist = [sum(x["hist"][i] for x in b0) for i in range(32)]
    mc = T2.BT.median_class(hist)
    lc = min((3 * (mc + 1) + 1) // 2, 31)
    hz = statistics.fmean(x["hz"] for xs in runs.values() for x in xs)
    print("  cell %s: tick rate %.4f GHz. Middle class of the block times of setting B0: %d to %d ticks. Slow block: %d ticks or more" % (
        cell, hz / 1e9, mc * T2.CLASS, (mc + 1) * T2.CLASS - 1, lc * T2.CLASS))
    loads = [x["load"] for xs in runs.values() for x in xs if x["load"]]
    if loads:
        print("  CPU use sampled before each run: " + ", ".join(
            "%s %.2f to %.2f %%" % (k, min(v[k] for v in loads), max(v[k] for v in loads)) for k in sorted(loads[0])))
    share = lambda x: 100.0 * sum(x["hist"][lc:]) / max(sum(x["hist"]), 1)
    out = {"cell": cell, "hz": hz, "limit_ticks": lc * T2.CLASS, "lines_ok": check_lines(runs), "settings": {}, "contrasts": {}}
    print("  setting   runs   mean block, ticks   ns per key token   slow blocks, %   layer time, us   loop per ready visit, ticks")
    for s in ("A0", "B0", "A8", "B8"):
        if s not in runs:
            continue
        xs = runs[s]
        v = {"runs": [x["run"] for x in xs], "block": statistics.fmean(x["block"] for x in xs), "slow": statistics.fmean(share(x) for x in xs),
             "layer_us": statistics.fmean(x["layer_us"] for x in xs), "loop": statistics.fmean(x.get("loop", 0.0) for x in xs),
             "softmax": statistics.fmean(x.get("softmax", 0.0) for x in xs), "join": statistics.fmean(x["join"] for x in xs),
             "own": statistics.fmean(x["own"] for x in xs)}
        v["ns_per_token"] = v["block"] / 16 / hz * 1e9
        tot = float(sum(sum(x["hist"]) for x in xs))
        v["hist_percent"] = [100.0 * sum(x["hist"][i] for x in xs) / tot for i in range(32)]
        out["settings"][s] = v
        print("  %-7s %6d %19.1f %17.2f %16.2f %16.2f %29.1f" % (s, len(xs), v["block"], v["ns_per_token"], v["slow"], v["layer_us"], v["loop"]))
    for off in ("A", "B"):
        if off + "0" in out["settings"] and off + "8" in out["settings"]:
            ratio = out["settings"][off + "8"]["slow"] / max(out["settings"][off + "0"]["slow"], 1e-9)
            out["ratio_slow_" + off] = ratio
            print("  ratio of the slow blocks at side %s (share with the request divided by the share without it): %.3f" % (off, ratio))
    for name, first, second, kind in pairs_of:
        # The words of the design hold for the mean block (offset contrasts) and for the request contrasts.
        word = word_sign if kind == "offset" else word_request
        print("  contrast %s = %s minus %s" % (name, first, second))
        c = {"block": contrast("mean block, ticks", [x["block"] for x in runs[first]], [x["block"] for x in runs[second]], "ticks",
                               word_block if kind == "offset" else word_request, "%.1f"),
             "slow": contrast("share of slow blocks, percent", [share(x) for x in runs[first]], [share(x) for x in runs[second]], "points", word),
             "layer_us": contrast("layer time, us", [x["layer_us"] for x in runs[first]], [x["layer_us"] for x in runs[second]], "us", word),
             "join": contrast("join wait per job, ticks", [x["join"] for x in runs[first]], [x["join"] for x in runs[second]], "ticks", word, "%.0f")}
        if all("loop" in x for x in runs[first] + runs[second]):
            c["loop"] = contrast("the loop, ticks per ready visit", [x["loop"] for x in runs[first]], [x["loop"] for x in runs[second]], "ticks", word, "%.1f")
            c["softmax"] = contrast("the softmax step with the V sum, ticks per ready visit", [x["softmax"] for x in runs[first]],
                                    [x["softmax"] for x in runs[second]], "ticks", word, "%.1f")
        out["contrasts"][name] = c
    print("  histogram of the block times, percent of the blocks of each setting (classes with 0.3 % or more in a setting)")
    names = [s for s in ("A0", "B0", "A8", "B8") if s in out["settings"]]
    print("    class of ticks   " + "".join("%8s" % s for s in names))
    for i in range(32):
        if max(out["settings"][s]["hist_percent"][i] for s in names) < 0.3:
            continue
        label = "%5d to %5d" % (i * T2.CLASS, (i + 1) * T2.CLASS - 1) if i < 31 else "%5d and more" % (i * T2.CLASS)
        print("    %-16s " % label + "".join("%8.2f" % out["settings"][s]["hist_percent"][i] for s in names) + ("   <- limit of a slow block" if i == lc else ""))
    return out


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("amd", "intel"):
        raise SystemExit(__doc__)
    machine = args[0]
    l2 = os.path.normpath(os.path.join(T2.RES, "amd-mech-20261130", "andoria-b1a3", "l2") if machine == "amd"
                          else os.path.join(T2.RES, "intel-amd-diff-20261202", "delphi-3b35", "l2"))
    if "--l2" in args:   # for a check of this script on stand-in files
        i = args.index("--l2")
        l2 = args[i + 1]
        del args[i:i + 2]
    if args[1] == "--logline":
        for run in args[2:]:
            print("%s: K prefetch rows ahead in the engine logs: %s" % (run, log_rows(l2, run)))
        return
    jpath = args[args.index("--json") + 1] if "--json" in args else None
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("read %s, run folder %s" % (now, l2))
    out = {"read": now, "machine": machine, "cells": {}}
    if machine == "amd":
        n = int(args[1])
        print("test 10 on andoria-b1a3 (AMD CPU): build Y, cell T (4 users), %d rounds of the settings A0, B0, A8, B8" % n)
        ref, noisy = {}, False
        print("reference runs (nightly files x and y, cell H): layer time in us at the last point of queue u9a (pass 60903) and at the end (pass 67901)")
        for arm in ("x", "y"):
            vals = []
            for p in (60903, 67901):
                try:
                    vals.append(T2.JW.totals(l2, "H", arm, p, "sw")[T2.JW.PILOT_TIME])
                except SystemExit:
                    vals.append(None)
            span = abs(vals[0] - vals[1]) if None not in vals else None
            flag = span is None or span > T_AMD_US
            noisy = noisy or flag
            ref[arm] = {"layer_us": vals, "span_us": span, "noisy": flag}
            print("  file %s: %s   difference %s%s" % (arm, "  ".join("%.2f" % v if v is not None else "missing" for v in vals),
                                                       "%.2f us" % span if span is not None else "- (a run is missing)",
                                                       "   NOISY (above 2.6 us)" if flag and span is not None else ""))
        out["references"], out["noisy"] = ref, noisy
        passes = {s: [AMD_PASS[s][0] + 2 * k + AMD_PASS[s][1] for k in range(1, n + 1)] for s in AMD_PASS}
        runs = read_settings(l2, "T", passes)
        out["cells"]["T"] = summary(l2, "T", runs, [("D0", "A0", "B0", "offset"), ("D8", "A8", "B8", "offset"),
                                                    ("RB", "B8", "B0", "request"), ("RA", "A8", "A0", "request")])
    else:
        n, cells = int(args[1]), args[2].split()
        slowx = "slowx" in args[3:]
        print("test 10 on delphi-3b35 (Intel CPU, AMX off): build Y, %d pairs of B8 and B0 in the cells %s%s" % (
            n, ", ".join(cells), ", and of A8 and A0 in cell X" if slowx else ""))
        out["references"], out["noisy"] = T2.references(l2, "H", [("x", [69901, 69902, 69903]), ("y", [69901, 69902, 69903])])
        for c in cells:
            passes = {"B8": [INTEL_BASE[c] + 2 * k - 1 for k in range(1, n + 1)], "B0": [INTEL_BASE[c] + 2 * k for k in range(1, n + 1)]}
            pairs = [("RB", "B8", "B0", "request")]
            if c == "X" and slowx:
                passes["A8"] = [INTEL_BASE["slowx"] + 2 * k - 1 for k in range(1, n + 1)]
                passes["A0"] = [INTEL_BASE["slowx"] + 2 * k for k in range(1, n + 1)]
                pairs += [("RA", "A8", "A0", "request")]
            out["cells"][c] = summary(l2, c, read_settings(l2, c, passes), pairs)
    print("the queue is %s by the reference runs" % ("NOISY" if out["noisy"] else "not noisy"))
    print("WORDS of the design (exploring):")
    for c, v in out["cells"].items():
        for name, k in v["contrasts"].items():
            print("  cell %s, %s: mean block \"%s\" (%+.1f ticks, %+.1f to %+.1f). Share of slow blocks %+.2f points (%+.2f to %+.2f). Layer time %+.2f us (%+.2f to %+.2f)" % (
                c, name, k["block"]["word"], k["block"]["mean"], k["block"]["lo"], k["block"]["hi"], k["slow"]["mean"], k["slow"]["lo"],
                k["slow"]["hi"], k["layer_us"]["mean"], k["layer_us"]["lo"], k["layer_us"]["hi"]))
    if jpath:
        json.dump(out, open(jpath, "w"), indent=1)
        print("stored: %s" % jpath)


if __name__ == "__main__":
    main()
