#!/usr/bin/env python3
"""Read-out of the K-row capture on the Intel CPU, part A: tron build E (record ../intel-capture.md).

Words used here
  tron        the inference program under test. rinzler = its production server. Engine = one rinzler process.
  build E     the probe build of tron: the two work arrays of the attention kernel start at offsets that the engine
              reads from its environment (TRON_PROBE_S_OFFSET, TRON_PROBE_Q_OFFSET).
  kernel      the compiled function apply_page_range of the Muse Glimmer model on 4 cards (software attention).
  K row       the stored key vector of one token: 256 bytes = 4 cache lines.
  K-row read  the 4 loads that read one K row once. The kernel reads every K row 16 times (once per query head).
  s_pages     the score array of the kernel on the worker stack. dot_q = the copy of the 16 query vectors on the
              stack. Offset = start address of the array modulo 4096.
  slow, fast  the two sides of the test: offsets 512/512 (slow on the AMD CPU) and 2304/2304 (fast on the AMD CPU).
  L1, L2, L3  the first-level, second-level and third-level cache. LFB = the fill buffer: the line was already on
              its way into L1 for an earlier load.
  TLB         the table of the CPU that translates addresses. DTLB = its first level, STLB = its second level.
  PEBS        precise event-based sampling of Intel CPUs: for a sampled load the CPU stores the instruction
              address, the data address, the source of the data and latencies in clock cycles.
  window      12 s inside the generation phase of one round of the load. Windows 1 to 3 count events (counter
              groups g1, g2, g3 of events-gnr.txt). Window 4 takes samples and counts group g4.
  kmem        the list of load samples with latency (event mem-loads). weight = cache latency of the load,
              ins_lat = instruction latency (dispatch to completion), both in clock cycles.
  kld         the list of precise samples: all retired loads, loads that missed L1, loads that missed the DTLB
              and hit the STLB. Each event has a fixed count between two samples.
  fp512       the work counter: retired 512-bit packed single-precision arithmetic instructions.

How the numbers are made
  K-row loads of window 4 = (counted retired loads) x (share of the all-loads samples that lie on the 4 K-row
  instructions). K-row reads = K-row loads / 4. Factor of a run = fp512 of window 4 / K-row reads of window 4.
  A counter of window 1, 2 or 3 is divided by the fp512 count of its own window and multiplied by this factor.
  That gives events per K-row read, although the windows differ.

The rule (fixed before the start, see the record). Yardstick of a measure = the larger of a relative part of the
fast mean and the floor of the measure. Error = the counting error of the difference of the two side means (est.,
1 standard deviation; a measure without sampling has none).
  no difference  the means differ by less than the yardstick, and 3 errors are not above the yardstick
  not resolved   the means differ by less than 3 errors: the samples cannot show a difference of this size
  differs        the means differ by at least the yardstick and at least 3 errors, and the runs of the two sides
                 do not overlap
  not decided    the rest

usage: icap_readout.py --l2 DIR --binary RINZLER --slow RUN[,RUN...] --fast RUN[,RUN...] [--json OUT] [--work tokens]
       --work tokens: the work of a window is the number of generated tokens inside it (est. from the request list),
       not the count of fp512. It is the fallback of the record for the case that fp512 is not usable.
       icap_readout.py --binary RINZLER --classes        (prints the instruction classes and ends)
"""
import collections
import glob
import hashlib
import json
import math
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pebs_parse  # noqa: E402

PAGE_BYTES = 4096
K_ROW_BYTES = 256
LINE_BYTES = 64
V_ROW_BYTES = 512
WORK = "fp512"
KERNEL_MARKS = ("Muse_Glimmer", "tp4_min512_tensor")
WINDOWS = ("kstat1", "kstat2", "kstat3", "kstat4", "kmem", "kld")
LD_EVENTS = ("all_loads", "l1_miss", "stlb_hit_loads")   # the precise sample events of the list kld
FILE_PERIODS = {}   # sample event -> count between two samples as events-gnr.txt has it now
CLASS_TITLES = collections.OrderedDict((
    ("k", "K-row loads (4 instructions of the dot-product loop)"), ("q", "dot_q loads of the loop"),
    ("v", "V-row loads of the softmax part"), ("sl", "loads of s_pages in the softmax part")))
EVENT_TITLES = collections.OrderedDict()


def load_event_titles():
    """Reads events-gnr.txt: the titles of the counted events, and the count between two samples of the precise
    sample events (the term period= of their perf text)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events-gnr.txt")
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("|")
        if f[0] == "smp":
            m = re.search(r"period=(\d+)", f[2])
            if m:
                FILE_PERIODS[f[1]] = int(m.group(1))
        else:
            EVENT_TITLES[f[1]] = (f[0], f[3], f[5])


def norm_event(name):
    """The event name as events-gnr.txt has it. perf can print a name with a modifier (l1_miss:upp) or in the long
    form (cpu/event=0xd1,umask=0x08,name=l1_miss,period=100003/upp)."""
    if not name:
        return "none"
    m = re.search(r"name=([A-Za-z0-9_]+)", name)
    if m:
        return m.group(1)
    return name.split(":")[0]


# ---------------------------------------------------------------- the instructions of the program
# The five functions of this part are copies from ../a07/kcap_readout.py (the AMD read-out) of 2026-12-03.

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
    """Returns (info, table, found). table: file offset (hex text) -> (class, sub index)."""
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
    rec = {"run": run, "record": os.path.exists(path), "windows": {}, "lists": {}, "env": [], "problems": [],
           "requests": [], "rounds": {}}
    if not rec["record"]:
        rec["problems"].append("no record %s" % path)
        return rec
    txt = open(path, errors="replace").read()
    rec["ok"] = ("RUN-OK " + run) in txt
    if not rec["ok"]:
        rec["problems"].append("the record has no RUN-OK line")
    for m in re.finditer(r"^RUN-ABORTED (.*)", txt, re.M):
        rec["problems"].append("record: RUN-ABORTED %s" % m.group(1)[:200])
    m = re.search(r"binary: sha256 (\w+) \(expected (\w+)\), (\d+) of (\d+) engine processes run it", txt)
    rec["sha"] = m.group(1) if m else None
    rec["sha_ok"] = bool(m and m.group(1) == m.group(2) and m.group(3) == m.group(4))
    for m in re.finditer(r"engine (\d+,\d+) extra environment: (.*)", txt):
        rec["env"].append((m.group(1), m.group(2).strip()))
    offs = set()
    amx_off = True
    for _, e in rec["env"]:
        ms, mq = re.search(r"TRON_PROBE_S_OFFSET=(\d+)", e), re.search(r"TRON_PROBE_Q_OFFSET=(\d+)", e)
        offs.add((int(ms.group(1)) if ms else None, int(mq.group(1)) if mq else None))
        amx_off = amx_off and "TRON_AMX_DISABLE=1" in e
    rec["offsets"] = sorted(offs, key=str)
    rec["amx_off"] = bool(rec["env"]) and amx_off
    if not rec["amx_off"]:
        rec["problems"].append("the engine environment does not hold TRON_AMX_DISABLE=1")
    m = re.search(r"load start \S+ epoch ([0-9.]+)", txt)
    rec["load_start"] = float(m.group(1)) if m else None
    m = re.search(r"^load: (.*)", txt, re.M)
    rec["load_before"] = m.group(1)[:400] if m else None
    m = re.search(r"^load after the run: (.*)", txt, re.M)
    rec["load_after"] = m.group(1)[:400] if m else None
    for k in WINDOWS:
        starts = [float(x) for x in re.findall(r"^%s: engine \S+ pid \d+, \d+ threads,.* s from \S+ epoch ([0-9.]+)" % k, txt, re.M)]
        secs = re.search(r"^%s: engine \S+ pid \d+, (\d+) threads,.*?(\d+) s from" % k, txt, re.M)
        end = re.search(r"^%s: window ended \S+ epoch ([0-9.]+)" % k, txt, re.M)
        if starts:
            rec["windows"][k] = {"start": min(starts), "threads": int(secs.group(1)), "seconds": int(secs.group(2)),
                                 "end": float(end.group(1)) if end else None}
        m = re.search(r"^%s: engine \S+, messages of perf record: (.*)" % k, txt, re.M)
        if m:
            rec["problems"].append("%s: perf record said: %s" % (k, m.group(1)[:200]))
        m = re.search(r"^%s engine \S+: (\d+) events were counted less than" % k, txt, re.M)
        if m:
            rec["problems"].append("%s: %s events were counted less than 99.9 %% of the window" % (k, m.group(1)))
        m = re.search(r"^%s engine (\d+,\d+): capture file (\d+) bytes, list file (\d+) bytes; (.*)" % k, txt, re.M)
        if m:
            rec["lists"][k] = m.group(4)[:400]
    # The end of window 4. perf stat ends as soon as its "sleep" ends, and the hook prints that time ("counting
    # ended"). perf record still writes its capture file after the sleep, so the line "window ended" (printed when
    # all three tools have ended) can be seconds late. The three tools start within a few milliseconds.
    count_end = [float(x) for x in re.findall(r"^kstat4: engine \S+, counting ended \S+ epoch ([0-9.]+)", txt, re.M)]
    for k in ("kstat4", "kmem", "kld"):
        w = rec["windows"].get(k)
        if not w or not count_end:
            continue
        w["end_all_tools"] = w["end"]
        w["end"] = max(count_end) if w["end"] is None else min(w["end"], max(count_end))
        ended = [float(x) for x in re.findall(r"^%s: engine \S+, perf record ended \S+ epoch ([0-9.]+)" % k, txt, re.M)]
        if ended:
            w["record_write_seconds"] = max(ended) - max(count_end)
    m = re.search(r"L2-LOAD COMPLETE: .* per round (.*)", txt)
    rec["tps_rounds"] = [float(x) for x in m.group(1).split()] if m else []
    jp = os.path.join(l2, run + ".json")
    if os.path.exists(jp):
        rows = [r for r in json.load(open(jp)).get("requests", []) if "error" not in r]
        rec["requests"] = rows
        for k in sorted(set(r["round"] for r in rows)):
            rr = [r for r in rows if r["round"] == k]
            if all("first_epoch" in r for r in rr):
                rec["rounds"][k] = {"gen_start": max(r["first_epoch"] for r in rr), "gen_end": min(r["last_epoch"] for r in rr)}
    else:
        rec["problems"].append("no request list %s" % jp)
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
    for k in WINDOWS:
        if k not in rec["windows"]:
            rec["problems"].append("no window %s in the record" % k)
    return rec


def tokens_in_window(rec, w):
    """Generated tokens of all users between the start and the end of a window (est.: the mean rate of every
    request over all its tokens, times the overlap of the window with its generation phase)."""
    tot = 0.0
    for r in rec["requests"]:
        if "first_epoch" not in r:
            return None
        ov = min(w["end"], r["last_epoch"]) - max(w["start"], r["first_epoch"])
        if ov > 0:
            tot += ov * r["tps_all_tokens"]
    return tot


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
            name = f[2][:-2] if f[2].endswith(":u") else f[2]
            out[name] = (val, float(f[4]) if f[4] else 0.0)
    except OSError:
        pass
    return out


# ---------------------------------------------------------------- the sample lists

def lvl_bucket(text):
    if text.startswith("L1 "):
        return "L1"
    if text.startswith("LFB"):
        return "LFB"
    if text.startswith("L2 "):
        return "L2"
    if text.startswith("L3 hit"):
        return "L3"
    if "RAM" in text or text.startswith("L3 miss"):
        return "RAM"      # memory, or a miss of L3 whose source the CPU did not name
    return "other"


def tlb_bucket(text):
    if "miss" in text:
        return "miss"
    if "hit" in text:
        return "hit"
    return "na"


MEM_KEYS = ("n", "w", "L1", "LFB", "L2", "L3", "RAM", "other", "tlb_miss", "tlb_na", "blk_data", "blk_addr", "blk_cut",
            "lat", "inslat", "ins30", "lat_n", "lat2", "inslat2", "c_notl1", "c_beyond", "c_tlb_miss", "c_blk")
# n = samples; w and every other key without "c_" = sums weighted by the count between two samples;
# lat2, inslat2 = weighted sums of squares; c_... = plain numbers of samples (for the counting errors)


def new_mem():
    return dict.fromkeys(MEM_KEYS, 0)


def add_mem(a, s, w):
    a["n"] += 1
    a["w"] += w
    lv = lvl_bucket(s["lvl"])
    a[lv] += w
    if lv != "L1":
        a["c_notl1"] += 1
    if lv in ("L2", "L3", "RAM"):
        a["c_beyond"] += 1
    t = tlb_bucket(s["tlb"])
    if t == "miss":
        a["tlb_miss"] += w
        a["c_tlb_miss"] += 1
    elif t == "na":
        a["tlb_na"] += w
    b = s["blk"]
    if "Data" in b:
        a["blk_data"] += w
    if "Addr" in b:
        a["blk_addr"] += w
    if "Data" in b or "Addr" in b:
        a["c_blk"] += 1
    if b == "cut":
        a["blk_cut"] += w
    lat = s["weight"] or 0
    a["lat"] += w * lat
    a["lat2"] += w * lat * lat
    if s["ins_lat"] is not None:
        a["lat_n"] += w
        a["inslat"] += w * s["ins_lat"]
        a["inslat2"] += w * s["ins_lat"] * s["ins_lat"]
        if s["ins_lat"] >= 30:
            a["ins30"] += w


def merge(a, b, keys):
    for k in keys:
        a[k] += b[k]
    return a


def classify(s, table, info, tot, w):
    """Count the sample in the totals. Returns (class, sub) for an instruction of a known class, else None."""
    tot["all"] += w
    tot["all_n"] += 1
    if not s["dso"].endswith("/bin/rinzler") or s["off"] is None:
        tot["kernel_os" if s["ip"] >> 47 else "other"] += w
        return None
    tot["program"] += w
    o = int(s["off"], 16)
    if not info["kernel_off"][0] <= o < info["kernel_off"][1]:
        return None
    tot["kernel_fn"] += w
    if info["block_off"][0] <= o <= info["block_off"][1]:
        tot["block"] += w
    return table.get(s["off"])


def read_kmem(path, table, info):
    """The list of load samples with latency. Weights: the period of every sample (the sample rate was fixed, so
    the count between two samples varies)."""
    tot = collections.Counter()
    cls = collections.defaultdict(new_mem)
    krow = collections.defaultdict(new_mem)
    kline = collections.defaultdict(new_mem)
    lvl_text = collections.Counter()
    stats = {}
    with pebs_parse.open_text(path) as fh:
        for s in pebs_parse.samples(fh, stats):
            w = s["period"] or 1
            hit = classify(s, table, info, tot, w)
            if hit is None:
                continue
            c, sub = hit
            if s["op"] != "LOAD" or s["addr"] == 0:
                tot["class_no_load"] += 1
                continue
            add_mem(cls[c], s, w)
            if c == "k":
                lvl_text[s["lvl"]] += 1
                row_start = s["addr"] - LINE_BYTES * sub
                add_mem(krow[(row_start % PAGE_BYTES) // K_ROW_BYTES], s, w)
                add_mem(kline[sub], s, w)
                if row_start % K_ROW_BYTES:
                    tot["k_row_not_aligned"] += 1
    return {"tot": dict(tot), "cls": {k: dict(v) for k, v in cls.items()}, "krow": {k: dict(v) for k, v in krow.items()},
            "kline": {k: dict(v) for k, v in kline.items()}, "lvl_text": dict(lvl_text), "stats": {k: v for k, v in stats.items() if k != "bad_examples"}}


def read_kld(path, table, info):
    """The list of precise samples. Per event: samples in all, per class, and per place of the K row. "period" of
    an event is the count between two samples as the list has it (None when the list has several values)."""
    ev = {}
    stats = {}
    with pebs_parse.open_text(path) as fh:
        for s in pebs_parse.samples(fh, stats):
            e = ev.setdefault(norm_event(s["event"]), {"tot": collections.Counter(), "cls": collections.Counter(), "krow": collections.Counter(),
                                                       "kline": collections.Counter(), "periods": collections.Counter()})
            e["periods"][s["period"]] += 1
            hit = classify(s, table, info, e["tot"], 1)
            if hit is None:
                continue
            c, sub = hit
            e["cls"][c] += 1
            if c == "k" and s["addr"]:
                row_start = s["addr"] - LINE_BYTES * sub
                e["krow"][(row_start % PAGE_BYTES) // K_ROW_BYTES] += 1
                e["kline"][sub] += 1
    period = {k: (list(v["periods"])[0] if len(v["periods"]) == 1 else None) for k, v in ev.items()}
    return {"events": {k: {kk: dict(vv) for kk, vv in v.items()} for k, v in ev.items()}, "period": period,
            "stats": {k: v for k, v in stats.items() if k != "bad_examples"}}


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def per(a, b):
    return a / b if b else float("nan")


def mean(v):
    return sum(v) / len(v) if v else float("nan")


# Floors of the counted events, in events per 1,000 K-row reads: a difference below the floor can cost at most about
# 15 clock cycles per 1,000 K-row reads (est. from the cost of one event: L1 miss or fill-buffer hit about 12 cycles,
# L2 miss about 60, L3 miss about 300, first-level TLB miss about 8, page walk up to about 100, blocked load about 12).
COUNT_FLOOR = {"l1_hit": 1.0, "l1_miss": 1.0, "fb_hit": 1.0, "l2_miss": 0.25, "l3_miss": 0.05, "stlb_hit": 1.0, "walk_done": 0.1,
               "addr_alias": 1.0, "store_fwd_blk": 1.0}
# Events that count clock cycles. Their yardstick is the yardstick of the cycles themselves.
CYCLE_EVENTS = ("bound_on_loads", "walk_active", "stalls_total", "stalls_l1d_miss", "fb_full", "cycles_mem_any")
MAIN_COUNTERS = ("l1_miss", "l2_miss", "l3_miss", "stlb_hit", "walk_done")
CYCLES_REL = 0.0117   # yardstick of the cycles per K-row read: 1.17 %, the layer-time yardstick of the queue fq
# Floor of the cache shares of the K-row loads, in percentage points: one tenth of the difference that the AMD CPU
# showed between the slow and the fast offset (3.7 and 4.6 percentage points more K-row loads that missed L1,
# stored/scout-perf_data.md). The precise L1 misses per 1,000 K-row loads use the same size (4 per 1,000).
SHARE_FLOOR = 0.4


def judge(vs, vf, rel, floor, es=None, ef=None):
    """The rule of the record (intel-capture.md), fixed before the start.
    vs, vf = the values of the runs of the slow and of the fast side. es, ef = the counting errors of these values
    (est., 1 standard deviation), or None for a measure without sampling.
      yardstick  the larger of rel x fast mean and the floor
      error      the counting error of the difference of the two side means
      no difference   the difference is below the yardstick, and 3 errors are not above the yardstick
      not resolved    the difference is below 3 errors: the samples cannot show a difference of this size
      differs         the difference is at least the yardstick and at least 3 errors, and the runs of the two sides
                      do not overlap
      not decided     the difference is at least the yardstick and at least 3 errors, but the runs overlap"""
    keep_s = [i for i, x in enumerate(vs) if x == x]
    keep_f = [i for i, x in enumerate(vf) if x == x]
    xs, xf = [vs[i] for i in keep_s], [vf[i] for i in keep_f]
    out = {"word": "Insufficient data", "slow_mean": mean(xs), "fast_mean": mean(xf), "ratio": float("nan"), "separated": False,
           "yardstick": float("nan"), "error": 0.0}
    if len(xs) < 2 or len(xf) < 2:
        return out
    ms, mf = out["slow_mean"], out["fast_mean"]
    d = abs(ms - mf)
    yard = max(rel * abs(mf), floor)
    err = 0.0
    if es is not None and ef is not None:
        err = math.sqrt(sum(es[i] ** 2 for i in keep_s) / len(xs) ** 2 + sum(ef[i] ** 2 for i in keep_f) / len(xf) ** 2)
    sep = min(xs) > max(xf) or max(xs) < min(xf)
    if d < yard and 3 * err <= yard:
        word = "no difference"
    elif d < 3 * err:
        word = "not resolved"
    elif d >= yard and sep:
        word = "differs, slow higher" if ms > mf else "differs, slow lower"
    else:
        word = "not decided"
    out.update(word=word, ratio=per(ms, mf), separated=sep, yardstick=yard, error=err)
    return out


HEAD3 = ("%8s %7s | %6s %6s %6s %6s %6s %6s | %8s %7s %7s %6s | %7s %7s %6s" % (
    "samples", "share%", "L1%", "LFB%", "L2%", "L3%", "RAM%", "other%", "STLBmis%", "blkDat%", "blkAdr%", "cut%",
    "cache", "instr", "i30%"))
LEGEND3 = """columns: samples = load samples at the instructions of the class; share% = their weighted share of all samples of
  the list; L1% LFB% L2% L3% RAM% other% = where the data came from, in percent of the loads of the class
  (LFB = the line was on its way into L1 for an earlier load; RAM = memory, or a miss of L3 whose source the
  CPU did not name; other = any other text of perf, see the JSON);
  STLBmis% = share whose address was not found in the second-level TLB either (the only TLB result that an
  Intel load sample carries); blkDat% blkAdr% = share that was blocked by an earlier store (data not
  forwarded, or possible address conflict); cut% = share whose text perf cut before the block field;
  cache = mean cache latency in cycles (field weight); instr = mean instruction latency in cycles (ins_lat);
  i30% = share with an instruction latency of 30 cycles or more. All shares and means use the count between two
  samples as the weight of a sample."""


def row3(a, total):
    w = a["w"]
    return ("%8d %7.3f | %6.2f %6.2f %6.2f %6.2f %6.2f %6.2f | %8.4f %7.3f %7.3f %6.2f | %7.2f %7.2f %6.2f" % (
        a["n"], pct(w, total), pct(a["L1"], w), pct(a["LFB"], w), pct(a["L2"], w), pct(a["L3"], w), pct(a["RAM"], w),
        pct(a["other"], w), pct(a["tlb_miss"], w), pct(a["blk_data"], w), pct(a["blk_addr"], w), pct(a["blk_cut"], w),
        per(a["lat"], w), per(a["inslat"], a["lat_n"]), pct(a["ins30"], a["lat_n"])))


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    binary = opt("--binary")
    if not binary:
        print(__doc__)
        return 2
    load_event_titles()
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
        raise SystemExit("the 4 K-row loads do not cover the 4 cache lines of a K row: %s" % info["k_lines"])
    if "--classes" in argv:
        for c, items in found.items():
            for a, sub, t in items:
                print("    %-4s 0x%x sub %d  %s" % (c, a, sub, t))
        return 0
    l2 = opt("--l2")
    sides = collections.OrderedDict((("slow", [r for r in (opt("--slow") or "").split(",") if r]),
                                     ("fast", [r for r in (opt("--fast") or "").split(",") if r])))
    out_json = opt("--json")
    # The work of a window. fp512 = the count of the work counter (the default). tokens = the generated tokens inside
    # the window (est. from the request list): the fallback of the record, for the case that fp512 is not usable.
    work_mode = opt("--work", "fp512")
    if work_mode not in ("fp512", "tokens"):
        print("--work must be fp512 or tokens")
        return 2
    WL = "fp512" if work_mode == "fp512" else "tokens"
    res = {"binary": binary, "sha": sha, "info": info, "runs": {}, "measures": {}, "events": {k: list(v) for k, v in EVENT_TITLES.items()}}
    problems = []
    side_of = {r: s for s, runs in sides.items() for r in runs}
    order = [r for runs in sides.values() for r in runs]

    # ---- table 0: checks
    print()
    print("== 0. Checks of the runs")
    recs, kmem, kld, stat = {}, {}, {}, {}

    def work_of(run, k):
        """The work of window k of a run (see --work), or None."""
        if work_mode == "tokens":
            w = recs[run]["windows"].get(k)
            v = tokens_in_window(recs[run], w) if w and w.get("end") else None
        else:
            st = stat.get(run, {}).get(k)
            v = st[WORK][0] if st and WORK in st else None
        return v if v and v > 0 else None
    for run in order:
        side = side_of[run]
        rec = read_record(l2, run)
        recs[run] = rec
        if rec.get("sha") != sha or not rec.get("sha_ok"):
            rec["problems"].append("the record does not prove that the engine ran this program (sha256 in the record: %s)" % rec.get("sha"))
        print("run %s (%s side): offsets of s_pages/dot_q from the engine environment %s; AMX off: %s; record ok: %s; program proved: %s" % (
            run, side, rec.get("offsets"), rec.get("amx_off"), rec.get("ok"), rec.get("sha_ok") and rec.get("sha") == sha))
        print("   load before the run: %s" % rec.get("load_before"))
        ls = rec.get("load_start")
        for k in WINDOWS:
            w = rec["windows"].get(k)
            if not w:
                continue
            print("   window %-6s %2d s on %d threads, from %.1f s after the load start; %s" % (
                k, w["seconds"], w["threads"], w["start"] - ls if ls else float("nan"),
                ("inside the generation phase of round %d (%.1f s after its start, %.1f s before its end)" % (
                    w["round"] + 1, w["margin"][0], w["margin"][1])) if w.get("round") is not None else "NOT inside one round"))
            if w.get("record_write_seconds") is not None:
                print("          perf record ended %.1f s after the end of the window (it writes its capture file after the last sample)" % w["record_write_seconds"])
        stat[run] = {}
        for k in ("kstat1", "kstat2", "kstat3", "kstat4"):
            paths = sorted(glob.glob(os.path.join(l2, "logs", "%s.*.%s" % (run, k))))
            if len(paths) != 1:
                rec["problems"].append("%d counter files of %s (need 1)" % (len(paths), k))
                continue
            st = read_stat(paths[0])
            stat[run][k] = st
            if not work_of(run, k):
                rec["problems"].append("%s: no work measure (%s)" % (k, "work counter fp512" if work_mode == "fp512" else "generated tokens inside the window"))
            for ev, (v, running) in st.items():
                if running < 99.9:
                    rec["problems"].append("%s: event %s was counted %.1f %% of the time" % (k, ev, running))
        for k, reader, store in (("kmem", read_kmem, kmem), ("kld", read_kld, kld)):
            paths = sorted(glob.glob(os.path.join(l2, "logs", "%s.*.%s.txt.gz" % (run, k))))
            if len(paths) != 1:
                rec["problems"].append("%d sample lists of %s (need 1)" % (len(paths), k))
                continue
            store[run] = reader(paths[0], table, info)
            st = store[run]["stats"]
            if st["bad"] * 100 >= max(1, st["lines"]):
                rec["problems"].append("%s: %d of %d lines of the list were not understood" % (k, st["bad"], st["lines"]))
        if run in kmem:
            t = kmem[run]["tot"]
            nk = kmem[run]["cls"].get("k", {}).get("n", 0)
            print("   list kmem: %d samples (weighted: program %.1f %%, kernel function %.1f %%, loop %.1f %%); K-row loads %d" % (
                t.get("all_n", 0), pct(t.get("program", 0), t.get("all", 0)), pct(t.get("kernel_fn", 0), t.get("all", 0)),
                pct(t.get("block", 0), t.get("all", 0)), nk))
            if nk < 10000:
                rec["problems"].append("kmem: %d K-row loads (the rule needs 10,000)" % nk)
            if t.get("k_row_not_aligned"):
                rec["problems"].append("kmem: %d K-row loads whose row start is not a multiple of 256" % t["k_row_not_aligned"])
        if run in kld:
            for e in LD_EVENTS:
                d = kld[run]["events"].get(e)
                if not d:
                    rec["problems"].append("kld: no sample of event %s" % e)
                    continue
                pp = d["periods"]
                print("   list kld, event %-15s %7d samples (K-row loads %d); count between two samples: %s" % (
                    e, d["tot"].get("all_n", 0), d["cls"].get("k", 0), ", ".join("%s (%d samples)" % kv for kv in sorted(pp.items(), key=lambda kv: -kv[1])[:3])))
                if not kld[run]["period"].get(e):
                    rec["problems"].append("kld: the samples of event %s do not have one count between two samples: %s" % (e, sorted(pp, key=str)[:5]))
                elif kld[run]["period"][e] != FILE_PERIODS.get(e):
                    print("   note: events-gnr.txt has %s for event %s now; the read-out uses the value of the list" % (FILE_PERIODS.get(e), e))
            unknown = sorted(set(kld[run]["events"]) - set(LD_EVENTS))
            if unknown:
                rec["problems"].append("kld: samples of unknown events %s" % unknown[:4])
        print("   decode rate per round (tokens per second and user, tokens 896 to 1024): %s" % " ".join("%.2f" % x for x in rec.get("tps_rounds", [])))
        allr = collections.defaultdict(list)
        for r in rec["requests"]:
            allr[r["round"]].append(r["tps_all_tokens"])
        rec["tps_all_rounds"] = [sum(v) / len(v) for _, v in sorted(allr.items())]
        print("   decode rate per round over all tokens of the round: %s (round 4 holds the sampling)" % " ".join("%.2f" % x for x in rec["tps_all_rounds"]))
        for p in rec["problems"]:
            print("   PROBLEM %s" % p)
            problems.append("%s: %s" % (run, p))
        res["runs"][run] = {"side": side, "offsets": rec.get("offsets"), "windows": rec["windows"], "tps_rounds": rec.get("tps_rounds"),
                            "tps_all_rounds": rec.get("tps_all_rounds"), "problems": rec["problems"], "lists": rec["lists"],
                            "load_before": rec.get("load_before"), "load_after": rec.get("load_after")}
    rate = {}
    for side, runs in sides.items():
        vals = [x for run in runs for x in recs[run].get("tps_all_rounds", [])[:3]]
        rate[side] = mean(vals)
    if rate.get("slow") == rate.get("slow") and rate.get("fast") == rate.get("fast"):
        print("decode rate over all tokens in rounds 1 to 3 (no sampling there): slow %.3f, fast %.3f tokens per second and user; slow is %+.2f %%" % (
            rate["slow"], rate["fast"], 100.0 * (rate["slow"] / rate["fast"] - 1)))
    res["rate_rounds_1_3"] = rate

    # ---- table 1: the scale of window 4
    print()
    print("== 1. Scale of the sample window (window 4), per run")
    print("loads = retired loads counted by perf stat; check = all-loads samples x count between two samples / loads")
    print("(should lie near 1); K share = share of the all-loads samples on the 4 K-row instructions, with its sampling")
    print("error (est., 1 standard deviation, relative); K-row reads = loads x K share / 4; %s/read = work measure per" % WL)
    print("K-row read; tokens = generated tokens of all users inside the window (est. from the mean rate of every request).")
    if work_mode == "tokens":
        print("Work measure of this read-out: the generated tokens inside a window (option --work tokens), not the counter fp512.")
    print("%-14s %5s %14s %6s %8s %7s %14s %10s %9s %12s" % ("run", "side", "loads", "check", "K share%", "error%", "K-row reads", WL + "/read", "tokens", "reads/token"))
    scale = {}
    for run in order:
        st = stat.get(run, {}).get("kstat4")
        d = kld.get(run, {}).get("events", {}).get("all_loads")
        period = kld.get(run, {}).get("period", {}).get("all_loads")
        if not st or not d or not period or "all_loads" not in st or not work_of(run, "kstat4"):
            problems.append("%s: no scale of window 4 (counter group g4 or the all-loads samples are missing)" % run)
            continue
        loads = st["all_loads"][0]
        n_all, n_k = d["tot"].get("all_n", 0), d["cls"].get("k", 0)
        share = per(n_k, n_all)
        reads = loads * share / 4.0
        w = recs[run]["windows"].get("kstat4")
        toks = tokens_in_window(recs[run], w) if w and w.get("end") else None
        sc = {"loads": loads, "samples_all_loads": n_all, "samples_k": n_k, "period": period, "check": per(n_all * period, loads),
              "k_share": share, "k_share_error": math.sqrt((1 - share) / n_k) if n_k and share < 1 else float("nan"),
              "k_reads": reads, "work": work_of(run, "kstat4"), "factor": per(work_of(run, "kstat4"), reads), "tokens": toks,
              "reads_per_token": per(reads, toks) if toks else float("nan")}
        scale[run] = sc
        print("%-14s %5s %14.0f %6.3f %8.2f %7.2f %14.0f %10.5g %9.0f %12.0f" % (
            run, side_of[run], loads, sc["check"], 100 * share, 100 * sc["k_share_error"], reads, sc["factor"],
            toks or float("nan"), sc["reads_per_token"]))
        if not 0.90 <= sc["check"] <= 1.05:
            problems.append("%s: the all-loads samples times their count give %.3f of the counted loads (expected 0.90 to 1.05)" % (run, sc["check"]))
    # One factor for all runs: the work counter counts retired instructions of fixed code, so the work counter per
    # K-row read is the same number in every run. The runs differ in it only by the sampling error of the K share.
    F = per(sum(sc["work"] for sc in scale.values()), sum(sc["k_reads"] for sc in scale.values()))
    res["scale"] = scale
    res["work_mode"] = work_mode
    res["factor_pooled"] = F
    if scale:
        print("%s per K-row read, all runs together: %.6g. Tables 2 and 6 use this one factor for every run." % (WL, F))
        for run, sc in scale.items():
            if abs(sc["factor"] / F - 1) > 0.03:
                problems.append("%s: %s per K-row read is %.6g, %.1f %% away from the value of all runs (limit 3 %%)" % (
                    run, WL, sc["factor"], 100 * (sc["factor"] / F - 1)))
        fs = [scale[r]["factor"] for r in sides["slow"] if r in scale]
        ff = [scale[r]["factor"] for r in sides["fast"] if r in scale]
        if fs and ff:
            dside = 100 * (mean(fs) / mean(ff) - 1)
            print("%s per K-row read, slow side against fast side: %+.2f %% (limit 2 %%: above it the work measure is not the same work at both offsets)" % (WL, dside))
            if abs(dside) > 2.0:
                problems.append("%s per K-row read differs by %+.2f %% between the sides (limit 2 %%)" % (WL, dside))

    measures = collections.OrderedDict()   # name -> dict(title, unit, slow, fast, rel, floor, main)

    def measure(name, title, unit, values, rel, floor, main, errors=None):
        m = {"title": title, "unit": unit, "rel": rel, "floor": floor, "main": main,
             "slow": [values.get(r, float("nan")) for r in sides["slow"]],
             "fast": [values.get(r, float("nan")) for r in sides["fast"]]}
        es = ef = None
        if errors is not None:
            es = [errors.get(r, 0.0) for r in sides["slow"]]
            ef = [errors.get(r, 0.0) for r in sides["fast"]]
            m["slow_errors"], m["fast_errors"] = es, ef
        m.update(judge(m["slow"], m["fast"], rel, floor, es, ef))
        measures[name] = m
        return m

    def row2(ev, window, m):
        print("%-18s %-7s %-34s %-24s %-24s %10.4g %10.4g %9.3f %s%s" % (
            ev, window, EVENT_TITLES.get(ev, ("", "", ""))[1][:34], " ".join("%.5g" % v for v in m["slow"]), " ".join("%.5g" % v for v in m["fast"]),
            m["slow_mean"], m["fast_mean"], m["ratio"], m["word"], " (runs separated)" if m["separated"] else ""))

    # ---- table 2: counters per 1,000 K-row reads
    print()
    print("== 2. Counters of the worker threads (all their code in user mode), events per 1,000 K-row reads")
    print("value = 1,000 x (count of the event / %s of the same window) x (%s per K-row read of table 1)." % (WL, WL))
    print("1 K-row read = 4 loads = one K row read once for one query head. Multiply by 16 for 1,000 key tokens.")
    print("%-18s %-7s %-34s %-24s %-24s %10s %10s %9s %s" % ("event", "window", "Intel name", "slow: one value per run", "fast: one value per run", "slow mean", "fast mean", "slow/fast", "by the rule"))
    # cycles and instructions of the three counter windows together: one value per run
    for ev in ("cycles", "instructions"):
        vals = {}
        for run in order:
            parts = [g for g in ("kstat1", "kstat2", "kstat3") if g in stat.get(run, {}) and ev in stat[run][g] and work_of(run, g)]
            den = sum(work_of(run, g) for g in parts)
            if len(parts) == 3 and den > 0 and F == F:
                vals[run] = 1000.0 * sum(stat[run][g][ev][0] for g in parts) / den * F
        measure("ctr_%s_w123" % ev, "%s of the worker threads per 1,000 K-row reads, windows 1 to 3 together" % ev, "per 1,000 K-row reads",
                vals, CYCLES_REL if ev == "cycles" else 0.10, 0.0, ev == "cycles")
    cyc_ref = measures["ctr_cycles_w123"]["fast_mean"]
    for grp in ("kstat1", "kstat2", "kstat3"):
        names = []
        for run in order:
            for ev in stat.get(run, {}).get(grp, {}):
                if ev not in names and ev != WORK:
                    names.append(ev)
        for ev in names:
            vals = {}
            for run in order:
                st = stat.get(run, {}).get(grp)
                if st and ev in st and work_of(run, grp) and F == F:
                    vals[run] = 1000.0 * st[ev][0] / work_of(run, grp) * F
            if ev == "cycles":
                rel, floor = CYCLES_REL, 0.0
            elif ev == "instructions":
                rel, floor = 0.10, 0.0
            elif ev in CYCLE_EVENTS:
                rel, floor = 0.0, CYCLES_REL * cyc_ref
            else:
                rel, floor = 0.10, COUNT_FLOOR.get(ev, 1.0)
            name = "ctr_%s_%s" % (ev, grp) if ev in ("cycles", "instructions") else "ctr_" + ev
            row2(ev, grp[-1], measure(name, "%s per 1,000 K-row reads (window %s)" % (ev, grp[-1]), "per 1,000 K-row reads", vals,
                                      rel, floor, ev in MAIN_COUNTERS))
    for ev in ("cycles", "instructions"):
        row2(ev, "1 to 3", measures["ctr_%s_w123" % ev])
    print("order of the values: slow %s; fast %s" % (" ".join(sides["slow"]), " ".join(sides["fast"])))
    print("The worker threads also wait in user mode. So cycles and instructions hold wait time, and fp512 does not.")

    # ---- table 3: load samples with latency, per class
    print()
    print("== 3. Load samples with latency (list kmem, window 4), per class of instructions")
    print(LEGEND3)

    def pooled_mem(runs, part, key):
        out = new_mem()
        for r in runs:
            if r in kmem and key in kmem[r][part]:
                merge(out, kmem[r][part][key], MEM_KEYS)
        return out

    def total_w(runs):
        return sum(kmem[r]["tot"].get("all", 0) for r in runs if r in kmem)
    for c, ctitle in CLASS_TITLES.items():
        print()
        print(ctitle)
        print("%-26s %s" % ("", HEAD3))
        for run in order:
            if run in kmem and c in kmem[run]["cls"]:
                print("%-26s %s" % ("%s run %s" % (side_of[run], run), row3(kmem[run]["cls"][c], kmem[run]["tot"].get("all", 0))))
        for side, runs in sides.items():
            a = pooled_mem(runs, "cls", c)
            if a["n"]:
                print("%-26s %s" % ("%s side, runs pooled" % side, row3(a, total_w(runs))))
    if any(kmem[r]["lvl_text"] for r in kmem):
        texts = collections.Counter()
        for r in kmem:
            texts.update(kmem[r]["lvl_text"])
        print("texts of perf for the cache level of the K-row loads (samples, all runs): %s" % ", ".join("%s=%d" % kv for kv in texts.most_common(10)))

    def kval(fn):
        return {r: fn(kmem[r]["cls"]["k"]) for r in order if r in kmem and "k" in kmem[r]["cls"] and kmem[r]["cls"]["k"]["w"]}

    def share_err(key):
        """Counting error of a share in percent (est.): square root of the samples behind it, over all samples."""
        return kval(lambda a: 100.0 * math.sqrt(max(a[key], 1)) / a["n"])

    def lat_err(sum_key, sq_key, w_key):
        """Counting error of a mean latency (est.): standard deviation over the square root of the samples."""
        def fn(a):
            w = a[w_key]
            if not w:
                return 0.0
            return math.sqrt(max(a[sq_key] / w - (a[sum_key] / w) ** 2, 0.0) / a["n"])
        return kval(fn)
    measure("k_not_l1", "K-row loads whose data did not come from L1 (LFB, L2, L3, memory, other), percent", "% of the K-row loads",
            kval(lambda a: pct(a["w"] - a["L1"], a["w"])), 0.10, SHARE_FLOOR, True, share_err("c_notl1"))
    measure("k_beyond_lfb", "K-row loads whose data came from L2, L3 or memory, percent", "% of the K-row loads",
            kval(lambda a: pct(a["L2"] + a["L3"] + a["RAM"], a["w"])), 0.10, SHARE_FLOOR, True, share_err("c_beyond"))
    measure("k_stlb_miss", "K-row loads that missed the second-level TLB, percent", "% of the K-row loads",
            kval(lambda a: pct(a["tlb_miss"], a["w"])), 0.10, 0.025, False, share_err("c_tlb_miss"))
    measure("k_blocked", "K-row loads that an earlier store blocked (data or address), percent", "% of the K-row loads",
            kval(lambda a: pct(a["blk_data"] + a["blk_addr"], a["w"])), 0.10, 0.025, False, share_err("c_blk"))
    measure("k_cache_lat", "mean cache latency of a K-row load", "cycles", kval(lambda a: per(a["lat"], a["w"])), 0.05, 0.25, True,
            lat_err("lat", "lat2", "w"))
    # perf prints the instruction latency only when the samples carry it (field ins_lat). When no list holds it, the
    # measure cannot be a main measure, and the read-out says so.
    has_ins = any(kmem[r]["cls"].get("k", {}).get("lat_n", 0) for r in kmem)
    if kmem and not has_ins:
        print("note: no list holds an instruction latency (perf printed no field ins_lat). The measure k_instr_lat is not a main measure in this read-out.")
    res["instruction_latency_in_lists"] = has_ins
    measure("k_instr_lat", "mean instruction latency of a K-row load", "cycles", kval(lambda a: per(a["inslat"], a["lat_n"])), 0.05, 0.25, has_ins,
            lat_err("inslat", "inslat2", "lat_n"))

    # ---- table 4: K-row loads by place
    def kld_events(runs, ev, part, key):
        """Events of one kind (samples x count between two samples), summed over the runs."""
        tot = 0
        for r in runs:
            d = kld.get(r, {}).get("events", {}).get(ev)
            period = kld.get(r, {}).get("period", {}).get(ev)
            if d and period:
                tot += d[part].get(key, 0) * period
        return tot

    def kld_samples(run, ev, part, key):
        d = kld.get(run, {}).get("events", {}).get(ev)
        return d[part].get(key, 0) if d else 0
    for part, title, keys in (("krow", "the place of the K row inside its 4 KiB page (0 = first 256 bytes)", range(16)),
                              ("kline", "the cache line of the K row (one instruction per line)", range(4))):
        print()
        print("== 4. K-row loads by %s, runs of a side pooled" % title)
        print("first block of columns: list kmem (as table 3). Last two columns: list kld, events per 1,000 K-row loads of the")
        print("same place: L1mis/k = loads that missed L1, DTLBmis/k = loads that missed the first-level TLB and hit the second.")
        print("%-16s %s | %9s %9s" % ("", HEAD3, "L1mis/k", "DTLBmis/k"))
        for key in keys:
            for side, runs in sides.items():
                a = pooled_mem(runs, part, key)
                if not a["n"]:
                    continue
                base = kld_events(runs, "all_loads", part, key)
                print("%-16s %s | %9.3f %9.4f" % ("%s place %2d" % (side, key), row3(a, total_w(runs)),
                                                  1000.0 * per(kld_events(runs, "l1_miss", part, key), base),
                                                  1000.0 * per(kld_events(runs, "stlb_hit_loads", part, key), base)))
        res.setdefault("by_place", {})[part] = {side: {str(key): pooled_mem(runs, part, key) for key in keys} for side, runs in sides.items()}

    # ---- table 5: precise events per class
    print()
    print("== 5. Precise samples (list kld, window 4): events per 1,000 loads of the class")
    print("loads of a class (est.) = all-loads samples at its instructions x their count between two samples. L1 misses and")
    print("DTLB misses (first-level TLB missed, second level hit) = their samples x their count between two samples.")
    print("%-14s %5s %-5s %14s %10s %10s %12s %12s" % ("run", "side", "class", "loads (est.)", "L1mis smp", "DTLB smp", "L1mis/1000", "DTLBmis/1000"))
    def rate(run, ev, c):
        """Events per 1,000 loads of the class, with the counting error (est.), the samples of the event and the loads."""
        base = kld_events([run], "all_loads", "cls", c)
        n_a, n_e = kld_samples(run, "all_loads", "cls", c), kld_samples(run, ev, "cls", c)
        p_e = kld.get(run, {}).get("period", {}).get(ev) or 0
        if not base:
            return float("nan"), 0.0, n_e, base
        v = 1000.0 * n_e * p_e / base
        return v, math.sqrt((1000.0 * p_e * math.sqrt(max(n_e, 1)) / base) ** 2 + v * v / max(n_a, 1)), n_e, base
    pv = {"l1_miss": ({}, {}), "stlb_hit_loads": ({}, {})}   # event -> (values of class k per run, their errors)
    for run in order:
        if run not in kld:
            continue
        for c in CLASS_TITLES:
            v1, e1, n1, base = rate(run, "l1_miss", c)
            v2, e2, n2, _ = rate(run, "stlb_hit_loads", c)
            if c == "k":
                pv["l1_miss"][0][run], pv["l1_miss"][1][run] = v1, e1
                pv["stlb_hit_loads"][0][run], pv["stlb_hit_loads"][1][run] = v2, e2
            print("%-14s %5s %-5s %14.0f %10d %10d %12.3f %12.4f" % (run, side_of[run], c, base, n1, n2, v1, v2))
    measure("k_l1_miss_precise", "K-row loads that missed L1 (precise samples), per 1,000 K-row loads", "per 1,000 K-row loads",
            pv["l1_miss"][0], 0.10, 10 * SHARE_FLOOR, True, pv["l1_miss"][1])
    measure("k_dtlb_miss_precise", "K-row loads that missed the first-level TLB and hit the second (precise samples), per 1,000 K-row loads",
            "per 1,000 K-row loads", pv["stlb_hit_loads"][0], 0.10, 0.25, True, pv["stlb_hit_loads"][1])
    measure("cycles_w4", "cycles of the worker threads per 1,000 K-row reads in window 4 (with sampling)", "per 1,000 K-row reads",
            {r: 1000.0 * stat[r]["kstat4"]["cycles"][0] / work_of(r, "kstat4") * F for r in scale if "cycles" in stat[r]["kstat4"]},
            CYCLES_REL, 0.0, False)

    # ---- table 6: the rule
    print()
    print("== 6. The measures by the rule")
    print("yardstick = the larger of the relative part and the floor of the measure. 3 x error = 3 counting errors of the")
    print("difference (est.; a measure without sampling has none). no difference: the difference is below the yardstick, and")
    print("3 errors are not above the yardstick. not resolved: the difference is below 3 errors. differs: the difference")
    print("is at least the yardstick and 3 errors, and the runs of the two sides do not overlap. not decided: the rest.")
    print("%-4s %-70s %-20s %-20s %9s %9s %7s %9s %9s  %s" % ("main", "measure", "slow runs", "fast runs", "slow", "fast", "ratio", "yardstick", "3 x error", "by the rule"))
    for name, m in measures.items():
        print("%-4s %-70s %-20s %-20s %9.4g %9.4g %7.3f %9.3g %9.3g  %s%s" % (
            "yes" if m["main"] else "", m["title"][:70], " ".join("%.4g" % v for v in m["slow"]), " ".join("%.4g" % v for v in m["fast"]),
            m["slow_mean"], m["fast_mean"], m["ratio"], m["yardstick"], 3 * m["error"], m["word"], ", runs separated" if m["separated"] else ""))
    main_names = [n for n, m in measures.items() if m["main"]]
    words = {n: m["word"] for n, m in measures.items()}
    higher = [n for n in main_names if words[n] == "differs, slow higher"]
    lacking = [n for n in main_names if words[n] == "Insufficient data"]
    open_ = [n for n in main_names if words[n] != "no difference"]
    if problems:
        verdict = "NO VERDICT: the checks report problems (see below)"
    elif lacking:
        verdict = "Insufficient data for: %s" % ", ".join(lacking)
    elif higher:
        verdict = "The Intel CPU SHOWS a difference, higher at the slow offset, in: %s" % ", ".join(
            "%s (slow %.4g, fast %.4g)" % (n, measures[n]["slow_mean"], measures[n]["fast_mean"]) for n in higher)
    elif not open_:
        verdict = "The Intel CPU shows NO difference between the slow and the fast offset in any of the %d main measures" % len(main_names)
    else:
        verdict = "NOT DECIDED: these main measures are not 'no difference': %s" % ", ".join("%s (%s)" % (n, words[n]) for n in open_)
    print()
    print("VERDICT: %s" % verdict)
    res["measures"] = measures
    res["verdict"] = verdict
    print()
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems:
            print("  %s" % p)
    else:
        print("PROBLEMS: none")
    res["problems"] = problems
    res["kmem"] = {r: {"tot": kmem[r]["tot"], "cls": kmem[r]["cls"], "lvl_text": kmem[r]["lvl_text"], "stats": kmem[r]["stats"]} for r in kmem}
    res["kld"] = kld
    res["counters_raw"] = {r: {g: {e: list(v) for e, v in st.items()} for g, st in stat[r].items()} for r in stat}
    if out_json:
        def clean(o):
            if isinstance(o, dict):
                return {str(k): clean(v) for k, v in o.items()}
            if isinstance(o, (list, tuple)):
                return [clean(v) for v in o]
            if isinstance(o, float) and o != o:
                return None
            return o
        json.dump(clean(res), open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
