#!/usr/bin/env python3
"""Verifier (extra): where the hot functions of a Muse Glimmer decode lie in build D, and by how much they move in
build h. Hot functions: a stored profile of cell G on another AMD machine and another build (amd-fix-20261128,
andoria-11, arm M = swdbuild.m-d78690db, run G__M__p7101, engine 0-2). The profile gives names and cycle shares only.
The names are looked up in the symbol tables of the builds D and h (own ELF reader). This is an indication, not a
profile of build D or h on andoria-07."""
import sys, os, json, re, subprocess, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
(an, ap), (bn, bp) = [a.split('=', 1) for a in sys.argv[1:3]]
prof = json.load(open(sys.argv[3]))
tot = prof['cycles']
def shorten(name):                      # same idea as perf-funcs.py: template arguments and parameters dropped
    name = re.sub(r"\(anonymous namespace\)::", "", name)
    out = []; depth = 0
    for ch in name:
        if ch == '<':
            if depth == 0: out.append('<>')
            depth += 1
        elif ch == '>': depth -= 1
        elif depth == 0: out.append(ch)
    s = ''.join(out)
    return re.sub(r"\(.*\)( const)?$", "()", s)
def table(path):
    e = Elf(path)
    syms = [(v, s, n) for v, s, t, b, sh, n in e.symbols() if t == 2 and s > 0 and sh != 0]
    dem = subprocess.run(['c++filt'], input='\n'.join(n for _, _, n in syms), capture_output=True, text=True).stdout.split('\n')
    return [(v, s, n, shorten(d)) for (v, s, n), d in zip(syms, dem)]
TA, TB = table(ap), table(bp)
bname = collections.defaultdict(list)
for v, s, n, d in TB: bname[n].append(v)
byshort = collections.defaultdict(list)
for v, s, n, d in TA: byshort[d].append((v, s, n))
def rng(a): return 1 if a < 0x1a4d400 else (2 if a < 0x2516b80 else 3)
print('profile: %s' % sys.argv[3])
print('profile binary: %s; cycles %d' % (prof['binary'], tot))
share = collections.Counter(); rows = []
for fname, v in sorted(prof['functions'].items(), key=lambda kv: -kv[1]['cycles']):
    pct = 100.0 * v['cycles'] / tot
    cands = byshort.get(fname, [])
    # prefer the copies of the model and layout that cell G runs
    pick = [c for c in cands if 'Muse_Glimmer' in c[2] and 'tp4_min512_tensor' in c[2]] or [c for c in cands if 'Muse_Glimmer' in c[2]] or cands
    if not cands:
        share['not found by name in build %s' % an] += pct
        if pct >= 0.1: rows.append((pct, fname, 'not found by name', '', ''))
        continue
    rs = sorted(set(rng(c[0]) for c in pick))
    deltas = sorted(set((bname[c[2]][0] - c[0]) % 64 for c in pick if len(bname.get(c[2], [])) == 1))
    key = 'range %s' % '/'.join(map(str, rs))
    share[key] += pct
    if pct >= 0.1: rows.append((pct, fname, key, '%d copies of this name, %d taken' % (len(cands), len(pick)), 'address in %s minus %s, modulo 64: %s' % (bn, an, deltas)))
print('functions with at least 0.1 %% of the cycles:')
for pct, fname, key, n, dl in rows: print('  %6.2f %%  %-12s %-34s %s | %s' % (pct, key, n, fname[:95], dl))
print('share of the cycles by code range of build %s (range 1: before the 16-head QK kernel, moved by a multiple of 64 in build %s; range 2: moved by 16 modulo 64; range 3: multiple of 64):' % (an, bn))
for k, v in sorted(share.items()): print('  %-40s %6.2f %%' % (k, v))
