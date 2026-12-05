#!/usr/bin/env python3
"""Step 5 of the Q2 check, extra: every function symbol of build D (PR 5022) against build h (PR 5022 with block 3
taken out), from "nm --print-size --defined-only" of both builds.

It prints: how many function symbols exist in both builds, which ones differ in size, and the distribution of the
address difference (address in h minus address in D). A symbol name that occurs more than once in a build (local
symbols of several object files) is matched by its order of address.
Usage: s5_symbol_compare.py <nm output of D> <nm output of h>
"""
import collections, sys

def read(path):
    by = collections.defaultdict(list)
    for line in open(path):
        p = line.split()
        if len(p) == 4 and p[2] in "TtWw":
            by[p[3]].append((int(p[0], 16), int(p[1], 16)))
    for v in by.values():
        v.sort()
    return by

a, b = read(sys.argv[1]), read(sys.argv[2])
only_a = [n for n in a if n not in b]
only_b = [n for n in b if n not in a]
pairs, diff_count = [], 0
for n in a:
    if n in b:
        if len(a[n]) != len(b[n]):
            diff_count += 1
            continue
        for (aa, asz), (ba, bsz) in zip(a[n], b[n]):
            pairs.append((aa, asz, ba, bsz, n))
print("function symbols (types T, t, W, w): D %d names, h %d names; only in D %d, only in h %d; names with another count of copies %d" % (
    len(a), len(b), len(only_a), len(only_b), diff_count))
for n in only_a[:10]: print("   only in D:", n[:140])
for n in only_b[:10]: print("   only in h:", n[:140])
print("matched function symbols: %d" % len(pairs))
size_diff = [p for p in pairs if p[1] != p[3]]
print("matched symbols with another size: %d" % len(size_diff))
for aa, asz, ba, bsz, n in sorted(size_diff)[:20]:
    print("   0x%x %d bytes in D, 0x%x %d bytes in h (%+d): %s" % (aa, asz, ba, bsz, bsz - asz, n[:150]))
delta = collections.Counter(ba - aa for aa, asz, ba, bsz, n in pairs if aa)
print("address in h minus address in D, count of symbols per value (the 8 most frequent values):")
for d, c in delta.most_common(8):
    grp = [p for p in pairs if p[0] and p[2] - p[0] == d]
    print("   %+7d bytes (modulo 64: %2d, modulo 4096: %4d): %6d symbols, addresses in D from 0x%x to 0x%x" % (
        d, d % 64, d % 4096, c, min(p[0] for p in grp), max(p[0] for p in grp)))
print("number of different values: %d" % len(delta))
