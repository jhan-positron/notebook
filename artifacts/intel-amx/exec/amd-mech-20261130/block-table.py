#!/usr/bin/env python3
"""amd-mech-20261130: the block times of the dot-product loop of build L (leaves <class>_probe5 and <class>_probe6
of tron's attention statistics).

Words: tron = the inference program under test. Visit = one call of the attention kernel for one KV page (a
64-token block of stored keys and values) and one query token. Block = 16 key tokens in a row inside the
dot-product loop of a visit (tokens 0 to 15, 16 to 31, 32 to 47, 48 to 63). One block reads one memory page of K
rows (16 rows of 256 bytes). Ready pass = the visits of the pages that were complete before the forward. Pending
pass = the visits of the pages with the new tokens. Tick = one tick of the CPU time stamp counter (2.4 GHz on
andoria-b1a3). The leaves hold, per block, the number of blocks, their ticks, and a histogram of the block
durations in classes of 256 ticks (the last class holds every block of 7,936 ticks or more).

The tool sums the leaves over the engines of a run and over the runs of each side. It prints per block the mean
duration of side A and side B, and the share of "long" blocks: blocks at or above the limit --long (default: 1.5
times the middle duration of side B for that block, rounded up to a class edge). Then it prints the histogram of
both sides in percent of the blocks.

Usage:
  block-table.py --l2 <l2 folder> --cell G --a "L:25101 L:25103" --b "L:25102 L:25104" [--cls decode_like] [--long TICKS]
"""
import argparse
import glob
import json
import os
import statistics
import sys

CLASS = 256


def read(l2, run, cls, leaf):
    acc = None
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
                if acc is None:
                    acc = {k: list(v) for k, v in d.items()}
                else:
                    for k, v in d.items():
                        acc[k] = [x + y for x, y in zip(acc[k], v)]
    return acc


def name_of(cell, item):
    arm, p = item.split(":")
    return "%s__%s__p%s" % (cell, arm, p)


def median_class(hist):
    total = sum(hist)
    run = 0
    for i, n in enumerate(hist):
        run += n
        if run * 2 >= total:
            return i
    return len(hist) - 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", required=True)
    ap.add_argument("--cell", required=True)
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--cls", default="decode_like")
    ap.add_argument("--long", type=int, default=0)
    ap.add_argument("--name", default="")
    args = ap.parse_args()
    A = [name_of(args.cell, x) for x in args.a.split()]
    B = [name_of(args.cell, x) for x in args.b.split()]
    print(args.name or "block times of the dot-product loop")
    print("forward class %s. Ticks of the time stamp counter. Block = 16 key tokens = one memory page of K rows." % args.cls)
    print("side A: " + " ".join(A))
    print("side B: " + " ".join(B))
    for leaf, ps in (("_probe5", "ready"), ("_probe6", "pending")):
        da = [read(args.l2, r, args.cls, leaf) for r in A]
        db = [read(args.l2, r, args.cls, leaf) for r in B]
        pairs = [(x, y) for x, y in zip(da, db) if x and y]
        if not pairs:
            print("")
            print("%s pass: no run with the block leaf" % ps)
            continue
        print("")
        print("%s pass, %d pairs" % (ps, len(pairs)))
        print("  %-6s %12s | %10s %10s %9s %8s | %-22s %9s %9s %9s %8s" % (
            "block", "blocks/run", "ticks A", "ticks B", "A - B", "sd", "long blocks: limit", "share A %", "share B %", "A - B", "sd"))
        for blk in range(4):
            key = "blk_hist_%d" % blk
            n = statistics.mean(p[0]["blk_count"][blk] for p in pairs)
            if n < 1:
                continue
            ta = [p[0]["blk_cycles"][blk] / max(p[0]["blk_count"][blk], 1) for p in pairs]
            tb = [p[1]["blk_cycles"][blk] / max(p[1]["blk_count"][blk], 1) for p in pairs]
            td = [x - y for x, y in zip(ta, tb)]
            hb = [sum(p[1][key][i] for p in pairs) for i in range(32)]
            limit_cls = (args.long + CLASS - 1) // CLASS if args.long else (3 * (median_class(hb) + 1) + 1) // 2
            limit_cls = min(limit_cls, 31)
            sa = [100.0 * sum(p[0][key][limit_cls:]) / max(sum(p[0][key]), 1) for p in pairs]
            sb = [100.0 * sum(p[1][key][limit_cls:]) / max(sum(p[1][key]), 1) for p in pairs]
            sdd = [x - y for x, y in zip(sa, sb)]
            sd = lambda v: statistics.stdev(v) if len(v) > 1 else float("nan")
            print("  %-6d %12.0f | %10.1f %10.1f %+9.1f %8.1f | %-22s %9.2f %9.2f %+9.2f %8.2f" % (
                blk, n, statistics.mean(ta), statistics.mean(tb), statistics.mean(td), sd(td),
                "%d ticks and more" % (limit_cls * CLASS), statistics.mean(sa), statistics.mean(sb), statistics.mean(sdd), sd(sdd)))
        print("  histogram of the block durations, percent of the blocks of each side (all runs summed). Columns: block 0 A, B | block 1 A, B | block 2 A, B | block 3 A, B")
        ha = [[sum(p[0]["blk_hist_%d" % blk][i] for p in pairs) for i in range(32)] for blk in range(4)]
        hbb = [[sum(p[1]["blk_hist_%d" % blk][i] for p in pairs) for i in range(32)] for blk in range(4)]
        for i in range(32):
            if all(ha[blk][i] + hbb[blk][i] == 0 for blk in range(4)):
                continue
            label = "%5d to %5d" % (i * CLASS, (i + 1) * CLASS - 1) if i < 31 else "%5d and more" % (i * CLASS)
            cells = []
            for blk in range(4):
                ta_, tb_ = max(sum(ha[blk]), 1), max(sum(hbb[blk]), 1)
                cells.append("%6.2f %6.2f" % (100.0 * ha[blk][i] / ta_, 100.0 * hbb[blk][i] / tb_))
            print("    %-14s %s" % (label, " | ".join(cells)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
