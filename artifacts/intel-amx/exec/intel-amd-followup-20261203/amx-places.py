#!/usr/bin/env python3
"""Read where the five work arrays of the AMX code stand in a build without offset switches, from register samples.

Input: a table of the sampler spsample (one line = one thread at one sample: rip, rsp, fs_base, general registers)
and the maps file that the sampler copied. Both come from a run on the test machine.

The rules come from the listing (objdump -d) of the two 16-head AMX kernels. Both programs below hold the same
kernel code, instruction for instruction at the lines named here, so one set of distances from the kernel start
serves both. I checked the listing of each program on 2026-12-04.

First kernel (qk_rowmajor_128x4 for 16 heads), start QK:
  Q  packed query        = rsi          from the entry to "add $0xc00,%rsi" (QK+0x11f); rsi - 0xc00 up to QK+0x12c
  S  s_pages             = rdx          from the entry to the start of the transposing loop (QK+0x19a)
  T  s_transposed        = rsp          after the prologue (QK+0xf) to "mov %rbp,%rsp" (QK+0x4ef)
  caller's stack pointer = rbp + 16     after "mov %rsp,%rbp" (QK+0x4) to "mov %rbp,%rsp" (QK+0x4ef)
Second kernel (weights_times_v_128x4 for 16 heads), start PV:
  O  amx_o               = rbx          after "mov %rcx,%rbx" (PV+0xb) to "add $0x1c0,%rbx" (PV+0x4dc)
  S  s_pages (weights)   = r15          after "mov %rsi,%r15" (PV+0x11) to "pop %r15" (PV+0x4ee)
  P  thread-local P      = fs_base - D  ("mov %fs:0x0,%rax", "lea -D(%rax),%rax" at PV+0x17)
A rule is used for a sample only when the instruction pointer lies inside the range of the rule.
The tool does not check which program made the table. Use a rule name only on a table of its own program: compare
the line "binary: sha256" in the record of the run with the list below. Not for test build YB: its first 16-head
kernel starts at 0x1a6f9a0, the PV address of probe-Y. By the listing of build YB the rules probe-Y would then print
the place of T as S and the row stride (64) as O.

Programs (name: server program, sha256, QK, PV, D):
  nightly-y  rinzler of the nightly package 2026.11.26-d78690db, sha256 83fc3961befa17d9, 0x337edb0, 0x337f560, 0x2f40
  probe-Y    rinzler of the probe build Y (commit 8ea3868a3f), sha256 a0b197549f9e764e, 0x1a6f1f0, 0x1a6f9a0, 0x3080

Usage: amx-places.py TSV MAPS PROGRAM_PATH_ON_THE_TEST_MACHINE [nightly-y|probe-Y]     (default: nightly-y)
Output: one line for each thread with samples in the two kernels, then the count of different offsets per array.
An offset is the address modulo 4096.
"""
import collections
import sys

PROGRAMS = {"nightly-y": (0x337EDB0, 0x337F560, 0x2F40), "probe-Y": (0x1A6F1F0, 0x1A6F9A0, 0x3080)}


def read(tsv, maps, program, name="nightly-y"):
    """The places of the five arrays in one sample table.
    program: the path of the server program on the test machine, or the end of that path (for example "bin/rinzler").
    Returns dict(base, lines, qk_lines, pv_lines, threads=[(tid, comm, lines, {array: [offsets]})],
    offsets={array: {offset: threads}}, multi={array: threads with more than one offset})."""
    QK0, PV0, P_BELOW_THREAD_POINTER = PROGRAMS[name]
    QK_RBP, QK_PRO, QK_ADD, QK_LEA, QK_LOOP, QK_END = (QK0 + d for d in (0x4, 0xF, 0x11F, 0x12C, 0x19A, 0x4EF))
    PV_RBX, PV_R15, PV_RBX_END, PV_R15_END, PV_END = (PV0 + d for d in (0xB, 0x11, 0x4DC, 0x4EE, 0x4F4))
    base = None
    for line in open(maps):
        f = line.split()
        if len(f) >= 6 and f[5].endswith(program) and int(f[2], 16) == 0:
            base = int(f[0].split("-")[0], 16)
            break
    if base is None:
        raise SystemExit("no mapping of %s with offset 0 in %s" % (program, maps))
    head = None
    seen = collections.OrderedDict()          # (tid, comm) -> {array: set of addresses}
    n_lines = n_qk = n_pv = 0
    for line in open(tsv):
        f = line.rstrip("\n").split("\t")
        if head is None:
            head = {col: i for i, col in enumerate(f)}
            continue
        n_lines += 1
        g = lambda col: int(f[head[col]], 16)
        rip = g("rip") - base
        got = {}
        if QK0 <= rip <= QK_END:
            n_qk += 1
            if rip <= QK_ADD:
                got["Q"] = g("rsi")
            elif rip <= QK_LEA:
                got["Q"] = g("rsi") - 0xC00
            if rip <= QK_LOOP:
                got["S"] = g("rdx")
            if QK_PRO <= rip <= QK_END:
                got["T"] = g("rsp")
            if QK_RBP <= rip <= QK_END:
                got["caller"] = g("rbp") + 16
        elif PV0 <= rip <= PV_END:
            n_pv += 1
            if PV_RBX < rip <= PV_RBX_END:
                got["O"] = g("rbx")
            if PV_R15 < rip <= PV_R15_END:
                got["S"] = g("r15")
        if not got:
            continue
        got["P"] = g("fs_base") - P_BELOW_THREAD_POINTER
        got["thread pointer"] = g("fs_base")
        d = seen.setdefault((f[head["tid"]], f[head["comm"]].strip()), collections.defaultdict(set))
        for k, v in got.items():
            d[k].add(v)
        d["n"].add(n_lines)
    out = {"base": base, "lines": n_lines, "qk_lines": n_qk, "pv_lines": n_pv, "threads": [],
           "offsets": {k: collections.Counter() for k in NAMES}, "multi": collections.Counter()}
    for (tid, comm), d in seen.items():
        offs = {k: sorted({a % 4096 for a in d.get(k, ())}) for k in NAMES}
        for k in NAMES:
            for o in offs[k]:
                out["offsets"][k][o] += 1
            if len(offs[k]) > 1:
                out["multi"][k] += 1
        out["threads"].append((tid, comm, len(d["n"]), offs))
    return out


NAMES = ("Q", "T", "S", "P", "O", "caller", "thread pointer")


def main():
    tsv, maps, program = sys.argv[1:4]
    name = sys.argv[4] if len(sys.argv) > 4 else "nightly-y"
    r = read(tsv, maps, program, name)
    print("table %s" % tsv)
    print("rules of the program %s" % name)
    print("load address %#x, %d lines, %d lines in the first kernel, %d lines in the second kernel, %d threads" % (
        r["base"], r["lines"], r["qk_lines"], r["pv_lines"], len(r["threads"])))
    for tid, comm, n, offs in r["threads"]:
        print("  tid %s %-14s %2d lines: %s" % (tid, comm, n, ", ".join(
            "%s %s" % (k, " ".join(str(o) for o in offs[k]) if offs[k] else "-") for k in NAMES)))
    for k in NAMES:
        c = r["offsets"][k]
        print("%-14s offsets modulo 4096 (threads): %d different: %s; threads with more than one value: %d; not a multiple of 64: %d"
              % (k, len(c), " ".join("%d(%d)" % (o, n) for o, n in sorted(c.items())), r["multi"][k], sum(n for o, n in c.items() if o % 64)))


if __name__ == "__main__":
    main()
