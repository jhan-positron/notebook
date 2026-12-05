#!/usr/bin/env python3
"""Read the address of the packed query (Q) from register samples of a tron build with AMX on.

Input: a table of the sampler spsample (one line = one thread at one sample: rip, rsp, general registers) and
the maps file that the sampler copied. Both come from a run on the test machine.

Rule (from the listing of the first AMX kernel, qk_rowmajor_128x4 for 16 heads, objdump -d):
  the kernel gets the Q address in register rsi (second argument). rsi keeps it from the entry of the kernel
  up to the instruction "add $0xc00,%rsi". After that instruction and before "lea 0xc0(%rax),%rsi" overwrites
  it, rsi holds Q + 0xc00.
So for a sample whose rip lies in the first range, Q = rsi, and in the second range, Q = rsi - 0xc00.
A slot of the vector has 4096 bytes, so Q modulo 4096 is the same for every token of one vector.

Origin: written on 2026-12-04 by a checking agent of the review of the switch build (record build-ya-review.md,
finding 6). The main session repeated both read-outs with it at 19:01 UTC and stored the outputs as
results/intel-amd-followup-20261203/stored/qaddr-H__y__p39107.txt and qaddr-P__m__amxon__default.txt.

The two calls (tables of the work of 2026-12-01, results/pr5666-intel-amd-20261201/delphi-3b35):
  nightly build y as rinzler:  qaddr.py l2/sp/H__y__p39107.tsv l2/sp/H__y__p39107.maps.0
                               /var/tmp/jhan/l2-arm-y/tron-2026.11.26-d78690db/bin/rinzler 0x337edb0 0x337eecf 0x337eedc
  build M (tron main d78690dbf6, built by us) as runtron:
                               qaddr.py sp/P__m__amxon__default.tsv sp/P__m__amxon__default.maps.0
                               /var/tmp/jhan/swd-amxfix-m/gen/runtron 0x1bd5d50 0x1bd5e6f 0x1bd5e7c

Usage: qaddr.py TSV MAPS PROGRAM_PATH_ON_THE_TEST_MACHINE KERNEL_START ADD_INSN LEA_INSN
  KERNEL_START  file address of the kernel
  ADD_INSN      file address of "add $0xc00,%rsi"
  LEA_INSN      file address of "lea 0xc0(%rax),%rsi"
"""
import collections
import sys


def main():
    tsv, maps, program = sys.argv[1], sys.argv[2], sys.argv[3]
    k0, add_insn, lea_insn = (int(x, 16) for x in sys.argv[4:7])
    base = None
    for line in open(maps):
        f = line.split()
        if len(f) >= 6 and f[5] == program and int(f[2], 16) == 0:
            base = int(f[0].split("-")[0], 16)
            break
    if base is None:
        raise SystemExit("no mapping of %s with offset 0 in %s" % (program, maps))
    head = None
    per_tid = collections.OrderedDict()
    n_lines = n_kernel = 0
    for line in open(tsv):
        f = line.rstrip("\n").split("\t")
        if head is None:
            head = {name: i for i, name in enumerate(f)}
            continue
        n_lines += 1
        rip = int(f[head["rip"]], 16) - base
        rsi = int(f[head["rsi"]], 16)
        if k0 <= rip <= add_insn:
            q = rsi
        elif add_insn < rip <= lea_insn:
            q = rsi - 0xC00
        else:
            continue
        n_kernel += 1
        per_tid.setdefault((f[head["tid"]], f[head["comm"]].strip()), []).append((int(f[head["sample"]]), q))
    print("table %s" % tsv)
    print("load address %#x, %d lines, %d lines with rip in the readable part of the kernel, %d threads"
          % (base, n_lines, n_kernel, len(per_tid)))
    offsets = []
    vectors = collections.defaultdict(set)
    for (tid, comm), rows in per_tid.items():
        offs = sorted({q % 4096 for _, q in rows})
        offsets.extend(offs)
        for _, q in rows:
            vectors[q % 4096].add(tid)
        first, last = rows[0][0], rows[-1][0]
        print("  tid %s %-14s %2d lines, samples %3d to %3d, Q modulo 4096: %s, Q modulo 64: %s, example %#x"
              % (tid, comm, len(rows), first, last, " ".join(str(o) for o in offs),
                 " ".join(str(o) for o in sorted({q % 64 for _, q in rows})), rows[0][1]))
    distinct = sorted(set(offsets))
    print("distinct values of Q modulo 4096 over all threads: %d: %s" % (len(distinct), distinct))
    print("threads with more than one value: %d"
          % sum(1 for rows in per_tid.values() if len({q % 4096 for _, q in rows}) > 1))
    print("values that are multiples of 4096 (page aligned): %d of %d thread values"
          % (sum(1 for o in offsets if o == 0), len(offsets)))


main()
