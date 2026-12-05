#!/usr/bin/env python3
"""amd-mech-20261130, step 1 (desk analysis): where do the extra samples of the slow place lie, instruction by instruction?

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape. s_pages = the score array of the kernel on the stack. Offset = the start
address of an array modulo 4,096. IBS = instruction-based sampling of AMD CPUs. The stored runs counted CPU cycles,
and the CPU marked the next operation that it dispatched when a count ended. So the number of samples of an
instruction follows the time that the CPU spent before that instruction was dispatched: an instruction in front of
which the CPU waits gets more samples.

Input: the stored sample lists of one slow run and one fast run of the same binary (hook PERFMEM of l2-run.sh:
<run>.<engine>.mem.gz, one line per sampled operation with the data address, the wait for the data in cycles, the
kind of memory access, and the instruction address inside the file).
Output: per instruction of the kernel the samples of the pool workers at the slow place and at the fast place, and
the difference, for the instructions with the largest differences and for the whole loop per key token. For an
instruction with a memory access also the most frequent places of the data inside a memory page (bits 11:0).
The numbers are leads. The script decides nothing.

Usage: ip-hist.py --l2 DIR --binary <rinzler file> --slow RUN --fast RUN [--top 40] [--json FILE]
"""
import collections
import glob
import gzip
import importlib.util
import json
import os
import sys

FIX = "/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128"


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FIX, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, binary, top = opt("--l2"), opt("--binary"), int(opt("--top", "40"))
    kp = module("kernel_pair", "kernel-pair.py")
    pms = module("perf_mem_summary", "perf-mem-summary.py")
    addr, size, _ = kp.kernel_symbol(binary, "G")
    listing = kp.listing(binary, addr, size)
    text = dict(listing)
    segs = pms.load_segments(binary)
    # file offset of every instruction of the kernel -> offset inside the kernel
    file_to_kernel = {}
    for off, _ in listing:
        va = addr + off
        for p_offset, p_vaddr, p_filesz in segs:
            if p_vaddr <= va < p_vaddr + p_filesz:
                file_to_kernel["%x" % (va - p_vaddr + p_offset)] = off
    res = {}
    for side in ("slow", "fast"):
        run = opt("--" + side)
        count = collections.Counter()
        wait = collections.Counter()
        places = collections.defaultdict(collections.Counter)
        ops = collections.defaultdict(collections.Counter)
        total = in_binary = 0
        for f in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.mem.gz"))):
            with gzip.open(f, "rt", errors="replace") as fh:
                for line in fh:
                    total += 1
                    if "rinzler+0x" not in line:
                        continue
                    in_binary += 1
                    off = file_to_kernel.get(line.rsplit("+0x", 1)[1].split(")")[0])
                    if off is None:
                        continue
                    m = pms.LINE.match(line)
                    if not m or not m.group("comm").strip().endswith("worker"):
                        continue
                    count[off] += 1
                    wait[off] += int(m.group("weight"))
                    a = int(m.group("addr"), 16)
                    ops[off][m.group("op").strip()] += 1
                    if a:
                        places[off][a % 4096] += 1
        res[side] = {"run": run, "total": total, "in_binary": in_binary, "in_kernel": sum(count.values()), "count": count, "wait": wait,
                     "places": places, "ops": ops}
        print("%s run %s: %d sampled operations, %d in the rinzler file, %d of pool workers in the kernel" % (
            side, run, total, in_binary, sum(count.values())))
    s, f = res["slow"], res["fast"]
    extra_total = s["in_kernel"] - f["in_kernel"]
    print("kernel samples slow - fast: %+d (%+.2f %% of the fast run)" % (extra_total, 100.0 * extra_total / f["in_kernel"]))

    def row(off):
        cs, cf = s["count"][off], f["count"][off]
        pl = s["places"][off].most_common(3)
        place = " ".join("%d:%d" % (p, n) for p, n in pl)
        return "+0x%04x %7d %7d %+7d  wait %5.1f|%5.1f  %-58s %s" % (
            off, cs, cf, cs - cf, s["wait"][off] / cs if cs else 0, f["wait"][off] / cf if cf else 0, text[off][:58], place)
    offs = sorted(set(s["count"]) | set(f["count"]))
    print("\nthe %d instructions with the largest difference (slow - fast). Columns: offset, samples slow, samples fast, difference," % top)
    print("mean wait for the data in cycles slow|fast, instruction, most frequent places of the data inside a page at the slow place (place:samples)")
    for off in sorted(offs, key=lambda o: -abs(s["count"][o] - f["count"][o]))[:top]:
        print(row(off))
    lo, hi = 0x165d, 0x1a68
    if text.get(0x19d0, "").startswith("vmovaps zmm0"):
        print("\nthe loop per key token (+0x%x to +0x%x), every instruction with 30 or more samples on one side" % (lo, hi))
        sub_s = sub_f = 0
        for off in offs:
            if lo <= off <= hi:
                sub_s += s["count"][off]; sub_f += f["count"][off]
                if max(s["count"][off], f["count"][off]) >= 30:
                    print(row(off))
        print("loop per key token: %d slow, %d fast, difference %+d" % (sub_s, sub_f, sub_s - sub_f))
        dot_s = sum(s["count"][o] for o in offs if 0x19d0 <= o <= 0x1a62); dot_f = sum(f["count"][o] for o in offs if 0x19d0 <= o <= 0x1a62)
        print("of it the dot-product block (+0x19d0 to +0x1a62): %d slow, %d fast, difference %+d" % (dot_s, dot_f, dot_s - dot_f))
        rest_s = s["in_kernel"] - sub_s; rest_f = f["in_kernel"] - sub_f
        print("rest of the kernel (fills, softmax step, V sum, joins): %d slow, %d fast, difference %+d" % (rest_s, rest_f, rest_s - rest_f))
    js = opt("--json")
    if js:
        json.dump({side: {"run": r["run"], "in_kernel": r["in_kernel"], "count": {"%x" % k: v for k, v in r["count"].items()}}
                   for side, r in res.items()}, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
