#!/usr/bin/env python3
"""verify-reading: recompute the 14 pairs of the gate-off test from the run records (not from analyze.py).
Rate of a run = mean over its 32 requests of the request field tps (capture interval). Pair = 100*(second/first-1)
per pass. Interval = mean +- t * sd / sqrt(n), t = two-sided 97.5 % Student t with n-1 degrees of freedom."""
import json, math, statistics, sys
from pathlib import Path
R = Path('/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07')
PASSES = [601, 602, 603, 604]
ARMS = list('CDgopl')
try:
    from scipy import stats
    def tq(n): return float(stats.t.ppf(1 - 0.0125, n - 1))
except Exception:
    def tq(n):
        assert n == 4
        return 4.176534845
rate, rounds, eng = {}, {}, {}
for a in ARMS:
    for p in PASSES:
        d = json.loads((R / 'l2' / f'G__{a}__p{p}.json').read_text())
        assert (R / 'l2' / f'G__{a}__p{p}.ok').exists()
        rq = d['requests']
        assert len(rq) == 32 and d['summary']['complete'] and not d['summary']['errors']
        rate[a, p] = statistics.fmean(r['tps'] for r in rq)
        assert abs(rate[a, p] - d['summary']['tps']) < 1e-9, (a, p)
        rounds[a, p] = [statistics.fmean(r['tps'] for r in rq if r['round'] == k) for k in range(4)]
        eng[a, p] = {e: statistics.fmean(r['tps'] for r in rq if r['engine'] == e) for e in sorted(set(r['engine'] for r in rq))}
def pair(x, y, src=rate):
    d = [100 * (src[y, p] / src[x, p] - 1) for p in PASSES]
    m, sd = statistics.fmean(d), statistics.stdev(d)
    h = tq(len(d)) * sd / math.sqrt(len(d))
    return d, m, sd, m - h, m + h
LIM = 0.85
TWO = {('C','o'),('C','p'),('C','l'),('g','o'),('g','p'),('o','p')}
def verdict(x, y, lo, hi):
    if (x, y) in TWO:
        return 'stable' if lo > -LIM and hi < LIM else 'loss' if hi < -LIM else 'gain' if lo > LIM else 'open'
    return 'loss' if hi < -LIM else 'no loss of the nightly size' if lo > -LIM else 'open'
def sign(lo, hi): return 'shows a loss' if hi < 0 else 'shows a gain' if lo > 0 else 'contains 0'
PAIRS = 'C:D,C:g,C:o,C:p,C:l,g:o,g:p,o:p,D:g,D:o,D:p,D:l,o:l,p:l'.split(',')
A = json.loads((R / 'analysis-gateoff.json').read_text())['cells']['G']
out = {'t': tq(4), 'rates': {a: {p: rate[a, p] for p in PASSES} for a in ARMS}, 'pairs': {}}
print('t value', tq(4))
for a in ARMS:
    print('arm', a, ' '.join('%.3f' % rate[a, p] for p in PASSES), 'mean %.3f' % statistics.fmean(rate[a, p] for p in PASSES),
          'json mean %.3f' % statistics.fmean(A['rates'][a].values()))
for q in PAIRS:
    x, y = q.split(':')
    d, m, sd, lo, hi = pair(x, y)
    v, s = verdict(x, y, lo, hi), sign(lo, hi)
    j = A['pairs'][f'{x}_{y}']
    same = abs(j['mean'] - m) < 1e-6 and abs(j['lo'] - lo) < 1e-4 and abs(j['hi'] - hi) < 1e-4 and j['verdict'] == v and j['sign'] == s
    out['pairs'][q] = dict(diffs=d, mean=m, sd=sd, lo=lo, hi=hi, verdict=v, sign=s, equals_json=same)
    print('%s to %s: %+.4f (%+.4f to %+.4f) sd %.3f  per pass %s  %s; %s  json-equal=%s' % (
        x, y, m, lo, hi, sd, ' '.join('%+.2f' % v_ for v_ in d), v, s, same))
json.dump({'t': out['t'], 'rates': {a: {str(p): rate[a, p] for p in PASSES} for a in ARMS}, 'pairs': out['pairs'],
           'rounds': {f'{a}_{p}': rounds[a, p] for a in ARMS for p in PASSES},
           'engines': {f'{a}_{p}': eng[a, p] for a in ARMS for p in PASSES}},
          open(Path(__file__).parent / 'recompute.json', 'w'), indent=1)
