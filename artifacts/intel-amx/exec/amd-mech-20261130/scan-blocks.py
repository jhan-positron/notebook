#!/usr/bin/env python3
"""amd-mech-20261130: one line per offset of the score array for a scan with a build that has block timers.

Words: tron = the inference program under test. s_pages = the score array of the attention kernel. Offset = its
start address modulo 4,096. Block = 16 key tokens in a row inside the dot-product loop of a page visit (one memory
page of K rows). Long block = a block of 3,072 ticks and more (the usual block has 1,536 to 2,047 ticks). Tick = one
tick of the CPU time stamp counter (2.4 GHz on andoria-b1a3). T5 = the time a worker waits in the join.

Usage: scan-blocks.py --l2 <l2 folder> --cell G --arm D --first 29000 [--step 128] [--count 32] [--cls decode_like]
The run of offset o has the pass <first> + o / <step>.
"""
import argparse
import importlib.util
import os
import sys

E = os.path.dirname(os.path.abspath(__file__))


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(E, file))
    mod = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(mod)
    sys.argv = argv
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", required=True)
    ap.add_argument("--cell", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--first", type=int, required=True)
    ap.add_argument("--step", type=int, default=128)
    ap.add_argument("--count", type=int, default=32)
    ap.add_argument("--cls", default="decode_like")
    ap.add_argument("--refs", default="")
    args = ap.parse_args()
    bt = load("block_table", "block-table.py")
    ct = load("class_table", "class-table.py")
    pt = load("probe_table", "probe-table.py")
    ss = load("scan_summary", "b1a3/scan-summary.py")
    print("offset | layer us | T5 per job | block ticks | long blocks % by block 0 1 2 3 | all blocks | blocks of 3,584 to 5,119 ticks % | loop ticks per ready visit")
    for k in range(args.count):
        o = k * args.step
        run = "%s__%s__p%d" % (args.cell, args.arm, args.first + k)
        rec = ss.run_record(args.l2, args.cell, args.arm, args.first + k)
        d = bt.read(args.l2, run, args.cls, "_probe5")
        c = ct.read(args.l2, run, args.cls)
        p = pt.read(args.l2, run, args.cls)
        if not rec or not rec.get("layer_us") or not d or not c:
            print("%6d | no complete run" % o)
            continue
        share = [100.0 * sum(d["blk_hist_%d" % b][12:]) / max(sum(d["blk_hist_%d" % b]), 1) for b in range(4)]
        tot = [sum(d["blk_hist_%d" % b][i] for b in range(4)) for i in range(32)]
        n = float(sum(tot))
        mean = sum(d["blk_cycles"]) / max(sum(d["blk_count"]), 1)
        loop = p["phase_cycles_ready"][1] / max(sum(p["fill_visits_ready"]), 1) if p else float("nan")
        print("%6d | %8.2f | %10.0f | %11.1f | %5.2f %5.2f %5.2f %5.2f | %6.2f | %6.2f | %8.1f" % (
            o, rec["layer_us"], c["T5 per job"], mean, share[0], share[1], share[2], share[3], 100.0 * sum(tot[12:]) / n, 100.0 * sum(tot[14:20]) / n, loop))
    for item in args.refs.split():
        arm, p = item.split(":")
        rec = ss.run_record(args.l2, args.cell, arm, int(p))
        if rec and rec.get("layer_us"):
            print("reference run %s__%s__p%s: %.2f us" % (args.cell, arm, p, rec["layer_us"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
