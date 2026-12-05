# Recompute the first looks of the runtron blocks A1, A2, B1, B2, B3 from their JSON (read only).
import json, statistics as st
R = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/'
for n in ('A1', 'A2', 'B1', 'B2', 'B3'):
    d = json.load(open(R + n + '-look1.json'))
    A, B = d['runs_a'], d['runs_b']
    dd = [100 * (a['layer_us'] - b['layer_us']) / b['layer_us'] for a, b in zip(A, B)]
    m, sd = st.fmean(dd), st.stdev(dd)
    lo, hi = m - 2.09 * sd, m + 2.09 * sd
    T = d['T_percent']
    v = 'differs' if (lo > T or hi < -T) else ('same' if (-T < lo and hi < T) else 'open')
    print('%s %s: A %.3f us, B %.3f us, %+.3f %% (%+.3f to %+.3f), sd %.3f, pairs %s -> %s (stored %s); probe A %s B %s; users %s; dotter share %.1f %% to %.1f %%; join A %s' % (
        n, d['block'], st.fmean(a['layer_us'] for a in A), st.fmean(b['layer_us'] for b in B), m, lo, hi, sd, ' '.join('%+.3f' % x for x in dd), v, d['verdict'],
        sorted(set(tuple(a['probe']) for a in A)), sorted(set(tuple(b['probe']) for b in B)), sorted(set(a['users'] for a in A + B)),
        100 * min(a['dotter_share'] for a in A + B), 100 * max(a['dotter_share'] for a in A + B), ['%.0f' % a['join_us'] for a in A]))
