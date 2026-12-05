#!/usr/bin/env python3
"""Per-CPU-group read-out of a kvhello raw scan file (R lines).
usage: halfread.py FILE [--split 144] [--by thread] [--per-thread]
Prints, for the threads below and at/above the split (by cpu or by thread index), the visit time at the median
setting and the difference of chosen W offsets against the median setting, in percent."""
import sys, statistics as st, collections
f = sys.argv[1]
split = 144; by = 'cpu'; per_thread = False
a = sys.argv[2:]
i = 0
while i < len(a):
    if a[i] == '--split': split = int(a[i+1]); i += 2
    elif a[i] == '--by': by = a[i+1]; i += 2
    elif a[i] == '--per-thread': per_thread = True; i += 1
    else: i += 1
tsc = None; cols = None
rows = []
for line in open(f):
    if line.startswith('# tsc_hz='):
        tsc = float(line.split('tsc_hz=')[1].split()[0])
    elif line.startswith('#cols'):
        cols = line.split()[1:]
    elif line.startswith('R '):
        v = line.split()[1:]
        rows.append(v)
ix = {c: k for k, c in enumerate(cols)}
ns = 1e9 / tsc
# per (set, thread): sum of ticks per visit
acc = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0])  # k, smv, pre, n
setoff = {}
thr_cpu = {}
for v in rows:
    s = int(v[ix['set']]); t = int(v[ix['thread']]); c = int(v[ix['cpu']]); vis = float(v[ix['visits']])
    setoff[s] = (int(v[ix['s_off']]), int(v[ix['q_off']]), int(v[ix['w_off']]))
    thr_cpu[t] = c
    e = acc[(s, t)]
    e[0] += float(v[ix['k_ticks']]) / vis; e[1] += float(v[ix['smv_ticks']]) / vis; e[2] += float(v[ix['pre_ticks']]) / vis; e[3] += 1
sets = sorted(setoff)
thr = sorted(thr_cpu)
def grp(t):
    key = thr_cpu[t] if by == 'cpu' else t
    return 0 if key < split else 1
print(f"file {f.split('/')[-1]}: {len(thr)} threads, {len(sets)} settings, split by {by} at {split}")
for g in (0, 1):
    ts = [t for t in thr if grp(t) == g]
    if not ts: continue
    vis = {}; kk = {}; sm = {}
    for s in sets:
        vals = [(acc[(s, t)][0] + acc[(s, t)][1] + acc[(s, t)][2]) / acc[(s, t)][3] for t in ts]
        vis[s] = st.mean(vals) * ns
        kk[s] = st.mean([(acc[(s, t)][0] + acc[(s, t)][2]) / acc[(s, t)][3] for t in ts]) * ns
        sm[s] = st.mean([acc[(s, t)][1] / acc[(s, t)][3] for t in ts]) * ns
    med = st.median(vis.values()); medk = st.median(kk.values()); meds = st.median(sm.values())
    pct = {s: 100 * (vis[s] - med) / med for s in sets}
    cpus = sorted(thr_cpu[t] for t in ts)
    print(f" group {g}: {len(ts)} threads, CPUs {cpus[0]}-{cpus[-1]}, median visit {med:.0f} ns (row loop {medk:.0f}, softmax+V {meds:.0f}); range {min(pct.values()):+.2f} to {max(pct.values()):+.2f} %")
    line = []
    for s in sets:
        so, qo, wo = setoff[s]
        line.append(f"{wo}:{pct[s]:+.2f}")
    # print first 12 and the largest 6
    print("   W offset:% of the visit, first 12 settings: " + "  ".join(line[:12]))
    top = sorted(sets, key=lambda s: -pct[s])[:6]
    print("   largest: " + "  ".join(f"{setoff[s][2]}:{pct[s]:+.2f} (row loop {100*(kk[s]-medk)/med:+.2f}, softmax {100*(sm[s]-meds)/med:+.2f})" for s in top))
if per_thread:
    s0 = sets[0]
    # reference: the setting with the median visit over all threads
    allv = {s: st.mean([(acc[(s, t)][0] + acc[(s, t)][1] + acc[(s, t)][2]) / acc[(s, t)][3] for t in thr]) for s in sets}
    ref = sorted(sets, key=lambda s: allv[s])[len(sets) // 2]
    print(f" per thread: setting W {setoff[s0][2]} against setting W {setoff[ref][2]} (median setting)")
    for t in thr:
        v0 = (acc[(s0, t)][0] + acc[(s0, t)][1] + acc[(s0, t)][2]) / acc[(s0, t)][3]
        v1 = (acc[(ref, t)][0] + acc[(ref, t)][1] + acc[(ref, t)][2]) / acc[(ref, t)][3]
        print(f"   thread {t:2d} cpu {thr_cpu[t]:3d}: {v1*ns:8.0f} ns at the median setting, W {setoff[s0][2]}: {100*(v0-v1)/v1:+6.2f} %")
