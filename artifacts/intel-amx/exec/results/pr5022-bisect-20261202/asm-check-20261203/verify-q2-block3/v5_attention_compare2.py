#!/usr/bin/env python3
"""Verifier, second form: the attention function of Muse Glimmer in two builds, instruction by instruction.
Every instruction is put into one of these classes:
  identical       same raw bytes
  branch/call     bytes differ in the rel32 field; the target is the same offset inside the function, or the same
                  symbol+offset outside it
  rip data        bytes differ in the rip displacement; the operation and registers are equal; the data that the two
                  builds name is compared: for a read (broadcast, mov, vpmovsx ...) the bytes at the target
                  (operand width); for lea into .rodata the C string at the target; for lea elsewhere the symbol name
  OTHER           anything else (would be a real difference)"""
import sys, os, re, subprocess, struct, hashlib, collections, bisect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
def kernel(e):
    hits = []
    for v, s, t, b, sh, n in e.symbols():
        if t == 2 and '16apply_page_rangeI' in n and 'Muse_Glimmer' in n and 'tp4_min512_tensor' in n:
            tail = n[n.index('16apply_page_rangeI'):]
            if not ('for_each_range_run' in n or 'perfetto' in n or 'ENKUl' in tail or 'clE' in tail): hits.append((v, s, n))
    assert len(hits) == 1
    return hits[0]
def listing(path, start, size):
    out = subprocess.run(['objdump', '-d', '-M', 'intel', '--insn-width=16', '--start-address=%d' % start, '--stop-address=%d' % (start + size), path],
                         capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(.*)$', line)
        if m: res.append((int(m.group(1), 16), m.group(2).replace(' ', ''), re.sub(r'\s+', ' ', m.group(3).strip())))
    return res
class B:
    def __init__(self, path):
        self.e = Elf(path); self.v, self.s, self.n = kernel(self.e); self.L = listing(path, self.v, self.s)
        self.syms = sorted((v, s, n) for v, s, t, b, sh, n in self.e.symbols() if t in (1, 2) and sh != 0 and s > 0)
        self.starts = [x[0] for x in self.syms]
    def sec(self, a):
        for s in self.e.sh:
            if s['addr'] and s['addr'] <= a < s['addr'] + s['size']: return s
    def data(self, a, n):
        s = self.sec(a)
        if s is None or s['type'] == 8: return None
        o = s['off'] + a - s['addr']; return bytes(self.e.m[o:o + n])
    def cstr(self, a):
        s = self.sec(a); o = s['off'] + a - s['addr']; e = self.e.m.find(b'\0', o); return bytes(self.e.m[o:min(e, o + 400)])
    def symof(self, a):
        i = bisect.bisect_right(self.starts, a) - 1
        if i >= 0 and self.syms[i][0] <= a < self.syms[i][0] + self.syms[i][1]: return self.syms[i][2], a - self.syms[i][0]
        return None, None
(an, ap), (bn, bp) = [a.split('=', 1) for a in sys.argv[1:3]]
A, Bb = B(ap), B(bp)
print('build %s: function at 0x%x, %d bytes, %d instructions' % (an, A.v, A.s, len(A.L)))
print('build %s: function at 0x%x, %d bytes, %d instructions' % (bn, Bb.v, Bb.s, len(Bb.L)))
assert len(A.L) == len(Bb.L)
WIDTH = {'BYTE': 1, 'WORD': 2, 'DWORD': 4, 'QWORD': 8, 'XMMWORD': 16, 'YMMWORD': 32, 'ZMMWORD': 64}
cls = collections.Counter(); other = []; datakinds = collections.Counter(); sections = collections.Counter()
for (aa, ra, ta), (ab, rb, tb) in zip(A.L, Bb.L):
    if aa - A.v != ab - Bb.v:
        cls['OTHER'] += 1; other.append((aa - A.v, ta, tb, 'offset')); continue
    if ra == rb:
        cls['identical'] += 1; continue
    ma = re.match(r'^(j\w+|call) ([0-9a-f]+)', ta); mb = re.match(r'^(j\w+|call) ([0-9a-f]+)', tb)
    if ma and mb and ma.group(1) == mb.group(1):
        xa, xb = int(ma.group(2), 16), int(mb.group(2), 16)
        if A.v <= xa < A.v + A.s:
            ok = xa - A.v == xb - Bb.v; kind = 'branch/call inside the function'
        else:
            ok = A.symof(xa) == Bb.symof(xb) and A.symof(xa)[0] is not None; kind = 'branch/call to the same symbol+offset outside'
            if not ok and A.sec(xa)['name'] == '.plt' and Bb.sec(xb)['name'] == '.plt':
                ok = (xa - A.sec(xa)['addr']) == (xb - Bb.sec(xb)['addr']); kind = 'call of the same .plt slot'
        if ok: cls[kind] += 1
        else: cls['OTHER'] += 1; other.append((aa - A.v, ta, tb, 'target'))
        continue
    pa = re.search(r'\[rip\+0x([0-9a-f]+)\]\s*# ([0-9a-f]+)', ta); pb = re.search(r'\[rip\+0x([0-9a-f]+)\]\s*# ([0-9a-f]+)', tb)
    if pa and pb:
        sa = re.sub(r'\[rip\+0x[0-9a-f]+\].*$', '[rip+X]', ta); sb = re.sub(r'\[rip\+0x[0-9a-f]+\].*$', '[rip+X]', tb)
        xa, xb = int(pa.group(2), 16), int(pb.group(2), 16)
        seca, secb = A.sec(xa)['name'], Bb.sec(xb)['name']
        if sa != sb or seca != secb:
            cls['OTHER'] += 1; other.append((aa - A.v, ta, tb, 'operation or section')); continue
        op = ta.split()[0]
        w = re.search(r'(\w+) PTR \[rip', ta)
        if op == 'lea':
            if seca == '.rodata':
                ok = A.cstr(xa) == Bb.cstr(xb); kind = 'rip data: lea of an equal string or constant in .rodata'
            else:
                ok = A.symof(xa) == Bb.symof(xb) and A.symof(xa)[0] is not None; kind = 'rip data: lea of the same symbol+offset in %s' % seca
        elif w:
            n = WIDTH[w.group(1)]
            da, db = A.data(xa, n), Bb.data(xb, n)
            if da is None:      # .bss or .tbss: compare the symbol
                ok = A.symof(xa) == Bb.symof(xb) and A.symof(xa)[0] is not None; kind = 'rip data: same symbol+offset in %s' % seca
            elif seca in ('.rodata',):
                ok = da == db; kind = 'rip data: read of equal bytes in .rodata'
            else:
                ok = A.symof(xa) == Bb.symof(xb) and A.symof(xa)[0] is not None; kind = 'rip data: same symbol+offset in %s' % seca
        else:
            ok = False; kind = '?'
        if ok: cls[kind] += 1
        else: cls['OTHER'] += 1; other.append((aa - A.v, ta, tb, kind))
        continue
    cls['OTHER'] += 1; other.append((aa - A.v, ta, tb, 'no class'))
for k, v in sorted(cls.items(), key=lambda x: -x[1]): print('   %5d  %s' % (v, k))
print('   total %d' % sum(cls.values()))
for o, ta, tb, why in other[:30]: print('   OTHER +0x%x (%s)\n      %s\n      %s' % (o, why, ta, tb))
