#!/usr/bin/env python3
"""Read-out of a run file of kvmini4.pt (lab copy of kvmini4 with one T line per thread) and of membw steps.
usage: kvmini4_pt_read.py FILE [--threads]
For every run it prints the mean over all threads and the means of the CPU groups (half A = CPUs below 144 on
socket 1, half B = CPUs 144-191; on socket 0: below 48 and 48-95): visit time with W at the fast place, row loop
time there, and the visit difference slow place minus fast place in ns and percent.
With --threads it also prints the percent of every thread."""
import sys, re, statistics as st
f = sys.argv[1]
show = '--threads' in sys.argv
runs = []; cur = None
for line in open(f):
    line = line.rstrip('\n')
    if line.startswith('== '):
        cur = {'label': line[3:], 'T': [], 'M': [], 'head': None, 'diff': None, 'prob': False}
        runs.append(cur)
    elif cur is None:
        continue
    elif line.startswith('T '):
        m = re.match(r'T\s+(\d+) cpu\s+(\d+) slice\s+(\d+) :\s+([\d.]+)\s+([\d.]+) :\s+([\d.]+)\s+([\d.]+) :\s+([+-][\d.]+) ns\s+([+-][\d.]+) %', line)
        cur['T'].append(tuple(float(x) for x in m.groups()))
    elif line.startswith('cpu '):
        p = line.split()
        cur['M'].append((int(p[1]), int(p[3]), float(p[4])))
    elif line.startswith('difference of the visit time'):
        cur['diff'] = line
    elif line.startswith('kvmini4:'):
        cur['head'] = line
    elif line.startswith('PROBLEM'):
        cur['prob'] = True
def half(cpu):
    if cpu < 48: return 's0 A (CPUs 0-47)'
    if cpu < 96: return 's0 B (CPUs 48-95)'
    if cpu < 144: return 'A (CPUs 96-143)'
    return 'B (CPUs 144-191)'
for r in runs:
    print('== ' + r['label'] + ('   PROBLEM' if r['prob'] else ''))
    if r['M']:
        groups = {}
        for cpu, node, g in r['M']: groups.setdefault(half(cpu), []).append(g)
        tot = sum(g for _, _, g in r['M'])
        nodes = sorted(set(n for _, n, _ in r['M']))
        print(f"   membw: {len(r['M'])} threads, total {tot:.1f} GB/s, buffers on node {nodes}; " +
              '; '.join(f"half {k}: {len(v)} threads, {sum(v):.1f} GB/s, {st.mean(v):.2f} per thread (min {min(v):.2f}, max {max(v):.2f})" for k, v in sorted(groups.items())))
        continue
    if r['diff']:
        m = re.search(r'([+-][\d.]+) ns = ([+-][\d.]+) % \(standard error ([\d.]+) %', r['diff'])
        print(f"   all threads: {m.group(1)} ns = {m.group(2)} % (standard error {m.group(3)} %)" + ('' if '1 GiB pages' in (r['head'] or '') else '   NOT 1 GiB PAGES'))
    if r['T']:
        groups = {}
        for t in r['T']: groups.setdefault(half(int(t[1])), []).append(t)
        for k, v in sorted(groups.items()):
            fast = [t[5] + t[6] for t in v]; rowf = [t[5] for t in v]; rows = [t[3] for t in v]
            softf = [t[6] for t in v]; softs = [t[4] for t in v]
            d = [t[7] for t in v]; p = [t[8] for t in v]
            thr = sorted(int(t[0]) for t in v)
            print(f"   half {k}: {len(v)} threads (numbers {thr[0]}-{thr[-1]}), visit {st.mean(fast):.0f} ns (row loop {st.mean(rowf):.0f}); "
                  f"difference {st.mean(d):+.1f} ns = {100*st.mean(d)/st.mean(fast):+.2f} % (row loop {st.mean(rows)-st.mean(rowf):+.1f} ns, softmax+V {st.mean(softs)-st.mean(softf):+.1f} ns); per thread {min(p):+.2f} to {max(p):+.2f} %")
            if show:
                print('      ' + ' '.join(f"{int(t[1])}:{t[8]:+.1f}" for t in sorted(v, key=lambda t: t[1])))
