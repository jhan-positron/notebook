#!/usr/bin/env python3
"""Verifier (extra): the places longer than 4 bytes of v5_text_compare.py, looked at as instructions.
For a sample of them the instructions of both builds are printed. Then all of them are classified by the pair of
instructions that holds them."""
import sys, os, bisect, collections, re, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
(an, ap), (bn, bp) = [a.split('=', 1) for a in sys.argv[1:3]]
A, B = Elf(ap), Elf(bp)
ta, tb = A.by['.text'], B.by['.text']
xa = np.frombuffer(A.m, dtype=np.uint8, count=ta['size'], offset=ta['off'])
xb = np.frombuffer(B.m, dtype=np.uint8, count=tb['size'], offset=tb['off'])
syms = sorted((v, s, n) for v, s, t, b, sh, n in A.symbols() if t == 2 and s > 0 and ta['addr'] <= v < ta['addr'] + ta['size'])
starts = [s[0] for s in syms]
def fn(a):
    i = bisect.bisect_right(starts, a) - 1
    return syms[i] if i >= 0 and syms[i][0] <= a < syms[i][0] + syms[i][1] else None
R = [(ta['addr'], 0x1a4d400, 26560), (0x1a4d900, 0x2516b58, 26768), (0x2516b80, ta['addr'] + ta['size'], 26752)]
places = []
for lo, hi, sh in R:
    a = xa[lo - ta['addr']:hi - ta['addr']]; b0 = lo + sh - tb['addr']; b = xb[b0:b0 + (hi - lo)]
    d = np.flatnonzero(a != b)
    brk = np.flatnonzero(np.diff(d) >= 4)
    first = np.concatenate(([d[0]], d[brk + 1])); last = np.concatenate((d[brk], [d[-1]])); ln = last - first + 1
    for f, l in zip(first[ln > 4].tolist(), ln[ln > 4].tolist()): places.append((lo + f, l, sh))
def dis(path, start, stop):
    out = subprocess.run(['objdump', '-d', '-M', 'intel', '--insn-width=12', '--start-address=%d' % start, '--stop-address=%d' % stop, path], capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(.*)$', line)
        if m: res.append((int(m.group(1), 16), m.group(2).replace(' ', ''), re.sub(r'\s+', ' ', m.group(3).strip())))
    return res
print('places longer than 4 bytes: %d' % len(places))
# group the places by function, disassemble each function once (only functions with such places: about 1,070)
byfn = collections.defaultdict(list)
for a, l, sh in places:
    s = fn(a)
    if s: byfn[s].append((a, l, sh))
kinds = collections.Counter(); shown = 0; imm = collections.Counter(); mgk = collections.Counter()
for s in sorted(byfn):
    sh = byfn[s][0][2]
    LA = dis(ap, s[0], s[0] + s[1]); LB = dis(bp, s[0] + sh, s[0] + sh + s[1])
    if len(LA) != len(LB) or [x[0] - s[0] for x in LA] != [x[0] - s[0] - sh for x in LB]:
        kinds['function with another instruction layout'] += len(byfn[s]); continue
    addrs = [x[0] for x in LA]
    for a, l, _ in byfn[s]:
        i = bisect.bisect_right(addrs, a) - 1
        j = bisect.bisect_right(addrs, a + l - 1) - 1
        group = []
        for k in range(i, j + 1):
            if LA[k][1] != LB[k][1]:
                ta_, tb_ = LA[k][2], LB[k][2]
                na = re.sub(r'\[rip\+0x[0-9a-f]+\].*$', '[rip+X]', ta_); nb = re.sub(r'\[rip\+0x[0-9a-f]+\].*$', '[rip+X]', tb_)
                na = re.sub(r'^(j\w+|call) .*$', r'\1 T', na); nb = re.sub(r'^(j\w+|call) .*$', r'\1 T', nb)
                if na == nb: group.append('address field of ' + ta_.split()[0])
                else:
                    ma = re.sub(r'0x[0-9a-f]+', 'N', na); mb = re.sub(r'0x[0-9a-f]+', 'N', nb)
                    if ma == mb:
                        group.append('constant of ' + ma)
                        va = re.findall(r'0x[0-9a-f]+', na); vb = re.findall(r'0x[0-9a-f]+', nb)
                        for p, q in zip(va, vb):
                            if p != q: imm[(int(p, 16), int(q, 16), int(q, 16) - int(p, 16))] += 1
                    else: group.append('OTHER: %s | %s' % (ta_, tb_))
        key = ' + '.join(group)
        kinds[key] += 1
        if 'Muse_Glimmer' in s[2]: mgk[key] += 1
        if shown < 6 and 'constant' in key:
            shown += 1
            print('--- example in %s...' % s[2][:100])
            for k in range(max(i - 1, 0), min(j + 2, len(LA))):
                print('   %s +0x%x: %-44s | %s: %s' % (an, LA[k][0] - s[0], LA[k][2][:44], bn, LB[k][2][:90]))
print('classes of the %d places:' % sum(kinds.values()))
for k, v in kinds.most_common(30): print('   %5d  %s' % (v, k[:200]))
print('classes of the places in functions with Muse_Glimmer in the name:')
for k, v in mgk.most_common(12): print('   %5d  %s' % (v, k[:200]))
print('constants that differ (value in %s, value in %s, difference): most common' % (an, bn))
for (p, q, dlt), v in imm.most_common(15): print('   %5d  %d -> %d (%+d)' % (v, p, q, dlt))
print('differences of the constants: %s' % dict(collections.Counter(d for (_, _, d), v in imm.items() for _ in range(v)).most_common(8)))
