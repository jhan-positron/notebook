#!/usr/bin/env python3
"""K-row reads of the op window, split by the place of the sample inside its thread's list.

The sample lists hold no time. The samples of one thread stand in time order, and the op window takes one sample
per 1,000,000 operations of the thread. So the place of a sample in the list of its thread says how far the
thread was through its operations of the window. The context of a request grows through the window, so a
quarter of the list is a range of context lengths. Use: kcap_timesplit.py L2DIR RUN[,RUN...] [ibsop|ibscyc]
"""
import gzip, sys, collections

# the 4 K-row read instructions of build E: addresses 0x1940d0c, 0x1940d1f, 0x1940d27, 0x1940d2f.
# The lists hold the file offset, which is the address minus 0x1000.
K = {"%x" % (a - 0x1000) for a in (0x1940d0c, 0x1940d1f, 0x1940d27, 0x1940d2f)}
NQ = 4

def one_list(path):
    per_tid = collections.defaultdict(list)          # tid -> [(is_k, dcmiss, l2miss, l1tlb, lat)]
    with gzip.open(path, "rt") as f:
        head = f.readline().rstrip("\n").split("\t")
        ix = {n: i for i, n in enumerate(head)}
        for line in f:
            c = line.rstrip("\n").split("\t")
            isk = c[ix["off"]] in K and c[ix["ld"]] == "1"
            per_tid[c[ix["tid"]]].append((isk, int(c[ix["dcmiss"]]), int(c[ix["l2miss"]]),
                                          int(c[ix["l1tlb"]]), int(c[ix["lat"]])) if isk else None)
    out = [[0, 0, 0, 0, 0] for _ in range(NQ)]       # n, dcmiss, l2miss, l1tlb, lat
    for tid, rows in per_tid.items():
        n = len(rows)
        for i, r in enumerate(rows):
            if r is None:
                continue
            q = min(NQ - 1, i * NQ // n)
            o = out[q]
            o[0] += 1; o[1] += r[1]; o[2] += (r[1] and r[2]); o[3] += r[3]; o[4] += r[4]
    return out

def main():
    l2dir, runs = sys.argv[1], sys.argv[2].split(",")
    mode = sys.argv[3] if len(sys.argv) > 3 else "ibsop"
    print(f"K-row reads, {mode} window, by quarter of the sample list of each thread (quarter 1 = earliest)")
    print("run            quarter   samples  L1 miss %  of these also L2 miss %  wait per read (cycles)  L1 TLB misses")
    for run in runs:
        tot = [[0, 0, 0, 0, 0] for _ in range(NQ)]
        for eng in ("0-2", "1-2"):
            o = one_list(f"{l2dir}/logs/{run}.{eng}.{mode}.tsv.gz")
            for q in range(NQ):
                for j in range(5):
                    tot[q][j] += o[q][j]
        for q in range(NQ):
            n, m, m2, t, lat = tot[q]
            print(f"{run:14s} {q + 1:7d} {n:9d} {100.0 * m / n:10.3f} {100.0 * m2 / max(m, 1):24.2f} "
                  f"{lat / n:23.2f} {t:14d}")

main()
