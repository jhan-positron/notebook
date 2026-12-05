# Recompute the read-out of the Intel scan S1 from S1-scan.json (read only).
import json, statistics as st
R = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/'
d = json.load(open(R + 'S1-scan.json'))
print('top keys:', [k for k in d if k != 'points'])
for k in d:
    if k != 'points':
        print(k, '=', d[k])
pts = {}
refs = []
for p in d['points']:
    s, q = p['probe']
    name = p['run']
    if '__ref' in name:
        refs.append((name, p['layer_us'], p['tps'], p['join_us']))
    else:
        pts[s] = (p['layer_us'], p['tps'], p['join_us'], q, p['users'], p['dotter_share'])
print('number of scan points', len(pts), 'refs', len(refs))
for s in sorted(pts):
    print(s, '%.2f us' % pts[s][0], 'tps %.2f' % pts[s][1], 'join %.0f' % pts[s][2], 'q', pts[s][3])
for r in refs:
    print(r)
low = [pts[s][0] for s in (0, 256, 512)]
others13 = [pts[s][0] for s in sorted(pts) if s > 512]
others12 = [pts[s][0] for s in sorted(pts) if s > 512 and s != 2560]
m = st.mean
print('mean 0..512 = %.3f' % m(low))
print('mean of the 13 other offsets = %.3f, diff = %+.3f %%' % (m(others13), 100 * (m(low) / m(others13) - 1)))
print('mean of the 12 other offsets (without 2560) = %.3f, diff = %+.3f %%' % (m(others12), 100 * (m(low) / m(others12) - 1)))
fifteen = [pts[s][0] for s in sorted(pts) if s != 2560]
print('15 points: min %.2f max %.2f mean %.2f span %.2f %%' % (min(fifteen), max(fifteen), m(fifteen), 100 * (max(fifteen) - min(fifteen)) / m(fifteen)))
print('2560 point: %.2f us, %+.2f %% against the mean of the 15 others' % (pts[2560][0], 100 * (pts[2560][0] / m(fifteen) - 1)))
# AMD-style statistic on the Intel scan: each low point against the median of the offsets 768..3840
med13 = st.median(others13)
print('median of 768..3840 (13 points) = %.2f; low points against it: ' % med13, ['%+.2f %%' % (100 * (x / med13 - 1)) for x in low])
