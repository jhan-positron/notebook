#!/usr/bin/env python3
"""verify-reading: order of the runs of the passes 601 to 604 from l2-chain.log, deviation of each run from the mean
of its arm, and the first counted run of each earlier queue. Reads only."""
import json, re, statistics
from pathlib import Path
R = Path('/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07')
starts = []
for line in (R / 'l2-chain.log').read_text().splitlines():
    m = re.match(r'^(\S+Z) start G__([A-Za-z])__p(\d+) \(attempt (\d+)\)', line)
    if m:
        starts.append((m.group(1), m.group(2), int(m.group(3)), int(m.group(4))))
def rate(a, p):
    f = R / 'l2' / f'G__{a}__p{p}.json'
    return json.loads(f.read_text())['summary']['tps'] if f.exists() and (R / 'l2' / f'G__{a}__p{p}.ok').exists() else None
order = {}
for t, a, p, att in starts:
    if p < 9000:
        order.setdefault(p, []).append((t, a))
print('order and rate of the passes 601 to 604')
dev = {}
arms = 'CDgopl'
mean = {a: statistics.fmean(rate(a, p) for p in range(601, 605)) for a in arms}
for p in range(601, 605):
    print(' pass', p, ' '.join('%s@%s=%.3f(%+.2f%%)' % (a, t[11:19], rate(a, p), 100 * (rate(a, p) / mean[a] - 1)) for t, a in order[p]))
    for i, (t, a) in enumerate(order[p]):
        dev.setdefault(i + 1, []).append(100 * (rate(a, p) / mean[a] - 1))
for i in sorted(dev):
    print(' position %d: mean deviation %+.3f %%, values %s' % (i, statistics.fmean(dev[i]), ' '.join('%+.2f' % v for v in dev[i])))
print(' positions per arm:', {a: [[x for _, x in order[p]].index(a) + 1 for p in range(601, 605)] for a in arms})
# first counted run of each queue: deviation from the mean of the other runs of its arm in the same queue
queues = {'101': range(101, 105), '201': range(201, 205), '301': range(301, 305), '401': range(401, 405), '501': range(501, 505),
          '505': range(505, 509), '601': range(601, 605)}
print('first counted run of each queue against the other runs of its arm in the same queue')
for q, ps in queues.items():
    t, a = order[ps[0]][0]
    r0 = rate(a, ps[0]); others = [rate(a, p) for p in ps[1:]]
    print('  queue %s: arm %s first run %.3f, other runs %s, deviation from their mean %+.2f %%' % (
        q, a, r0, ' '.join('%.3f' % x for x in others), 100 * (r0 / statistics.fmean(others) - 1)))
# arm g over both days
print('arm g, all counted runs:', {p: round(rate('g', p), 3) for p in list(range(501, 505)) + list(range(601, 605))})
print('arm C, same passes   :', {p: round(rate('C', p), 3) for p in list(range(501, 505)) + list(range(601, 605))})
print('C to g per pass      :', {p: round(100 * (rate('g', p) / rate('C', p) - 1), 2) for p in list(range(501, 505)) + list(range(601, 605))})
# all arms at the place 4,032 across the record: rate and loss against C in the same pass
print('arms with s_pages at byte 4,032, loss against arm C per pass')
for a, pss in (('T', list(range(201, 205)) + list(range(301, 305)) + list(range(401, 405))), ('Q', range(401, 405)), ('g', list(range(501, 505)) + list(range(601, 605))),
               ('o', range(601, 605)), ('p', range(601, 605))):
    v = [100 * (rate(a, p) / rate('C', p) - 1) for p in pss]
    r = [rate(a, p) for p in pss]
    print('  arm %s: rate %.3f to %.3f, loss %+.2f to %+.2f, mean %+.2f (%d runs)' % (a, min(r), max(r), max(v), min(v), statistics.fmean(v), len(v)))
print('arms with s_pages at byte 1,984 (place of arm C), difference to arm C per pass')
for a, pss in (('W', range(301, 305)), ('Z', range(301, 305)), ('n', range(501, 505)), ('l', range(601, 605))):
    v = [100 * (rate(a, p) / rate('C', p) - 1) for p in pss]
    print('  arm %s: %+.2f to %+.2f, mean %+.2f (%d runs)' % (a, min(v), max(v), statistics.fmean(v), len(v)))
