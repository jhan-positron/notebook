#!/usr/bin/env python3
"""verify-reading: compare every cell of the 14-pair table of the README results sub-section with recompute.json, and
judge each prediction (text of the 16:05 sub-section) by its own words. Reads only; writes table-check.txt."""
import json, re
from pathlib import Path
H = Path(__file__).parent
rc = json.loads((H / 'recompute.json').read_text())['pairs']
lines = Path('/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/README.md').read_text().splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith('### Gate-off test: results'))
rows = [l for l in lines[start:start + 60] if re.match(r'^\| [CDgopl] to [CDgopl] \|', l)]
assert len(rows) == 14, len(rows)
pre = next(i for i, l in enumerate(lines) if l.startswith('### Gate-off test: predicted results and the reading rule'))
print('prediction rows as written at 16:05 (README lines %d ff.):' % (pre + 1))
for l in lines[pre:pre + 20]:
    if l.startswith('| C to') or l.startswith('| g to') or l.startswith('| o to') or l.startswith('| D to'):
        print('   ', l.split('|')[1].strip(), '=>', l.split('|')[2].strip())
num = lambda s: float(s.replace('−', '-').replace('%', '').strip())
# the predictions, by the words of the 16:05 table
def held(x, y, r):
    m, lo, hi, v = r['mean'], r['lo'], r['hi'], r['verdict']
    if (x, y) == ('C', 'D'): return v == 'loss' and -3.4 <= m <= -2.4, 'loss, -2.4 to -3.4'
    if (x, y) in (('C', 'g'), ('C', 'o'), ('C', 'p')): return -2.0 <= m <= -0.9 and hi < 0 and v in ('loss', 'open'), 'mean -0.9 to -2.0, interval < 0, loss or open'
    if (x, y) in (('g', 'o'), ('g', 'p'), ('o', 'p')): return abs(m) < 0.9, 'mean inside +-0.9'
    if (x, y) == ('C', 'l'): return lo > -0.85 and hi < 0.85 and v == 'stable', 'whole interval inside +-0.85, stable'
    if (x, y) in (('o', 'l'), ('p', 'l')): return 0.9 <= m <= 2.0, '+0.9 to +2.0'
    if (x, y) in (('D', 'g'), ('D', 'o'), ('D', 'p')): return 0.6 <= m <= 1.6, '+0.6 to +1.6'
    if (x, y) == ('D', 'l'): return 2.4 <= m <= 3.6, '+2.4 to +3.6'
bad = 0; n_held = 0; out = []
for l in rows:
    c = [x.strip() for x in l.strip().strip('|').split('|')]
    pair, pred, mean, iv, per, verdict, sign, heldtxt = c
    x, y = pair.split(' to ')
    r = rc[f'{x}:{y}']
    lo, hi = [num(v) for v in iv.split(' to ')]
    pp = [num(v) for v in per.split()]
    ok = (abs(num(mean) - r['mean']) < 0.005 and abs(lo - r['lo']) < 0.005 and abs(hi - r['hi']) < 0.005
          and all(abs(a - b) < 0.005 for a, b in zip(pp, r['diffs'])) and r['verdict'] in verdict and sign == r['sign'])
    h, words = held(x, y, r)
    readme_h = heldtxt.startswith('yes')
    n_held += h
    if not ok or h != readme_h: bad += 1
    out.append('%-7s mean %+.4f (%+.4f to %+.4f) %-28s %-12s | README cells equal: %s | prediction (%s) held by my check: %s, README says: %s' % (
        pair, r['mean'], r['lo'], r['hi'], r['verdict'], r['sign'], ok, words, 'yes' if h else 'no', heldtxt))
out.append('rows with a difference between the README and my check: %d; predictions held by my check: %d of 14' % (bad, n_held))
out.append('margins: C to p upper end %+.4f against the limit -0.85 (distance %.4f); C to o upper end %+.4f; o to p lower end %+.4f against 0' % (
    rc['C:p']['hi'], -0.85 - rc['C:p']['hi'], rc['C:o']['hi'], rc['o:p']['lo']))
out.append('misses: p to l %.4f below 0.9; D to g %.4f above 1.6; D to p %.4f above 1.6' % (0.9 - rc['p:l']['mean'], rc['D:g']['mean'] - 1.6, rc['D:p']['mean'] - 1.6))
out.append('shares of the loss of the PR: o %.1f %%, p %.1f %%' % (100 * rc['C:o']['mean'] / rc['C:D']['mean'], 100 * rc['C:p']['mean'] / rc['C:D']['mean']))
print('\n'.join(out)); (H / 'table-check.txt').write_text('\n'.join(out) + '\n')
