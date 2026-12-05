#!/usr/bin/env python3
"""Read the page offset of v_star (the running output rows of one token and one KV head, 4096 bytes) and of m_star
from stored register samples of the nightly build y. Rule from my listing of the calling function (0x88f68c0):
in the update loop after the second kernel, 0x88f912c <= rip < 0x88f935b, rdx = v_star base of this visit (constant
in the loop), and for rip >= 0x88f9134 r13 + 4*head = m_star, r13 - 0x20000 + 4*head = s_star."""
import collections, sys
tsv, maps, prog = sys.argv[1:4]
LO, HI, R13 = 0x88F912C, 0x88F935B, 0x88F9134
base = None
for line in open(maps):
    f = line.split()
    if len(f) >= 6 and f[5].endswith(prog) and int(f[2], 16) == 0:
        base = int(f[0].split("-")[0], 16); break
head = None
per_thread = collections.defaultdict(set); m_thread = collections.defaultdict(set)
n = 0; allv = collections.Counter(); rows = []
for line in open(tsv):
    f = line.rstrip("\n").split("\t")
    if head is None:
        head = {c: i for i, c in enumerate(f)}; continue
    g = lambda c: int(f[head[c]], 16)
    rip = g("rip") - base
    if LO <= rip < HI:
        n += 1
        v = g("rdx"); per_thread[f[head["tid"]]].add(v % 4096); allv[v % 4096] += 1
        rows.append((f[head["sample"]], f[head["tid"]], hex(rip), v % 4096, v % 64, (g("r13") % 4096) if rip >= R13 else None, g("rsp") % 4096))
print("samples in the update loop: %d, threads: %d" % (n, len(per_thread)))
print("v_star base offsets modulo 4096 (samples): %s" % " ".join("%d(%d)" % kv for kv in sorted(allv.items())))
print("different offsets: %d; threads with more than one offset: %d; offsets that are not a multiple of 64: %d" % (
    len(allv), sum(len(s) > 1 for s in per_thread.values()), sum(c for o, c in allv.items() if o % 64)))
for r in rows:
    print("  sample %s tid %s rip %s: v_star offset %d (modulo 64: %d), m_star array offset %s, rsp offset %d" % r)
