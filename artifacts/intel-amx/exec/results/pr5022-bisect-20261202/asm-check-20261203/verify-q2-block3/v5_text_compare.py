#!/usr/bin/env python3
"""Verifier (extra): all code bytes of two builds, compared range by range with the known address shift.
The code of build h is the code of build D moved by three constant shifts (v5_symbol_shift.py), with one function
of another size between range 1 and range 2. For each range: bytes that differ, places (differing bytes less than
4 bytes apart are one place), the length of the places. A place of at most 4 bytes fits an address field (rel32)
of one instruction. Longer places are listed with the function that holds them."""
import sys, os, bisect, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
(an, ap), (bn, bp) = [a.split('=', 1) for a in sys.argv[1:3]]
A, B = Elf(ap), Elf(bp)
ta, tb = A.by['.text'], B.by['.text']
xa = np.frombuffer(A.m, dtype=np.uint8, count=ta['size'], offset=ta['off'])
xb = np.frombuffer(B.m, dtype=np.uint8, count=tb['size'], offset=tb['off'])
syms = sorted((v, s, n) for v, s, t, b, sh, n in A.symbols() if t == 2 and s > 0 and ta['addr'] <= v < ta['addr'] + ta['size'])
starts = [s[0] for s in syms]
def fn(a):
    i = bisect.bisect_right(starts, a) - 1
    if i >= 0 and syms[i][0] <= a < syms[i][0] + syms[i][1]: return syms[i]
    return None
# ranges in addresses of build A: (first, last+1, shift)
qk16 = [s for s in syms if 'qk_rowmajor_128x4ILm16E' in s[2]][0]
R = [(ta['addr'], qk16[0], 26560), (0x1a4d900, 0x2516880 + 1, 26768), (0x2516b80, ta['addr'] + ta['size'], 26752)]
# widen range 2 to the last byte of its last function, and report the gap to range 3
last2 = fn(0x2516880); R[1] = (R[1][0], last2[0] + last2[1], 26768)
print('%s .text 0x%x, %d bytes; %s .text 0x%x, %d bytes' % (an, ta['addr'], ta['size'], bn, tb['addr'], tb['size']))
tot_bytes = tot_diff = tot_places = 0; lens = collections.Counter(); longp = []; funcs_diff = set(); funcs_long = collections.Counter()
for lo, hi, sh in R:
    a = xa[lo - ta['addr']:hi - ta['addr']]
    b0 = lo + sh - tb['addr']
    b = xb[b0:b0 + (hi - lo)]
    d = np.flatnonzero(a != b)
    if len(d):
        brk = np.flatnonzero(np.diff(d) >= 4)
        first = np.concatenate(([d[0]], d[brk + 1])); last = np.concatenate((d[brk], [d[-1]]))
        ln = last - first + 1
    else:
        first = last = ln = np.array([], dtype=np.int64)
    c = collections.Counter(ln.tolist())
    lens.update(c)
    print('range %s 0x%x to 0x%x (%d bytes), shift %+d: %d bytes differ (%.3f %%) in %d places; places longer than 4 bytes: %d' % (
        an, lo, hi, hi - lo, sh, len(d), 100.0 * len(d) / (hi - lo), len(ln), int((ln > 4).sum())))
    tot_bytes += hi - lo; tot_diff += len(d); tot_places += len(ln)
    for f, l in zip(first[ln > 4].tolist(), ln[ln > 4].tolist()):
        s = fn(lo + f); longp.append((lo + f, l, s)); funcs_long[s[2] if s else '(between functions)'] += 1
    # functions with any differing byte
    idx = np.searchsorted(np.array(starts), lo + d, side='right') - 1
    funcs_diff.update(np.unique(idx).tolist())
print('all three ranges: %d code bytes compared (%.2f %% of .text of %s), %d differ (%.3f %%) in %d places' % (
    tot_bytes, 100.0 * tot_bytes / ta['size'], an, tot_diff, 100.0 * tot_diff / tot_bytes, tot_places))
print('length of the places (span from the first to the last differing byte): %s' % dict(sorted(lens.items())))
print('function symbols of %s in .text: %d; with at least one differing byte: %d; with identical bytes: %d' % (an, len(syms), len(funcs_diff), len(syms) - len(funcs_diff)))
print('places longer than 4 bytes: %d, in %d functions' % (len(longp), len(funcs_long)))
for name, n in funcs_long.most_common(25): print('   %4d  %s' % (n, name[:150]))
mg = [i for i, s in enumerate(syms) if 'Muse_Glimmer' in s[2]]
print('functions with Muse_Glimmer in the name: %d; with a place longer than 4 bytes: %d' % (len(mg), sum(1 for i in mg if syms[i][2] in funcs_long)))
