#!/usr/bin/env python3
"""kvmini4_pair.py - split the samples of ONE process of kvmini4.load6 by the W place that was active at the time of
each sample (record ../intel-capture.md, section 14.7). Used by kvmini4_cap_trial_check.py and
kvmini4_pair_report.py.

Words: kvmini4.load6 = the small test program of this folder. Its lab threads repeat the visit of the attention
kernel of tron (the inference program under test). W = the 4,096-byte array that the softmax step writes. Place =
the offset of an array inside its 4 KiB page. Stock pair = one process that changes the W place every batch of
1,024 visits, in the order slow, fast, fast, slow per round. Block = the time in which one W place is active
without a change: one batch, or two batches where two rounds meet. Marker = a sampled load whose data address lies
in the part of W that only one of the two places covers.

How the split works:
- The two W arrays of a thread lie in the same window of its pool, at two offsets. They overlap. The bytes that
  only the slow array covers, and the bytes that only the fast array covers, are the marker ranges.
- All lab threads start a batch together. So the markers of all threads, sorted by time, show one common order of
  blocks. A change of the place is taken when 3 markers in a row name the new place. The change time is the middle
  between the last marker of the old place and the first marker of the new place.
- The first and the last block of a list are cut by the perf window, so they are not used.
- A block holds 1 or 2 batches. Its count comes from its length against the median length of all blocks.
- Only the blocks of 2 batches are counted. They all lie in the measured rounds of the program: the 4 warm-up
  batches and the first batch of round 1 are blocks of 1 batch. So a counted place holds 2 x 1,024 visits per block
  and lab thread, and the work behind every count is known without a work counter.
"""
import bisect
import gzip
import math
import os
import re

PAIR_PERF_EXIT = "143"  # exit code of perf record in a pair run that counts (the capture holds the run to its end)

PAGE = 4096
WIN = 3 * PAGE


def place(b, off):
    """Address at or above b whose low 12 bits equal off (the function place() of the program)."""
    return b + ((off - (b & (PAGE - 1))) & (PAGE - 1))


def read_time_list(path):
    """Lines of perf script -F tid,time,period,event,addr -> ([(tid, time, period or None, event, addr)], bad lines)."""
    out, bad = [], 0
    with gzip.open(path, "rt", errors="replace") as fh:
        for line in fh:
            f = line.split()
            if len(f) < 3:
                bad += bool(f)
                continue
            try:
                tid = int(f[0])
            except ValueError:
                bad += 1
                continue
            t, i = None, 1
            while i < len(f):
                tok = f[i]
                i += 1
                if tok.endswith(":"):
                    try:
                        t = float(tok[:-1])
                        break
                    except ValueError:
                        pass
            if t is None:
                bad += 1
                continue
            per = None
            if i < len(f) and f[i].isdigit():
                per = int(f[i])
                i += 1
            if i >= len(f) or not f[i].endswith(":"):
                bad += 1
                continue
            ev = f[i][:-1]
            i += 1
            addr = 0
            if i < len(f):
                try:
                    addr = int(f[i], 16)
                except ValueError:
                    addr = 0
            out.append((tid, t, per, ev.split(":")[0], addr))
    return out, bad


def marker_ranges(prog_A, slow, fast):
    """Sorted [(lo, hi, sign)] over all lab threads: sign +1 = only the slow W array covers the bytes, -1 = only the
    fast one. prog_A = the address lines of the program output (kvmini4_cap_report.read_program()["A"])."""
    out = []
    for a in prog_A:
        b = a["pool"] + PAGE + 2 * WIN
        ws, wf = place(b, slow), place(b, fast)
        if ws < wf:
            out += [(ws, wf, 1), (ws + PAGE, wf + PAGE, -1)]
        elif wf < ws:
            out += [(wf, ws, -1), (wf + PAGE, ws + PAGE, 1)]
    out.sort()
    return out


def w_all_ranges(prog_A, slow, fast):
    """Sorted [(lo, hi)] of the bytes that the slow or the fast W array of a thread covers."""
    out = []
    for a in prog_A:
        b = a["pool"] + PAGE + 2 * WIN
        ws, wf = place(b, slow), place(b, fast)
        out.append((min(ws, wf), max(ws, wf) + PAGE))
    out.sort()
    return out


def sign_of(ranges, starts, addr):
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0 and ranges[i][0] <= addr < ranges[i][1]:
        return ranges[i][2]
    return 0


def find_blocks(markers, need=3):
    """markers = [(time, sign)] sorted by time. Returns (blocks, facts). blocks = [[t0, t1, sign, batches]] of the whole
    blocks (the first and the last block of the list are left out)."""
    facts = {"markers": len(markers), "changes": 0, "blocks": 0, "single": 0, "double": 0, "other": 0, "disagree": 0, "median_ms": float("nan")}
    if len(markers) < 2 * need:
        return [], facts
    cur = markers[0][1]
    start = markers[0][0]
    last_cur = markers[0][0]      # time of the last marker that named the current place
    raw = []
    run_n, run_t0 = 0, None       # markers in a row that name the other place, and the time of the first of them
    for t, s in markers[1:]:
        if s == cur:
            last_cur = t
            run_n, run_t0 = 0, None
            continue
        if run_n == 0:
            run_t0 = t
        run_n += 1
        if run_n >= need:
            change = (last_cur + run_t0) / 2.0
            raw.append([start, change, cur])
            cur, start, last_cur = s, change, t
            run_n, run_t0 = 0, None
    raw.append([start, markers[-1][0], cur])
    facts["changes"] = len(raw) - 1
    whole = raw[1:-1]
    if not whole:
        return [], facts
    durs = sorted(b[1] - b[0] for b in whole)
    med = durs[len(durs) // 2]
    one = med / 2.0     # a pair run has 59 blocks of 2 batches and at most 6 of 1 batch, so the median block holds 2
    for b in whole:
        n = (b[1] - b[0]) / one
        k = int(round(n))
        b.append(k if (k in (1, 2) and abs(n - k) < 0.25) else 0)
        facts["single" if b[3] == 1 else ("double" if b[3] == 2 else "other")] += 1
    facts["blocks"] = len(whole)
    facts["median_ms"] = 1000.0 * med
    facts["batch_ms"] = 1000.0 * one
    starts = [b[0] for b in whole]
    for t, s in markers:
        i = bisect.bisect_right(starts, t) - 1
        if i >= 0 and t < whole[i][1] and whole[i][2] != s:
            facts["disagree"] += 1
    return whole, facts


def split(samples, prog_A, slow, fast, classify=None, batches=(2,)):
    """samples = [(tid, time, period, event, addr)] in file order. Returns (res, facts, blocks, assign).
    res[sign] = {"batches": n, "time": seconds, "events": {event: {class: [samples, sum of the counts between two
    samples]}}} for the counted blocks of a place (sign +1 slow, -1 fast). assign[i] = the sign of the counted block
    that holds sample i, or 0. classify(addr) gives the class of a data address (None: one class "all").
    batches = the block lengths that are counted (default: blocks of 2 batches alone)."""
    ranges = marker_ranges(prog_A, slow, fast)
    starts = [r[0] for r in ranges]
    order = sorted(range(len(samples)), key=lambda i: samples[i][1])
    markers = []
    for i in order:
        addr = samples[i][4]
        if addr:
            sg = sign_of(ranges, starts, addr)
            if sg:
                markers.append((samples[i][1], sg))
    blocks, facts = find_blocks(markers)
    res = {1: {"batches": 0, "time": 0.0, "events": {}}, -1: {"batches": 0, "time": 0.0, "events": {}}}
    for b in blocks:
        if b[3] in batches:
            res[b[2]]["batches"] += b[3]
            res[b[2]]["time"] += b[1] - b[0]
    bst = [b[0] for b in blocks]
    assign = [0] * len(samples)
    used = 0
    for i in order:
        tid, t, per, ev, addr = samples[i]
        j = bisect.bisect_right(bst, t) - 1
        if j < 0 or t >= blocks[j][1] or blocks[j][3] not in batches:
            continue
        used += 1
        assign[i] = blocks[j][2]
        c = classify(addr) if classify else "all"
        d = res[blocks[j][2]]["events"].setdefault(ev, {}).setdefault(c, [0, 0])
        d[0] += 1
        d[1] += per or 1
    facts["samples"] = len(samples)
    facts["samples_in_counted_blocks"] = used
    if samples:
        facts["first_s"], facts["last_s"] = samples[order[0]][1], samples[order[-1]][1]
    return res, facts, blocks, assign


def load_tids(path):
    """The thread list of a run: {tid: CPU}."""
    tids = {}
    try:
        for line in open(path):
            f = line.split()
            if len(f) == 2:
                tids[int(f[0])] = int(f[1])
    except OSError:
        pass
    return tids


def regions_pair(prog, slow, fast):
    """Sorted address ranges of the arrays of all lab threads of a pair run. The W range holds both W arrays."""
    import kvmini4_cap_report as C
    out = []
    for a in prog["A"]:
        sa = place(a["pool"] + PAGE, C.S_OFF)
        qa = place(a["pool"] + PAGE + WIN, C.S_OFF)
        b = a["pool"] + PAGE + 2 * WIN
        ws, wf = place(b, slow), place(b, fast)
        out += [(a["kv"], a["kv"] + C.AREA, "kv"), (a["qsrc"], a["qsrc"] + PAGE, "qsrc"), (sa - C.SL_SIZE, sa, "slot"), (sa, sa + PAGE, "s"),
                (qa, qa + PAGE, "q"), (min(ws, wf), max(ws, wf) + PAGE, "w"), (a["res"], a["res"] + 5 * PAGE, "res"),
                (a["rec"], a["rec"] + PAGE, "rec"), (a["stack"] - 32768, a["stack"] + 8192, "stack")]
    out.sort()
    return out, [r[0] for r in out]


def read_stats(path):
    """The stats line that the run script took from perf report --stats: {name: count}, first value of every name."""
    out = {}
    try:
        text = open(path, errors="replace").read()
    except OSError:
        return None
    for m in re.finditer(r"([A-Z_]+) events:\s+(\d+)", text):
        out.setdefault(m.group(1), int(m.group(2)))
    return out


def rate(pl, ev, cls=None):
    """One event at one W place: (events per 1,000 K-row reads, counting error (est., 1 standard deviation), samples).
    cls = a class of the data address, or None for all samples of the event."""
    d = pl["events"].get(ev, {})
    n = sum(v[0] for c, v in d.items() if cls is None or c == cls)
    w = sum(v[1] for c, v in d.items() if cls is None or c == cls)
    kreads = pl["visits"] * 1.024   # thousands of K-row reads: 1,024 per visit
    if not kreads:
        return float("nan"), float("nan"), n
    v = w / kreads
    one = (pl["period"].get(ev) or 1) / kreads
    return v, (v / math.sqrt(n) if n else one), n


def analyze(folder, name, slow, fast, entry=None, desk=False, throttle_note=False):
    """All facts of one pair run (files <folder>/<name>.*). entry = the log entry of the run (kvmini4_cap_report.read_log).
    Returns a dict:
      problems  what keeps the run from being counted (rule of the record ../intel-capture.md, section 14.7)
      notes     remarks that do not keep it from being counted
      prog      the facts of the program output (its own difference line, the visit times)
      facts     the facts of the split (markers, blocks)
      lab       number of lab threads
      place     {+1: slow, -1: fast}: batches, visits (all lab threads), time, period {event: count between two samples},
                events {event: {class: [samples, sum of the counts]}}, and for a list of load samples with latency
                mem {class: accumulator of icap_readout.new_mem()}
    """
    import kvmini4_cap_report as C
    import icap_readout as R
    import pebs_parse
    out = {"name": name, "problems": [], "notes": [], "place": {}, "facts": {}, "lab": 0}
    prob = out["problems"]

    def soft(text):
        (out["notes"] if desk else prob).append(text)
    base = os.path.join(folder, name)
    prog = C.read_program(base + ".txt")
    out["prog"] = {k: v for k, v in prog.items() if k != "A"}
    out["lab"] = nlab = prog["threads"]
    if entry is not None:
        if entry["exit"] != "0":
            prob.append("the program ended with exit code %s" % entry["exit"])
        # A pair run has a perf window that is longer than the run. perf record then ends when the lab threads end:
        # it stops its own "sleep" with SIGTERM and ends with the same signal, so the shell shows 128 + 15 = 143.
        # Exit code 0 would mean that the window ended before the lab threads (record ../intel-capture.md, 15.3, 15.4).
        if entry["perf_exit"] != PAIR_PERF_EXIT or entry["lab"] != nlab:
            prob.append("perf exit %s (need %s), %d lab threads found (need %d)" % (entry["perf_exit"], PAIR_PERF_EXIT, entry["lab"], nlab))
        for t in entry["problems"]:
            if "1 GiB" not in t and "program exit" not in t:
                prob.append(t)
    if prog["kind"] != "1 GiB pages":
        soft("the K and V rows are on '%s', not on 1 GiB pages" % prog["kind"])
    if prog["diff_pct"] is None:
        prob.append("no difference line in the program output")
    if not prog["A"] or len(prog["A"]) != nlab:
        prob.append("%d address lines in the program output, need %d" % (len(prog["A"]), nlab))
        return out
    if not os.path.exists(base + ".time.txt.gz"):
        prob.append("no time list")
        return out
    tids = load_tids(base + ".tids")
    raw, bad = read_time_list(base + ".time.txt.gz")
    out["facts"]["time_lines_bad"] = bad
    reg, starts = regions_pair(prog, slow, fast)

    def cls_of(addr):
        return C.classify(reg, starts, addr)[0] if addr else "no_address"
    smp = [(tid, t, per, R.norm_event(ev), addr) if (not tids or tid in tids) else (tid, t, per, "_other_thread", 0) for tid, t, per, ev, addr in raw]
    res, facts, blocks, assign = split(smp, prog["A"], slow, fast, cls_of)
    out["facts"].update(facts)
    out["facts"]["other_thread"] = sum(1 for x in smp if x[3] == "_other_thread")
    periods = {}
    for tid, t, per, ev, addr in smp:
        periods.setdefault(ev, {}).setdefault(per, 0)
        periods[ev][per] += 1
    for sg in (1, -1):
        res[sg]["events"].pop("_other_thread", None)
        res[sg]["visits"] = res[sg]["batches"] * 1024 * nlab
        res[sg]["period"] = {ev: (list(d)[0] if len(d) == 1 else None) for ev, d in periods.items() if ev != "_other_thread"}
        out["place"][sg] = res[sg]
    out["periods"] = {ev: sorted(d.items(), key=lambda x: -x[1])[:3] for ev, d in periods.items() if ev != "_other_thread"}
    # the checks of the rule
    m = None
    try:
        m = re.search(r"samples (\d+) of (\d+) lines; lines not understood (\d+)", open(base + ".parse", errors="replace").read())
    except OSError:
        pass
    out["facts"]["list_samples"] = int(m.group(1)) if m else None
    if m is None:
        prob.append("no parse line of the sample list")
    elif int(m.group(1)) != len(raw) or bad:
        prob.append("the sample list holds %s samples, the time list %d lines (%d not understood)" % (m.group(1), len(raw), bad))
    if facts["double"] < 50:
        prob.append("%d blocks of 2 batches found (need 50); markers %d, changes %d, blocks of 1 batch %d, of another length %d" % (
            facts["double"], facts["markers"], facts["changes"], facts["single"], facts["other"]))
    if facts["markers"] and facts["disagree"] * 100 >= facts["markers"]:
        prob.append("%d of %d markers name the other place inside a whole block (need less than 1 %%)" % (facts["disagree"], facts["markers"]))
    st = read_stats(base + ".stats")
    out["stats"] = st
    if st is None:
        prob.append("no stats line of perf")
    else:
        lost = {k: v for k, v in st.items() if v and ("LOST" in k or "THROTTLE" in k)}
        if throttle_note:  # the look outside the rule: throttle events become a note, lost samples stay a problem
            thr = {k: v for k, v in lost.items() if "THROTTLE" in k}
            lost = {k: v for k, v in lost.items() if "THROTTLE" not in k}
            if thr:
                out["notes"].append("perf throttled samples: %s (by the rule of the record this run does not count)" % ", ".join("%s %d" % kv for kv in sorted(thr.items())))
        if lost:
            prob.append("perf lost or throttled samples: %s" % ", ".join("%s %d" % kv for kv in sorted(lost.items())))
        if "SAMPLE" not in st:
            out["notes"].append("the stats line of perf has no SAMPLE count")
    # the load samples with latency carry more fields: join the full list by its order
    if "memld" in periods and os.path.exists(base + ".txt.gz"):
        mem = {1: {}, -1: {}}
        stats, i, mism, no_load = {}, 0, 0, 0
        with pebs_parse.open_text(base + ".txt.gz") as fh:
            for s in pebs_parse.samples(fh, stats):
                if i >= len(raw):
                    mism += 1
                    break
                if s["tid"] != raw[i][0] or (s["addr"] or 0) != raw[i][4]:
                    mism += 1
                sg = assign[i]
                i += 1
                if not sg or (tids and s["tid"] not in tids):
                    continue
                if s["op"] != "LOAD" or not s["addr"]:
                    no_load += 1
                    continue
                c = cls_of(s["addr"])
                R.add_mem(mem[sg].setdefault(c, R.new_mem()), s, s["period"] or 1)
                R.add_mem(mem[sg].setdefault("all", R.new_mem()), s, s["period"] or 1)
        out["facts"]["mem_no_load"] = no_load
        if mism or i != len(raw):
            prob.append("the sample list and the time list do not agree line by line (%d lines differ, %d of %d joined)" % (mism, i, len(raw)))
        for sg in (1, -1):
            out["place"][sg]["mem"] = mem[sg]
    return out
