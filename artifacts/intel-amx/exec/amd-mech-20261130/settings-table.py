#!/usr/bin/env python3
"""amd-mech-20261130: one line per setting for a block of single runs with a build that has block timers.

Words: tron = the inference program under test. Block = 16 key tokens in a row inside the dot-product loop of a page
visit (one memory page of K rows). Slow block = a block of 3,072 ticks and more (the usual block has 1,536 to 2,047
ticks). Tick = one tick of the CPU time stamp counter (2.4 GHz on andoria-b1a3). T5 = the time a worker waits in the
join. The first setting of --sets is the reference: the last columns give the difference of each setting to it.

Usage: settings-table.py --l2 <l2 folder> --cell G --arm O --sets "R:33001,33002,33003 S:33011,33012,33013" [--cls decode_like]
"""
import argparse
import importlib.util
import os
import statistics
import sys

E = os.path.dirname(os.path.abspath(__file__))


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(E, file))
    mod = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(mod)
    sys.argv = argv
    return mod


def one_run(mods, l2, cell, arm, p, cls):
    bt, ct, pt, ss = mods
    run = "%s__%s__p%d" % (cell, arm, p)
    rec = ss.run_record(l2, cell, arm, p)
    d = bt.read(l2, run, cls, "_probe5")
    c = ct.read(l2, run, cls)
    q = pt.read(l2, run, cls)
    if not rec or not rec.get("layer_us") or not d or not c:
        return None
    tot = [sum(d["blk_hist_%d" % b][i] for b in range(4)) for i in range(32)]
    return {"layer_us": rec["layer_us"], "t5": c["T5 per job"], "block": sum(d["blk_cycles"]) / max(sum(d["blk_count"]), 1),
            "slow": 100.0 * sum(tot[12:]) / max(sum(tot), 1),
            "loop": q["phase_cycles_ready"][1] / max(sum(q["fill_visits_ready"]), 1) if q else float("nan"),
            "softmax": q["phase_cycles_ready"][2] / max(sum(q["fill_visits_ready"]), 1) if q else float("nan")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", required=True)
    ap.add_argument("--cell", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--cls", default="decode_like")
    ap.add_argument("--refs", default="")
    args = ap.parse_args()
    mods = (load("block_table", "block-table.py"), load("class_table", "class-table.py"), load("probe_table", "probe-table.py"),
            load("scan_summary", "b1a3/scan-summary.py"))
    rows = []
    for item in args.sets.split():
        name, passes = item.split(":")
        vals = [one_run(mods, args.l2, args.cell, args.arm, int(p), args.cls) for p in passes.split(",")]
        rows.append((name, [v for v in vals if v]))
    mean = lambda vs, k: statistics.fmean(v[k] for v in vs)
    sd = lambda vs, k: statistics.stdev(v[k] for v in vs) if len(vs) > 1 else float("nan")
    print("setting | runs | layer us (each run) | block ticks, mean and sd | slow blocks %, mean and sd | loop ticks per ready visit | softmax step ticks | "
          "minus the first setting: block ticks, slow blocks points, layer us")
    ref = rows[0][1]
    for name, vs in rows:
        if not vs:
            print("%-7s | no complete run" % name)
            continue
        print("%-7s | %4d | %-27s | %8.1f %6.1f | %6.2f %5.2f | %9.1f | %9.1f | %+7.1f %+6.2f %+6.2f" % (
            name, len(vs), " ".join("%.2f" % v["layer_us"] for v in vs), mean(vs, "block"), sd(vs, "block"), mean(vs, "slow"), sd(vs, "slow"),
            mean(vs, "loop"), mean(vs, "softmax"),
            mean(vs, "block") - mean(ref, "block") if ref else float("nan"), mean(vs, "slow") - mean(ref, "slow") if ref else float("nan"),
            mean(vs, "layer_us") - mean(ref, "layer_us") if ref else float("nan")))
    for item in args.refs.split():
        arm, p = item.split(":")
        rec = mods[3].run_record(args.l2, args.cell, arm, int(p))
        if rec and rec.get("layer_us"):
            print("reference run %s__%s__p%s: %.2f us" % (args.cell, arm, p, rec["layer_us"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
