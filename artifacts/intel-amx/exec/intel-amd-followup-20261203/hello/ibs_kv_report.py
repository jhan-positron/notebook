#!/usr/bin/env python3
"""Read-out of IBS sample files of kvhello (made by ibs-kv.sh and ibs_parse.py), one file per setting.

It keeps the samples of the worker threads and sorts every load by its data address:
  K row   the address lies in the K half of a kv block (first 16 KiB of every 32 KiB)
  V row   the address lies in the V half
  other   any other address (the arrays S, Q, W, the stack)
For the K-row loads it prints, per file:
  share of loads that missed the first-level data cache (DcMiss), and of those the share that also missed the
  second-level cache (L2Miss), the mean wait of a miss in cycles (DcMissLat), the share of the misses that found
  a fill of the line in work already (DcMissNoMabAlloc), the mean number of fills in work (OpDcMissOpenMemReqs),
  the shares of loads that missed the first-level and the second-level data TLB,
  the mean TagToRetCtr (cycles from the tag of the operation to its retirement) and CompToRetCtr.
Then the same numbers by the place of the K row: block of 16 rows (0 to 3) and row inside its 4 KiB page (0 to 15).

usage: ibs_kv_report.py LABEL=FILE.tsv.gz ... [--json OUT]
The program output of the same run (FILE.txt) must lie beside the sample file: it gives the kv address range.
"""
import gzip
import json
import re
import sys
from collections import defaultdict

KV = 32768
KHALF = 16384


def kv_range(txt):
    lo = hi = None
    kvoff = 0
    per = None
    for line in open(txt):
        if line.startswith("# kvhello"):
            m = re.search(r"kvoff=(\d+)", line)
            kvoff = int(m.group(1)) if m else 0
        elif "kv_bytes_per_thread=" in line:
            per = int(line.split("kv_bytes_per_thread=")[1].split()[0])
        elif line.startswith("# map ") and lo is None:
            m = re.match(r"# map ([0-9a-f]+)-([0-9a-f]+) ", line)
            if m:
                lo, hi = int(m.group(1), 16), int(m.group(2), 16)
        elif line.startswith("R "):
            break
    return lo, hi, kvoff, per


class Acc:
    __slots__ = ("n", "miss", "l2miss", "lat", "nomab", "open", "l1tlb", "l2tlb", "tag", "comp", "tlblat")

    def __init__(self):
        self.n = self.miss = self.l2miss = self.lat = self.nomab = self.open = 0
        self.l1tlb = self.l2tlb = self.tag = self.comp = self.tlblat = 0

    def add(self, f):
        self.n += 1
        dcmiss = f[9] == "1"
        self.miss += dcmiss
        if dcmiss:
            self.l2miss += f[10] == "1"
            self.lat += int(f[13])
            self.nomab += f[11] == "1"
            self.open += int(f[12])
        self.l1tlb += f[7] == "1"
        self.l2tlb += f[8] == "1"
        self.tlblat += int(f[14])
        self.tag += int(f[4])
        self.comp += int(f[3])

    def row(self):
        n = max(1, self.n)
        m = max(1, self.miss)
        return {"n": self.n, "miss_pct": 100.0 * self.miss / n, "l2miss_pct_of_miss": 100.0 * self.l2miss / m,
                "miss_lat": self.lat / m, "nomab_pct_of_miss": 100.0 * self.nomab / m, "open": self.open / m,
                "l1tlb_pct": 100.0 * self.l1tlb / n, "l2tlb_pct": 100.0 * self.l2tlb / n,
                "tag": self.tag / n, "comp": self.comp / n, "wait_per_load": self.lat / n}


def read(path):
    txt = path.replace(".tsv.gz", ".txt")
    lo, hi, kvoff, per = kv_range(txt)
    tot = defaultdict(int)
    k_all, v_all, other_ld, st_other = Acc(), Acc(), Acc(), Acc()
    by_blk = defaultdict(Acc)
    by_row = defaultdict(Acc)
    by_line = defaultdict(Acc)
    stbits = 0
    with gzip.open(path, "rt") as fh:
        next(fh)
        for line in fh:
            f = line.rstrip("\n").split("\t")
            ip = int(f[2], 16)
            if ip >> 47:
                tot["kernel"] += 1
                continue
            tot["user"] += 1
            ld, st = f[5] == "1", f[6] == "1"
            if not (ld or st):
                continue
            addr = int(f[18], 16)
            d3 = int(f[17], 16)
            if d3 & 0x1800:
                stbits += 1
            if lo is not None and lo + kvoff <= addr < hi:
                rel = (addr - lo - kvoff) % KV
                if ld:
                    if rel < KHALF:
                        row = rel // 256
                        k_all.add(f)
                        by_blk[row // 16].add(f)
                        by_row[row % 16].add(f)
                        by_line[(rel % 256) // 64].add(f)
                        tot["k_load"] += 1
                    else:
                        v_all.add(f)
                        tot["v_load"] += 1
            elif ld:
                other_ld.add(f)
                tot["other_load"] += 1
            elif st:
                st_other.add(f)
                tot["store"] += 1
    return {"file": path, "counts": dict(tot), "st_fwd_or_cancel_bits": stbits, "k": k_all.row(), "v": v_all.row(),
            "other_load": other_ld.row(), "store": st_other.row(),
            "by_block": {b: by_blk[b].row() for b in sorted(by_blk)},
            "by_row": {r: by_row[r].row() for r in sorted(by_row)},
            "by_line": {r: by_line[r].row() for r in sorted(by_line)}}


def fmt(r):
    return ("%7d %6.2f %6.1f %7.1f %6.1f %5.2f %7.4f %7.4f %7.1f %6.1f %7.2f" % (
        r["n"], r["miss_pct"], r["l2miss_pct_of_miss"], r["miss_lat"], r["nomab_pct_of_miss"], r["open"],
        r["l1tlb_pct"], r["l2tlb_pct"], r["tag"], r["comp"], r["wait_per_load"]))


HEAD = ("%7s %6s %6s %7s %6s %5s %7s %7s %7s %6s %7s" % (
    "loads", "miss%", "L2m%", "lat", "noMAB%", "open", "L1TLB%", "L2TLB%", "tag", "comp", "wait/ld"))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    out_json = args[args.index("--json") + 1] if "--json" in args else None
    items = [a for a in args if "=" in a]
    res = {}
    for it in items:
        label, path = it.split("=", 1)
        res[label] = read(path)
    print("columns: loads = samples, miss% = share that missed the first-level data cache, L2m% = share of these")
    print("misses that also missed the second-level cache, lat = mean cycles of a miss, noMAB% = share of the misses")
    print("that found a fill in work, open = fills in work, L1TLB% / L2TLB% = share of loads that missed the")
    print("first-level / second-level data TLB, tag / comp = mean TagToRetCtr / CompToRetCtr in cycles,")
    print("wait/ld = miss cycles per load (lat x miss share)")
    print()
    print("%-22s %s" % ("K-row loads", HEAD))
    for label in res:
        print("%-22s %s" % (label, fmt(res[label]["k"])))
    for part, title in (("v", "V-row loads"), ("other_load", "other loads"), ("store", "stores (not kv)")):
        if any(res[l][part]["n"] for l in res):
            print("%-22s %s" % (title, HEAD))
            for label in res:
                print("%-22s %s" % (label, fmt(res[label][part])))
    print()
    for label in res:
        c = res[label]["counts"]
        print("%-22s samples: user %d, kernel %d; K loads %d, V loads %d, other loads %d, stores %d; samples with a "
              "store-forward bit (bits 11, 12 of IbsOpData3): %d" % (
                  label, c.get("user", 0), c.get("kernel", 0), c.get("k_load", 0), c.get("v_load", 0),
                  c.get("other_load", 0), c.get("store", 0), res[label]["st_fwd_or_cancel_bits"]))
    for key, title in (("by_block", "K-row loads by block of 16 rows inside the visit"),
                       ("by_row", "K-row loads by row inside its 4 KiB page"),
                       ("by_line", "K-row loads by cache line inside the row")):
        print()
        print(title)
        print("%-22s %4s %s" % ("", "", HEAD))
        keys = sorted({k for l in res for k in res[l][key]})
        for k in keys:
            for label in res:
                if k in res[label][key]:
                    print("%-22s %4d %s" % (label, k, fmt(res[label][key][k])))
    if out_json:
        json.dump(res, open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
