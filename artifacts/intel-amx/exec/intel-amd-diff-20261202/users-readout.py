#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of the user-count test (test 9 of the record README.md of this folder).

Words: tron = the inference program under test. Engine = one server process of tron with its 4 FPGA cards. Build Y =
the newest probe build of tron with block timers (arm Y of the run scripts). The cells of this test are Muse Glimmer
30B on one engine with prompt 2048 and 1024 generated tokens: N = 1 user, D = 2 users, T = 4 users, K = 8 users,
X = 16 users. Comparison A = tron as it is, the array that the softmax step writes at offset 512 (side A) against
offset 2304 (side B). Block = 16 key tokens in a row inside the dot-product loop of one page visit. Tick = one count of
the CPU clock. Key token = one stored token that the attention code of the CPU reads in one decode step. K and V rows
= the stored key and value data of one key token and one KV head, 512 bytes together. Layer time = the time of one
software-attention layer in microseconds (us), from tron's own timers.

The rule of test 9 (fixed in the record before the runs):
  runs        cell c, pair k: <cell>__Y__p<base + 2k - 1> (side A) and p<base + 2k> (side B). Bases: N 61000, D 62000,
              T 63000, K 65000, X 66000. Reference runs: cell H, nightly files x and y, passes 60901, 60902, 60903.
  quantities  for every cell the three quantities of test 2 (share of slow blocks, mean block, layer time), read by
              the functions of test2-readout.py. Main quantity: the block difference of a pair = mean block of side A
              minus mean block of side B, in ticks.
  interval    mean +- f x sd over the pairs (f = 1.00 for 8 pairs, 1.29 for 6, 1.56 for 5, 2.09 for 4)
  words       for a cell: "a block difference shows" when the whole interval of the block difference lies above zero,
              "no block difference shows" in every other case. For two cells, pair by pair, the block difference of
              the cell with more users minus the one of the cell with fewer users: "higher with more users" (whole
              interval above zero), "lower with more users" (whole interval below zero), "not decided" (other cases).
  noisy queue AMD: the three reference runs of one file span more than 2.6 us. Intel: more than 1.17 % of their mean.
  one read    the words count from one read after the last run, with every pair complete and a queue that is not noisy
The verdict words of test 2 that the cell blocks print use the limits of comparison A of test 2. They are part of
the rule only on the Intel CPU. Every other line is an exploring read-out.

Usage: users-readout.py amd|intel [--pairs 6] [--cells "N D T K X"] [--json FILE] [--l2 DIR]
       users-readout.py amd|intel --smoke [--cells "N D T K X"]       the single smoke runs (side B) of the cells
"""
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util

spec = importlib.util.spec_from_file_location("test2_readout", os.path.join(HERE, "test2-readout.py"))
T2 = importlib.util.module_from_spec(spec)
_argv, sys.argv = sys.argv, ["test2-readout.py"]
spec.loader.exec_module(T2)
sys.argv = _argv
T1, JW = T2.T1, T2.JW
BASE = {"N": 61000, "D": 62000, "T": 63000, "K": 65000, "X": 66000}
USERS = {"N": 1, "D": 2, "T": 4, "K": 8, "X": 16}
REF = 60900
ROW_BYTES = 512
T_AMD_US = 2.6


def tokens_per_step(l2, cell, p):
    t = JW.totals(l2, cell, "Y", p, "sw")
    return t["work"][0] / t["forwards"][0]


def run_seconds(l2, run):
    """Wall time of a run from its record: the time of the head line to the time of the last line with a time."""
    text = open(os.path.join(l2, run + ".txt"), errors="replace").read()
    times = re.findall(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)Z", text)
    if len(times) < 2:
        return None
    import datetime
    f = lambda s: datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
    return (f(max(times)) - f(min(times))).total_seconds()


def references_amd(l2):
    out, noisy = {}, False
    print("reference runs (nightly files x and y at their default setting, cell H): layer time of the run in us")
    for arm in ("x", "y"):
        vals = []
        for r in (1, 2, 3):
            try:
                vals.append(JW.totals(l2, "H", arm, REF + r, "sw")[JW.PILOT_TIME])
            except SystemExit:
                vals.append(None)
        got = [v for v in vals if v is not None]
        span = max(got) - min(got) if len(got) == 3 else None
        flag = span is None or span > T_AMD_US
        noisy = noisy or flag
        out[arm] = {"layer_us": vals, "span_us": span, "noisy": flag}
        print("  file %s: %s   span %s%s" % (
            arm, "  ".join("%.2f" % v if v is not None else "missing" for v in vals),
            "%.2f us" % span if span is not None else "- (not 3 complete runs)", "   NOISY (above 2.6 us)" if flag and span is not None else ""))
    return out, noisy


def smoke(l2, cells):
    print("smoke runs of the cells (single runs of side B, exploring)")
    print("  %-4s %5s %-14s %10s %12s %12s %10s %9s %10s %9s" % (
        "cell", "users", "run", "forwards", "key tok/step", "rows MiB", "block", "ns/token", "layer us", "run s"))
    for c in cells:
        run = "%s__Y__p%d" % (c, BASE[c] + 991)
        try:
            r = T2.one_run(l2, c, "Y", BASE[c] + 991)
            t = JW.totals(l2, c, "Y", BASE[c] + 991, "sw")
        except SystemExit as e:
            print("  %-4s %5d %-14s not complete (%s)" % (c, USERS[c], run, str(e)[:90]))
            continue
        tok = t["work"][0] / t["forwards"][0]
        print("  %-4s %5d %-14s %10d %12.0f %12.1f %10.1f %9.2f %10.2f %9s" % (
            c, USERS[c], run, t["forwards"][0], tok, tok * ROW_BYTES / 2 ** 20, r.get("block", float("nan")),
            r.get("block", float("nan")) / 16 / r["hz"] * 1e9, r["layer_us"], "%.0f" % run_seconds(l2, run) if run_seconds(l2, run) else "-"))


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    machine = argv[0] if argv else ""
    if machine not in ("amd", "intel"):
        raise SystemExit(__doc__)
    l2 = os.path.normpath(os.path.join(T2.RES, "amd-mech-20261130", "andoria-b1a3", "l2") if machine == "amd"
                          else os.path.join(T2.RES, "intel-amd-diff-20261202", "delphi-3b35", "l2"))
    l2 = opt("--l2", l2)   # for a check of this script on stand-in files
    cells = opt("--cells", "N D T K X" if machine == "amd" else "T X").split()
    if "--smoke" in argv:
        smoke(l2, cells)
        return
    n = int(opt("--pairs", "6" if machine == "amd" else "8"))
    where = "andoria-b1a3 (AMD CPU)" if machine == "amd" else "delphi-3b35 (Intel CPU), AMX off"
    print("test 9 of the record intel-amd-diff-20261202 (the count of users): build Y on %s, comparison A, one engine" % where)
    print("read %s from %d pairs, cells %s, run folder %s" % (os.popen("date -u +%FT%TZ").read().strip(), n, " ".join(cells), l2))
    print()
    if machine == "amd":
        refs, noisy = references_amd(l2)
    else:
        refs, noisy = T2.references(l2, "H", [("x", [REF + 1, REF + 2, REF + 3]), ("y", [REF + 1, REF + 2, REF + 3])])
    print()
    out = {"machine": machine, "pairs": n, "cells": cells, "references": refs, "noisy": noisy, "l2": l2}
    diff = {}
    for c in cells:
        pairs = [(BASE[c] + 2 * k - 1, BASE[c] + 2 * k) for k in range(1, n + 1)]
        print("CELL %s: %d user%s" % (c, USERS[c], "" if USERS[c] == 1 else "s"))
        try:
            r = T2.comparison("A", l2, c, "Y", pairs)
            tok = [tokens_per_step(l2, c, pb) for _, pb in pairs]
        except SystemExit as e:
            print("  NOT COMPLETE: %s" % str(e)[:160])
            print()
            continue
        if "block" not in r:
            print("  NOT COMPLETE: no block timers")
            print()
            continue
        d = [a - b for a, b in zip(r["block"]["a"], r["block"]["b"])]
        i = T1.interval(d)
        word = "a block difference shows" if i["lo"] > 0 else "no block difference shows"
        r["block_diff_ticks"] = dict(i, d=d, word=word)
        r["tokens_per_step_b"] = statistics.fmean(tok)
        r["rows_mib_per_step"] = statistics.fmean(tok) * ROW_BYTES / 2 ** 20
        r["users"] = USERS[c]
        q = [x / (t / 1e5) for x, t in zip(r["layer_us"]["d"] if "d" in r["layer_us"] else
                                           [a - b for a, b in zip(r["layer_us"]["a"], r["layer_us"]["b"])], tok)]
        r["q_us_per_100k"] = dict(T1.interval(q), d=q)
        print("  MAIN QUANTITY, block difference side A minus side B in ticks, pair by pair: %s" % " ".join("%+.1f" % x for x in d))
        print("    mean %+.2f ticks, sd %.2f, interval %+.2f to %+.2f ticks (factor %.4f, %d pairs): %s" % (
            i["mean"], i["sd"], i["lo"], i["hi"], i["factor"], i["n"], word))
        print("    in ns at the tick rate of the runs: %+.2f ns per block, %+.3f ns per key token" % (
            i["mean"] / r["hz"] * 1e9, i["mean"] / 16 / r["hz"] * 1e9))
        print("  key tokens of the CPU per decode step (software-attention layers, side B): %.0f. That is %.1f MiB of K and V rows" % (
            r["tokens_per_step_b"], r["rows_mib_per_step"]))
        qi = r["q_us_per_100k"]
        print("  layer time difference per 100,000 key tokens: mean %+.4f us, interval %+.4f to %+.4f us" % (qi["mean"], qi["lo"], qi["hi"]))
        print()
        out[c] = r
        diff[c] = d
    complete = all(c in diff for c in cells)
    final = complete and not noisy
    out["final"] = final
    print("RULE: every pair is complete and the queue is not noisy. The words of test 9 hold." if final else
          "INTERIM: the queue is noisy, or a cell or a reference run is not complete. The words decide nothing.")
    print()
    print("summary by cell (block = mean block of side B in ticks; difference = side A minus side B)")
    print("  %-4s %5s %10s %9s %9s %24s %22s %24s" % ("cell", "users", "rows MiB", "block B", "ns/token", "block difference, ticks",
                                                    "slow blocks, points", "layer time, us"))
    for c in cells:
        if c not in out:
            continue
        r = out[c]
        b, s, l = r["block_diff_ticks"], r["slow"], r["layer_us"]
        print("  %-4s %5d %10.1f %9.1f %9.2f %+8.1f (%+6.1f to %+6.1f) %+7.2f (%+5.2f to %+5.2f) %+7.2f (%+6.2f to %+6.2f)   %s" % (
            c, USERS[c], r["rows_mib_per_step"], r["block_ticks"]["b"], r["block_ticks"]["b"] / 16 / r["hz"] * 1e9,
            b["mean"], b["lo"], b["hi"], s["mean"], s["lo"], s["hi"], l["mean"], l["lo"], l["hi"], b["word"]))
    print()
    out["contrasts"] = {}
    for a_i, lo_c in enumerate(cells):
        for hi_c in cells[a_i + 1:]:
            if lo_c not in diff or hi_c not in diff:
                continue
            if USERS[hi_c] < USERS[lo_c]:
                lo_c, hi_c = hi_c, lo_c
            cdiff = [y - x for x, y in zip(diff[lo_c], diff[hi_c])]
            r = T1.interval(cdiff)
            word = "higher with more users" if r["lo"] > 0 else "lower with more users" if r["hi"] < 0 else "not decided"
            r.update(d=cdiff, word=word)
            out["contrasts"]["%s minus %s" % (hi_c, lo_c)] = r
            print("contrast %s minus %s (%d against %d users), block difference in ticks, pair by pair: %s" % (
                hi_c, lo_c, USERS[hi_c], USERS[lo_c], " ".join("%+.1f" % x for x in cdiff)))
            print("    mean %+.2f, sd %.2f, interval %+.2f to %+.2f ticks (factor %.4f): %s" % (
                r["mean"], r["sd"], r["lo"], r["hi"], r["factor"], word))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
