#!/usr/bin/env python3
"""Verifier: the attention function of Muse Glimmer (apply_page_range, tp4_min512_tensor copy) in two builds.
Own method: raw bytes from the ELF file, instruction by instruction (objdump with raw bytes on the address range);
where the bytes of an instruction differ, the target it names is resolved to symbol+offset in each build and compared.
Also: the TLS segment (program header PT_TLS) read with struct."""
import sys, os, re, subprocess, struct, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf
def tls(e):
    m = e.m
    (phoff,) = struct.unpack_from('<Q', m, 0x20); phentsize, phnum = struct.unpack_from('<HH', m, 0x36)
    for i in range(phnum):
        typ, flags, off, vaddr, paddr, filesz, memsz, align = struct.unpack_from('<IIQQQQQQ', m, phoff + i * phentsize)
        if typ == 7: return filesz, memsz, align
def kernel(e):
    hits = []
    for v, s, t, b, sh, n in e.symbols():
        if t == 2 and '16apply_page_rangeI' in n and 'Muse_Glimmer' in n and 'tp4_min512_tensor' in n:
            tail = n[n.index('16apply_page_rangeI'):]
            hits.append((v, s, n, ('for_each_range_run' in n or 'perfetto' in n or 'ENKUl' in tail or 'clE' in tail)))
    return hits
def listing(path, start, size):
    out = subprocess.run(['objdump', '-d', '-M', 'intel', '--insn-width=16', '--start-address=%d' % start, '--stop-address=%d' % (start + size), path],
                         capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(.*)$', line)
        if m: res.append((int(m.group(1), 16) - start, m.group(2).replace(' ', ''), re.sub(r'\s+', ' ', m.group(3).strip())))
    return res
(an, ap), (bn, bp) = [a.split('=', 1) for a in sys.argv[1:3]]
info = {}
for name, path in ((an, ap), (bn, bp)):
    e = Elf(path)
    fs, ms, al = tls(e)
    ks = kernel(e)
    main = [k for k in ks if not k[3]]
    print('build %s: PT_TLS file size %d, memory size %d bytes, alignment %d' % (name, fs, ms, al))
    print('   symbols with apply_page_range + Muse_Glimmer + tp4_min512_tensor: %d, of them not a lambda or helper: %d' % (len(ks), len(main)))
    assert len(main) == 1
    v, s, n, _ = main[0]
    raw = bytes(e.code(v, s))
    L = listing(path, v, s)
    frame = [t for _, _, t in L[:40] if re.match(r'(sub|and) rsp,', t)]
    print('   attention function at 0x%x (modulo 64: %d), %d bytes, sha256 of its bytes %s, %d instructions, frame %s' % (v, v % 64, s, hashlib.sha256(raw).hexdigest()[:16], len(L), frame))
    print('   symbol: %s...' % n[:130])
    info[name] = (v, s, n, raw, L)
A, B = info[an], info[bn]
print('symbol names equal: %s; sizes equal: %s' % (A[2] == B[2], A[1] == B[1]))
if A[1] == B[1]:
    nd = sum(1 for x, y in zip(A[3], B[3]) if x != y)
    print('raw bytes of the function: %d of %d bytes differ' % (nd, A[1]))
LA, LB = A[4], B[4]
print('instructions: %d and %d; offsets of all instructions equal: %s' % (len(LA), len(LB), [x[0] for x in LA] == [x[0] for x in LB]))
if len(LA) == len(LB):
    same = diff_ok = diff_bad = 0; kinds = collections.Counter(); bad = []
    def norm(t, start, size):
        # target written as symbol+offset (objdump resolved it with the symbol table of the build)
        m = re.search(r'<([^>]+)>\s*$', t)
        sym = m.group(1) if m else None
        t2 = re.sub(r'\b[0-9a-f]{6,} <[^>]+>', 'ADDR', t)
        t2 = re.sub(r'\[rip\+0x[0-9a-f]+\]\s*# [0-9a-f]+ <[^>]+>', '[rip+X]', t2)
        t2 = re.sub(r'\[rip\+0x[0-9a-f]+\]\s*# [0-9a-f]+', '[rip+X] NOSYM', t2)
        return t2, sym
    for (oa, ra, ta), (ob, rb, tb) in zip(LA, LB):
        if ra == rb and ta == tb:
            same += 1; continue
        na, sa = norm(ta, A[0], A[1]); nb_, sb = norm(tb, B[0], B[1])
        if na == nb_ and sa == sb and sa is not None:
            diff_ok += 1; kinds[ta.split()[0]] += 1
        else:
            diff_bad += 1; bad.append((oa, ta, tb))
    print('instructions with identical bytes and text: %d' % same)
    print('instructions whose bytes differ only in an address field, and that name the same symbol+offset in both builds: %d (by operation: %s)' % (diff_ok, dict(kinds)))
    print('instructions that differ in another way: %d' % diff_bad)
    for o, ta, tb in bad[:40]: print('   +0x%x\n      %s: %s\n      %s: %s' % (o, an, ta, bn, tb))
    fsrefs = [t for _, _, t in LA if 'fs:' in t]
    print('instructions with an fs: (thread-local) operand in build %s: %d; equal text in build %s: %s' % (an, len(fsrefs), bn, fsrefs == [t for _, _, t in LB if 'fs:' in t]))
    for t in sorted(set(fsrefs))[:12]: print('      %s' % t)
