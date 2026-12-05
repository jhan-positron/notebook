#!/usr/bin/env python3
"""amd-fix-20261128: do the two work arrays of the attention kernel lie at the expected offsets? Read from the
memory-access samples of one run. This is the extended address check of section 3.2 of the plan
muse-glimmer/status/fix-amd-regression.md (check A8, and the extra runs of step S3a). The first version,
array-address-check.py, knows four binaries of cell G only and stays as it is, because the number check of the plan
reads its output.

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape. s_pages = the score array of one KV page (a 64-token block of stored
keys and values). dot_q = the copy of the query vectors that the dot products read. Worker = one thread of the
worker pool of an engine. Offset of an array = its start address modulo 4096 (a memory page has 4,096 bytes).
IBS = instruction-based sampling of AMD CPUs: the profiler perf picks single executed operations and stores the
address of the instruction and the address of the data that it reads or writes (hook PERFMEM of l2-run.sh).

How it works:
  1. The exact binary. The kernel start comes from the symbol table of the given rinzler file, and the places of
     the score stores and of the query loads come from the listing of that same file (kernel-pair.py). The script
     prints the sha256 of the file and the sha256 that the run record holds, and stops when they differ.
  2. Cell L. The llama-3.1-8b kernel has four score stores, and all four are taken. When the listing shows that the
     dot products read the query vectors from CPU registers, the query loads are "not applicable".
  3. Every worker. For each worker and array: the lowest sampled data address, rounded down to 64 bytes (both
     arrays are aligned to 64 bytes), and its forward distance from the expected offset, modulo 4096.
  4. Too few samples. A worker with fewer than 20 samples of an array is not counted and is reported apart. When
     fewer than 90 % of the workers are counted, the result is "not decided": sample for a longer time.
  5. The rule. "pass": more than half of the counted workers have the distance 0, and no counted worker has a
     distance above 256 bytes. "fail": every other decided case.

Usage: array-address-check2.py --l2 DIR --run G__E__p910 --cell G --binary <rinzler file> --s 2048 [--q 2048]
       (--q is left out for a kernel that reads the query vectors from registers)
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
MIN_SAMPLES = 20
MIN_COUNTED = 0.90
MAX_DISTANCE = 256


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
    expect = {"store": int(opt("--s")), "loads": int(opt("--q")) if opt("--q") is not None else None}
    kp = module("kernel_pair", "kernel-pair.py")
    pms = module("perf_mem_summary", "perf-mem-summary.py")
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
    addr, size, _ = kp.kernel_symbol(binary, cell)
    L = kp.listing(binary, addr, size)
    lo_i, hi_i, _ = kp.dot_loop(L)
    places = {"store": [a for a, t in L[lo_i:hi_i + 1] if re.match(r"vmovss DWORD PTR \[", t)],
              "loads": [a for a, t in L[max(lo_i - 2, 0):hi_i + 1] if re.match(r"vmov(aps|ups|dqa64|dqu64) zmm\d+,ZMMWORD PTR \[", t)]}
    print("   kernel at 0x%x; score stores at +%s; query loads at +%s" % (
        addr, ", +".join("0x%x" % a for a in places["store"]),
        ", +".join("0x%x" % a for a in places["loads"]) if places["loads"] else "none (the dot products read CPU registers)"))
    segs = pms.load_segments(binary)
    want = {}
    for kind, offs in places.items():
        for o in offs:
            va = addr + o
            for p_offset, p_vaddr, p_filesz in segs:
                if p_vaddr <= va < p_vaddr + p_filesz:
                    want["%x" % (va - p_vaddr + p_offset)] = kind      # the file offset, as perf prints it
    lo = collections.defaultdict(dict)
    cnt = collections.defaultdict(collections.Counter)
    workers = set()
    files = sorted(glob.glob(os.path.join(l2, "logs", run + ".*.mem.gz")))
    for f in files:
        eng = os.path.basename(f).split(".")[-3]
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                if "worker" not in line:
                    continue
                m = pms.LINE.match(line)
                if not m or not m.group("comm").strip().endswith("worker"):
                    continue
                key = (eng, m.group("tid"))
                if "rinzler+0x" not in line:
                    continue
                kind = want.get(line.rsplit("+0x", 1)[1].split(")")[0])
                a = int(m.group("addr"), 16)
                if not kind or a == 0:
                    continue
                workers.add(key)      # a worker of the kernel: it has a sample at one of these instructions
                cnt[key][kind] += 1
                if kind not in lo[key] or a < lo[key][kind]:
                    lo[key][kind] = a
    print("   %d sample files, %d workers with a sample at one of these instructions" % (len(files), len(workers)))
    verdicts = []
    for kind, label in (("store", "s_pages (score stores)"), ("loads", "dot_q (query loads)")):
        if expect[kind] is None:
            if places[kind]:
                print("   %-24s the listing has query loads from memory, and no expected offset was given: fail" % label)
                verdicts.append("fail")
            else:
                print("   %-24s not applicable: the listing shows that the query vectors come from CPU registers" % label)
            continue
        if not places[kind]:
            print("   %-24s an offset was given, and the listing has no such instruction: fail" % label)
            verdicts.append("fail")
            continue
        good = [k for k in workers if cnt[k][kind] >= MIN_SAMPLES]
        few = len(workers) - len(good)
        dist = collections.Counter((lo[k][kind] // 64 * 64 - expect[kind]) % 4096 for k in good)
        share = len(good) / len(workers) if workers else 0.0
        if share < MIN_COUNTED:
            v = "not decided"
        elif dist.get(0, 0) * 2 > len(good) and max(dist) <= MAX_DISTANCE:
            v = "pass"
        else:
            v = "fail"
        verdicts.append(v)
        print("   %-24s expected offset %4d; samples %d; workers counted %d of %d (%d with fewer than %d samples); workers by "
              "forward distance in bytes: %s -> %s" % (label, expect[kind], sum(cnt[k][kind] for k in workers), len(good), len(workers),
                                                       few, MIN_SAMPLES, ", ".join("%d (%d)" % kv for kv in sorted(dist.items())) or "-", v))
    overall = "fail" if "fail" in verdicts else "not decided" if "not decided" in verdicts else "pass"
    print("RESULT %s: %s" % (run, overall))
    sys.exit(0 if overall == "pass" else 1)


if __name__ == "__main__":
    main()
