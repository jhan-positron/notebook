#!/usr/bin/env python3
"""kprefetch-pr-20261204: where does the score array s_pages start inside its memory page? Read from the stack
pointer samples of one run (hook PERFSP of b1a3/l2-run.sh).

Words: tron = the inference program under test. rinzler = its production server. Engine = one rinzler process with
its own FPGA cards. Attention kernel = the compiled function apply_page_range of one model shape. Stack pointer =
the CPU register that holds the address of the current stack frame. s_pages = the score array of the kernel. It
starts a fixed number of bytes above the stack pointer (the frame byte, read from the listing of the kernel:
exec/amd-fix-20261128/kernel-pair.py). Place = the start byte of s_pages inside its 4,096-byte memory page.

It does the work of exec/amd-fix-20261128/sp-check.py and reads two sample formats:
  - with the offset inside the program file ("rinzler+0x...", perf versions that know the field dsoff)
  - without it (perf 5.15 on andoria-b1a3): the address of the instruction. The stored memory map of the engine
    (<run>.<engine>.maps) gives the offset inside the program file.
Only samples whose instruction lies inside the kernel count. The place is (stack pointer + frame byte) modulo 4096.
With --expect N the result is "pass" when, in every engine, the most frequent place is N and holds at least 90 %
of at least 200 samples inside the kernel. "not decided": fewer samples. "fail": every other case.

Usage: sp-place.py --run G__b__p80011 --cell G --binary <rinzler file> --s-byte 1472 [--expect 512] [--l2 DIR]
"""
import collections
import glob
import gzip
import hashlib
import importlib.util
import os
import re
import sys

FIX = "/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128"
L2 = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2"
MIN_SAMPLES, MIN_SHARE, PAGE = 200, 0.90, 4096


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FIX, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def text_maps(path):
    """The mappings of the rinzler file in a stored /proc/<pid>/maps: (start, end, file offset)."""
    out = []
    for line in open(path, errors="replace"):
        p = line.split()
        if len(p) >= 6 and p[5].endswith("/rinzler"):
            a, b = (int(v, 16) for v in p[0].split("-"))
            out.append((a, b, int(p[2], 16)))
    return out


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, run, cell, binary = opt("--l2", L2), opt("--run"), opt("--cell"), opt("--binary")
    s_byte = int(opt("--s-byte"))
    expect = int(opt("--expect")) if opt("--expect") is not None else None
    sha = hashlib.sha256(open(binary, "rb").read()).hexdigest()[:16]
    rec = open(os.path.join(l2, run + ".txt"), errors="replace").read()
    ran = re.search(r"binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", rec)
    env = " ".join(sorted(set(re.findall(r"extra environment: (.*)", rec))))
    print("%s: sha256 of the file %s; the run record says %s, %s of %s engines ran it; environment: %s" % (
        run, sha, ran.group(1) if ran else "?", ran.group(3) if ran else "?", ran.group(4) if ran else "?", env.strip() or "-"))
    if not ran or ran.group(1) != sha or ran.group(3) != ran.group(4):
        print("RESULT %s: fail (the run record does not prove that the engines ran this file)" % run)
        sys.exit(2)
    start, size, _ = module("kernel_pair", "kernel-pair.py").kernel_symbol(binary, cell)
    segs = module("perf_funcs", "perf-funcs.py").load_segments(binary)

    def vaddr(off):
        for p_offset, p_vaddr, p_filesz in segs:
            if p_offset <= off < p_offset + p_filesz:
                return off - p_offset + p_vaddr
        return None

    files = sorted(glob.glob(os.path.join(l2, "logs", run + ".*.sp.gz")))
    verdicts, places = [], []
    for f in files:
        eng = os.path.basename(f).split(".")[-3]
        maps_file = f[:-len(".sp.gz")] + ".maps"
        maps = text_maps(maps_file) if os.path.exists(maps_file) else []
        inside, total, fmt = collections.Counter(), 0, set()
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                m = re.search(r"SP:0x([0-9a-f]+)", line)
                if not m:
                    continue
                total += 1
                sp = int(m.group(1), 16)
                d = re.search(r"rinzler\+0x([0-9a-f]+)\)", line)
                if d:
                    off = int(d.group(1), 16); fmt.add("offset in the file")
                else:
                    a = re.search(r"\s([0-9a-f]{6,16})\s+\(\S*/rinzler\)", line)
                    if not a:
                        continue
                    ip = int(a.group(1), 16); fmt.add("address and stored map")
                    off = next((ip - lo + o for lo, hi, o in maps if lo <= ip < hi), None)
                    if off is None:
                        continue
                va = vaddr(off)
                if va is not None and start <= va < start + size:
                    inside[sp % PAGE] += 1
        n = sum(inside.values())
        top = inside.most_common(3)
        text = ", ".join("stack pointer %d -> place %d (%.1f %%)" % (v, (v + s_byte) % PAGE, 100.0 * k / n) for v, k in top) if n else "-"
        v = ""
        if n:
            places.append((top[0][0] + s_byte) % PAGE)
        if expect is not None:
            if n < MIN_SAMPLES:
                v = "not decided"
            elif (top[0][0] + s_byte) % PAGE == expect and top[0][1] / n >= MIN_SHARE:
                v = "pass"
            else:
                v = "fail"
            verdicts.append(v)
        print("   engine %-5s samples %6d (%s), inside the kernel %6d: %s%s" % (eng, total, ", ".join(sorted(fmt)) or "no sample", n, text, (" -> " + v) if v else ""))
    if expect is None:
        print("RESULT %s: place of s_pages %s (frame byte %d, kernel at 0x%x, %d bytes, %d sample files)" % (
            run, sorted(set(places)) or "not sampled", s_byte, start, size, len(files)))
        return
    if not files:
        verdicts.append("not decided")
    overall = "fail" if "fail" in verdicts else "not decided" if "not decided" in verdicts else "pass"
    print("RESULT %s: expected place %d: %s" % (run, expect, overall))
    sys.exit(0 if overall == "pass" else 1)


if __name__ == "__main__":
    main()
