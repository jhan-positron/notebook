#!/usr/bin/env python3
"""pr5666-hugepage-20261130: which page size held the data of the attention kernel in the stored AMD runs.

Question (tron PR 5666, comment 7296352853): the PR uses 4096 bytes as the memory page size. Is it affected when
huge pages (2 MiB or 1 GiB) are used?

Words: tron = the inference program under test. rinzler = its production server (one process is one engine).
Attention kernel = the compiled function apply_page_range of one model shape. K row = the stored key vector of one
token. s_pages = the score array of the kernel on the stack. dot_q = the copy of the query vectors on the stack.
Mapping = one line of /proc/<pid>/maps: a range of addresses with one kind of memory behind it. hugetlbfs = the
Linux file system whose files consist of huge pages (1 GiB on these machines). THP = transparent huge pages: the
kernel may back ordinary memory with 2 MiB pages on its own. IBS = instruction-based sampling of AMD CPUs: per
sampled operation the instruction address and the data address.

Input per run, all stored by l2-run.sh of the fix work (exec/amd-fix-20261128):
  <run>.txt                 the run record (hash of the rinzler file that the engines ran)
  logs/<run>.<e>.mem.gz     the sampled memory accesses of the worker threads of engine <e>
  logs/<run>.<e>.maps       /proc/<pid>/maps of the engine, read after the load
  logs/<run>.<e>.numa_maps  /proc/<pid>/numa_maps: the page size of every mapping (kernelpagesize_kB)
  logs/<run>.<e>.smaps      of /proc/<pid>/smaps, one line per mapping with 1 MiB or more resident: AnonHugePages

The script keeps the samples of three kinds of instruction of the dot-product loop (found in the listing of the
rinzler file, as mem-leads.py of exec/amd-mech-20261130 does): the 4 reads of the K row, the 4 reads of dot_q, the
score store. For each sample it finds the mapping that holds the data address, and reports per kind: the page size
of the mapping, what the mapping is, and whether any mapping of the engine holds a transparent huge page.

Usage: access-page-size.py [--json FILE]
"""
import bisect
import collections
import glob
import gzip
import hashlib
import importlib.util
import json
import os
import re
import sys

FIX = "/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128"
RES = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128"
BUILDS = "/home/jhan/workspace/ai-runs/amd-fix-20261128-build"
# (host, run, build tree, what the run is)
RUNS = [
    ("andoria-11", "G__M__p6900", "swd-m", "base build, slow stack position"),
    ("andoria-11", "G__M__p6901", "swd-m", "base build, fast stack position"),
    ("andoria-07", "G__M__p6900", "swd-m", "base build, slow stack position"),
    ("andoria-07", "G__M__p6901", "swd-m", "base build, fast stack position"),
    ("andoria-11", "G__S__p7201", "swd-s", "build of the PR"),
    ("andoria-11", "G__S__p7203", "swd-s", "build of the PR"),
    ("andoria-11", "G__S__p7205", "swd-s", "build of the PR"),
    ("andoria-11", "G__S__p7206", "swd-s", "build of the PR"),
]
KIND_NAME = {"k": "K-row reads", "q": "dot_q reads", "s": "score stores"}
# One line of "perf script -F comm,tid,cpu,ip,dso,dsoff,addr,weight,data_src". The BLK field can be empty: perf prints
# no value there for the cache level "Remote core, same node Any cache hit". The pattern LINE of perf-mem-summary.py
# needs a value and so drops these lines (found by the fact check of 2026-12-01). This pattern takes both forms.
LINE = re.compile(r"^\s*(?P<comm>.+?)\s+(?P<tid>\d+)\s+\[(?P<cpu>\d+)\]\s+(?P<addr>[0-9a-f]+)\s+(?P<src>[0-9a-f]+)\s+"
                  r"\|OP (?P<op>[^|]*)\|LVL (?P<lvl>[^|]*)\|SNP (?P<snp>[^|]*)\|TLB (?P<tlb>[^|]*)\|LCK (?P<lck>[^|]*)"
                  r"\|BLK\s+(?:(?P<blk>\S+)\s+)?(?P<weight>\d+)\s+(?P<ip>[0-9a-f]+)\s+"
                  r"\((?P<dso>.*?)(?:\+0x(?P<off>[0-9a-f]+))?\)\s*$")
GUARD_BYTES_4096 = 4096
THP_BYTES = 2 * 1024 * 1024


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FIX, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def wanted_instructions(kp, pms, binary):
    """File offsets of the three kinds of instruction: {offset as hex text: kind}."""
    addr, size, _ = kp.kernel_symbol(binary, "G")
    L = kp.listing(binary, addr, size)
    lo_i, hi_i, _ = kp.dot_loop(L)
    k_reads = [a for a, t in L[lo_i:hi_i + 1] if re.match(r"vdpbf16ps zmm\d+,zmm\d+,ZMMWORD PTR \[", t)]
    q_reads = [a for a, t in L[max(lo_i - 2, 0):hi_i + 1]
               if re.match(r"vmov(aps|ups|dqa64|dqu64) zmm\d+,ZMMWORD PTR \[rsp", t)]
    stores = [a for a, t in L[lo_i:hi_i + 1] if re.match(r"vmovss DWORD PTR \[", t)]
    assert len(k_reads) == 4 and len(q_reads) == 4 and len(stores) == 1, (k_reads, q_reads, stores)
    want = {}
    for kind, offs in (("k", k_reads), ("q", q_reads), ("s", stores)):
        for o in offs:
            va = addr + o
            for p_offset, p_vaddr, p_filesz in pms.load_segments(binary):
                if p_vaddr <= va < p_vaddr + p_filesz:
                    want["%x" % (va - p_vaddr + p_offset)] = kind
    assert len(want) == 9, want
    return want


def read_maps(path):
    """Every mapping of the engine: (start, end, permissions, name), in address order."""
    out = []
    for line in open(path, errors="replace"):
        m = re.match(r"^([0-9a-f]+)-([0-9a-f]+) (\S+) \S+ \S+ \S+\s*(.*)$", line.rstrip("\n"))
        if m:
            out.append((int(m.group(1), 16), int(m.group(2), 16), m.group(3), m.group(4).strip()))
    out.sort()
    return out


def read_numa_maps(path):
    """Start address -> (page size of the mapping in kB, whether the kernel marks it as huge page memory)."""
    out = {}
    for line in open(path, errors="replace"):
        parts = line.split()
        if not parts:
            continue
        size = [p for p in parts if p.startswith("kernelpagesize_kB=")]
        out[int(parts[0], 16)] = (int(size[0].split("=")[1]) if size else None, "huge" in parts[1:])
    return out


def read_smaps(path):
    """Start address -> kB of transparent huge pages, for every mapping with 1 MiB or more resident."""
    out = {}
    for line in open(path, errors="replace"):
        m = re.match(r"^([0-9a-f]+)-[0-9a-f]+ .*\banon_huge_kB=(\d+)\b", line)
        if m:
            out[int(m.group(1), 16)] = int(m.group(2))
    return out


def describe(maps, i):
    """What mapping i is: a hugetlbfs file, a thread stack of the C library, or other memory."""
    lo, hi, perms, name = maps[i]
    if name.startswith("/dev/hugepages/"):
        return "hugetlbfs file"
    if name == "[stack]":
        return "stack of the main thread"
    if name == "" and perms == "rw-p" and i > 0:
        g_lo, g_hi, g_perms, g_name = maps[i - 1]
        if g_hi == lo and g_perms == "---p" and g_name == "" and g_hi - g_lo == GUARD_BYTES_4096:
            return "thread stack (private memory of %.0f KiB with a 4 KiB guard below it)" % ((hi - lo) / 1024)
    return "other (%s %s)" % (perms, name or "no name")


def main():
    argv = sys.argv[1:]
    json_file = argv[argv.index("--json") + 1] if "--json" in argv else None
    kp = module("kernel_pair", "kernel-pair.py")
    pms = module("perf_mem_summary", "perf-mem-summary.py")
    want_of = {}
    result = []
    total = collections.Counter()
    total_tlb = collections.Counter()
    for host, run, tree, what in RUNS:
        binary = os.path.join(BUILDS, tree, "gen", "rinzler")
        sha = hashlib.sha256(open(binary, "rb").read()).hexdigest()[:16]
        l2 = os.path.join(RES, host, "l2")
        rec = open(os.path.join(l2, run + ".txt"), errors="replace").read()
        ran = re.search(r"binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", rec)
        assert ran and ran.group(1) == sha and ran.group(3) == ran.group(4), (run, sha, ran and ran.groups())
        if tree not in want_of:
            want_of[tree] = wanted_instructions(kp, pms, binary)
        want = want_of[tree]
        tally = collections.Counter()         # (kind, page size kB, description) -> samples
        mappings = collections.defaultdict(set)  # (kind, page size kB, description) -> the mappings that were hit
        thp_mappings = 0
        listed = 0
        engines = 0
        stack_listed = collections.Counter()  # for stack mappings that were hit: listed in smaps or not
        tlb = {k: collections.Counter() for k in "kqs"}  # level of the address translation, per kind
        old_pattern_drops = collections.Counter()        # samples that the pattern of perf-mem-summary.py drops
        unparsed = 0
        for f in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.mem.gz"))):
            base = f[:-len(".mem.gz")]
            maps = read_maps(base + ".maps")
            starts = [m[0] for m in maps]
            numa = read_numa_maps(base + ".numa_maps")
            smaps = read_smaps(base + ".smaps")
            engines += 1
            listed += len(smaps)
            thp_mappings += sum(1 for v in smaps.values() if v > 0)
            with gzip.open(f, "rt", errors="replace") as fh:
                for line in fh:
                    if "rinzler+0x" not in line:
                        continue
                    kind = want.get(line.rsplit("+0x", 1)[1].split(")")[0])
                    if not kind:
                        continue
                    m = LINE.match(line)
                    if not m:
                        unparsed += 1
                        continue
                    if not m.group("comm").strip().endswith("worker"):
                        continue
                    if not pms.LINE.match(line):
                        old_pattern_drops[kind] += 1
                    a = int(m.group("addr"), 16)
                    if a == 0 or m.group("op").strip() not in ("LOAD", "STORE"):
                        tally[(kind, None, "no data address in the sample")] += 1
                        continue
                    i = bisect.bisect_right(starts, a) - 1
                    if i < 0 or not (maps[i][0] <= a < maps[i][1]):
                        tally[(kind, None, "address in no mapping")] += 1
                        continue
                    page_kb, huge = numa.get(maps[i][0], (None, False))
                    tlb[kind][m.group("tlb").strip()] += 1
                    d = describe(maps, i)
                    key = (kind, page_kb, d + (", marked huge" if huge else ""))
                    tally[key] += 1
                    mappings[key].add((base, maps[i][0]))
                    if d.startswith("thread stack"):
                        thp = smaps.get(maps[i][0])
                        stack_listed["listed, %d kB of transparent huge pages" % thp if thp is not None
                                     else "not listed (under 1 MiB resident)"] += 1
        print("== %s %s (%s): rinzler sha256 %s, %d engines" % (host, run, what, sha, engines))
        for kind in "kqs":
            n = sum(v for (k, _, _), v in tally.items() if k == kind)
            for (k, page_kb, d), v in sorted(tally.items(), key=lambda kv: -kv[1]):
                if k != kind:
                    continue
                print("   %-12s %7d samples, %6.2f %%: page size %s kB, %s, in %d mappings" % (
                    KIND_NAME[kind], v, 100.0 * v / n, page_kb, d, len(mappings[(k, page_kb, d)])))
                total[(kind, page_kb, d.split(" (")[0])] += v
        assert unparsed == 0, "%s: %d lines of the wanted instructions do not parse" % (run, unparsed)
        for kind in "kqs":
            n = sum(tlb[kind].values())
            print("   %-12s address translation: %s" % (KIND_NAME[kind], ", ".join(
                "%s %d (%.4f %%)" % (k2, v, 100.0 * v / n) for k2, v in tlb[kind].most_common())))
            for k2, v in tlb[kind].items():
                total_tlb[(kind, k2)] += v
        print("   samples that the line pattern of perf-mem-summary.py drops: %s" % (
            ", ".join("%s %d" % (KIND_NAME[k], old_pattern_drops[k]) for k in "kqs")))
        thp_counters = {}
        kfile = os.path.join(l2, "logs", run + ".kernel")
        if os.path.exists(kfile):
            when = None
            for line in open(kfile, errors="replace"):
                if line.startswith("### "):
                    when = line.split()[1]
                elif line.startswith(("thp_fault_alloc ", "thp_collapse_alloc ")):
                    thp_counters.setdefault(line.split()[0], {})[when] = int(line.split()[1])
        print("   machine-wide counters before and after the load: %s" % (", ".join(
            "%s %s -> %s" % (k2, v.get("before"), v.get("after")) for k2, v in sorted(thp_counters.items())) or "none stored"))
        print("   mappings with an Rss of 1 MiB or more: %d, of these with AnonHugePages above 0: %d" % (
            listed, thp_mappings))
        print("   stack mappings of the samples in that list: %s" % (
            ", ".join("%s: %d samples" % kv for kv in sorted(stack_listed.items())) or "none hit"))
        result.append({"host": host, "run": run, "what": what, "sha256": sha, "engines": engines,
                       "tally": [{"kind": k, "page_kB": p, "mapping": d, "samples": v,
                                  "mappings": len(mappings[(k, p, d)])} for (k, p, d), v in tally.items()],
                       "listed_mappings": listed, "thp_mappings": thp_mappings,
                       "stack_listed": dict(stack_listed), "tlb": {k: dict(v) for k, v in tlb.items()},
                       "old_pattern_drops": dict(old_pattern_drops), "thp_counters": thp_counters})
    print("== all %d runs" % len(RUNS))
    for kind in "kqs":
        n = sum(v for (k, _, _), v in total.items() if k == kind)
        for (k, page_kb, d), v in sorted(total.items(), key=lambda kv: -kv[1]):
            if k == kind:
                print("   %-12s %8d of %8d samples (%7.3f %%): page size %s kB, %s" % (
                    KIND_NAME[kind], v, n, 100.0 * v / n, page_kb, d))
    for kinds, label in (("k", "K-row reads"), ("qs", "dot_q reads and score stores")):
        n = sum(v for (k, _), v in total_tlb.items() if k in kinds)
        l1 = sum(v for (k, t), v in total_tlb.items() if k in kinds and t == "L1 hit")
        print("   %-28s address translation in the L1 TLB: %d of %d samples (%.4f %%), elsewhere %d" % (
            label, l1, n, 100.0 * l1 / n, n - l1))
    if json_file:
        json.dump(result, open(json_file, "w"), indent=1)


if __name__ == "__main__":
    main()
