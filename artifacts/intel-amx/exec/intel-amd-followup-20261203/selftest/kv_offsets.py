#!/usr/bin/env python3
"""Read the page offsets of the K plane and the V plane of the KV pages from register samples of the sampler spsample.

Usage: kv_offsets.py TSV MAPS PROGRAM_PATH_END [nightly-y|probe-Y]        (default: nightly-y)

Rules (checked on 2026-12-04 against the stored listing nightly-y-amx-kernels.s and against my listing of the
rinzler of probe build Y, sha256 a0b197549f9e764e; both programs hold the same instructions at these distances):
  first kernel, start QK:  K plane pointer = rax after "mov (%rdi),%rax" (QK+0xf) up to "add $0x30c0,%rax" (QK+0x162)
  second kernel, start PV: V plane pointer = r14 after "mov %rdi,%r14" (PV+0x14) up to "add $0x21c0,%r14" (PV+0x4a3)
A sample at rip == X shows the state BEFORE the instruction at X runs.
Kernel starts: the same values as in amx-places.py (nightly-y 0x337edb0, 0x337f560; probe-Y 0x1a6f1f0, 0x1a6f9a0).
The test build YB has other kernel addresses and other instructions: no rule here."""
import collections, sys
tsv, maps, prog = sys.argv[1:4]
name = sys.argv[4] if len(sys.argv) > 4 else "nightly-y"
QK, PV = {"nightly-y": (0x337EDB0, 0x337F560), "probe-Y": (0x1A6F1F0, 0x1A6F9A0)}[name]
base = None
for line in open(maps):
    f = line.split()
    if len(f) >= 6 and f[5].endswith(prog) and int(f[2], 16) == 0:
        base = int(f[0].split("-")[0], 16); break
if base is None:
    raise SystemExit("no mapping of %s with offset 0 in %s" % (prog, maps))
head = None
K = collections.Counter(); V = collections.Counter(); K512 = collections.Counter(); V512 = collections.Counter()
kthreads = collections.defaultdict(set); vthreads = collections.defaultdict(set)
nk = nv = 0
for line in open(tsv):
    f = line.rstrip("\n").split("\t")
    if head is None:
        head = {c: i for i, c in enumerate(f)}; continue
    g = lambda c: int(f[head[c]], 16)
    rip = g("rip") - base
    if QK + 0x12 <= rip <= QK + 0x162:
        a = g("rax"); nk += 1; K[a % 4096] += 1; K512[a % 512] += 1; kthreads[f[head["tid"]]].add(a % 4096)
    elif PV + 0x17 <= rip <= PV + 0x4A3:
        a = g("r14"); nv += 1; V[a % 4096] += 1; V512[a % 512] += 1; vthreads[f[head["tid"]]].add(a % 4096)
print("rules of the program %s, load base %#x" % (name, base))
print("K plane: %d samples, %d threads; offsets modulo 4096: %s; modulo 512: %s" % (nk, len(kthreads), dict(K), dict(K512)))
print("V plane: %d samples, %d threads; offsets modulo 4096: %s; modulo 512: %s" % (nv, len(vthreads), dict(V), dict(V512)))
