#!/usr/bin/env python3
"""Read-out of the K-row capture on tron (exec/intel-amd-followup-20261203/a07, record amd-capture.md).

Words used here
  tron        the inference program under test. rinzler = its production server. Engine = one rinzler process.
  build E     the probe build of tron: the two work arrays of the attention kernel start at offsets that the engine
              reads from its environment (TRON_PROBE_S_OFFSET, TRON_PROBE_Q_OFFSET).
  kernel      the compiled function apply_page_range of the Muse Glimmer model on 4 cards (software attention).
  K row       the stored key vector of one token: 256 bytes = 4 cache lines. V row = stored values, 512 bytes.
  s_pages     the score array of the kernel on the worker stack (16 rows of 256 bytes). dot_q = the copy of the 16
              query vectors on the stack. Offset = start address of the array modulo 4096.
  slow, fast  the two sides of the test: offsets 512/512 (slow) and 2304/2304 (fast).
  IBS         instruction-based sampling of AMD CPUs. The CPU picks one operation and reports its instruction
              address, its data address, cache and TLB results and wait times.
  TLB         the table of the CPU that translates addresses. L1 TLB = its first level, L2 TLB = its second level.
  L1, L2, L3  the first-level, second-level and third-level cache.
  op window   IBS counted operations between two samples: every executed operation has the same chance.
  cycle window  IBS counted clock cycles between two samples: sample counts follow the time.

Input: the results folder of the runs (--l2), the rinzler program of build E (--binary), the run names of the two
sides. Per run the script reads the record <run>.txt, the request list <run>.json, the sample lists
logs/<run>.<engine>.ibsop.tsv.gz and .ibscyc.tsv.gz (made by ibs_parse2.py) and the counter files
logs/<run>.<engine>.kstat1 and .kstat2.

The script finds the instructions in the listing of the given program:
  k     the 4 reads of the K row (vdpbf16ps with a memory operand, inside the dot-product loop)
  q     the 4 reads of dot_q inside the loop                s    the score store of the loop (4 bytes into s_pages)
  v     the 16 reads of V rows in the softmax part          sl   reads of s_pages in the softmax part
  ss    stores into s_pages in the softmax part             fill the 64 stores that fill s_pages before the loop
The patterns for v, sl, ss and fill hold for build E only (they name the registers of that build).

Tables (every line names its run or its side; a side pools its runs):
  0  checks: program, offsets, windows against the rounds, sample lists, the start of the two work arrays as the
     sampled data addresses show it, decode rate of the rounds without sampling
  1  op window: the accesses per class: cache result, source of the data, wait, TLB result, cycles to retirement
  2  op window: K-row reads by the place of the K row inside its 4 KiB page (0 to 15), and by cache line of the row
  3  cycle window: clock cycles per generated token, by code region
  4  counters per million bf16 operations
  5  the numbers that speak for or against a TLB cause, side by side with the cache numbers

usage: kcap_readout.py --l2 DIR --binary RINZLER --slow RUN[,RUN...] --fast RUN[,RUN...] [--json OUT] [--scaled-groups 2]
       kcap_readout.py --binary RINZLER --classes        (prints the instruction classes and ends)
"""
import collections
import glob
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys

PAGE_BYTES = 4096
SPAN_BYTES = 4 * PAGE_BYTES   # K rows of one KV page (64 key tokens) for one head: 16 KiB
K_ROW_BYTES = 256
LINE_BYTES = 64
V_ROW_BYTES = 512
WORK = "fp_ret_sse_avx_ops.bfloat_mac_flops"
KERNEL_MARKS = ("Muse_Glimmer", "tp4_min512_tensor")
SRC_NAMES = collections.OrderedDict((("l2", "L2"), ("ccx", "L3 or core complex"), ("near", "other complex"),
                                     ("far", "other node cache"), ("dram", "memory"), ("none", "not given")))
# The classes that touch the two work arrays on the stack (dot_q: q; s_pages: s, sl, ss), and the least number of
# samples of one thread for the check of the array start.
PLACE_CLASSES = ("q", "s", "sl", "ss")
PLACE_NAMES = {"q": "dot_q, reads of the loop", "s": "s_pages, score stores of the loop",
               "sl": "s_pages, reads of the softmax part", "ss": "s_pages, stores of the softmax part"}
PLACE_MIN_SAMPLES = 50


# ---------------------------------------------------------------- the instructions of the program

def kernel_symbol(path):
    out = subprocess.run(["nm", "--print-size", "--defined-only", path], capture_output=True, text=True).stdout
    hits = []
    for line in out.splitlines():
        p = line.split()
        if len(p) == 4 and "16apply_page_rangeI" in p[3] and all(m in p[3] for m in KERNEL_MARKS):
            tail = p[3][p[3].index("16apply_page_rangeI"):]
            if "for_each_range_run" in p[3] or "perfetto" in p[3] or "ENKUl" in tail or "clE" in tail:
                continue
            hits.append((int(p[0], 16), int(p[1], 16)))
    if len(hits) != 1:
        raise SystemExit("%s: %d kernel symbols (need 1)" % (path, len(hits)))
    return hits[0]


def listing(path, start, size):
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), path], capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if m:
            res.append((int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2).strip())))
    return res


def segments(path):
    out = subprocess.run(["readelf", "-lW", path], capture_output=True, text=True).stdout
    segs = []
    for line in out.splitlines():
        p = line.split()
        if p and p[0] == "LOAD":
            segs.append((int(p[1], 16), int(p[2], 16), int(p[4], 16)))
    return segs


def disp(text):
    m = re.search(r"\[[^\]]*?([+-])0x([0-9a-f]+)\]", text)
    return (int(m.group(2), 16) * (1 if m.group(1) == "+" else -1)) if m else 0


def classes(binary):
    """Returns (info, table). table: file offset (hex text) -> (class, sub index)."""
    start, size = kernel_symbol(binary)
    L = listing(binary, start, size)
    dots = [i for i, (_, t) in enumerate(L) if re.match(r"vdpbf16ps zmm\d+,zmm\d+,ZMMWORD PTR \[", t)]
    if len(dots) != 4:
        raise SystemExit("%d dot products with a memory operand in the kernel (need 4)" % len(dots))
    first, last = dots[0], dots[-1]
    head = tail = None
    for j in range(last, min(last + 30, len(L))):
        m = re.match(r"j\w+ ([0-9a-f]+) ", L[j][1] + " ")
        if m and int(m.group(1), 16) <= L[first][0] and L[first][0] - int(m.group(1), 16) < 0x60:
            head = [k for k, (a, _) in enumerate(L) if a == int(m.group(1), 16)][0]
            tail = j
            break
    if head is None:
        raise SystemExit("the backward jump of the dot-product loop was not found")
    found = collections.OrderedDict((c, []) for c in ("k", "q", "s", "v", "sl", "ss", "fill"))
    for i, (a, t) in enumerate(L):
        if head <= i <= tail:
            if re.match(r"vdpbf16ps zmm\d+,zmm\d+,ZMMWORD PTR \[", t):
                found["k"].append((a, disp(t) // LINE_BYTES, t))
            elif re.match(r"vmov(aps|ups|dqa64|dqu64) zmm\d+,ZMMWORD PTR \[", t):
                found["q"].append((a, disp(t) // LINE_BYTES, t))
            elif re.match(r"vmovss DWORD PTR \[", t):
                found["s"].append((a, 0, t))
        elif i > tail:
            if re.match(r"vmovaps zmm\d+,ZMMWORD PTR \[rcx(-0x[0-9a-f]+)?\]$", t):
                found["v"].append((a, (V_ROW_BYTES - LINE_BYTES + disp(t)) // LINE_BYTES, t))
            elif re.match(r"v(mul|add)ps zmm\d+,zmm\d+,ZMMWORD PTR \[r13(\+0x[0-9a-f]+)?\]$", t):
                found["sl"].append((a, 0 if t.startswith("vmul") else 1, t))
            elif re.search(r"DWORD PTR \[r15\+rdx\*4", t):
                found["sl"].append((a, 2, t))
            elif re.match(r"vmovaps ZMMWORD PTR \[r13(\+0x[0-9a-f]+)?\],zmm\d+$", t):
                found["ss"].append((a, 0, t))
        elif re.match(r"vmovdqa64 ZMMWORD PTR \[rsp\+r15\*1\+0x[0-9a-f]+\],zmm\d+$", t):
            found["fill"].append((a, 0, t))
    segs = segments(binary)

    def file_off(va):
        for p_offset, p_vaddr, p_filesz in segs:
            if p_vaddr <= va < p_vaddr + p_filesz:
                return va - p_vaddr + p_offset
        raise SystemExit("address 0x%x is in no segment of the file" % va)

    table = {}
    for c, items in found.items():
        for a, sub, _ in items:
            table["%x" % file_off(a)] = (c, sub)
    info = {"kernel_start": start, "kernel_size": size, "kernel_off": [file_off(start), file_off(start) + size],
            "block_off": [file_off(L[head][0]), file_off(L[tail][0])],
            "counts": {c: len(v) for c, v in found.items()},
            "addresses": {c: ["0x%x" % a for a, _, _ in v] for c, v in found.items()},
            "k_lines": sorted(sub for _, sub, _ in found["k"])}
    return info, table, found


# ---------------------------------------------------------------- one run: record, requests, windows

def read_record(l2, run):
    path = os.path.join(l2, run + ".txt")
    rec = {"run": run, "record": os.path.exists(path), "windows": {}, "parse": {}, "env": [], "problems": [],
           "requests": [], "rounds": {}}
    if not rec["record"]:
        rec["problems"].append("no record %s" % path)
        return rec
    txt = open(path, errors="replace").read()
    rec["ok"] = ("RUN-OK " + run) in txt
    if not rec["ok"]:
        rec["problems"].append("the record has no RUN-OK line")
    m = re.search(r"binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", txt)
    rec["sha"] = m.group(1) if m else None
    rec["sha_ok"] = bool(m and m.group(1) == m.group(2) and m.group(3) == m.group(4))
    for m in re.finditer(r"engine (\d+,\d+) extra environment: (.*)", txt):
        rec["env"].append((m.group(1), m.group(2).strip()))
    offs = set()
    for _, e in rec["env"]:
        ms, mq = re.search(r"TRON_PROBE_S_OFFSET=(\d+)", e), re.search(r"TRON_PROBE_Q_OFFSET=(\d+)", e)
        offs.add((int(ms.group(1)) if ms else None, int(mq.group(1)) if mq else None))
    rec["offsets"] = sorted(offs, key=str)
    m = re.search(r"load start \S+ epoch ([0-9.]+)", txt)
    rec["load_start"] = float(m.group(1)) if m else None
    for k in ("kstat1", "kstat2", "ibsop", "ibscyc"):
        starts = [float(x) for x in re.findall(r"^%s: engine \S+ pid \d+, \d+ threads,.* s from \S+ epoch ([0-9.]+)" % k, txt, re.M)]
        secs = re.search(r"^%s: engine \S+ pid \d+, \d+ threads,.*?(\d+) s from" % k, txt, re.M)
        end = re.search(r"^%s: window ended \S+ epoch ([0-9.]+)" % k, txt, re.M)
        if starts:
            rec["windows"][k] = {"start": min(starts), "last_start": max(starts), "seconds": int(secs.group(1)),
                                 "end": float(end.group(1)) if end else None}
        for m in re.finditer(r"^%s engine (\d+,\d+): capture file (\d+) bytes, list file (\d+) bytes; (.*)" % k, txt, re.M):
            rec["parse"][(k, m.group(1))] = m.group(4)
            if "differences none" not in m.group(4):
                rec["problems"].append("%s engine %s: the layout check of the parser reports differences" % (k, m.group(1)))
            mm = re.search(r"equal (\d+), different (\d+)", m.group(4))
            if mm and int(mm.group(2)):
                rec["problems"].append("%s engine %s: %s file offsets differ from the output line of perf script" % (k, m.group(1), mm.group(2)))
            mm = re.search(r"lost-record lines (\d+)(?:, lost samples by these lines (\d+))?", m.group(4))
            if mm and int(mm.group(1)):
                rec["problems"].append("%s engine %s: %s lost-record lines (lost samples: %s)" % (
                    k, m.group(1), mm.group(1), mm.group(2) or "not given"))
            # The time from the first to the last sample of the list. perf record ends some seconds after its last
            # sample (it reads the capture file once more), so the end time of the hook is not the end of the window.
            mm = re.search(r"sample times \d+ to \d+ ns \(([0-9.]+) s\)", m.group(4))
            if mm and k in rec["windows"]:
                w = rec["windows"][k]
                w["sampled"] = max(w.get("sampled", 0.0), float(mm.group(1)))
        w = rec["windows"].get(k)
        if w and w.get("sampled"):
            w["hook_end"] = w["end"]
            w["tok_start"] = w["last_start"]
            w["end"] = w["last_start"] + w["sampled"]
    m = re.search(r"L2-LOAD COMPLETE: .* per round (.*)", txt)
    rec["tps_rounds"] = [float(x) for x in m.group(1).split()] if m else []
    # the requests
    rec["rounds"] = {}
    jp = os.path.join(l2, run + ".json")
    if os.path.exists(jp):
        rows = [r for r in json.load(open(jp)).get("requests", []) if "error" not in r]
        rec["requests"] = rows
        for k in sorted(set(r["round"] for r in rows)):
            rr = [r for r in rows if r["round"] == k]
            if all("first_epoch" in r for r in rr):
                rec["rounds"][k] = {"gen_start": max(r["first_epoch"] for r in rr), "gen_end": min(r["last_epoch"] for r in rr)}
    else:
        rec["requests"] = []
        rec["problems"].append("no request list %s" % jp)
    # every window against the generation phase of one round
    for k, w in rec["windows"].items():
        w["round"] = None
        if w["end"] is None:
            rec["problems"].append("%s: the record has no end time of the window" % k)
            continue
        for rnd, g in rec["rounds"].items():
            if g["gen_start"] <= w["start"] and w["end"] <= g["gen_end"]:
                w["round"] = rnd
                w["margin"] = (w["start"] - g["gen_start"], g["gen_end"] - w["end"])
        if w["round"] is None:
            rec["problems"].append("%s: the window does not lie inside the generation phase of one round" % k)
    return rec


def tokens_in_window(rec, w):
    """Generated tokens of all users, and per engine port, between the start and the end of a window (est.: the
    mean rate of the request over all its tokens, times the overlap of the window with its generation phase)."""
    tot = 0.0
    per = collections.defaultdict(float)
    for r in rec["requests"]:
        if "first_epoch" not in r:
            return None, {}
        ov = min(w["end"], r["last_epoch"]) - max(w.get("tok_start", w["start"]), r["first_epoch"])
        if ov > 0:
            tot += ov * r["tps_all_tokens"]
            per[r["engine"]] += ov * r["tps_all_tokens"]
    return tot, dict(per)


# ---------------------------------------------------------------- the sample lists

FIELDS = ("tid", "cpu", "ip", "off", "comp", "tag", "ld", "st", "l1tlb", "l2tlb", "h2m", "h1g", "l2h2m", "l2h1g", "dcmiss",
          "l2miss", "nomab", "swpf", "open", "lat", "tlblat", "width", "dsrc", "rmt", "d2", "d3", "addr", "phys")
IX = {k: i for i, k in enumerate(FIELDS)}
ACC = ("n", "nodata", "miss", "l2miss", "lat", "nomab", "open", "l1tlb", "l2tlb", "tlblat", "h1g", "h2m", "l2h1g", "tag", "comp",
       "wait30") + tuple("src_" + k for k in SRC_NAMES)


def new_acc():
    return dict.fromkeys(ACC, 0)


def add(acc, f, is_load):
    acc["n"] += 1
    tag, comp = int(f[IX["tag"]]), int(f[IX["comp"]])
    acc["tag"] += tag
    acc["comp"] += comp
    if tag - comp >= 30:
        acc["wait30"] += 1
    if f[IX["l1tlb"]] == "1":
        acc["l1tlb"] += 1
        acc["tlblat"] += int(f[IX["tlblat"]])
        if f[IX["l2tlb"]] == "1":
            acc["l2tlb"] += 1
        elif f[IX["l2h1g"]] == "1":
            acc["l2h1g"] += 1
    else:
        if f[IX["h1g"]] == "1":
            acc["h1g"] += 1
        elif f[IX["h2m"]] == "1":
            acc["h2m"] += 1
    if f[IX["dcmiss"]] == "1":
        acc["miss"] += 1
        if f[IX["nomab"]] == "1":
            acc["nomab"] += 1
        acc["open"] += int(f[IX["open"]])
        if f[IX["l2miss"]] == "1":
            acc["l2miss"] += 1
        if is_load:
            acc["lat"] += int(f[IX["lat"]])
            if f[IX["l2miss"]] != "1":
                acc["src_l2"] += 1
            else:
                acc["src_" + {"1": "ccx", "2": "near", "5": "far", "3": "dram"}.get(f[IX["dsrc"]], "none")] += 1


def merge(a, b):
    for k in ACC:
        a[k] += b[k]
    return a


def read_list(path, table, info):
    """One sample list. Returns totals and the sums per class, per K row place, per K row line, per V row place."""
    k0, k1 = info["kernel_off"]
    b0, b1 = info["block_off"]
    tot = collections.Counter()
    cls = collections.defaultdict(new_acc)
    krow = collections.defaultdict(new_acc)
    kline = collections.defaultdict(new_acc)
    kblock = collections.defaultdict(new_acc)   # 4 KiB page of the K row inside its 16 KiB span (0 to 3)
    kpos = collections.defaultdict(new_acc)     # place of the K row inside its 16 KiB span (0 to 63)
    vrow = collections.defaultdict(new_acc)
    by_off = collections.Counter()
    place = {}   # "<class>:<thread>" -> [lowest data address, highest data address, samples]
    with gzip.open(path, "rt") as fh:
        head = fh.readline().rstrip("\n").split("\t")
        if tuple(head) != FIELDS:
            raise SystemExit("%s: unexpected columns" % path)
        for line in fh:
            f = line.split("\t", 4)
            off = f[3]
            tot["all"] += 1
            if off == "-":
                tot["kernel_os" if f[2].startswith("ffff") else "other"] += 1
                continue
            tot["program"] += 1
            o = int(off, 16)
            if not k0 <= o < k1:
                continue
            tot["kernel_fn"] += 1
            if b0 <= o <= b1:
                tot["block"] += 1
            hit = table.get(off)
            if hit is None:
                continue
            by_off[off] += 1
            f = line.rstrip("\n").split("\t")
            c, sub = hit
            is_load = c in ("k", "q", "v", "sl")
            addr = int(f[IX["addr"]], 16)
            if addr == 0 or f[IX["ld" if is_load else "st"]] != "1":
                cls[c]["nodata"] += 1
                continue
            add(cls[c], f, is_load)
            if c in PLACE_CLASSES and not (c == "sl" and sub == 2):
                key = c + ":" + f[0]
                pl = place.get(key)
                if pl is None:
                    place[key] = [addr, addr, 1]
                else:
                    if addr < pl[0]:
                        pl[0] = addr
                    elif addr > pl[1]:
                        pl[1] = addr
                    pl[2] += 1
            if c == "k":
                row_start = addr - LINE_BYTES * sub
                add(krow[(row_start % PAGE_BYTES) // K_ROW_BYTES], f, True)
                add(kline[sub], f, True)
                add(kblock[(row_start % SPAN_BYTES) // PAGE_BYTES], f, True)
                add(kpos[(row_start % SPAN_BYTES) // K_ROW_BYTES], f, True)
                if row_start % K_ROW_BYTES:
                    tot["k_row_not_aligned"] += 1
            elif c == "v":
                row_start = addr - LINE_BYTES * sub
                add(vrow[(row_start % PAGE_BYTES) // V_ROW_BYTES], f, True)
    return {"tot": dict(tot), "cls": {k: dict(v) for k, v in cls.items()}, "krow": {k: dict(v) for k, v in krow.items()},
            "kline": {k: dict(v) for k, v in kline.items()}, "vrow": {k: dict(v) for k, v in vrow.items()},
            "kblock": {k: dict(v) for k, v in kblock.items()}, "kpos": {k: dict(v) for k, v in kpos.items()},
            "by_off": dict(by_off), "place": place}


def place_summary(places):
    """Where the two work arrays start inside their 4 KiB page, from the data addresses of the samples.

    places: the "place" results of the sample lists of one run. Per class and thread, the start of the array is the
    lowest sampled data address, rounded down to a cache line. The result gives, per class, the start modulo 4096
    that most threads show, the number of threads with that value, and the number of threads whose addresses span
    4096 bytes or more (the array has 4096 bytes, so such a thread used more than one place)."""
    both = {}
    for pl in places:
        for key, (lo, hi, n) in pl.items():
            b = both.get(key)
            if b is None:
                both[key] = [lo, hi, n]
            else:
                b[0], b[1], b[2] = min(b[0], lo), max(b[1], hi), b[2] + n
    out = {}
    for c in PLACE_CLASSES:
        starts = collections.Counter()
        threads = wide = 0
        for key, (lo, hi, n) in both.items():
            if key.split(":")[0] != c or n < PLACE_MIN_SAMPLES:
                continue
            threads += 1
            starts[(lo - lo % LINE_BYTES) % PAGE_BYTES] += 1
            if hi - lo >= PAGE_BYTES:
                wide += 1
        if threads:
            off, cnt = starts.most_common(1)[0]
            out[c] = {"threads": threads, "offset": off, "threads_at_offset": cnt, "threads_wider_than_page": wide}
    return out


def pool(parts):
    """Sum of several results of read_list."""
    out = {"tot": collections.Counter(), "cls": {}, "krow": {}, "kline": {}, "vrow": {}, "kblock": {}, "kpos": {},
           "by_off": collections.Counter()}
    for p in parts:
        out["tot"].update(p["tot"])
        out["by_off"].update(p["by_off"])
        for part in ("cls", "krow", "kline", "vrow", "kblock", "kpos"):
            for k, v in p[part].items():
                merge(out[part].setdefault(k, new_acc()), v)
    out["tot"] = dict(out["tot"])
    out["by_off"] = dict(out["by_off"])
    return out


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def per(a, b):
    return a / b if b else float("nan")


HEAD1 = ("%9s %7s | %6s %7s %6s %6s %6s %6s | %7s %7s %6s %5s | %7s %7s %7s %6s | %6s %6s %6s %6s" % (
    "accesses", "share%", "L1mis%", "mis>L2%", "L2%", "L3/cx%", "mem%", "other%", "lat/mis", "lat/acc", "noMAB%", "open",
    "L1TLB%", "L2TLB%", "tlb/acc", "1Gent%", "tag", "comp", "tag-cmp", "w30%"))
LEGEND1 = """columns: accesses = samples with a data address; share% = their share of all samples of the window;
  L1mis% = share that missed the first-level cache; mis>L2% = share of these misses that also missed the
  second-level cache (bit L2Miss); then where the data of the misses came from, in percent of
  the accesses: L2% = second-level cache, L3/cx% = third-level cache or another core of the same core complex,
  mem% = memory, other% = another complex, the other NUMA node, or not given (loads only);
  lat/mis = mean DcMissLat of a miss in cycles; lat/acc = DcMissLat summed over the misses, per access (cycles);
  noMAB% = share of the misses that found a fill of the line in work; open = mean fills in work at a miss;
  L1TLB% = share that missed the first-level TLB; L2TLB% = share that also missed the second-level TLB (page walk);
  tlb/acc = TlbRefillLat summed over the first-level TLB misses, per access (cycles);
  1Gent% = share whose first-level TLB entry was a 1 GiB entry;
  tag, comp = mean TagToRetCtr and CompToRetCtr in cycles; tag-cmp = their difference (tagging to completion);
  w30% = share with tag-cmp of 30 cycles or more."""


def row1(a, total):
    n = a["n"]
    other = a["src_near"] + a["src_far"] + a["src_none"]
    return ("%9d %7.3f | %6.2f %7.2f %6.2f %6.2f %6.2f %6.2f | %7.1f %7.2f %6.1f %5.2f | %7.4f %7.4f %7.4f %6.2f | %6.1f %6.1f %6.1f %6.2f" % (
        n, pct(n, total), pct(a["miss"], n), pct(a["l2miss"], a["miss"]), pct(a["src_l2"], n), pct(a["src_ccx"], n), pct(a["src_dram"], n), pct(other, n),
        per(a["lat"], a["miss"]), per(a["lat"], n), pct(a["nomab"], a["miss"]), per(a["open"], a["miss"]),
        pct(a["l1tlb"], n), pct(a["l2tlb"], n), per(a["tlblat"], n), pct(a["h1g"], n),
        per(a["tag"], n), per(a["comp"], n), per(a["tag"] - a["comp"], n), pct(a["wait30"], n)))


def read_stat(path):
    out = {}
    try:
        for line in open(path):
            f = line.strip().split(",")
            if len(f) < 5 or not f[0] or f[0].startswith("#"):
                continue
            try:
                val = float(f[0])
            except ValueError:
                continue
            out[f[2].replace(":u", "")] = (val, float(f[4]) if f[4] else 0.0)
    except OSError:
        pass
    return out


CLASS_TITLES = collections.OrderedDict((
    ("k", "K-row reads (4 instructions of the dot-product loop)"), ("q", "dot_q reads of the loop"),
    ("s", "score store of the loop (into s_pages)"), ("v", "V-row reads of the softmax part"),
    ("sl", "reads of s_pages in the softmax part"), ("ss", "stores into s_pages in the softmax part"),
    ("fill", "fill stores of s_pages before the loop")))


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    binary = opt("--binary")
    if not binary:
        print(__doc__)
        return 2
    info, table, found = classes(binary)
    sha = hashlib.sha256(open(binary, "rb").read()).hexdigest()[:16]
    print("program %s sha256 %s" % (binary, sha))
    print("kernel at 0x%x, %d bytes; dot-product loop at file offsets 0x%x to 0x%x" % (
        info["kernel_start"], info["kernel_size"], info["block_off"][0], info["block_off"][1]))
    for c, items in found.items():
        print("  %-4s %2d instructions: %s" % (c, len(items), " ".join("0x%x" % a for a, _, _ in items[:16])))
    expect = {"k": 4, "q": 4, "s": 1, "v": 16, "sl": 16, "ss": 12, "fill": 64}
    for c, nexp in expect.items():
        if info["counts"][c] != nexp:
            print("  WARNING class %s: %d instructions found, %d expected for build E" % (c, info["counts"][c], nexp))
    if info["k_lines"] != [0, 1, 2, 3]:
        raise SystemExit("the 4 K-row reads do not cover the 4 cache lines of a K row: %s" % info["k_lines"])
    if "--classes" in argv:
        for c, items in found.items():
            for a, sub, t in items:
                print("    %-4s 0x%x sub %d  %s" % (c, a, sub, t))
        return 0
    l2 = opt("--l2")
    sides = collections.OrderedDict((("slow", [r for r in (opt("--slow") or "").split(",") if r]),
                                     ("fast", [r for r in (opt("--fast") or "").split(",") if r])))
    out_json = opt("--json")
    scaled_groups = set((opt("--scaled-groups") or "").replace(",", ""))   # for example "2": the files *.kstat2
    res = {"binary": binary, "sha": sha, "info": info, "runs": {}, "sides": {}}
    problems = []

    # ---- table 0: checks
    print()
    print("== 0. Checks of the runs")
    recs = {}
    lists = {}
    for side, runs in sides.items():
        for run in runs:
            rec = read_record(l2, run)
            recs[run] = rec
            if rec.get("sha") != sha or not rec.get("sha_ok"):
                rec["problems"].append("the record does not prove that the engines ran this program (sha256 in the record: %s)" % rec.get("sha"))
            print("run %s (%s side): offsets of s_pages/dot_q from the engine environment %s; record ok: %s; program proved: %s" % (
                run, side, rec.get("offsets"), rec.get("ok"), rec.get("sha_ok") and rec.get("sha") == sha))
            for k in ("kstat1", "kstat2", "ibsop", "ibscyc"):
                w = rec["windows"].get(k)
                if not w:
                    rec["problems"].append("no window %s in the record" % k)
                    continue
                ls = rec.get("load_start")
                print("   window %-6s %2d s, from %.1f s after the load start; %s" % (
                    k, w["seconds"], w["start"] - ls if ls else float("nan"),
                    ("inside the generation phase of round %d (%.1f s after its start, %.1f s before its end)" % (
                        w["round"] + 1, w["margin"][0], w["margin"][1])) if w.get("round") is not None else "NOT inside one round"))
                if w.get("sampled"):
                    print("      samples span %.2f s (longest list); perf record ended %.1f s after the start of the window" % (
                        w["sampled"], w["hook_end"] - w["start"] if w.get("hook_end") else float("nan")))
            for mode in ("ibsop", "ibscyc"):
                for path in sorted(glob.glob(os.path.join(l2, "logs", "%s.*.%s.tsv.gz" % (run, mode)))):
                    eng = os.path.basename(path).split(".")[1]
                    lists[(run, eng, mode)] = read_list(path, table, info)
                    t = lists[(run, eng, mode)]["tot"]
                    print("   list %-6s engine %s: %d samples (program %d, kernel function %d, loop %d); K-row reads %d" % (
                        mode, eng, t.get("all", 0), t.get("program", 0), t.get("kernel_fn", 0), t.get("block", 0),
                        lists[(run, eng, mode)]["cls"].get("k", {}).get("n", 0)))
                    if t.get("k_row_not_aligned"):
                        rec["problems"].append("%s engine %s: %d K-row reads whose row start is not a multiple of 256" % (mode, eng, t["k_row_not_aligned"]))
                if not any(k[0] == run and k[2] == mode for k in lists):
                    rec["problems"].append("no sample list of the %s window" % mode)
            # the place of the two work arrays, from the data addresses of both windows
            ps = place_summary([v["place"] for k, v in lists.items() if k[0] == run])
            rec["place"] = ps
            if ps:
                print("   start of the work arrays modulo 4096, from the lowest sampled data address of every thread:")
                for c in PLACE_CLASSES:
                    if c in ps:
                        print("      %-38s %4d in %3d of %3d threads; threads with a range of 4096 bytes or more: %d" % (
                            PLACE_NAMES[c], ps[c]["offset"], ps[c]["threads_at_offset"], ps[c]["threads"], ps[c]["threads_wider_than_page"]))
                env = rec.get("offsets") or []
                if len(env) == 1 and None not in env[0]:
                    for c in ps:
                        want = env[0][1] if c == "q" else env[0][0]
                        if ps[c]["offset"] != want % PAGE_BYTES:
                            rec["problems"].append("the samples put the array of class %s at offset %d; the engine environment says %d" % (
                                c, ps[c]["offset"], want))
            print("   decode rate per round (tokens per second and user, tokens 896 to 1024): %s" % " ".join("%.2f" % x for x in rec.get("tps_rounds", [])))
            allr = collections.defaultdict(list)
            for r in rec["requests"]:
                allr[r["round"]].append(r["tps_all_tokens"])
            rec["tps_all_rounds"] = [sum(v) / len(v) for _, v in sorted(allr.items())]
            print("   decode rate per round over all tokens of the round: %s (a round with an IBS window is slower by the cost of the sampling)" % (
                " ".join("%.2f" % x for x in rec["tps_all_rounds"])))
            for p in rec["problems"]:
                print("   PROBLEM %s" % p)
                problems.append("%s: %s" % (run, p))
            res["runs"][run] = {"side": side, "offsets": rec.get("offsets"), "windows": rec["windows"], "tps_rounds": rec.get("tps_rounds"), "tps_all_rounds": rec.get("tps_all_rounds"),
                                "problems": rec["problems"], "parse": {"%s %s" % k: v for k, v in rec["parse"].items()},
                                "place": rec.get("place", {})}
    # the decode rate of the rounds without sampling (rounds 1 and 2 hold the counter windows only)
    rate = {}
    for side, runs in sides.items():
        vals = [x for run in runs for x in recs[run].get("tps_rounds", [])[:2]]
        rate[side] = per(sum(vals), len(vals))
    if rate.get("slow") == rate.get("slow") and rate.get("fast") == rate.get("fast"):
        print("decode rate in rounds 1 and 2 (no sampling there): slow %.2f, fast %.2f tokens per second and user; slow is %+.2f %%" % (
            rate["slow"], rate["fast"], 100.0 * (rate["slow"] / rate["fast"] - 1)))
    res["rate_rounds_1_2"] = rate

    def pooled(runs, mode):
        return pool([v for k, v in lists.items() if k[0] in runs and k[2] == mode])

    # ---- table 1: op window, classes
    for mode, title in (("ibsop", "op window (every operation has the same chance)"),
                        ("ibscyc", "cycle window (samples follow the time; a wait is charged to operations that follow it)")):
        print()
        print("== 1. Accesses per class, %s" % title)
        print(LEGEND1)
        res["sides"][mode] = {}
        for c, ctitle in CLASS_TITLES.items():
            print()
            print("%s" % ctitle)
            print("%-26s %s" % ("", HEAD1))
            for side, runs in sides.items():
                for run in runs:
                    p = pooled([run], mode)
                    res.setdefault("per_run", {}).setdefault(mode, {})[run] = {
                        "tot": p["tot"], "cls": p["cls"], "krow": p["krow"], "kblock": p["kblock"], "kline": p["kline"]}
                    if c in p["cls"]:
                        print("%-26s %s" % ("%s run %s" % (side, run), row1(p["cls"][c], p["tot"].get("all", 0))))
            for side, runs in sides.items():
                p = pooled(runs, mode)
                res["sides"][mode].setdefault(side, {"tot": p["tot"], "cls": p["cls"], "krow": p["krow"], "kline": p["kline"], "vrow": p["vrow"],
                                                     "kblock": p["kblock"], "kpos": p["kpos"]})
                if c in p["cls"]:
                    print("%-26s %s" % ("%s side, runs pooled" % side, row1(p["cls"][c], p["tot"].get("all", 0))))
        if mode == "ibscyc":
            continue
        # ---- table 2: K rows by place
        for part, title2, keys in (("krow", "K-row reads by the place of the K row inside its 4 KiB page (0 = first 256 bytes)", range(16)),
                                   ("kline", "K-row reads by cache line of the K row (one instruction per line)", range(4)),
                                   ("vrow", "V-row reads by the place of the V row inside its 4 KiB page (0 = first 512 bytes)", range(8))):
            print()
            print("== 2. %s, op window, runs of a side pooled (%s)" % (title2, "; ".join("%s = %s" % (s, "+".join(r)) for s, r in sides.items())))
            print("%-26s %s" % ("", HEAD1))
            for key in keys:
                for side, runs in sides.items():
                    p = pooled(runs, mode)
                    if key in p[part]:
                        print("%-26s %s" % ("%s place %2d" % (side, key), row1(p[part][key], p["tot"].get("all", 0))))
    # ---- table 2b: K rows by block of 16 rows, table 2c: miss share by the 64 places of a 16 KiB span
    for mode, title in (("ibsop", "op window"), ("ibscyc", "cycle window")):
        print()
        print("== 2b. K-row reads by block of 16 K rows (the 4 KiB page of the K row inside its 16 KiB span), %s" % title)
        print("A KV page of 64 key tokens holds 16 KiB of K rows for one head. Block 0 holds the first 16 key tokens of a")
        print("page visit only if these 16 KiB start at a 16 KiB boundary. The samples do not prove this (table 2c shows")
        print("the 64 places).")
        print("%-26s %s" % ("", HEAD1))
        for key in range(4):
            for side, runs in sides.items():
                for run in runs:
                    p = pooled([run], mode)
                    if key in p["kblock"]:
                        print("%-26s %s" % ("block %d %s run %s" % (key, side, run[-5:]), row1(p["kblock"][key], p["tot"].get("all", 0))))
            for side, runs in sides.items():
                p = pooled(runs, mode)
                if key in p["kblock"]:
                    print("%-26s %s" % ("block %d %s side, pooled" % (key, side), row1(p["kblock"][key], p["tot"].get("all", 0))))
        print()
        print("== 2c. K-row reads: share that missed the first-level cache in percent, by the place of the K row inside its")
        print("16 KiB span (4 blocks x 16 rows), %s, runs of a side pooled; second line: accesses" % title)
        print("%-22s %s" % ("", " ".join("%6d" % i for i in range(16))))
        for key in range(4):
            for side, runs in sides.items():
                p = pooled(runs, mode)
                cells = [p["kpos"].get(16 * key + i) for i in range(16)]
                if any(cells):
                    print("%-22s %s" % ("block %d %s, miss %%" % (key, side), " ".join("%6.2f" % pct(c["miss"], c["n"]) if c else "%6s" % "-" for c in cells)))
                    print("%-22s %s" % ("block %d %s, accesses" % (key, side), " ".join("%6d" % c["n"] if c else "%6s" % "-" for c in cells)))
    # ---- table 3: cycle window, cycles per generated token by code region
    print()
    print("== 3. Cycle window: clock cycles per generated token, by code region")
    print("cycles = samples x count between two samples. tokens = generated tokens of all users inside the window (est. from")
    print("the mean rate of every request). A wait is charged to the operations that are dispatched after it, so the split")
    print("between single instructions is not exact. The split between large regions is.")
    regions = (("all", "all samples of the worker threads"), ("program", "rinzler program"), ("kernel_fn", "attention kernel (function)"),
               ("block", "dot-product loop"), ("kernel_os", "operating system"), ("other", "other user code"))
    cyc = {}
    for side, runs in sides.items():
        for run in runs:
            rec = recs[run]
            w = rec["windows"].get("ibscyc")
            if not w or w.get("end") is None:
                continue
            toks, _ = tokens_in_window(rec, w)
            m = re.search(r"period (\d+)", open(os.path.join(l2, run + ".txt"), errors="replace").read().split("ibscyc: engine", 1)[-1])
            period = int(m.group(1)) if m else 0
            p = pooled([run], "ibscyc")
            if not toks or not period:
                problems.append("%s: no token count or no period for the cycle window" % run)
                continue
            row = {name: p["tot"].get(name, 0) * period / toks for name, _ in regions}
            for c in CLASS_TITLES:
                row["class_" + c] = sum(n for off, n in p["by_off"].items() if table[off][0] == c) * period / toks
            row["tokens"] = toks
            row["period"] = period
            cyc[run] = row
    names = [n for n, _ in regions] + ["class_" + c for c in CLASS_TITLES]
    titles = dict(regions)
    titles.update({"class_" + c: "  instructions of class " + c for c in CLASS_TITLES})
    print("%-36s %s | %10s %10s %8s" % ("region", " ".join("%12s" % ("%s %s" % (s[0], r[-4:])) for s, runs in sides.items() for r in runs if r in cyc),
                                         "slow mean", "fast mean", "slow/fast"))
    res["cycles_per_token"] = cyc
    for name in names:
        vals = {s: [cyc[r][name] for r in runs if r in cyc] for s, runs in sides.items()}
        ms, mf = per(sum(vals["slow"]), len(vals["slow"])), per(sum(vals["fast"]), len(vals["fast"]))
        sep = ""
        if len(vals["slow"]) > 1 and len(vals["fast"]) > 1 and (min(vals["slow"]) > max(vals["fast"]) or max(vals["slow"]) < min(vals["fast"])):
            sep = " sep"
        print("%-36s %s | %10.0f %10.0f %8.3f%s" % (titles[name][:36], " ".join("%12.0f" % cyc[r][name] for s, runs in sides.items() for r in runs if r in cyc),
                                                    ms, mf, per(ms, mf), sep))
    print("tokens in the window: %s" % ", ".join("%s %.0f" % (r, cyc[r]["tokens"]) for r in cyc))
    print("sep = the values of one side do not overlap the values of the other side (2 runs per side: a weak test)")

    # ---- table 4: counters
    print()
    print("== 4. Counters of the worker threads, events per million bf16 operations (work counter %s)" % WORK)
    ctr = collections.defaultdict(lambda: collections.defaultdict(list))   # event -> side -> [(run, engine, value)]
    work = collections.defaultdict(list)
    share = collections.defaultdict(list)     # event -> counted share of the window, in percent, one value per file
    group_of = {}
    for side, runs in sides.items():
        for run in runs:
            for grp in ("kstat1", "kstat2"):
                for path in sorted(glob.glob(os.path.join(l2, "logs", "%s.*.%s" % (run, grp)))):
                    eng = os.path.basename(path).split(".")[1]
                    st = read_stat(path)
                    if WORK not in st or st[WORK][0] <= 0:
                        problems.append("%s engine %s %s: no work counter" % (run, eng, grp))
                        continue
                    work[side].append(st[WORK][0])
                    for ev, (v, running) in st.items():
                        # A group named by --scaled-groups holds more events than free counters: perf counts its
                        # events in turns and scales the counts. There the limit is 40 % of the time.
                        if running < (40.0 if grp[-1] in scaled_groups else 99.9):
                            problems.append("%s engine %s %s: event %s was counted %.1f %% of the time" % (run, eng, grp, ev, running))
                        share[ev if ev != WORK else "%s (%s)" % (WORK, grp)].append(running)
                        if ev != WORK:
                            ctr[ev][side].append((run, eng, 1e6 * v / st[WORK][0]))
                            group_of[ev] = grp
    print("%-46s %-9s %-40s %-40s %8s" % ("event", "counted %", "slow: one value per run and engine", "fast: one value per run and engine", "slow/fast"))
    res["counters"] = {}
    for ev in ctr:
        vs = [v for _, _, v in ctr[ev]["slow"]]
        vf = [v for _, _, v in ctr[ev]["fast"]]
        ms, mf = per(sum(vs), len(vs)), per(sum(vf), len(vf))
        sep = " sep" if vs and vf and (min(vs) > max(vf) or max(vs) < min(vf)) else ""
        sh = share[ev]
        shtxt = "%.0f" % min(sh) if max(sh) - min(sh) < 0.5 else "%.0f-%.0f" % (min(sh), max(sh))
        print("%-46s %-9s %-40s %-40s %8.3f%s" % (ev, shtxt, " ".join("%.4g" % v for v in vs), " ".join("%.4g" % v for v in vf), per(ms, mf), sep))
        res["counters"][ev] = {"slow": ctr[ev]["slow"], "fast": ctr[ev]["fast"], "ratio": per(ms, mf), "separated": bool(sep),
                               "group": group_of.get(ev), "counted_percent": [min(sh), max(sh)]}
    for ev in share:
        if ev.startswith(WORK):
            print("%-46s %-9s" % (ev, "%.0f-%.0f" % (min(share[ev]), max(share[ev]))))
    print("counted % = share of the window in which perf had the event on a hardware counter (lowest and highest file).")
    print("Below 100, perf scaled the count to the whole window: the value is an estimate. The work counter of the same")
    print("window is scaled in the same way.")
    for side in sides:
        if work[side]:
            print("work counter per window and engine, %s side: mean %.4g (%d values)" % (side, sum(work[side]) / len(work[side]), len(work[side])))
    if ctr:
        first = next(iter(ctr.values()))
        for side in sides:
            print("order of the values, %s side: %s" % (side, ", ".join("%s engine %s" % (r, e) for r, e, _ in first[side])))
    else:
        print("no counter file")
    print("sep = the values of one side do not overlap the values of the other side")

    # ---- table 5: for and against a TLB cause
    print()
    print("== 5. TLB numbers and cache numbers side by side (op window, runs of a side pooled)")
    print("%-44s %12s %12s %12s %12s" % ("", "slow", "fast", "slow - fast", "slow / fast"))

    def line5(label, fs, ff, fmt="%12.4f"):
        d = fs - ff
        print("%-44s %s %s %s %12.3f" % (label, fmt % fs, fmt % ff, fmt % d, per(fs, ff)))
    ps, pf = pooled(sides["slow"], "ibsop"), pooled(sides["fast"], "ibsop")
    summary = {}
    for c in ("k", "q", "s", "v", "sl", "ss", "fill"):
        a, b = ps["cls"].get(c), pf["cls"].get(c)
        if not a or not b:
            continue
        print("%s: %d accesses slow, %d fast" % (CLASS_TITLES[c], a["n"], b["n"]))
        line5("  missed the first-level TLB, %", pct(a["l1tlb"], a["n"]), pct(b["l1tlb"], b["n"]))
        line5("  also missed the second-level TLB, %", pct(a["l2tlb"], a["n"]), pct(b["l2tlb"], b["n"]))
        line5("  TLB refill cycles per access", per(a["tlblat"], a["n"]), per(b["tlblat"], b["n"]))
        line5("  missed the first-level cache, %", pct(a["miss"], a["n"]), pct(b["miss"], b["n"]))
        if c in ("k", "q", "v", "sl"):
            line5("  cache-miss wait cycles per access", per(a["lat"], a["n"]), per(b["lat"], b["n"]))
        line5("  cycles from tagging to completion", per(a["tag"] - a["comp"], a["n"]), per(b["tag"] - b["comp"], b["n"]))
        summary[c] = {"slow": a, "fast": b}
    res["summary_op"] = summary
    print()
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems:
            print("  %s" % p)
    else:
        print("PROBLEMS: none")
    res["problems"] = problems
    if out_json:
        def clean(o):
            if isinstance(o, dict):
                return {str(k): clean(v) for k, v in o.items()}
            if isinstance(o, (list, tuple)):
                return [clean(v) for v in o]
            return o
        json.dump(clean(res), open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
