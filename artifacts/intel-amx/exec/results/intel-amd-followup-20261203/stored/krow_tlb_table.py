#!/usr/bin/env python3
"""Scout script (read only): K-row loads of the dot-product loop of build M, by cache level AND data-TLB level.

Input: the stored "perf script" text lists <run>.<engine>.mem.gz (AMD IBS op samples).
The instruction file offsets are those of build M (sha256 b2f272b7a728b502): kernel at vaddr 0x193eac0,
text segment file offset = vaddr - 0x1000 (readelf -lW), K-row reads at +0x19f5 +0x1a0b +0x1a13 +0x1a1b,
dot_q reads at +0x19d0 +0x19db +0x19e6 +0x19fc, score store at +0x1a4f (d1-andoria-07-G__M__p6900.txt).
"""
import collections, glob, gzip, json, re, sys

LINE = re.compile(r"^\s*(?P<comm>.+?)\s+(?P<tid>\d+)\s+\[(?P<cpu>\d+)\]\s+(?P<addr>[0-9a-f]+)\s+(?P<src>[0-9a-f]+)\s+\|OP (?P<op>[^|]*)\|LVL (?P<lvl>[^|]*)\|SNP (?P<snp>[^|]*)\|TLB (?P<tlb>[^|]*)\|LCK (?P<lck>[^|]*)\|BLK\s+(?P<blk>\S+)\s+(?P<weight>\d+)\s+(?P<ip>[0-9a-f]+)\s+\((?P<dso>.*?)(?:\+0x(?P<off>[0-9a-f]+))?\)\s*$")
KERNEL = 0x193eac0
SHIFT = 0x1000
WANT = {}
for kind, offs in (("k", (0x19f5, 0x1a0b, 0x1a13, 0x1a1b)), ("q", (0x19d0, 0x19db, 0x19e6, 0x19fc)), ("s", (0x1a4f,))):
    for i, o in enumerate(offs):
        WANT["%x" % (KERNEL + o - SHIFT)] = (kind, i)


def one(pattern):
    cross = {k: collections.Counter() for k in "kqs"}     # (lvl, tlb) -> n
    wsum = {k: collections.Counter() for k in "kqs"}      # (lvl, tlb) -> sum of weight
    ops = {k: collections.Counter() for k in "kqs"}
    raw = collections.Counter()
    nfiles = 0
    for f in sorted(glob.glob(pattern)):
        nfiles += 1
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                if "rinzler+0x193f" not in line:
                    continue
                key = WANT.get(line.rsplit("+0x", 1)[1].split(")")[0])
                if not key:
                    continue
                m = LINE.match(line)
                if not m or not m.group("comm").strip().endswith("worker"):
                    continue
                kind = key[0]
                o = m.group("op").strip()
                ops[kind][o] += 1
                if int(m.group("addr"), 16) == 0 or o not in ("LOAD", "STORE"):
                    continue
                c = (m.group("lvl").strip(), m.group("tlb").strip())
                cross[kind][c] += 1
                wsum[kind][c] += int(m.group("weight"))
                if kind == "k":
                    raw[(m.group("src"), c)] += 1
    return nfiles, cross, wsum, ops, raw


def main():
    out = {}
    for label, pattern in (a.split("=", 1) for a in sys.argv[1:]):
        nfiles, cross, wsum, ops, raw = one(pattern)
        print("== %s (%d files: %s)" % (label, nfiles, pattern))
        for kind, name in (("k", "K-row loads"), ("q", "dot_q loads"), ("s", "score stores")):
            tot = sum(cross[kind].values())
            print("   %s: %d samples with a data address; operations %s" % (name, tot, dict(ops[kind])))
            for (lvl, tlb), n in sorted(cross[kind].items(), key=lambda kv: -kv[1]):
                print("      LVL %-36s TLB %-8s %7d  %7.3f %%  mean weight %8.2f cycles" % (lvl, tlb, n, 100.0 * n / tot, wsum[kind][(lvl, tlb)] / n))
        print("   raw data_src values of the K-row loads: " + ", ".join("%s=%s/%s:%d" % (s, c[0], c[1], n) for (s, c), n in raw.most_common(12)))
        out[label] = {kind: {"%s | %s" % c: {"n": n, "weight_sum": wsum[kind][c]} for c, n in cross[kind].items()} for kind in "kqs"}
    json.dump(out, open(sys.argv[0].replace(".py", ".json"), "w"), indent=1)


if __name__ == "__main__":
    main()
