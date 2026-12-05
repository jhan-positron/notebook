#!/usr/bin/env python3
"""amd-mech-20261130, step D1: leads on the CPU mechanism from stored memory-access samples (exploring).

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape. K row = the stored key vector of one token (256 bytes, 4 cache lines,
for Muse Glimmer 30B). s_pages = the score array of the kernel on the stack (16 rows of 256 bytes). dot_q = the
copy of the 16 query vectors on the stack. Offset of an array = its start address modulo 4096. Pass = one of the 16
runs of the dot-product loop for one stored token (one per query head). L1 = the first-level data cache of a core
(64 sets; bits 6 to 11 of an address give the set). IBS = instruction-based sampling of AMD CPUs: per sampled
operation the instruction address, the data address, the cache level that held the data, the level of the
address translation (TLB), and the wait for the data in CPU cycles ("weight").

Input: the sample lists of one run (<run>.<engine>.mem.gz, written by the hook PERFMEM of l2-run.sh), the run record
and the rinzler file that the run used. The script keeps the samples of the pool workers whose instruction is one
of: the 4 reads of the K row, the 4 reads of dot_q, the score store. It finds these instructions in the listing of
the given file.

Read-outs (README.md, section "Step D1"):
  R1  K-row reads: samples, share by cache level, share with a wait of 30 cycles or more, mean wait
  R2  K-row reads that miss L1: by cache line of the K row, and by the place of the K row inside its memory page
  R3  same-set test: K-row reads whose cache line lies in the L1 set of an s_pages line that is written during the
      same stored token, against the other K-row reads
  R4  score stores: share by cache level, per row of s_pages
  R5  reads of dot_q: share by cache level
  R6  share by the level of the address translation, for the three kinds of access

Usage: mem-leads.py --l2 DIR --run G__M__p6900 --binary <rinzler file> --s <offset of s_pages> [--json FILE]
"""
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
SLOW_WAIT_CYCLES_30 = 30
PAGE_BYTES_4096 = 4096
LINE_BYTES_64 = 64
ROW_BYTES_256 = 256
KV_BLOCK_BYTES_32768 = 32768


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FIX, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, run, binary, s_off = opt("--l2"), opt("--run"), opt("--binary"), int(opt("--s"))
    kp = module("kernel_pair", "kernel-pair.py")
    pms = module("perf_mem_summary", "perf-mem-summary.py")
    sha = hashlib.sha256(open(binary, "rb").read()).hexdigest()[:16]
    rec = open(os.path.join(l2, run + ".txt"), errors="replace").read()
    ran = re.search(r"binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", rec)
    if not ran or ran.group(1) != sha or ran.group(3) != ran.group(4):
        print("%s: the run record does not prove that the engines ran %s (sha256 %s)" % (run, binary, sha))
        sys.exit(2)
    addr, size, _ = kp.kernel_symbol(binary, "G")
    L = kp.listing(binary, addr, size)
    lo_i, hi_i, _ = kp.dot_loop(L)
    k_reads = [a for a, t in L[lo_i:hi_i + 1] if re.match(r"vdpbf16ps zmm\d+,zmm\d+,ZMMWORD PTR \[", t)]
    q_reads = [a for a, t in L[max(lo_i - 2, 0):hi_i + 1] if re.match(r"vmov(aps|ups|dqa64|dqu64) zmm\d+,ZMMWORD PTR \[rsp", t)]
    stores = [a for a, t in L[lo_i:hi_i + 1] if re.match(r"vmovss DWORD PTR \[", t)]
    # The displacement of a K-row read gives its cache line inside the K row (0x0, 0x40, 0x80, 0xc0).
    k_line = {}
    for a, t in L[lo_i:hi_i + 1]:
        if a in k_reads:
            m = re.search(r"\[[^\]]*?(?:\+0x([0-9a-f]+))?\]", t)
            k_line[a] = int(m.group(1), 16) // LINE_BYTES_64 if m and m.group(1) else 0
    assert len(k_reads) == 4 and sorted(k_line.values()) == [0, 1, 2, 3] and len(stores) == 1 and len(q_reads) == 4, (k_reads, k_line, q_reads, stores)
    segs = pms.load_segments(binary)
    want = {}
    for kind, offs in (("k", k_reads), ("q", q_reads), ("s", stores)):
        for o in offs:
            va = addr + o
            for p_offset, p_vaddr, p_filesz in segs:
                if p_vaddr <= va < p_vaddr + p_filesz:
                    want["%x" % (va - p_vaddr + p_offset)] = (kind, o)
    lo_off = min(a for a, _ in L[lo_i:hi_i + 1])
    print("== %s: binary sha256 %s, kernel at 0x%x, K-row reads at +%s, dot_q reads at +%s, score store at +0x%x; s_pages offset %d" % (
        run, sha, addr, ", +".join("0x%x" % a for a in k_reads), ", +".join("0x%x" % a for a in q_reads), stores[0], s_off))

    n = collections.Counter()
    lvl = {k: collections.Counter() for k in "kqs"}
    tlb = {k: collections.Counter() for k in "kqs"}
    op = {k: collections.Counter() for k in "kqs"}
    k_wait = collections.Counter()
    k_by_line = collections.defaultdict(collections.Counter)      # cache line of the K row -> counters
    k_by_slot = collections.defaultdict(collections.Counter)      # place of the K row in its memory page (0..15)
    k_by_token = collections.defaultdict(collections.Counter)     # token index in the KV page (0..63), when known
    k_same = collections.defaultdict(collections.Counter)         # same-set flag -> counters
    k_align = collections.Counter()
    s_by_row = collections.defaultdict(collections.Counter)
    wait_hist = collections.Counter()
    files = sorted(glob.glob(os.path.join(l2, "logs", run + ".*.mem.gz")))
    for f in files:
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                if "rinzler+0x" not in line:
                    continue
                key = want.get(line.rsplit("+0x", 1)[1].split(")")[0])
                if not key:
                    continue
                m = pms.LINE.match(line)
                if not m or not m.group("comm").strip().endswith("worker"):
                    continue
                kind, ioff = key
                a = int(m.group("addr"), 16)
                o = m.group("op").strip()
                op[kind][o] += 1
                if a == 0 or o not in ("LOAD", "STORE"):
                    n[kind + " without a data address"] += 1
                    continue
                level = m.group("lvl").strip()
                w = int(m.group("weight"))
                n[kind] += 1
                lvl[kind][level] += 1
                tlb[kind][m.group("tlb").strip()] += 1
                if kind == "k":
                    miss = level != "L1 hit"
                    row_start = a - LINE_BYTES_64 * k_line[ioff]
                    k_align["K row start modulo 256 = %d" % (row_start % ROW_BYTES_256)] += 1
                    slot = (row_start % PAGE_BYTES_4096) // ROW_BYTES_256
                    in_block = row_start % KV_BLOCK_BYTES_32768
                    k_align["K row start modulo 32768 below 16384" if in_block < 16384 else "K row start modulo 32768 at or above 16384"] += 1
                    token = in_block // ROW_BYTES_256 if in_block < 16384 else None
                    k_wait["wait"] += w
                    if "HitM" in m.group("snp"):
                        k_wait["hitm"] += 1
                    if w >= SLOW_WAIT_CYCLES_30:
                        k_wait["slow"] += 1
                    wait_hist["0" if w == 0 else "1-9" if w < 10 else "10-29" if w < 30 else "30-99" if w < 100 else "100-299" if w < 300 else "300+"] += 1
                    for table, k2 in ((k_by_line, k_line[ioff]), (k_by_slot, slot), (k_by_token, token)):
                        if k2 is None:
                            continue
                        table[k2]["n"] += 1
                        table[k2]["miss"] += miss
                        table[k2]["wait"] += w
                    if token is not None:
                        k_set = (a % PAGE_BYTES_4096) // LINE_BYTES_64
                        # Row h of s_pages is written at s_off + 256 h + 4 token. Its cache line has the set below.
                        same = (k_set - s_off // LINE_BYTES_64 - token // 16) % 4 == 0
                        k_same[same]["n"] += 1
                        k_same[same]["miss"] += miss
                        k_same[same]["wait"] += w
                elif kind == "s":
                    row = ((a % PAGE_BYTES_4096 - s_off) % PAGE_BYTES_4096) // ROW_BYTES_256
                    s_by_row[row]["n"] += 1
                    s_by_row[row]["miss"] += level not in ("L1 hit", "N/A")
                    s_by_row[row][level] += 1
    res = {"run": run, "binary_sha256": sha, "s_offset": s_off, "files": len(files), "n": dict(n)}
    print("   %d sample files; samples: K-row reads %d, dot_q reads %d, score stores %d" % (len(files), n["k"], n["q"], n["s"]))
    for kind, label in (("k", "K-row reads"), ("q", "dot_q reads"), ("s", "score stores")):
        tot = n[kind]
        print("   %-13s operation: %s" % (label, ", ".join("%s %d" % kv for kv in op[kind].most_common(4))))
        print("   %-13s cache level: %s" % (label, ", ".join("%s %.2f %% (%d)" % (k2, pct(v, tot), v) for k2, v in lvl[kind].most_common(8))))
        print("   %-13s address translation: %s" % (label, ", ".join("%s %.2f %%" % (k2, pct(v, tot)) for k2, v in tlb[kind].most_common(6))))
        res[kind] = {"levels": dict(lvl[kind]), "tlb": dict(tlb[kind]), "op": dict(op[kind])}
    nk = n["k"]
    miss_k = nk - lvl["k"]["L1 hit"]
    print("   R1 K-row reads: miss L1 %.2f %%, wait of 30 cycles or more %.2f %%, mean wait %.2f cycles, served by the cache of another core in modified state %d" % (
        pct(miss_k, nk), pct(k_wait["slow"], nk), k_wait["wait"] / nk if nk else 0, k_wait["hitm"]))
    print("      waits in cycles: " + ", ".join("%s: %.2f %%" % (b, pct(wait_hist[b], nk)) for b in ("0", "1-9", "10-29", "30-99", "100-299", "300+")))
    print("      alignment check: " + ", ".join("%s: %d" % kv for kv in sorted(k_align.items())))
    print("   R2 K-row reads, share that misses L1, by cache line of the K row: " + ", ".join(
        "line %d: %.2f %% of %d" % (k2, pct(c["miss"], c["n"]), c["n"]) for k2, c in sorted(k_by_line.items())))
    print("      by the place of the K row in its memory page (0 = starts at the page boundary): " + " ".join(
        "%d:%.1f" % (k2, pct(c["miss"], c["n"])) for k2, c in sorted(k_by_slot.items())))
    if k_by_token:
        print("      by token index in the KV page, in groups of 4 tokens: " + " ".join(
            "%d-%d:%.1f" % (g, g + 3, pct(sum(k_by_token[t]["miss"] for t in range(g, g + 4)), sum(k_by_token[t]["n"] for t in range(g, g + 4))))
            for g in range(0, 64, 4)))
    for same in (True, False):
        c = k_same[same]
        print("   R3 K-row reads %s an s_pages line of the same token: %d samples, miss L1 %.2f %%, mean wait %.2f cycles" % (
            "in the L1 set of" if same else "in no L1 set of", c["n"], pct(c["miss"], c["n"]), c["wait"] / c["n"] if c["n"] else 0))
    print("   R4 score stores by row of s_pages (samples, share not in L1): " + " ".join(
        "%d:%d/%.1f" % (r, c["n"], pct(c["miss"], c["n"])) for r, c in sorted(s_by_row.items())))
    res.update({"k_miss_pct": pct(miss_k, nk), "k_slow_pct": pct(k_wait["slow"], nk), "k_mean_wait": k_wait["wait"] / nk if nk else 0,
                "k_hitm": k_wait["hitm"], "wait_hist": dict(wait_hist), "k_align": dict(k_align),
                "k_by_line": {str(k2): dict(c) for k2, c in k_by_line.items()}, "k_by_slot": {str(k2): dict(c) for k2, c in k_by_slot.items()},
                "k_by_token": {str(k2): dict(c) for k2, c in k_by_token.items()},
                "k_same_set": {str(k2): dict(c) for k2, c in k_same.items()}, "s_by_row": {str(k2): dict(c) for k2, c in s_by_row.items()}})
    js = opt("--json")
    if js:
        json.dump(res, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
