#!/usr/bin/env python3
"""amd-regress-20261127: the memory-access samples of the pool workers inside the attention kernel, per arm.

Words: tron = the inference program under test. rinzler = its production server. Arm = one rinzler file under test.
Attention kernel = the function apply_page_range of the model. IBS = instruction-based sampling of AMD CPUs: perf
(the Linux profiler) picks one executed operation about every N CPU cycles. For a load it stores the address of the
instruction, the address of the data, the cache level that held the data, and the time that the load waited for the
data in CPU cycles ("weight"). HITM = the data was in the cache of another core in modified state.

Input: the sample lists that l2-run.sh writes with PERFMEM (<run>.<engine>.mem.gz) and the mapping list of the
engine (<run>.<engine>.maps). The script keeps the samples of the pool workers whose instruction lies inside the
attention kernel. It sorts them by the part of the kernel (the three hot loops and the rest), by the kind of memory
that the data address lies in (thread stack, huge pages, other), and by the cache level.

Output per arm: samples, loads, the share of the loads by cache level, the mean wait of a load, and the sum of the
waits, per part of the kernel and kind of memory.

Usage: perf-mem-summary.py --l2 DIR --pass 81 [--cell G] [--arms "x y X Y"] [--json FILE]
"""
import bisect
import collections
import glob
import gzip
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
U = "/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked"
KERNEL = {"x": ("2026.11.25-73ab1891", 0x887ced0, 0x2787), "y": ("2026.11.26-d78690db", 0x88f68c0, 0x337d),
          "X": ("b35build.x-73ab1891", 0x1923240, 0x2787), "Y": ("b35build.y-d78690db", 0x1939480, 0x337d)}
# parts of the kernel of commit y, by offset inside the function (from the disassembly of our build)
PARTS_Y = [(0x19d0, 0x1a68, "loop 1: Q times K (dot products)"), (0x2070, 0x2106, "loop 2: weights times V"), (0x24c0, 0x2556, "loop 3: weights times V")]
LINE = re.compile(r"^\s*(?P<comm>.+?)\s+(?P<tid>\d+)\s+\[(?P<cpu>\d+)\]\s+(?P<addr>[0-9a-f]+)\s+(?P<src>[0-9a-f]+)\s+\|OP (?P<op>[^|]*)\|LVL (?P<lvl>[^|]*)\|SNP (?P<snp>[^|]*)\|TLB (?P<tlb>[^|]*)\|LCK (?P<lck>[^|]*)\|BLK\s+(?P<blk>\S+)\s+(?P<weight>\d+)\s+(?P<ip>[0-9a-f]+)\s+\((?P<dso>.*?)(?:\+0x(?P<off>[0-9a-f]+))?\)\s*$")


def load_segments(path):
    spec = importlib.util.spec_from_file_location("pf", os.path.join(HERE, "perf-funcs.py"))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["pf"]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m.load_segments(path)


def read_maps(path):
    """Sorted list of (start, end, kind) of the mappings of an engine."""
    out = []
    prev_end, prev_kind = 0, ""
    for line in open(path, errors="replace"):
        q = line.split(None, 5)
        if len(q) < 5:
            continue
        a, b = (int(v, 16) for v in q[0].split("-"))
        name = q[5].strip() if len(q) > 5 else ""
        size = b - a
        if "hugepages" in name:
            kind = "huge pages (K, V, activations)"
        elif name == "[stack]":
            kind = "stack of the main thread"
        elif name.endswith("rinzler"):
            kind = "rinzler file (code, constants, globals)"
        elif name == "" and q[1].startswith("rw") and 4 * 1024 * 1024 <= size <= 64 * 1024 * 1024 and size % (4 * 1024 * 1024) in (0, 4 * 1024 * 1024 - 4096):
            kind = "thread stack"
        elif name == "":
            kind = "other anonymous memory (heap)"
        else:
            kind = "other file"
        out.append((a, b, kind))
        prev_end, prev_kind = b, kind
    out.sort()
    return out


def kind_of(maps, starts, addr):
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0 and maps[i][0] <= addr < maps[i][1]:
        return maps[i][2]
    return "no mapping"


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, p, cell = opt("--l2"), opt("--pass"), opt("--cell", "G")
    arms = opt("--arms", "x y X Y").split()
    res = {}
    for arm in arms:
        version, start, size = KERNEL[arm]
        segs = load_segments("%s/%s/opt/positron/bin/rinzler" % (U, version))
        def vaddr(off):
            for p_offset, p_vaddr, p_filesz in segs:
                if p_offset <= off < p_offset + p_filesz:
                    return off - p_offset + p_vaddr
            return None
        tot = collections.Counter()
        cells = collections.defaultdict(lambda: collections.Counter())      # (part, kind) -> counters
        offs = collections.defaultdict(lambda: collections.Counter())       # kernel offset of the instruction -> counters
        low12 = collections.defaultdict(collections.Counter)                 # kind -> data address modulo 4096 (in 64-byte steps) of slow loads
        for f in sorted(glob.glob(os.path.join(l2, "logs", "%s__%s__p%s.*.mem.gz" % (cell, arm, p)))):
            maps = read_maps(f[:-len(".mem.gz")] + ".maps")
            starts = [m[0] for m in maps]
            with gzip.open(f, "rt", errors="replace") as fh:
                for line in fh:
                    m = LINE.match(line)
                    if not m:
                        tot["unparsed"] += 1
                        continue
                    tot["samples"] += 1
                    if not m.group("comm").strip().endswith("worker"):
                        continue
                    tot["worker samples"] += 1
                    if m.group("off") is None or not m.group("dso").endswith("rinzler"):
                        continue
                    va = vaddr(int(m.group("off"), 16))
                    if va is None or not (start <= va < start + size):
                        continue
                    off = va - start
                    tot["worker samples in the kernel"] += 1
                    op = m.group("op").strip()
                    part = "rest of the kernel"
                    if arm in "yY":
                        for lo, hi, name in PARTS_Y:
                            if lo <= off < hi:
                                part = name
                    w = int(m.group("weight"))
                    lvl, snp = m.group("lvl").strip(), m.group("snp").strip()
                    kind = kind_of(maps, starts, int(m.group("addr"), 16)) if op in ("LOAD", "STORE") else "-"
                    c = cells[(part, kind)]
                    c["samples"] += 1
                    o = offs[off]
                    o["samples"] += 1
                    if op == "LOAD":
                        c["loads"] += 1
                        c["wait"] += w
                        c["lvl " + lvl] += 1
                        o["loads"] += 1
                        o["wait"] += w
                        if "HitM" in snp:
                            c["hitm"] += 1
                            o["hitm"] += 1
                        if w >= 30:
                            c["slow loads (30 cycles or more)"] += 1
                            c["slow wait"] += w
                            o["slow"] += 1
                            low12[kind][(int(m.group("addr"), 16) % 4096) // 64 * 64] += 1
                    elif op == "STORE":
                        c["stores"] += 1
                        o["stores"] += 1
        res[arm] = {"totals": dict(tot), "cells": {"%s | %s" % k: dict(v) for k, v in cells.items()},
                    "offsets": {"%x" % k: dict(v) for k, v in offs.items()}, "slow_low12": {k: dict(v) for k, v in low12.items()}}
        n = tot["worker samples in the kernel"]
        print("== arm %s: %d samples, %d of pool workers, %d of them inside the attention kernel (lines not parsed: %d)" % (
            arm, tot["samples"], tot["worker samples"], n, tot["unparsed"]))
        print("   %-34s %-40s %8s %8s %7s %7s %7s %7s %9s %10s %8s" % ("part of the kernel", "memory of the data", "samples", "loads", "L1 %", "L2 %", "L3 %", "HITM", "mean wait", "sum wait", "slow"))
        for (part, kind), c in sorted(cells.items(), key=lambda kv: -kv[1]["samples"]):
            if c["samples"] < max(20, n // 500):
                continue
            ld = c["loads"] or 1
            print("   %-34s %-40s %8d %8d %7.1f %7.1f %7.1f %7d %9.2f %10d %8d" % (
                part[:34], kind[:40], c["samples"], c["loads"], 100 * c["lvl L1 hit"] / ld, 100 * c["lvl L2 hit"] / ld, 100 * c["lvl L3 hit"] / ld,
                c["hitm"], c["wait"] / ld, c["wait"], c["slow loads (30 cycles or more)"]))
        lv = collections.Counter()
        for c in cells.values():
            for k, v in c.items():
                if k.startswith("lvl "):
                    lv[k[4:]] += v
        print("   cache levels of all loads in the kernel: " + ", ".join("%s %d" % kv for kv in lv.most_common(8)))
    js = opt("--json")
    if js:
        json.dump(res, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
