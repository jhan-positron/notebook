# Own recompute of the AMD scan SE (1) on andoria-b1a3 from the raw timer files and run records. Read only.
import glob, json, os, re, statistics as st, importlib.util, sys
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('rr', os.path.join(here, 'recompute_rinzler.py'))
src = open(os.path.join(here, 'recompute_rinzler.py')).read().split("I = '/home")[0]
ns = {}; exec(src, ns)
M = '/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2'
passes = list(range(15200, 15216)) + [15251, 15253, 15255, 15281]
pts = {}
for p in passes:
    r = ns['run'](M, 'G__T__p%d' % p)
    env = ' '.join(r['env'])
    s = int(re.search(r'TRON_PROBE_S_OFFSET=(\d+)', env).group(1)); q = re.search(r'TRON_PROBE_Q_OFFSET=(\d+)', env)
    pts[s] = (r['layer'], p, env, r['sha'], len(r['es']), r['ok'])
envs = sorted(set(re.sub(r'TRON_PROBE_S_OFFSET=\d+', 'TRON_PROBE_S_OFFSET=<s>', v[2]) for v in pts.values()))
print('points:', len(pts), '| env forms:', envs, '| sha:', sorted(set(x for v in pts.values() for x in v[3])), '| engines:', sorted(set(v[4] for v in pts.values())), '| ok:', all(v[5] for v in pts.values()))
for s in sorted(pts): print('  s_pages %4d  %.2f us  (pass %d)' % (s, pts[s][0], pts[s][1]))
slow = [pts[s][0] for s in sorted(pts) if s <= 640]; fast = [pts[s][0] for s in sorted(pts) if 768 <= s <= 3840]
med = st.median(fast)
print('slow range (0..640): %d points %.2f to %.2f us, median %.2f' % (len(slow), min(slow), max(slow), st.median(slow)))
print('fast range (768..3840): %d points %.2f to %.2f us, median %.2f' % (len(fast), min(fast), max(fast), med))
print('slow range against the median of the fast range: %+.2f %% to %+.2f %%' % (100 * (min(slow) / med - 1), 100 * (max(slow) / med - 1)))
print('2560: %.2f us = %+.2f %%; 3968: %.2f us = %+.2f %%' % (pts[2560][0], 100 * (pts[2560][0] / med - 1), pts[3968][0], 100 * (pts[3968][0] / med - 1)))
