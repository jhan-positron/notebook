# Own recompute of the runtron blocks (A1, A2, B1, B2, B3, S1) from the raw run logs, plus the load of all runs. Read only.
import glob, json, os, re, statistics as st
R = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/'
def rec(run):
    tot = fw = model = None; probe = None; rates = {}
    for line in open(R + 'rt/' + run + '.log', errors='replace'):
        m = re.search(r'attn_probe: s_pages offset (\d+), dot_q offset (\d+)', line)
        if m: probe = (int(m.group(1)), int(m.group(2)))
        m = re.search(r'\[Request (\d+)\] Generating (\d+) response tokens with (\d+) context took ([0-9.]+) s at ([0-9.]+) average tok/s', line)
        if m: rates[int(m.group(1))] = float(m.group(5))
        if line.startswith('[attn-stats] '):
            head, _, rest = line[len('[attn-stats] '):].partition(': ')
            if head.startswith('model '): model = json.loads(rest)
            elif head == 'decode_like totals' or head.startswith('decode_like') and head.endswith(' totals'): tot = json.loads(rest)
            elif head.startswith('decode_like') and head.endswith(' forwards'): fw = json.loads(rest)
    hz = float(model['tsc_hz'])
    avx = tot['ready_avx_k_tokens'] + tot['pending_avx_k_tokens']; amx = tot['ready_amx_k_tokens'] + tot['pending_amx_k_tokens']
    return dict(run=run, layer=tot['period_cycles_w0'] / tot['period_count_w0'] / hz * 1e6, join=tot['join_wait_cycles'] / tot['period_count_w0'] / hz * 1e6,
                probe=probe, users=len(rates), tps=st.fmean(rates.values()), share=100 * avx / (avx + amx), amx_avail=model.get('amx_available'))
F = {4: 2.09, 8: 1.00}
def pairs(block, passes, T=1.17):
    A = [rec('%s__p%d__a' % (block, p)) for p in passes]; B = [rec('%s__p%d__b' % (block, p)) for p in passes]
    d = [100 * (a['layer'] - b['layer']) / b['layer'] for a, b in zip(A, B)]
    n = len(d); m, sd = st.fmean(d), st.stdev(d); lo, hi = m - F[n] * sd, m + F[n] * sd
    v = 'differs' if (lo > T or hi < -T) else ('same' if (-T < lo and hi < T) else 'open')
    print('== %s passes %s: A %.3f B %.3f us | %s | %+.3f %% (%+.3f %% to %+.3f %%) sd %.3f -> %s' % (block, passes, st.fmean(a['layer'] for a in A), st.fmean(b['layer'] for b in B), ' '.join('%+.3f' % x for x in d), m, lo, hi, sd, v))
    print('   offsets A %s B %s | users %s | dotter share %.1f %% to %.1f %% | amx_available %s' % (sorted(set(a['probe'] for a in A)), sorted(set(b['probe'] for b in B)), sorted(set(r['users'] for r in A + B)), min(r['share'] for r in A + B), max(r['share'] for r in A + B), sorted(set(str(r['amx_avail']) for r in A + B))))
    print('   side A runs:', ' '.join('%.2f' % a['layer'] for a in A), '| side B runs:', ' '.join('%.2f' % b['layer'] for b in B))
    return A, B
pairs('A1-off-u4', [1, 2, 3, 4]); pairs('A1-off-u4', [1, 2, 3, 9]); pairs('A2-on-u4', [1, 2, 3, 4])
pairs('B1-off-u4', [1, 2, 3, 4]); b1a, b1b = pairs('B1-off-u4', list(range(1, 9)))
pairs('B2-off-u4', [1, 2, 3, 4]); pairs('B3-on-u4', [1, 2, 3, 4]); pairs('B3-on-u4', list(range(1, 9)))
# scan
runs = sorted(os.path.basename(f)[:-4] for f in glob.glob(R + 'rt/S1-off-u4__*.log'))
pts = {}; refs = []
for r in runs:
    x = rec(r)
    if '__ref' in r: refs.append(x)
    else: pts[x['probe'][0]] = x
print('== scan S1: %d points, %d reference runs; dot_q offsets %s' % (len(pts), len(refs), sorted(set(p['probe'][1] for p in pts.values()))))
for s in sorted(pts): print('   s_pages %4d: %.2f us  rate %.2f  join %.0f us' % (s, pts[s]['layer'], pts[s]['tps'], pts[s]['join']))
print('   refs:', ['%.2f' % r['layer'] for r in refs], [r['probe'] for r in refs])
low = [pts[s]['layer'] for s in (0, 256, 512)]
o13 = [pts[s]['layer'] for s in sorted(pts) if s > 512]; o12 = [pts[s]['layer'] for s in sorted(pts) if s > 512 and s != 2560]
f15 = [pts[s]['layer'] for s in sorted(pts) if s != 2560]
print('   mean(0,256,512) %.3f | vs mean of 13 others %+.3f %% | vs mean of 12 others (no 2560) %+.3f %%' % (st.fmean(low), 100 * (st.fmean(low) / st.fmean(o13) - 1), 100 * (st.fmean(low) / st.fmean(o12) - 1)))
print('   2560: %.2f us = %+.2f %% vs mean of the 15 others (%.2f); 15 others %.2f to %.2f' % (pts[2560]['layer'], 100 * (pts[2560]['layer'] / st.fmean(f15) - 1), st.fmean(f15), min(f15), max(f15)))
# all AMX-off timed runs, and the layout 2560/2304
alloff = []
for f in sorted(glob.glob(R + 'rt/*.log')):
    n = os.path.basename(f)[:-4]
    if n.startswith('P__'): continue
    x = rec(n)
    if x['share'] > 99: alloff.append(x)
print('== timed AMX-off runtron runs: %d' % len(alloff))
lay = [x for x in alloff if x['probe'] == (2560, 2304)]
print('   runs at layout s_pages 2560 / dot_q 2304 (AMX off): %d: %s' % (len(lay), ' '.join('%s=%.2f' % (x['run'].replace('-off-u4', ''), x['layer']) for x in lay)))
others = sorted(x['layer'] for x in alloff if x['layer'] < 238)
print('   %d runs %.2f to %.2f us; above: %s' % (len(others), others[0], others[-1], ['%s %.2f' % (x['run'], x['layer']) for x in alloff if x['layer'] >= 238]))
b = st.fmean(x['layer'] for x in b1b)
for x in lay:
    if x['layer'] >= 238: print('   slow run %s: %.2f us; vs mean of the 51 normal runs %+.2f %%; vs mean of B1 side B %+.2f %%' % (x['run'], x['layer'], 100 * (x['layer'] / st.fmean(others) - 1), 100 * (x['layer'] / b - 1)))
# load of the runtron runs
s0 = []; s1 = []; app = []
for f in sorted(glob.glob(R + 'load/*.txt')):
    t = open(f, errors='replace').read()
    a = re.search(r'^socket0\s+\d+\s+([0-9.]+)%', t, re.M); b = re.search(r'^socket1\s+\d+\s+([0-9.]+)%', t, re.M); c = re.search(r'^our-app-cores\s+\d+\s+([0-9.]+)%', t, re.M)
    s0.append(float(a.group(1))); s1.append(float(b.group(1))); app.append(float(c.group(1)))
print('== load snapshots of runtron runs: %d files | socket0 %.1f to %.1f %% | socket1 %.1f to %.1f %% | our app cores %.1f to %.1f %%' % (len(s0), min(s0), max(s0), min(s1), max(s1), min(app), max(app)))
n0 = []; n1 = []
L2 = R + 'l2/'
for f in sorted(glob.glob(L2 + '*.txt')):
    first = [l for l in open(f, errors='replace').read().split('\n') if l.startswith('load: ')][0]
    n0.append(float(re.search(r'busy_node0=([0-9.]+)%', first).group(1))); n1.append(float(re.search(r'busy_node1=([0-9.]+)%', first).group(1)))
print('== load lines of rinzler runs: %d records | node0 %.2f to %.2f %% | node1 %.2f to %.2f %%' % (len(n0), min(n0), max(n0), min(n1), max(n1)))
