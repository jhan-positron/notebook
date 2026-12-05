#!/usr/bin/env python3
"""amd-mech-20261130: the sampled K-row reads of the dot-product block, by key token and by cache line of the K row.

Words: tron = the inference program under test. Attention kernel = the compiled function apply_page_range of one
model shape. Dot-product block = the loop of the kernel that reads the K row of one key token (4 cache lines) once
per query head. KV page = 64 key tokens. K row of token t = bytes 256 x t to 256 x t + 255 of the K data of the page,
which starts at a memory page boundary. Line j = cache line number j (0 to 3) of a K row. IBS sample = one record of
the AMD sampling unit for one executed read: data address, the cache level that served it, and the wait for the data
in cycles ("weight").

Input: the stored sample lists of one run (hook PERFMEM of l2-run.sh: <run>.<engine>.mem.gz).
Output: for the reads of the dot-product block by pool workers, per key token (0 to 63) and per line: the number of
samples, the share that missed the first-level cache, and the mean wait in cycles. With two runs (--slow, --fast) the
difference of the miss shares is printed per token and line. The numbers are leads. The script decides nothing.

Usage: k-token-table.py --l2 DIR --binary <rinzler file> --slow RUN --fast RUN [--json FILE]
"""
import collections
import glob
import gzip
import importlib.util
import json
import os
import sys

FIX = "/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128"
DOT_LO, DOT_HI = 0x19d0, 0x1a62          # the dot-product block of build M, offsets inside the kernel
K_AREA_BYTES, ROW_BYTES, LINE_BYTES = 16384, 256, 64


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FIX, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def table(l2, binary, run, kp, pms):
    addr, size, _ = kp.kernel_symbol(binary, "G")
    listing = kp.listing(binary, addr, size)
    if not dict(listing).get(DOT_LO, "").startswith("vmovaps zmm0"):
        raise SystemExit("the dot-product block is not at +0x%x in %s" % (DOT_LO, binary))
    segs = pms.load_segments(binary)
    f2k = {}
    for off, _ in listing:
        va = addr + off
        for p_offset, p_vaddr, p_filesz in segs:
            if p_vaddr <= va < p_vaddr + p_filesz:
                f2k["%x" % (va - p_vaddr + p_offset)] = off
    cells = collections.defaultdict(lambda: [0, 0, 0])      # (token, line) -> samples, misses, sum of waits
    k_read = {off: text.startswith("vdpbf16ps") for off, text in listing if DOT_LO <= off <= DOT_HI}
    if sum(k_read.values()) != 4:
        raise SystemExit("expected 4 dot-product instructions in the block, found %d" % sum(k_read.values()))
    odd = [0]
    for f in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.mem.gz"))):
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                if "rinzler+0x" not in line:
                    continue
                off = f2k.get(line.rsplit("+0x", 1)[1].split(")")[0])
                if off is None or not DOT_LO <= off <= DOT_HI:
                    continue
                # Only the four dot-product instructions read a K row. The other reads of the block (vmovaps) are
                # reads of the query copies on the stack, and a first version of this script counted them by mistake.
                if not k_read.get(off):
                    continue
                m = pms.LINE.match(line)
                if not m or not m.group("comm").strip().endswith("worker") or "LOAD" not in m.group("op"):
                    continue
                a = int(m.group("addr"), 16)
                if a == 0:
                    continue
                if (a % 32768) >= K_AREA_BYTES:
                    odd[0] += 1                               # not in the K half of a 32 KiB block: counted, left out
                    continue
                t, j = (a % K_AREA_BYTES) // ROW_BYTES, (a % ROW_BYTES) // LINE_BYTES
                c = cells[(t, j)]
                c[0] += 1
                c[1] += 0 if "L1 hit" in m.group("lvl") else 1
                c[2] += int(m.group("weight"))
    if odd[0]:
        print("run %s: %d K-row reads with an address outside the K half of a 32 KiB block were left out" % (run, odd[0]))
    return cells


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    kp, pms = module("kernel_pair", "kernel-pair.py"), module("perf_mem_summary", "perf-mem-summary.py")
    l2, binary = opt("--l2"), opt("--binary")
    res = {side: table(l2, binary, opt("--" + side), kp, pms) for side in ("slow", "fast")}
    for side in ("slow", "fast"):
        n = sum(c[0] for c in res[side].values())
        miss = sum(c[1] for c in res[side].values())
        print("%s run %s: %d sampled K-line reads in the dot-product block, %.2f %% miss the first-level cache" % (
            side, opt("--" + side), n, 100.0 * miss / n if n else 0))

    def share(side, keys):
        n = sum(res[side][k][0] for k in keys)
        return (100.0 * sum(res[side][k][1] for k in keys) / n if n else float("nan")), n
    print("\nmiss share in percent by key token: slow, fast, difference (points), and samples slow|fast")
    for t in range(64):
        keys = [(t, j) for j in range(4)]
        (s, ns), (f, nf) = share("slow", keys), share("fast", keys)
        print("token %2d (row %2d of its memory page): %5.1f %5.1f %+5.1f   %5d|%5d  %s" % (t, t % 16, s, f, s - f, ns, nf, "#" * max(0, int(round(s - f)))))
    print("\nmean wait in cycles of the K-row reads by key token (slow | fast), and of the reads that missed (slow | fast)")
    for t in range(64):
        def waits(side):
            n = sum(res[side][(t, j)][0] for j in range(4)); w = sum(res[side][(t, j)][2] for j in range(4))
            return w / n if n else float("nan")
        print("token %2d: %6.1f | %6.1f" % (t, waits("slow"), waits("fast")))
    print("\nmiss share in percent by line of the K row (all tokens): slow, fast, difference")
    for j in range(4):
        (s, ns), (f, nf) = share("slow", [(t, j) for t in range(64)]), share("fast", [(t, j) for t in range(64)])
        print("line %d: %5.1f %5.1f %+5.1f   %6d|%6d" % (j, s, f, s - f, ns, nf))
    print("\ndifference of the miss share (slow - fast, points) by row inside the memory page (token modulo 16) and line")
    print("row    " + "".join("  line %d" % j for j in range(4)) + "    all lines")
    for r in range(16):
        d = []
        for j in range(4):
            keys = [(t, j) for t in range(r, 64, 16)]
            d.append(share("slow", keys)[0] - share("fast", keys)[0])
        keys = [(t, j) for t in range(r, 64, 16) for j in range(4)]
        print("row %2d " % r + "".join("%8.1f" % x for x in d) + "%12.1f" % (share("slow", keys)[0] - share("fast", keys)[0]))
    print("\ndifference of the miss share (slow - fast, points) by memory page of the K data (token // 16) and line")
    for q in range(4):
        d = []
        for j in range(4):
            keys = [(t, j) for t in range(16 * q, 16 * q + 16)]
            d.append(share("slow", keys)[0] - share("fast", keys)[0])
        print("page %d " % q + "".join("%8.1f" % x for x in d))
    js = opt("--json")
    if js:
        json.dump({side: {"%d,%d" % k: v for k, v in sorted(res[side].items())} for side in res}, open(js, "w"))


if __name__ == "__main__":
    main()
