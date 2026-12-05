#!/usr/bin/env python3
"""design-review of the gate-off run design (2026-12-04): compare the function symbols of two builds.
Input: two files with the output of "nm --print-size --defined-only <rinzler>". A function = a symbol of type t, T,
w or W with a size. For every function name that both builds hold exactly once the script compares size and address.
Usage: nmcmp.py NAME=<nm file> NAME=<nm file>"""
import collections, sys
def load(p):
    d = collections.defaultdict(list)
    for line in open(p, errors="replace"):
        f = line.rstrip("\n").split(" ", 3)
        if len(f) == 4 and f[2] in "tTwW":
            d[f[3]].append((int(f[0], 16), int(f[1], 16)))
    return d
(an, ap), (bn, bp) = (a.split("=", 1) for a in sys.argv[1:3])
A, B = load(ap), load(bp)
onlyA = [k for k in A if k not in B]; onlyB = [k for k in B if k not in A]
both = [k for k in A if k in B and len(A[k]) == 1 and len(B[k]) == 1]
size_diff = [(k, A[k][0][1], B[k][0][1]) for k in both if A[k][0][1] != B[k][0][1]]
shift = collections.Counter(B[k][0][0] - A[k][0][0] for k in both)
m64 = sum(1 for k in both if (B[k][0][0] - A[k][0][0]) % 64)
m4096 = sum(1 for k in both if (B[k][0][0] - A[k][0][0]) % 4096)
same = sum(1 for k in both if B[k][0][0] == A[k][0][0])
print("%s against %s: functions with a unique name in both builds: %d" % (an, bn, len(both)))
print("   functions only in %s: %d; only in %s: %d" % (an, len(onlyA), bn, len(onlyB)))
for k in sorted(onlyA)[:40]: print("      only in %s: size %6d  %s" % (an, A[k][0][1], k[:230]))
for k in sorted(onlyB)[:40]: print("      only in %s: size %6d  %s" % (bn, B[k][0][1], k[:230]))
print("   functions with another size: %d (sum of the size changes %+d bytes)" % (len(size_diff), sum(b - a for _, a, b in size_diff)))
for k, a, b in sorted(size_diff, key=lambda x: -abs(x[2] - x[1]))[:40]: print("      %6d -> %6d (%+d)  %s" % (a, b, b - a, k[:230]))
print("   functions at the same address: %d; at another address: %d" % (same, len(both) - same))
print("   address differs modulo 64 bytes: %d; modulo 4,096 bytes: %d" % (m64, m4096))
print("   most frequent address shifts (bytes: functions): %s" % ", ".join("%+d: %d" % x for x in shift.most_common(8)))
lo = min(A[k][0][0] for k in both if B[k][0][0] != A[k][0][0]) if same != len(both) else None
print("   lowest address in %s of a function that moved: %s" % (an, hex(lo) if lo else "-"))
