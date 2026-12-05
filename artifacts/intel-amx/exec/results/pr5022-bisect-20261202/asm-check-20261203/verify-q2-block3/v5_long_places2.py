#!/usr/bin/env python3
"""Verifier (extra): the places longer than 4 bytes of v5_text_compare.py.
Part 1, all places, no disassembler: each place is cut into its runs of differing bytes. For the last run the
4 bytes that start at its first byte are read as a little-endian number in both builds, and the difference is counted.
Part 2, a sample of functions (fixed random seed, Muse Glimmer functions first): the instructions of both builds."""
import sys, os, bisect, collections, re, subprocess, random, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
(an, ap), (bn, bp) = [a.split('=', 1) for a in sys.argv[1:3]]
NS = int(sys.argv[3]) if len(sys.argv) > 3 else 8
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
print('places longer than 4 bytes: %d' % len(places))
shape = collections.Counter(); delta = collections.Counter(); vals = collections.Counter()
for a, l, sh in places:
    pa = bytes(xa[a - ta['addr']:a - ta['addr'] + l + 4]); pb = bytes(xb[a + sh - tb['addr']:a + sh - tb['addr'] + l + 4])
    runs = []; k = 0
    while k < l:
        if pa[k] != pb[k]:
            j = k
            while j < l and pa[j] != pb[j]: j += 1
            runs.append((k, j - k)); k = j
        else: k += 1
    shape[tuple(r[1] for r in runs)] += 1
    k = runs[-1][0]
    va = struct.unpack_from('<I', pa, k)[0]; vb = struct.unpack_from('<I', pb, k)[0]
    delta[vb - va] += 1; vals[(va, vb)] += 1
print('run lengths inside a place (bytes that differ, in order): %s' % dict(shape.most_common(12)))
print('last run read as a 32-bit number, value in %s minus value in %s: %s' % (bn, an, dict(delta.most_common(12))))
print('most common pairs (value in %s, value in %s): %s' % (an, bn, vals.most_common(12)))
byfn = collections.defaultdict(list)
for a, l, sh in places:
    s = fn(a)
    if s: byfn[s].append((a, l, sh))
print('functions that hold such a place: %d (places between functions: %d)' % (len(byfn), len(places) - sum(len(v) for v in byfn.values())))
mg = sorted(s for s in byfn if 'Muse_Glimmer' in s[2]); rest = sorted(s for s in byfn if 'Muse_Glimmer' not in s[2])
print('   of them with Muse_Glimmer in the name: %d' % len(mg))
names = collections.Counter()
for s in mg:
    d = subprocess.run(['c++filt', '-p', s[2]], capture_output=True, text=True).stdout.strip() if False else s[2]
    m = re.search(r'(\d+)([a-z_0-9]+)I?', d[d.find('EEE'):] if 'EEE' in d else d)
    names[re.sub(r'.*EEEE', '', d)[:60]] += 1
def dis(path, start, stop):
    out = subprocess.run(['objdump', '-d', '-M', 'intel', '--insn-width=12', '--start-address=%d' % start, '--stop-address=%d' % stop, path], capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(.*)$', line)
        if m: res.append((int(m.group(1), 16), m.group(2).replace(' ', ''), re.sub(r'\s+', ' ', m.group(3).strip())))
    return res
random.seed(20261203)
sample = random.sample(mg, min(NS, len(mg))) + random.sample(rest, min(NS, len(rest)))
kinds = collections.Counter()
for s in sample:
    sh = byfn[s][0][2]
    LA = dis(ap, s[0], s[0] + s[1]); LB = dis(bp, s[0] + sh, s[0] + sh + s[1])
    dem = subprocess.run(['c++filt', s[2]], capture_output=True, text=True).stdout.strip()
    short = re.sub(r'<.*>', '<...>', dem)[:150]
    print('--- function at 0x%x in %s, %d bytes, %d places: %s' % (s[0], an, s[1], len(byfn[s]), short))
    if len(LA) != len(LB) or [x[0] - s[0] for x in LA] != [x[0] - s[0] - sh for x in LB]:
        print('    another instruction layout: %d and %d instructions' % (len(LA), len(LB))); kinds['another instruction layout'] += len(byfn[s]); continue
    addrs = [x[0] for x in LA]
    for n, (a, l, _) in enumerate(byfn[s]):
        i = bisect.bisect_right(addrs, a) - 1; j = bisect.bisect_right(addrs, a + l - 1) - 1
        group = []
        for k in range(i, j + 1):
            if LA[k][1] != LB[k][1]:
                na = re.sub(r'\[rip\+0x[0-9a-f]+\].*$', '[rip+X]', LA[k][2]); nb = re.sub(r'\[rip\+0x[0-9a-f]+\].*$', '[rip+X]', LB[k][2])
                na = re.sub(r'^(j\w+|call) .*$', r'\1 T', na); nb = re.sub(r'^(j\w+|call) .*$', r'\1 T', nb)
                group.append('address field of ' + na.split()[0] if na == nb else ('constant of ' + re.sub(r'0x[0-9a-f]+', 'N', na) if re.sub(r'0x[0-9a-f]+', 'N', na) == re.sub(r'0x[0-9a-f]+', 'N', nb) else 'OTHER'))
        kinds[' + '.join(group)] += 1
        if n < 2:
            for k in range(max(i - 1, 0), min(j + 3, len(LA))):
                print('    +0x%-5x %s: %-58s | %s: %s' % (LA[k][0] - s[0], an, LA[k][2][:58], bn, LB[k][2][:120]))
            print('    ..')
print('classes of the places in the %d sampled functions:' % len(sample))
for k, v in kinds.most_common(20): print('   %5d  %s' % (v, k[:200]))
