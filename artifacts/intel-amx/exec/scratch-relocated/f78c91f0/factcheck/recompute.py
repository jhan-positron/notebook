#!/usr/bin/env python3
"""Independent recompute for the fact check of the PR 5666 huge page reply.

Own code: it does not import access-page-size.py, kernel-pair.py or perf-mem-summary.py.
The 9 instructions are given as virtual addresses that I read myself from objdump listings
(kernel-m.lst, kernel-s.lst). A sample is selected by its ABSOLUTE instruction address
(ip), computed from the r-xp mapping of rinzler in the .maps file of the engine. The
dso+offset text of perf is used only as a cross-check.

Usage: recompute.py <host> <run> <M|S> <out.json>
"""
import bisect
import collections
import glob
import gzip
import json
import os
import re
import sys

RES = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128"
# virtual addresses read from my own objdump listings
INSN = {
    "M": {"q": [0x1940490, 0x194049b, 0x19404a6, 0x19404bc],
          "k": [0x19404b5, 0x19404cb, 0x19404d3, 0x19404db],
          "s": [0x194050f]},
    "S": {"q": [0x1940a40, 0x1940a4b, 0x1940a56, 0x1940a6c],
          "k": [0x1940a65, 0x1940a7b, 0x1940a83, 0x1940a8b],
          "s": [0x1940abf]},
}
# text segment of both binaries (readelf -lW): file offset 0xb54240, vaddr 0xb55240
TEXT_VADDR_MINUS_OFFSET = 0x1000


def parse_maps(path):
    out = []
    for line in open(path, errors="replace"):
        f = line.rstrip("\n").split(None, 5)
        if len(f) < 5 or "-" not in f[0]:
            continue
        lo, hi = (int(x, 16) for x in f[0].split("-"))
        out.append({"lo": lo, "hi": hi, "perm": f[1], "pgoff": int(f[2], 16), "dev": f[3],
                    "inode": f[4], "name": f[5].strip() if len(f) > 5 else ""})
    out.sort(key=lambda m: m["lo"])
    return out


def parse_numa(path):
    """start -> dict(pagesize_kB or None, huge marker, file name, raw)"""
    out = {}
    for line in open(path, errors="replace"):
        t = line.split()
        if not t:
            continue
        start = int(t[0], 16)
        kb = None
        fname = None
        for x in t[1:]:
            if x.startswith("kernelpagesize_kB="):
                kb = int(x.split("=", 1)[1])
            if x.startswith("file="):
                fname = x[5:]
        out[start] = {"kb": kb, "huge": "huge" in t[2:], "file": fname, "raw": line.strip()}
    return out


def parse_smaps(path):
    """condensed smaps of l2-run.sh: start -> dict"""
    out = {}
    for line in open(path, errors="replace"):
        t = line.split()
        if not t or "-" not in t[0]:
            continue
        lo, hi = (int(x, 16) for x in t[0].split("-"))
        d = {"lo": lo, "hi": hi, "perm": t[1], "line": line.rstrip("\n")}
        for x in t:
            for key in ("rss_kB", "anon_huge_kB", "kernel_page_kB"):
                if x.startswith(key + "="):
                    d[key] = int(x.split("=", 1)[1])
        d["flags"] = line.split("VmFlags:", 1)[1].split() if "VmFlags:" in line else []
        out[lo] = d
    return out


def main():
    host, run, build, outfile = sys.argv[1:5]
    logs = os.path.join(RES, host, "l2", "logs")
    files = sorted(glob.glob(os.path.join(logs, run + ".*.mem.gz")))
    res = {"host": host, "run": run, "build": build, "engines": []}
    tot = collections.Counter()
    for f in files:
        base = f[:-len(".mem.gz")]
        eng = os.path.basename(base).split(".", 1)[1]
        maps = parse_maps(base + ".maps")
        starts = [m["lo"] for m in maps]
        numa = parse_numa(base + ".numa_maps")
        smaps = parse_smaps(base + ".smaps")
        # r-xp mapping of the rinzler file
        text = [m for m in maps if m["name"].endswith("/bin/rinzler") and m["perm"] == "r-xp"]
        assert len(text) == 1, text
        text = text[0]
        ip_kind = {}
        off_kind = {}
        for kind, vas in INSN[build].items():
            for va in vas:
                file_off = va - TEXT_VADDR_MINUS_OFFSET
                assert text["pgoff"] <= file_off < text["pgoff"] + (text["hi"] - text["lo"])
                ip_kind[text["lo"] + file_off - text["pgoff"]] = kind
                off_kind["%x" % file_off] = kind
        assert len(ip_kind) == 9
        c = collections.Counter()
        cls = collections.Counter()        # (kind, class text) -> samples
        tid_maps = collections.defaultdict(set)   # tid -> stack mapping starts hit (q and s kinds)
        map_tids = collections.defaultdict(set)
        ktid = set()
        comms = collections.Counter()
        tlb = collections.defaultdict(collections.Counter)   # kind -> TLB text -> n (samples with address)
        depth_min = collections.defaultdict(lambda: 1 << 62)
        depth_max = collections.defaultdict(int)
        kmaps = collections.Counter()
        noaddr_ops = collections.Counter()
        mismatch = 0
        nlines = 0
        with gzip.open(f, "rt", errors="replace") as fh:
            for line in fh:
                nlines += 1
                p = line.split("|")
                if len(p) != 7:
                    c["lines with another shape"] += 1
                    continue
                tail = p[6].split()
                # tail: BLK <x> [<x> ...] weight ip (dso+off)
                try:
                    ip = int(tail[-2], 16)
                except (ValueError, IndexError):
                    c["lines with another shape"] += 1
                    continue
                kind = ip_kind.get(ip)
                dso = tail[-1]
                # cross-check with the dso+offset text of perf
                kind2 = None
                if "rinzler+0x" in dso:
                    kind2 = off_kind.get(dso.rsplit("+0x", 1)[1].rstrip(")"))
                if kind != kind2:
                    mismatch += 1
                if kind is None:
                    continue
                head = p[0].split()
                data_src, addr_txt, cpu, tid = head[-1], head[-2], head[-3], head[-4]
                comm = " ".join(head[:-4])
                addr = int(addr_txt, 16)
                op = p[1][3:].strip()
                comms[re.sub(r"^\d+/[0-9a-f?]+-", "N/C-", comm)] += 1
                c["samples " + kind] += 1
                if addr == 0 or op not in ("LOAD", "STORE"):
                    cls[(kind, "no data address (op %s, addr %s)" % (op, "0" if addr == 0 else "nonzero"))] += 1
                    noaddr_ops[(kind, op, addr == 0)] += 1
                    continue
                expect = "STORE" if kind == "s" else "LOAD"
                if op != expect:
                    c["op unexpected " + kind + " " + op] += 1
                i = bisect.bisect_right(starts, addr) - 1
                if i < 0 or not (maps[i]["lo"] <= addr < maps[i]["hi"]):
                    cls[(kind, "address in no mapping")] += 1
                    continue
                m = maps[i]
                n = numa.get(m["lo"])
                kb = n["kb"] if n else None
                if n is None:
                    desc_n = "no numa_maps line"
                else:
                    desc_n = "kernelpagesize_kB=%s%s" % (kb, " huge" if n["huge"] else "")
                # what is the mapping
                if m["name"].startswith("/dev/hugepages/"):
                    what = "hugetlbfs file %s" % re.sub(r"slice-\d+", "slice-<n>", m["name"])
                    kmaps[(eng, m["name"])] += 1
                elif m["name"] == "" and m["perm"] == "rw-p":
                    g = maps[i - 1] if i > 0 else None
                    guard = bool(g and g["hi"] == m["lo"] and g["perm"] == "---p" and g["name"] == "")
                    what = "anonymous rw-p %d KiB, %s" % ((m["hi"] - m["lo"]) // 1024,
                                                           "directly above a ---p mapping of %d KiB" % ((g["hi"] - g["lo"]) // 1024) if guard else "no guard below")
                    tid_maps[tid].add(m["lo"])
                    map_tids[m["lo"]].add(tid)
                    d = m["hi"] - addr
                    depth_min[kind] = min(depth_min[kind], d)
                    depth_max[kind] = max(depth_max[kind], d)
                    sm = smaps.get(m["lo"])
                    c["stack-like mapping %s" % ("listed in smaps rss>=1MiB" if sm else "not listed in smaps")] += 1
                else:
                    what = "other: %s %s" % (m["perm"], m["name"] or "anonymous")
                if kind == "k":
                    ktid.add(tid)
                cls[(kind, what + " | " + desc_n)] += 1
                tlb[kind][p[4][4:].strip()] += 1
        # smaps and numa_maps facts of the engine
        sm_listed = len(smaps)
        sm_thp = sum(1 for d in smaps.values() if d.get("anon_huge_kB", 0) > 0)
        sm_flag_hg = sum(1 for d in smaps.values() if "hg" in d["flags"])
        sm_flag_nh = sum(1 for d in smaps.values() if "nh" in d["flags"])
        sm_flag_ht = sum(1 for d in smaps.values() if "ht" in d["flags"])
        sm_kinds = collections.Counter()
        for d in smaps.values():
            name = d["line"].split()[2] if not d["line"].split()[2].startswith("rss_kB=") else ""
            sm_kinds["file" if name else "anonymous"] += 1
        numa_kb = collections.Counter(str(v["kb"]) for v in numa.values())
        numa_huge = sum(1 for v in numa.values() if v["huge"])
        one_to_one = all(len(v) == 1 for v in tid_maps.values()) and all(len(v) == 1 for v in map_tids.values())
        e = {"engine": eng, "lines": nlines, "counts": dict(c), "mismatch_ip_vs_dsoff": mismatch,
             "classes": [{"kind": k, "what": w, "n": v} for (k, w), v in sorted(cls.items(), key=lambda kv: (kv[0][0], -kv[1]))],
             "comms": dict(comms), "tids_on_stack": len(tid_maps), "stack_mappings": len(map_tids), "one_to_one": one_to_one,
             "k_tids": len(ktid), "k_mappings": {"%s %s" % k: v for k, v in kmaps.items()},
             "tlb": {k: dict(v) for k, v in tlb.items()},
             "depth_min": dict(depth_min), "depth_max": dict(depth_max),
             "noaddr": {"%s op=%s addr0=%s" % k: v for k, v in noaddr_ops.items()},
             "smaps_listed": sm_listed, "smaps_thp": sm_thp, "smaps_hg": sm_flag_hg, "smaps_nh": sm_flag_nh, "smaps_ht": sm_flag_ht,
             "smaps_kinds": dict(sm_kinds), "numa_kb": dict(numa_kb), "numa_huge_marked": numa_huge,
             "maps_lines": len(maps), "numa_lines": len(numa)}
        res["engines"].append(e)
    json.dump(res, open(outfile, "w"), indent=1)
    # short print
    print("== %s %s build %s" % (host, run, build))
    for e in res["engines"]:
        print("  engine %s: %d lines, ip/dsoff mismatches %d, comms %s" % (e["engine"], e["lines"], e["mismatch_ip_vs_dsoff"], e["comms"]))
        for x in e["classes"]:
            print("     %s %7d  %s" % (x["kind"], x["n"], x["what"]))
        print("     tids on stack-like mappings %d, mappings %d, one-to-one %s; K tids %d; K mappings %s" % (
            e["tids_on_stack"], e["stack_mappings"], e["one_to_one"], e["k_tids"], e["k_mappings"]))
        print("     depth below the mapping end: min %s max %s" % (e["depth_min"], e["depth_max"]))
        print("     smaps listed %d thp>0 %d flags hg %d nh %d ht %d kinds %s; numa kb %s huge-marked %d; maps %d numa %d" % (
            e["smaps_listed"], e["smaps_thp"], e["smaps_hg"], e["smaps_nh"], e["smaps_ht"], e["smaps_kinds"], e["numa_kb"], e["numa_huge_marked"], e["maps_lines"], e["numa_lines"]))
        print("     tlb %s" % e["tlb"])
        print("     counts %s" % e["counts"])


if __name__ == "__main__":
    main()
