#!/usr/bin/env python3
"""amd-mech-20261130: the phases of a ready page visit by the place of the visit in its call (build X, value
seq_phase_cycles_ready of the probe leaf of tron's attention statistics).

Words: tron = the inference program under test. Visit = one call of the attention kernel for one KV page (a
64-token block of stored keys and values) and one query token. Call = one call of apply_page_range, which makes the
visits of one section of pages one after the other. Place = the number of the visit among the scoring visits of its
call: first, second, third, every later one. Phase = a part of the kernel: prepare (the fill of the score array and
the query copies), the dot-product loop over the K rows, the softmax step with the V sum. Tick = one tick of the
CPU time stamp counter (2.4 GHz on andoria-b1a3).

The tool sums the leaf over the engines of a run and takes the mean over the runs of a setting. It prints ticks per
visit for every place and phase, and the difference of every setting to the first one.

Usage: place-table.py --l2 <l2 folder> --cell G --sets "R:X:34001,34002,34003 S:X:34011,34012" [--cls decode_like]
"""
import argparse
import importlib.util
import os
import statistics
import sys

E = os.path.dirname(os.path.abspath(__file__))
PLACES = ["first", "second", "third", "later"]
PHASES = ["prepare", "loop", "softmax"]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(E, file))
    mod = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(mod)
    sys.argv = argv
    return mod


def one_run(pt, l2, cell, arm, p, cls):
    """Per place: share of the visits, ticks of the whole visit, ticks of each phase. None without the leaf."""
    d = pt.read(l2, "%s__%s__p%d" % (cell, arm, p), cls)
    if not d or "seq_phase_cycles_ready" not in d:
        return None
    vis = d["seq_visits_ready"]
    tot = float(sum(vis))
    out = []
    for q in range(4):
        n = max(vis[q], 1)
        out.append([100.0 * vis[q] / tot, d["seq_cycles_ready"][q] / n] + [d["seq_phase_cycles_ready"][3 * q + ph] / n for ph in range(3)])
    return out


def setting(pt, l2, cell, arm, passes, cls):
    runs = [r for r in (one_run(pt, l2, cell, arm, p, cls) for p in passes) if r]
    if not runs:
        return None, 0
    return [[statistics.fmean(r[q][k] for r in runs) for k in range(5)] for q in range(4)], len(runs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", required=True)
    ap.add_argument("--cell", required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--cls", default="decode_like")
    args = ap.parse_args()
    pt = load("probe_table", "probe-table.py")
    rows = []
    for item in args.sets.split():
        name, arm, passes = item.split(":")
        v, n = setting(pt, args.l2, args.cell, arm, [int(x) for x in passes.split(",")], args.cls)
        rows.append((name, v, n))
    ref = rows[0][1]
    print("ready page visits, ticks per visit, by place in the call. Columns per place: visit, loop, softmax step with the V sum.")
    print("%-8s %4s | %s" % ("setting", "runs", " | ".join("%-27s" % p for p in PLACES)))
    for name, v, n in rows:
        if not v:
            print("%-8s    0 | no run with the leaf" % name)
            continue
        print("%-8s %4d | %s" % (name, n, " | ".join("%8.0f %8.0f %8.0f " % (v[q][1], v[q][3], v[q][4]) for q in range(4))))
    print("")
    print("minus the first setting")
    for name, v, n in rows[1:]:
        if not v or not ref:
            continue
        print("%-8s %4d | %s" % (name, n, " | ".join("%+8.0f %+8.0f %+8.0f " % (v[q][1] - ref[q][1], v[q][3] - ref[q][3], v[q][4] - ref[q][4]) for q in range(4))))
    if ref:
        print("")
        print("share of the visits by place, first setting: " + ", ".join("%s %.1f %%" % (PLACES[q], ref[q][0]) for q in range(4)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
