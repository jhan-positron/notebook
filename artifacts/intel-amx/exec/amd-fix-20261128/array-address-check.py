#!/usr/bin/env python3
"""amd-fix-20261128: where the two work arrays of the attention kernel really lie, read from memory-access samples.

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape. s_pages = the score array of one KV page (a 64-token block of stored
keys and values). dot_q = the copy of the query vectors that the dot products read. Worker = one thread of the
worker pool of an engine. Offset of an array = its start address modulo 4096 (a memory page has 4,096 bytes).
IBS = instruction-based sampling of AMD CPUs: the profiler perf picks single executed operations and stores the
address of the instruction and the address of the data that it reads or writes.

Input: the sample lists that the hook PERFMEM of ../amd-regress-20261127/l2-run.sh writes (<run>.<engine>.mem.gz).
The script keeps the samples of the workers at two kinds of instructions of the Muse Glimmer kernel:
  - the store of one score into s_pages (one instruction)
  - the four loads of a query vector from dot_q (four instructions)
For every worker it takes the lowest and the highest data address of each kind. The lowest address of a kind is the
start of the array when enough samples exist (the first row and the first value are written as often as the others).
It prints, per run: the number of workers, the offset of each array (the value of most workers), and every worker by
its forward distance from that offset modulo 4096. Workers with fewer than MIN_SAMPLES samples of a kind are reported
apart and are not counted.
The instruction places come from the listings of our builds (kernel-listing.py); a nightly file holds the same kernel.

Limits of this version, and the extension that the fix plan asks for (status/fix-amd-regression.md, section 3.2):
  - It knows four binaries of cell G only (table KERNEL). For a new build the kernel start comes from the symbol
    table of that exact binary, and the instruction places from its own listing.
  - Cell L (llama-3.1-8b): the kernel has four score stores and reads the query vectors from CPU registers. The
    extension takes the four store instructions and reports the query loads as "not applicable".
  - It prints offsets. The extension takes the expected offset as an argument and prints "pass", "fail" or "not
    decided" by the rule of the plan.

Usage: array-address-check.py --l2 DIR --runs "G__y__p81 G__Y__p81 ..."
"""
import collections
import glob
import gzip
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "amd-regress-20261127")
U = "/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked"
# kernel of Muse Glimmer: file version, start address, and the places of the instructions inside the function
KERNEL = {"x": ("2026.11.25-73ab1891", 0x887ced0), "y": ("2026.11.26-d78690db", 0x88f68c0),
          "X": ("b35build.x-73ab1891", 0x1923240), "Y": ("b35build.y-d78690db", 0x1939480)}
PLACES = {"x": {"store": [0x1343], "loads": [0x12d0, 0x12d8, 0x12e0, 0x12f3]},
          "y": {"store": [0x1a4f], "loads": [0x19d0, 0x19db, 0x19e6, 0x19fc]}}
PLACES["X"], PLACES["Y"] = PLACES["x"], PLACES["y"]
SIZE = 4096   # bytes of each array in the Muse Glimmer kernel (16 rows of 256 bytes)
MIN_SAMPLES = 20   # a worker with fewer samples of one kind cannot give the start of that array


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(OLD, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def main():
    argv = sys.argv[1:]
    l2 = argv[argv.index("--l2") + 1]
    runs = argv[argv.index("--runs") + 1].split()
    pms = module("perf_mem_summary", "perf-mem-summary.py")
    for run in runs:
        arm = run.split("__")[1]
        version, start = KERNEL[arm]
        segs = pms.load_segments("%s/%s/opt/positron/bin/rinzler" % (U, version))
        want = {}
        for kind, offs in PLACES[arm].items():
            for o in offs:
                va = start + o
                for p_offset, p_vaddr, p_filesz in segs:
                    if p_vaddr <= va < p_vaddr + p_filesz:
                        want["%x" % (va - p_vaddr + p_offset)] = kind    # the file offset, as perf prints it
        lo = collections.defaultdict(lambda: {"store": None, "loads": None})
        hi = collections.defaultdict(lambda: {"store": None, "loads": None})
        cnt = collections.defaultdict(collections.Counter)
        n = collections.Counter()
        files = sorted(glob.glob(os.path.join(l2, "logs", run + ".*.mem.gz")))
        for f in files:
            eng = os.path.basename(f).split(".")[-3]
            with gzip.open(f, "rt", errors="replace") as fh:
                for line in fh:
                    if "rinzler+0x" not in line or "worker" not in line:
                        continue
                    off = line.rsplit("+0x", 1)[1].split(")")[0]
                    kind = want.get(off)
                    if not kind:
                        continue
                    m = pms.LINE.match(line)
                    if not m or not m.group("comm").strip().endswith("worker"):
                        continue
                    addr = int(m.group("addr"), 16)
                    if addr == 0:
                        continue
                    key = (eng, m.group("tid"))
                    n[kind] += 1
                    cnt[key][kind] += 1
                    if lo[key][kind] is None or addr < lo[key][kind]:
                        lo[key][kind] = addr
                    if hi[key][kind] is None or addr > hi[key][kind]:
                        hi[key][kind] = addr
        print("%s: %d files, %d samples of score stores, %d samples of query loads, %d workers" % (
            run, len(files), n["store"], n["loads"], len(lo)))
        for kind, label, last in (("store", "s_pages (score stores)", 4), ("loads", "dot_q (query loads)", 64)):
            # Both arrays are aligned to 64 bytes. A worker with few samples can miss the first values of the array,
            # so the lowest address is rounded down to 64 bytes. The offset of most workers is the result. Every
            # worker is then listed by its forward distance from that offset, modulo 4096. A worker with fewer than
            # MIN_SAMPLES samples of a kind is reported apart and is not counted.
            few = [k for k in lo if cnt[k][kind] < MIN_SAMPLES]
            good = [k for k in lo if cnt[k][kind] >= MIN_SAMPLES]
            if not good:
                print("   %-24s no worker has %d samples or more: not decided, sample for a longer time" % (label, MIN_SAMPLES))
                continue
            starts = collections.Counter(lo[k][kind] // 64 * 64 % 4096 for k in good)
            top = starts.most_common(1)[0][0]
            dist = collections.Counter((lo[k][kind] // 64 * 64 - top) % 4096 for k in good)
            spans = [hi[k][kind] - lo[k][kind] + last for k in good]
            print("   %-24s offset %4d; workers by forward distance from it in bytes: %s; workers with fewer than %d samples: %d; "
                  "span of the sampled addresses: %d to %d bytes (array: %d)" % (
                      label, top, ", ".join("%d (%d)" % kv for kv in sorted(dist.items())), MIN_SAMPLES, len(few),
                      min(spans), max(spans), SIZE))


if __name__ == "__main__":
    main()
