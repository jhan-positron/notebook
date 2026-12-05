#!/usr/bin/env python3
"""Verifier: the QK kernels of the builds C, D, h. Raw byte compare (own ELF reader) and an own instruction compare
(objdump on the address range of each function only; targets inside the function written as offsets)."""
import sys, os, re, subprocess, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
OUT = os.path.dirname(os.path.abspath(__file__))
builds = dict(a.split('=', 1) for a in sys.argv[1:])
fn = {}
for name, path in builds.items():
    e = Elf(path)
    for v, s, t, b, sh, n in e.symbols():
        if t == 2 and 'qk_rowmajor_128x4' in n:
            key = name + (' qk<16>' if 'ILm16E' in n else ' qk<4>' if 'ILm4E' in n else ' qk')
            fn[key] = (path, v, s, bytes(e.code(v, s)))
def listing(path, start, size):
    out = subprocess.run(['objdump', '-d', '--no-show-raw-insn', '-M', 'intel', '--start-address=%d' % start, '--stop-address=%d' % (start + size), path],
                         capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\s+(\S.*)$', line)
        if not m: continue
        a = int(m.group(1), 16); t = re.sub(r'\s+', ' ', m.group(2).strip())
        def tgt(mm):
            x = int(mm.group(2), 16)
            return '%s fn+0x%x' % (mm.group(1), x - start) if start <= x < start + size else '%s OUTSIDE' % mm.group(1)
        t = re.sub(r'^(j\w+|call) ([0-9a-f]+)( <.*>)?$', tgt, t)
        t = re.sub(r'\[rip\+0x[0-9a-f]+\]\s*#.*$', '[rip+X]', t)
        res.append((a - start, t))
    return res
L = {}
for key in sorted(fn):
    path, v, s, raw = fn[key]
    L[key] = listing(path, v, s)
    ins = [t for _, t in L[key]]
    stores = [(o, t) for o, t in L[key] if re.match(r'vmov[au]ps ZMMWORD PTR \[[^\]]*\],zmm\d+', t)]
    notstack = [(o, t) for o, t in stores if not re.search(r'\[r[sb]p', t)]
    back = [(o, t) for o, t in L[key] if re.match(r'j\w+ fn\+0x([0-9a-f]+)$', t) and int(t.split('+0x')[1], 16) <= o]
    frame = [t for t in ins[:30] if re.match(r'(sub|and) rsp,', t)]
    tiles = sum(1 for t in ins if re.match(r'(tdpbf16ps|tileloadd|tilestored|tilezero|tilerelease|ldtilecfg)', t))
    open(os.path.join(OUT, 'v4_listing_%s.txt' % key.replace(' ', '_').replace('<', '').replace('>', '')), 'w').write(
        '\n'.join('+0x%03x %s' % x for x in L[key]) + '\n')
    print('%-9s at 0x%x, %d bytes, sha256 of the bytes %s, %d instructions, %d AMX tile instructions' % (key, v, s, hashlib.sha256(raw).hexdigest()[:16], len(ins), tiles))
    print('          frame: %s; backward jumps: %s' % (frame, [(hex(o), t) for o, t in back]))
    print('          64-byte vector stores to memory: %d, of them not to the stack (rsp/rbp base): %d' % (len(stores), len(notstack)))
    for o, t in notstack: print('             +0x%03x %s' % (o, t))
def cmp(a, b):
    ra, rb = fn[a][3], fn[b][3]
    ta, tb = [t for _, t in L[a]], [t for _, t in L[b]]
    nb = sum(1 for x, y in zip(ra, rb) if x != y) if len(ra) == len(rb) else None
    print('%-9s against %-9s: raw bytes %s; instruction text %s (%d and %d instructions)' % (
        a, b, 'IDENTICAL' if ra == rb else ('same length, %d bytes differ' % nb if nb is not None else 'lengths %d and %d' % (len(ra), len(rb))),
        'EQUAL' if ta == tb else 'DIFFERENT', len(ta), len(tb)))
print()
keys = sorted(fn)
cmp('C qk', 'D qk<4>'); cmp('D qk<4>', 'h qk<4>'); cmp('h qk<4>', 'h qk<16>'); cmp('C qk', 'h qk<16>'); cmp('D qk<16>', 'h qk<16>'); cmp('D qk<4>', 'D qk<16>')
