#!/usr/bin/env python3
"""Verifier: FUNC symbols of two builds matched by name; the address difference and the size difference.
Own .symtab reader (velf.py). Names that occur more than once (local functions) are matched in address order
when both builds have the same count; otherwise they are counted as not matched."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
(an, ap), (bn, bp) = [a.split('=', 1) for a in sys.argv[1:3]]
def funcs(path):
    e = Elf(path)
    t = e.by['.text']
    d = collections.defaultdict(list)
    n_all = 0
    for value, size, typ, bind, shndx, name in e.symbols():
        if typ == 2 and shndx != 0:
            n_all += 1
            d[name].append((value, size))
    for k in d: d[k].sort()
    return d, t, n_all
A, ta, na = funcs(ap); B, tb, nb = funcs(bp)
print('%s: .text 0x%x size 0x%x; defined FUNC symbols %d, distinct names %d' % (an, ta['addr'], ta['size'], na, len(A)))
print('%s: .text 0x%x size 0x%x; defined FUNC symbols %d, distinct names %d' % (bn, tb['addr'], tb['size'], nb, len(B)))
print('.text start difference: %d bytes; .text size difference: %d bytes' % (tb['addr'] - ta['addr'], tb['size'] - ta['size']))
pairs = []; unmatched = 0
for name in A:
    if name in B and len(A[name]) == len(B[name]):
        for (va, sa), (vb, sb) in zip(A[name], B[name]):
            pairs.append((va, sa, vb, sb, name))
    else:
        unmatched += len(A[name])
only_b = sum(len(B[n]) for n in B if n not in A)
print('matched symbols: %d; symbols of %s not matched: %d; names only in %s: %d symbols' % (len(pairs), an, unmatched, bn, only_b))
intext = [p for p in pairs if ta['addr'] <= p[0] < ta['addr'] + ta['size']]
print('matched symbols inside .text of %s: %d' % (an, len(intext)))
diffsize = [p for p in pairs if p[1] != p[3]]
print('matched symbols with another size: %d' % len(diffsize))
for va, sa, vb, sb, name in diffsize[:20]:
    print('   0x%x %d bytes in %s, 0x%x %d bytes in %s (%+d): %s' % (va, sa, an, vb, sb, bn, sb - sa, name[:150]))
groups = collections.defaultdict(list)
for p in intext:
    groups[p[2] - p[0]].append(p)
print('address difference (%s minus %s) of the matched symbols inside .text:' % (bn, an))
for delta in sorted(groups, key=lambda d: min(p[0] for p in groups[d])):
    g = groups[delta]
    lo = min(p[0] for p in g); hi = max(p[0] for p in g)
    print('   %+7d bytes (modulo 64: %2d, modulo 4096: %4d): %6d symbols, %s addresses 0x%x to 0x%x, code bytes %d' % (
        delta, delta % 64, delta % 4096, len(g), an, lo, hi, sum(p[1] for p in g)))
# monotonic check: is the delta a step function of the address?
intext.sort()
steps = [(intext[i][0], intext[i][2] - intext[i][0]) for i in range(len(intext)) if i == 0 or intext[i][2] - intext[i][0] != intext[i - 1][2] - intext[i - 1][0]]
print('places where the address difference changes (in address order): %d' % len(steps))
for a, d in steps[:20]:
    print('   from 0x%x on: %+d' % (a, d))
# named groups
for label, pat in (('Muse_Glimmer', 'Muse_Glimmer'), ('apply_page_range', 'apply_page_range'), ('thread_pool', 'thread_pool'), ('3llm', '3llm')):
    c = collections.Counter(p[2] - p[0] for p in intext if pat in p[4])
    print('   names with %-18s: %s' % (label, dict(c)))
