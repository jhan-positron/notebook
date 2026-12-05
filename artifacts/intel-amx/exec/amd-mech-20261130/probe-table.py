#!/usr/bin/env python3
"""amd-mech-20261130: the probe histograms of build H (leaf <class>_probe of tron's attention statistics).

Words: tron = the inference program under test. Visit = one call of the attention kernel for one KV page (a
64-token block of stored keys and values) and one query token. K token = a stored key vector that the visit scores.
Ready pass = the visits of the pages that were complete before the forward. Pending pass = the visits of the pages
with the new tokens. Phase = a part of the kernel: prepare (the fill of the score array and the query copies), the
dot-product loop, the softmax step with the V sum. Fill class = the visits by their number of K tokens, in classes
of 8. Place = the place of a visit among the scoring visits of one call of apply_page_range. Tick = one tick of
the CPU time stamp counter (2.4 GHz on andoria-b1a3).

The tool sums the arrays of the probe leaf over the engines of a run, takes the mean over the runs of each side,
and prints ticks per K token and ticks per visit for side A and side B, with the difference. The last column of
the first table is the standard deviation of the pair differences (pair i = run i of A against run i of B).

Usage:
  probe-table.py --l2 <l2 folder> --cell G --a "H:21101 H:21103" --b "H:21102 H:21104" [--cls decode_like] [--name TEXT]
"""
import argparse
import glob
import json
import os
import statistics
import sys

PHASES = ["fill and query copies", "dot-product loop", "softmax step and V sum"]
PLACES = ["first visit of a call", "second", "third", "every later one"]
CRIT = ["count", "ticks from the entry of the job to the completion", "its stage entry", "its ready pass",
        "its wait for the new K/V rows", "its pending pass up to the completion", "its scoring visits, ready pass",
        "its scoring visits, pending pass", "its K tokens, ready pass", "its K tokens, pending pass",
        "its kernel ticks, ready pass", "its kernel ticks, pending pass", "ticks of its last scoring visit",
        "ticks of its decrement of the section counter"]


def read(l2, run, cls, leaf="_probe"):
    """Sum of every array of the probe leaf over the engines of the run, or None."""
    acc = None
    n = 0
    for path in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.attnstats"))):
        sec = None
        for line in open(path):
            line = line.rstrip("\n")
            if line.startswith("== "):
                sec = line.rsplit("/attention/", 1)[-1]
            elif line.startswith("{") and sec == cls + leaf:
                d = json.loads(line)
                if not d:
                    continue
                n += 1
                if acc is None:
                    acc = {k: list(v) for k, v in d.items()}
                else:
                    for k, v in d.items():
                        acc[k] = [x + y for x, y in zip(acc[k], v)]
    return acc if n else None


def parse_runs(text, cell):
    return ["%s__%s__p%s" % (cell, item.split(":")[0], item.split(":")[1]) for item in text.split()]


def ratio(num, den):
    return num / den if den else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", required=True)
    ap.add_argument("--cell", required=True)
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--cls", default="decode_like")
    ap.add_argument("--name", default="")
    args = ap.parse_args()
    A = parse_runs(args.a, args.cell)
    B = parse_runs(args.b, args.cell)
    da = [read(args.l2, r, args.cls) for r in A]
    db = [read(args.l2, r, args.cls) for r in B]
    missing = [r for r, d in zip(A + B, da + db) if d is None]
    if missing:
        print("runs without a probe leaf (left out): " + " ".join(missing))
    pairs = [(x, y) for x, y in zip(da, db) if x is not None and y is not None]
    if not pairs:
        print("no complete pair")
        return 1
    print(args.name or "probe table")
    print("forward class %s, %d pairs. Ticks of the time stamp counter. Mean over the runs of each side." % (args.cls, len(pairs)))
    print("side A: " + " ".join(A))
    print("side B: " + " ".join(B))

    def side_values(fn):
        a = [fn(p[0]) for p in pairs]
        b = [fn(p[1]) for p in pairs]
        d = [x - y for x, y in zip(a, b)]
        sd = statistics.stdev(d) if len(d) > 1 else float("nan")
        return statistics.mean(a), statistics.mean(b), statistics.mean(d), sd

    def line(label, fn, unit=""):
        ma, mb, md, sd = side_values(fn)
        pct = 100.0 * md / mb if mb else float("nan")
        print("  %-62s %11.1f %11.1f %+10.1f %+8.2f%% %9.1f %s" % (label, ma, mb, md, pct, sd, unit))

    for ps in ("pending", "ready"):
        kt = lambda d, ps=ps: sum(d["fill_k_tokens_" + ps])
        vis = lambda d, ps=ps: sum(d["fill_visits_" + ps])
        print("")
        print("%s pass: %.0f K tokens and %.0f visits per run (side A, summed over engines, layers and periods)" % (
            ps, statistics.mean(kt(p[0]) for p in pairs), statistics.mean(vis(p[0]) for p in pairs)))
        print("  %-62s %11s %11s %10s %9s %9s" % ("read-out", "side A", "side B", "A - B", "A-B in %", "sd pairs"))
        line("kernel ticks per K token, all phases", lambda d, ps=ps: ratio(sum(d["phase_cycles_" + ps]), kt(d)))
        line("kernel ticks per visit, all phases", lambda d, ps=ps: ratio(sum(d["phase_cycles_" + ps]), vis(d)))
        line("K tokens per visit", lambda d, ps=ps: ratio(kt(d), vis(d)))
        for i, name in enumerate(PHASES):
            line("phase: %s, ticks per visit" % name, lambda d, ps=ps, i=i: ratio(d["phase_cycles_" + ps][i], vis(d)))
        for i in range(8):
            lo, hi = 8 * i + 1, 8 * i + 8
            if statistics.mean(p[0]["fill_visits_" + ps][i] for p in pairs) < 1:
                continue
            share = 100.0 * statistics.mean(ratio(p[0]["fill_visits_" + ps][i], vis(p[0])) for p in pairs)
            line("fill class %2d to %2d K tokens (%4.1f %% of the visits), ticks per visit" % (lo, hi, share),
                 lambda d, ps=ps, i=i: ratio(d["fill_cycles_" + ps][i], d["fill_visits_" + ps][i]))
            line("fill class %2d to %2d K tokens, ticks per K token" % (lo, hi),
                 lambda d, ps=ps, i=i: ratio(d["fill_cycles_" + ps][i], d["fill_k_tokens_" + ps][i]))
        for i, name in enumerate(PLACES):
            if statistics.mean(p[0]["seq_visits_" + ps][i] for p in pairs) < 1:
                continue
            share = 100.0 * statistics.mean(ratio(p[0]["seq_visits_" + ps][i], vis(p[0])) for p in pairs)
            line("place: %s (%4.1f %% of the visits), ticks per visit" % (name, share),
                 lambda d, ps=ps, i=i: ratio(d["seq_cycles_" + ps][i], d["seq_visits_" + ps][i]))
            line("place: %s, ticks per K token" % name,
                 lambda d, ps=ps, i=i: ratio(d["seq_cycles_" + ps][i], d["seq_k_tokens_" + ps][i]))
            line("place: %s, K tokens per visit" % name,
                 lambda d, ps=ps, i=i: ratio(d["seq_k_tokens_" + ps][i], d["seq_visits_" + ps][i]))
    # ---- build J: the second probe leaf ----
    da2 = [read(args.l2, r, args.cls, leaf="_probe2") for r in A]
    db2 = [read(args.l2, r, args.cls, leaf="_probe2") for r in B]
    pairs2 = [(x, y) for x, y in zip(da2, db2) if x is not None and y is not None]
    if not pairs2:
        return 0
    pairs[:] = pairs2
    print("")
    print("second probe leaf (build J), %d pairs" % len(pairs2))
    for ps in ("pending", "ready"):
        n_crit = statistics.mean(p[0]["crit_" + ps][0] for p in pairs2)
        n_dec = statistics.mean(p[0]["dec_" + ps][1] for p in pairs2)
        print("")
        print("%s pass: %.0f section ends per run, %.0f of them complete a KV head (side A)" % (ps, n_dec, n_crit))
        print("  %-62s %11s %11s %10s %9s %9s" % ("read-out", "side A", "side B", "A - B", "A-B in %", "sd pairs"))
        line("ticks of one decrement of the section counter, all section ends", lambda d, ps=ps: ratio(d["dec_" + ps][0], d["dec_" + ps][1]))
        if n_crit >= 1:
            line("completions of a KV head in this pass, per run", lambda d, ps=ps: float(d["crit_" + ps][0]))
            for i, name in enumerate(CRIT):
                if i == 0:
                    continue
                line("completing worker: %s" % name, lambda d, ps=ps, i=i: ratio(d["crit_" + ps][i], d["crit_" + ps][0]))
        tot = lambda d, ps=ps: sum(d["dur_visits_" + ps])
        for i in range(16):
            if statistics.mean(p[0]["dur_visits_" + ps][i] + p[1]["dur_visits_" + ps][i] for p in pairs2) < 1:
                continue
            hi = "%d" % (2048 * (i + 1) - 1) if i < 15 else "more"
            line("visits of %5d to %s ticks, share of the visits in %%" % (2048 * i, hi),
                 lambda d, ps=ps, i=i: 100.0 * ratio(d["dur_visits_" + ps][i], tot(d)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
