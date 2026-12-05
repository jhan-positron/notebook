#!/usr/bin/env python3
"""amd-fix-20261128: where is the stack pointer inside the attention kernel? Read from the stack pointer samples of
one run. It serves the stack pointer runs of step S5 item 4 of muse-glimmer/status/fix-amd-regression.md.
tls-test-summary.py does the same for the nightly files from a table of kernel addresses. This script takes the
kernel address from the symbol table of the given file, so it works for every build of this work.

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape. Stack pointer = the CPU register that holds the address of the
current stack frame. Engine = one rinzler process with its own cards. Hook PERFSP of l2-run.sh = the profiler perf
stores the stack pointer with every sample of the worker threads.

How it works:
  1. The exact binary. The script prints the sha256 of the file and the sha256 that the run record holds, and
     stops when they differ.
  2. For every engine: the samples whose instruction lies inside the kernel, and the stack pointer modulo 4096 of
     these samples (a memory page has 4,096 bytes). It prints the three most frequent values with their shares.
  3. With --expect N the rule of position-gate.py is applied. "pass": in every engine the most frequent value is
     N and holds at least 90 % of the samples. "not decided": an engine has fewer than 200 samples inside the
     kernel. "fail": every other case.

Usage: sp-check.py --l2 DIR --run G__F__p7002 --cell G --binary <rinzler file> [--expect 0]
       sp-check.py --l2 DIR --run L__x__p600 --cell L --binary <rinzler file> --kernel 0xb96e3f0:0x3278
       (--kernel <address>:<size> is for a file without a symbol table, for example a nightly file)
"""
import collections
import glob
import gzip
import hashlib
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_SAMPLES = 200
MIN_SHARE = 0.90
MEMORY_PAGE_BYTES = 4096


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, run, cell, binary = opt("--l2"), opt("--run"), opt("--cell"), opt("--binary")
    expect = int(opt("--expect")) if opt("--expect") is not None else None
    sha = hashlib.sha256(open(binary, "rb").read()).hexdigest()[:16]
    rec = open(os.path.join(l2, run + ".txt"), errors="replace").read()
    ran = re.search(r"binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", rec)
    env = " ".join(sorted(set(re.findall(r"extra environment: (.*)", rec))))
    print("%s: binary %s" % (run, binary))
    print("   sha256 of the file %s; the run record says %s, %s of %s engines ran it; environment: %s" % (
        sha, ran.group(1) if ran else "?", ran.group(3) if ran else "?", ran.group(4) if ran else "?", env.strip() or "-"))
    if not ran or ran.group(1) != sha or ran.group(3) != ran.group(4):
        print("RESULT %s: fail (the run record does not prove that the engines ran this file)" % run)
        sys.exit(2)
    if opt("--kernel"):
        start, size = (int(v, 16) for v in opt("--kernel").split(":"))
    else:
        start, size, _ = module("kernel_pair", "kernel-pair.py").kernel_symbol(binary, cell)
    segs = module("perf_funcs", "perf-funcs.py").load_segments(binary)

    def vaddr(off):
        for p_offset, p_vaddr, p_filesz in segs:
            if p_offset <= off < p_offset + p_filesz:
                return off - p_offset + p_vaddr
        return None

    print("   kernel at 0x%x, %d bytes" % (start, size))
    files = sorted(glob.glob(os.path.join(l2, "logs", run + ".*.sp.gz")))
    verdicts = []
    for f in files:
        eng = os.path.basename(f).split(".")[-3]
        inside = collections.Counter()
        total = 0
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                m = re.search(r"SP:0x([0-9a-f]+)", line)
                if not m:
                    continue
                total += 1
                d = re.search(r"rinzler\+0x([0-9a-f]+)\)", line)
                if not d:
                    continue
                va = vaddr(int(d.group(1), 16))
                if va is not None and start <= va < start + size:
                    inside[int(m.group(1), 16) % MEMORY_PAGE_BYTES] += 1
        n = sum(inside.values())
        top = inside.most_common(3)
        text = ", ".join("%d (%.1f %%)" % (v, 100.0 * k / n) for v, k in top) if n else "-"
        if expect is None:
            v = ""
        elif n < MIN_SAMPLES:
            v = "not decided"
        elif top[0][0] == expect and top[0][1] / n >= MIN_SHARE:
            v = "pass"
        else:
            v = "fail"
        if v:
            verdicts.append(v)
        print("   engine %-6s samples %7d, inside the kernel %7d; stack pointer modulo 4096 inside the kernel: %s%s" % (
            eng, total, n, text, (" -> " + v) if v else ""))
    if expect is None:
        print("RESULT %s: recorded (%d sample files, no expected value given)" % (run, len(files)))
        return
    if not files:
        verdicts.append("not decided")
    overall = "fail" if "fail" in verdicts else "not decided" if "not decided" in verdicts else "pass"
    print("RESULT %s: expected %d: %s" % (run, expect, overall))
    sys.exit(0 if overall == "pass" else 1)


if __name__ == "__main__":
    main()
