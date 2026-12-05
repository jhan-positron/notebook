#!/usr/bin/env python3
"""Per-array read-out of kvhello IBS samples: the small arrays S, Q, W and the scratch row.

The program output of a run (FILE.txt) lists the address of the thread-local pool of every thread
("# thread N cpu C ... pool=0x..."). The pool holds four windows of 12,288 bytes: S, Q, W, scratch row.
This script sorts every sampled load and store by its data address into: K rows, V rows, the four windows,
and "other" (heap and stack), and prints per class the number of samples and the share that missed the
first-level data cache, for loads and for stores, plus the mean wait of a load miss in cycles.

usage: ibs_small_arrays.py LABEL=FILE.tsv.gz ... [--json OUT]
"""
import gzip
import json
import re
import sys

WIN = 3 * 4096
KV = 32768
KHALF = 16384
NAMES = ["K rows", "V rows", "S", "Q", "W", "scratch", "other"]


def facts(txt):
    lo = hi = None
    pools = []
    for line in open(txt):
        if line.startswith("# map ") and lo is None:
            m = re.match(r"# map ([0-9a-f]+)-([0-9a-f]+) ", line)
            if m:
                lo, hi = int(m.group(1), 16), int(m.group(2), 16)
        elif line.startswith("# thread "):
            m = re.search(r"pool=0x([0-9a-f]+)", line)
            if m:
                pools.append(int(m.group(1), 16))
        elif line.startswith("R "):
            break
    return lo, hi, sorted(pools)


def read(path):
    lo, hi, pools = facts(path.replace(".tsv.gz", ".txt"))
    acc = {n: {"ld": 0, "ld_miss": 0, "ld_lat": 0, "ld_l2miss": 0, "st": 0, "st_miss": 0} for n in NAMES}
    import bisect
    with gzip.open(path, "rt") as fh:
        next(fh)
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if int(f[2], 16) >> 47:
                continue
            ld, st = f[5] == "1", f[6] == "1"
            if not (ld or st):
                continue
            addr = int(f[18], 16)
            if lo <= addr < hi:
                name = "K rows" if (addr - lo) % KV < KHALF else "V rows"
            else:
                i = bisect.bisect_right(pools, addr) - 1
                name = "other"
                if i >= 0 and addr - pools[i] < 4 * WIN:
                    name = ("S", "Q", "W", "scratch")[(addr - pools[i]) // WIN]
            a = acc[name]
            miss = f[9] == "1"
            if ld:
                a["ld"] += 1
                a["ld_miss"] += miss
                if miss:
                    a["ld_lat"] += int(f[13])
                    a["ld_l2miss"] += f[10] == "1"
            else:
                a["st"] += 1
                a["st_miss"] += miss
    return acc


def main():
    args = sys.argv[1:]
    out_json = args[args.index("--json") + 1] if "--json" in args else None
    items = [a for a in args if "=" in a]
    res = {}
    for it in items:
        label, path = it.split("=", 1)
        res[label] = read(path)
    print("%-9s %-8s %9s %7s %8s %7s | %9s %7s" % ("array", "run", "loads", "miss %", "wait cyc", "L2m %", "stores", "miss %"))
    for n in NAMES:
        for label in res:
            a = res[label][n]
            print("%-9s %-8s %9d %7.2f %8.1f %7.1f | %9d %7.2f" % (
                n, label, a["ld"], 100.0 * a["ld_miss"] / max(1, a["ld"]), a["ld_lat"] / max(1, a["ld_miss"]),
                100.0 * a["ld_l2miss"] / max(1, a["ld_miss"]), a["st"], 100.0 * a["st_miss"] / max(1, a["st"])))
    if out_json:
        json.dump(res, open(out_json, "w"), indent=1)


if __name__ == "__main__":
    main()
