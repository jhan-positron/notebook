#!/usr/bin/env python3
"""Read-out of kvmini4-3b35-cap.sh: counters and load samples on the lab threads of kvmini4.load6 under the copy
load, on an Intel CPU (record ../intel-capture.md, section 14: design, predictions and rule, fixed before the runs).

Words used here
  kvmini4.load6  the small test program of this folder. Its lab threads repeat the visit of the attention kernel of
            tron (tron = the inference program under test). Its stream threads copy memory on other cores.
  visit     the work of a lab thread on one block of 64 K rows: 1,024 K-row reads (each K row is read 16 times).
  W         the 4,096-byte array that the softmax step writes. qsrc = the 4 KiB source of the 16 query rows.
  place     the offset of an array inside its 4 KiB page. "slow" and "fast" are the two W places of a run list.
  K-row load  a load whose data address lies in the K half of a block of the K and V area of a lab thread
            (first 16 KiB of every 32 KiB). The program prints the start of that area per thread (lines "A").
  fp512     the work counter: retired 512-bit packed single-precision arithmetic instructions. A visit holds a
            fixed number of them, so fp512 of a window gives the visits and the K-row reads of that window.
  coverage  the share of the work of a whole run that a perf window holds (a window starts after the program).
  PEBS      precise event-based sampling of Intel CPUs. List mem = load samples with latency. List ld = precise
            samples of three load events with a fixed count between two samples.
  L1, L2, L3  first-level, second-level, third-level cache. LFB = fill buffer. DTLB, STLB = first and second
            level of the table that translates addresses.

Every measured process runs ONE W place. The two places are compared between processes, per qsrc place.
Runs of a side: counters = pass 1 and pass 2 of a group; samples and timing = positions 1 and 4 (slow), 2 and 3
(fast) of the order slow, fast, fast, slow.

Tables: 0 checks, 1 visit times (the method check), 2 counters per 1,000 K-row reads, 3 the same per lab thread,
4 load samples with latency per class, 5 precise events per 1,000 loads, 6 the measures by the rule.

usage: kvmini4_cap_report.py RESULTS-FOLDER [--json OUT] [--effect "1088"] [--desk]
  --effect  qsrc places at which the stored timing runs show the place effect (the method check must find it there)
  --desk    for desk tests: runs without 1 GiB pages and short lists are notes, not problems
"""
import bisect
import collections
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "icap"))
import icap_readout as R  # noqa: E402
import pebs_parse  # noqa: E402

PAGE = 4096
WIN = 3 * PAGE
KVB = 32768            # one block: 16 KiB of K rows, then 16 KiB of V rows
KHALF = 16384
AREA = 4096 * KVB      # 128 MiB of K and V rows per lab thread
S_OFF = 2304
SL_SIZE = 1472
VISITS_RUN = (4 + 4 * 30) * 1024   # visits of one lab thread in one run: 4 warm-up batches, 30 rounds of 4 batches
TIME_REL = 0.009       # yardstick of the visit time and of the cycles: half of the stored effect of 1.82 %
MAIN_COUNTERS = ("l1_miss", "fb_hit", "l2_miss", "l3_miss", "stlb_hit", "walk_done", "addr_alias")
CLASSES = collections.OrderedDict((
    ("k", "K-row loads"), ("v", "V-row loads"), ("qsrc", "loads from qsrc (the copy of the query rows into Q)"),
    ("q", "loads from Q"), ("s", "loads from S"), ("w", "loads from W"), ("slot", "loads from the slot block below S"),
    ("res", "loads from the results"), ("rec", "loads from the page records"), ("stack", "loads from the stack"),
    ("other", "other loads")))


def place(b, off):
    """Address at or above b whose low 12 bits equal off (the function place() of the program)."""
    return b + ((off - (b & (PAGE - 1))) & (PAGE - 1))


def read_program(path):
    """The output of one run of kvmini4.load6."""
    p = {"threads": 0, "kind": "", "sides": [], "diff_ns": None, "diff_pct": None, "se_pct": None, "stream": None, "T": [], "A": []}
    try:
        text = open(path, errors="replace").read()
    except OSError:
        return p
    for line in text.split("\n"):
        m = re.match(r"kvmini4: (\d+) threads, ([^,]+),", line)
        if m:
            p["threads"], p["kind"] = int(m.group(1)), m.group(2).strip()
        m = re.match(r"W at offset\s+(\d+) \((slow|fast)\?\)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", line)
        if m:
            p["sides"].append({"w": int(m.group(1)), "row": float(m.group(3)), "soft": float(m.group(4)), "visit": float(m.group(5))})
        m = re.match(r"difference of the visit time: ([+-][\d.]+) ns = ([+-][\d.]+) % \(standard error ([\d.]+) %", line)
        if m:
            p["diff_ns"], p["diff_pct"], p["se_pct"] = float(m.group(1)), float(m.group(2)), float(m.group(3))
        m = re.match(r"stream rate over ([\d.]+) s: mean ([\d.]+) GB/s", line)
        if m:
            p["stream"] = float(m.group(2))
        m = re.match(r"T\s+(\d+) cpu\s+(\d+) slice\s+\d+ :\s+([\d.]+)\s+([\d.]+) :\s+([\d.]+)\s+([\d.]+) :", line)
        if m:
            p["T"].append({"i": int(m.group(1)), "cpu": int(m.group(2)), "row": (float(m.group(3)) + float(m.group(5))) / 2,
                           "visit": (float(m.group(3)) + float(m.group(4)) + float(m.group(5)) + float(m.group(6))) / 2})
        m = re.match(r"A\s+(\d+) cpu\s+(\d+) : qsrc (0x[0-9a-f]+) in page\s+(\d+) : res (0x[0-9a-f]+) rec (0x[0-9a-f]+) kv (0x[0-9a-f]+) "
                     r"pool (0x[0-9a-f]+) : stack (0x[0-9a-f]+)", line)
        if m:
            p["A"].append({"i": int(m.group(1)), "cpu": int(m.group(2)), "qsrc": int(m.group(3), 16), "qsrc_place": int(m.group(4)),
                           "res": int(m.group(5), 16), "rec": int(m.group(6), 16), "kv": int(m.group(7), 16),
                           "pool": int(m.group(8), 16), "stack": int(m.group(9), 16)})
    if len(p["sides"]) == 2:
        p["visit"] = (p["sides"][0]["visit"] + p["sides"][1]["visit"]) / 2
        p["row"] = (p["sides"][0]["row"] + p["sides"][1]["row"]) / 2
        p["soft"] = (p["sides"][0]["soft"] + p["sides"][1]["soft"]) / 2
    return p


def regions(prog):
    """Sorted address ranges of the arrays of all lab threads of a run in which both sides have one W place."""
    out = []
    w_off = prog["sides"][0]["w"] if prog["sides"] else 0
    for a in prog["A"]:
        s = place(a["pool"] + PAGE, S_OFF)
        q = place(a["pool"] + PAGE + WIN, S_OFF)
        w = place(a["pool"] + PAGE + 2 * WIN, w_off)
        out += [(a["kv"], a["kv"] + AREA, "kv"), (a["qsrc"], a["qsrc"] + PAGE, "qsrc"), (s - SL_SIZE, s, "slot"), (s, s + PAGE, "s"),
                (q, q + PAGE, "q"), (w, w + PAGE, "w"), (a["res"], a["res"] + 5 * PAGE, "res"), (a["rec"], a["rec"] + PAGE, "rec"),
                (a["stack"] - 32768, a["stack"] + 8192, "stack")]
    out.sort()
    return out, [r[0] for r in out]


def classify(reg, starts, addr):
    """Returns (class, line of the K row, place of the K row inside its 4 KiB page)."""
    i = bisect.bisect_right(starts, addr) - 1
    while i >= 0:
        lo, hi, c = reg[i]
        if lo <= addr < hi:
            if c == "kv":
                rel = (addr - lo) % KVB
                if rel < KHALF:
                    return "k", (rel % 256) // 64, (addr % PAGE) // 256
                return "v", 0, 0
            return c, 0, 0
        if addr - lo > AREA:
            break
        i -= 1
    return "other", 0, 0


def read_stat(path):
    """A counter file of perf stat -x, : {tid or None: {event: (count or None, percent of the time counted)}}."""
    out = collections.OrderedDict()
    try:
        lines = open(path, errors="replace").read().split("\n")
    except OSError:
        return out
    for line in lines:
        f = line.strip().split(",")
        if len(f) < 5 or line.startswith("#"):
            continue
        m = re.match(r".*-(\d+)$", f[0])
        if m and len(f) >= 6 and not re.match(r"^[\d.]+$", f[0]):
            tid, val, name, pc = int(m.group(1)), f[1], f[3], f[5]
        else:
            tid, val, name, pc = None, f[0], f[2], f[4]
        try:
            v = float(val)
        except ValueError:
            v = None
        try:
            pcv = float(pc)
        except ValueError:
            pcv = 0.0
        out.setdefault(tid, collections.OrderedDict())[R.norm_event(name)] = (v, pcv)
    return out


def read_log(folder):
    """One entry per run from the log lines of the run script."""
    runs = {}
    for path in sorted(glob.glob(os.path.join(folder, "kvcap-*.log"))):
        for line in open(path, errors="replace"):
            m = re.match(r"\S+ (\S+) qsrc (-?\d+) W (\d+)/(\d+) tool (\S+): program exit (\S+), perf exit (\S+), lab threads (\d+) found "
                         r"([\d.]+) s after the start, perf ended at ([\d.]+) s, program ended at ([\d.]+) s;(.*)", line)
            if m:
                runs[m.group(1)] = {"q": int(m.group(2)), "w1": int(m.group(3)), "w2": int(m.group(4)), "tool": m.group(5), "exit": m.group(6),
                                    "perf_exit": m.group(7), "lab": int(m.group(8)), "t_found": float(m.group(9)), "t_perf": float(m.group(10)),
                                    "t_end": float(m.group(11)), "problems": re.findall(r"PROBLEM: ([^;]*);", m.group(12))}
    return runs


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    folder = argv[0]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    desk = "--desk" in argv
    effect = [int(x) for x in (opt("--effect", "1088") or "").split()]
    out_json = opt("--json")
    log = read_log(folder)
    problems, notes = [], []
    res = {"folder": folder}

    def note_or_problem(text, soft):
        (notes if (soft and desk) else problems).append(text)
    # the trial part is read by kvmini4_cap_trial_check.py, the pair runs (p-...) by kvmini4_pair_report.py
    names = sorted(n for n in log if not n.startswith(("trial-", "p-")))
    if not names:
        print("no run lines in %s/kvcap-*.log" % folder)
        return 1
    prog = {n: read_program(os.path.join(folder, n + ".txt")) for n in names}
    cal = [n for n in names if log[n]["tool"] == "cal" and n.startswith("cal-")]
    qs = sorted({log[n]["q"] for n in names if n.startswith(("t-", "c-", "s-"))}, key=lambda q: (q not in effect, q))
    ws = sorted({log[n]["w1"] for n in names if n.startswith(("c-", "s-"))}, reverse=True)
    if len(ws) != 2 or not qs:
        print("the run list does not hold two W places and a qsrc place: W %s, qsrc %s" % (ws, qs))
        return 1
    # the slow place is the first argument of the stock pair
    pair = {q: "t-q%d-pair" % q for q in qs}
    slow = log[pair[qs[0]]]["w1"] if pair[qs[0]] in log else ws[0]
    fast = [w for w in ws if w != slow][0]
    side_of = {slow: "slow", fast: "fast"}
    nlab = max([prog[n]["threads"] for n in names] or [0])
    print("== 0. Checks")
    print("folder %s; runs in the log: %d; lab threads %d; W places: slow %d, fast %d; qsrc places: %s (the stored effect is at %s)" % (
        folder, len(names), nlab, slow, fast, ", ".join(str(q) for q in qs), ", ".join(str(q) for q in effect)))
    for n in names:
        e, p = log[n], prog[n]
        if e["exit"] != "0":
            problems.append("%s: the program ended with exit code %s" % (n, e["exit"]))
        if p["kind"] != "1 GiB pages":
            note_or_problem("%s: the K and V rows are on '%s', not on 1 GiB pages" % (n, p["kind"]), True)
        if e["tool"] not in ("none", "cal") and (e["lab"] != nlab or e["perf_exit"] != "0"):
            problems.append("%s: %d lab threads found (need %d), perf exit %s" % (n, e["lab"], nlab, e["perf_exit"]))
        for t in e["problems"]:
            if "1 GiB" not in t and "program exit" not in t:
                problems.append("%s: %s" % (n, t))

    # ---- calibration: fp512 and loads per visit
    fpv = []
    print()
    print("calibration runs (perf started a process without stream threads and counted all its threads):")
    for n in cal:
        st = read_stat(os.path.join(folder, n + ".stat")).get(None, {})
        th = prog[n]["threads"]
        if "fp512" not in st or not st["fp512"][0] or not th:
            problems.append("%s: no count of fp512" % n)
            continue
        v = st["fp512"][0] / (th * VISITS_RUN)
        fpv.append(v)
        print("  %-12s W %4d: fp512 per visit %.4f, loads per visit %.1f, instructions per visit %.1f, visit %.1f ns; counted %s %% of the time" % (
            n, log[n]["w1"], v, st.get("all_loads", (0, 0))[0] / (th * VISITS_RUN), st.get("instructions", (0, 0))[0] / (th * VISITS_RUN),
            prog[n].get("visit", float("nan")), "/".join("%.1f" % x[1] for x in st.values())))
    FPV = R.mean(fpv)
    res["fp512_per_visit"] = FPV
    if len(fpv) < 1:
        problems.append("no calibration run: fp512 per visit is not known")
    elif max(fpv) / min(fpv) - 1 > 0.001:
        problems.append("fp512 per visit differs between the calibration runs: %s (limit 0.1 %%)" % ", ".join("%.4f" % v for v in fpv))
    else:
        print("  fp512 per visit used: %.4f (8 x value = %.3f; a whole number is expected, because the visits repeat in groups of 8)" % (FPV, 8 * FPV))

    # ---- table 1: visit times
    print()
    print("== 1. Visit times (the method check)")
    print("stock pair = one process that changes the W place every 1,024 visits (the form of run 11). One place per process =")
    print("both sides of a process have the same W place; the value is the mean visit time of that process.")
    measures = collections.OrderedDict()   # qsrc place -> name -> measure

    def measure(q, name, title, vs, vf, rel, floor, main, es=None, ef=None):
        m = {"title": title, "rel": rel, "floor": floor, "main": main, "slow": vs, "fast": vf}
        m.update(R.judge(vs, vf, rel, floor, es, ef))
        measures.setdefault(q, collections.OrderedDict())[name] = m
        return m
    timing = {}
    for q in qs:
        pp = prog.get(pair[q])
        if pp and pp["diff_pct"] is not None:
            print("qsrc at %4d, stock pair: W %d against %d: %+.1f ns = %+.2f %% (standard error %.2f %%); row loop %+.1f ns, softmax step %+.1f ns; stream %.2f GB/s per thread" % (
                q, pp["sides"][0]["w"], pp["sides"][1]["w"], pp["diff_ns"], pp["diff_pct"], pp["se_pct"],
                pp["sides"][0]["row"] - pp["sides"][1]["row"], pp["sides"][0]["soft"] - pp["sides"][1]["soft"], pp["stream"] or 0))
        else:
            problems.append("qsrc %d: no stock pair run" % q)
        vals = {w: [] for w in (slow, fast)}
        rows_ = {w: [] for w in (slow, fast)}
        for n in names:
            if n.startswith("t-q%d-w" % q) and "visit" in prog[n]:
                vals[log[n]["w1"]].append(prog[n]["visit"])
                rows_[log[n]["w1"]].append(prog[n]["row"])
        m = measure(q, "visit_time", "visit time without perf, one W place per process, ns", vals[slow], vals[fast], TIME_REL, 0.0, False)
        timing[q] = m
        print("qsrc at %4d, one place per process, no perf: slow %s ns, fast %s ns: %+.2f %% (row loop %+.1f ns): %s%s" % (
            q, " ".join("%.1f" % v for v in vals[slow]), " ".join("%.1f" % v for v in vals[fast]), 100 * (m["ratio"] - 1),
            R.mean(rows_[slow]) - R.mean(rows_[fast]), m["word"], ", runs separated" if m["separated"] else ""))
        for kind, label in (("c-", "under the counters"), ("s-", "under the sampling")):
            v = {w: [prog[n]["visit"] for n in names if n.startswith("%sq%d-w%d-" % (kind, q, w)) and "visit" in prog[n]] for w in (slow, fast)}
            if v[slow] and v[fast]:
                print("             %s: slow mean %.1f ns (%d runs, %.1f to %.1f), fast mean %.1f ns (%d runs, %.1f to %.1f): %+.2f %%" % (
                    label, R.mean(v[slow]), len(v[slow]), min(v[slow]), max(v[slow]), R.mean(v[fast]), len(v[fast]), min(v[fast]), max(v[fast]),
                    100 * (R.mean(v[slow]) / R.mean(v[fast]) - 1)))
    res["timing"] = {str(q): timing[q] for q in qs}

    # ---- counters
    stat = {}
    for n in names:
        if not n.startswith("c-"):
            continue
        st = read_stat(os.path.join(folder, n + ".stat"))
        st.pop(None, None)
        stat[n] = st
        if len(st) != nlab:
            problems.append("%s: counter lines of %d threads, need %d" % (n, len(st), nlab))
        for tid, evs in st.items():
            for ev, (v, pc) in evs.items():
                if v is None:
                    problems.append("%s thread %d: %s was not counted" % (n, tid, ev))
                elif pc < 99.9:
                    problems.append("%s thread %d: %s was counted %.1f %% of the time (need 99.9 %%)" % (n, tid, ev, pc))
            cov = (evs.get("fp512", (0, 0))[0] or 0) / (FPV * VISITS_RUN) if FPV == FPV and FPV else float("nan")
            if not (0.5 <= cov <= 1.02):
                problems.append("%s thread %d: the window holds %.0f %% of the work of a run (need 50 to 102 %%)" % (n, tid, 100 * cov))
    cpu_of = {}
    for n in names:
        try:
            for line in open(os.path.join(folder, n + ".tids")):
                f = line.split()
                if len(f) == 2:
                    cpu_of[(n, int(f[0]))] = int(f[1])
        except OSError:
            pass

    def run_value(n, ev, tid=None):
        """Events per 1,000 K-row reads of one run (all lab threads, or one thread)."""
        st = stat.get(n, {})
        num = den = 0.0
        for t, evs in st.items():
            if tid is not None and t != tid:
                continue
            if ev in evs and evs[ev][0] is not None and evs.get("fp512", (None,))[0]:
                num += evs[ev][0]
                den += evs["fp512"][0] / FPV * 1.024
        return num / den if den else float("nan")

    def coverage(n):
        st = stat.get(n, {})
        c = [(evs.get("fp512", (0, 0))[0] or 0) / (FPV * VISITS_RUN) for evs in st.values()]
        return (min(c), max(c)) if c else (float("nan"), float("nan"))
    print()
    print("== 2. Counters of the lab threads, events per 1,000 K-row reads")
    print("value = 1,000 x count / K-row reads of the same window; K-row reads = fp512 / (fp512 per visit) x 1,024.")
    print("One value per run: pass 1, pass 2. cycles and instructions: the 6 runs of the three groups.")
    groups = ("g1", "g2", "g3")
    for q in qs:
        print()
        covs = [coverage(n) for n in stat if n.startswith("c-q%d-" % q)]
        if covs:
            print("qsrc at %d: the windows hold %.0f to %.0f %% of the work of a run (lowest and highest thread of %d runs)" % (
                q, 100 * min(c[0] for c in covs), 100 * max(c[1] for c in covs), len(covs)))
        print("%-16s %-5s %-26s %-26s %10s %10s %9s  %s" % ("event", "group", "slow: one value per run", "fast: one value per run", "slow mean", "fast mean", "slow/fast", "by the rule"))

        def runs_of(w, g):
            return ["c-q%d-w%d-%s-p%d" % (q, w, g, p) for p in (1, 2) if "c-q%d-w%d-%s-p%d" % (q, w, g, p) in stat]
        for ev in ("cycles", "instructions"):
            vs = [run_value(n, ev) for g in groups for n in runs_of(slow, g)]
            vf = [run_value(n, ev) for g in groups for n in runs_of(fast, g)]
            measure(q, "ctr_" + ev, "%s per 1,000 K-row reads (all three groups)" % ev, vs, vf, TIME_REL if ev == "cycles" else 0.10, 0.0, ev == "cycles")
        cyc_ref = measures[q]["ctr_cycles"]["fast_mean"]
        for g in groups:
            evs = []
            for n in runs_of(slow, g) + runs_of(fast, g):
                for evd in stat[n].values():
                    for ev in evd:
                        if ev not in evs and ev not in ("cycles", "instructions", "fp512"):
                            evs.append(ev)
            for ev in evs:
                vs, vf = [run_value(n, ev) for n in runs_of(slow, g)], [run_value(n, ev) for n in runs_of(fast, g)]
                if ev in R.CYCLE_EVENTS:
                    rel, floor = 0.0, TIME_REL * cyc_ref
                else:
                    rel, floor = 0.10, R.COUNT_FLOOR.get(ev, 1.0)
                m = measure(q, "ctr_" + ev, "%s per 1,000 K-row reads" % ev, vs, vf, rel, floor, ev in MAIN_COUNTERS)
                print("%-16s %-5s %-26s %-26s %10.4g %10.4g %9.3f  %s%s" % (ev, g, " ".join("%.5g" % v for v in vs), " ".join("%.5g" % v for v in vf),
                                                                           m["slow_mean"], m["fast_mean"], m["ratio"], m["word"], " (runs separated)" if m["separated"] else ""))
        for ev in ("cycles", "instructions"):
            m = measures[q]["ctr_" + ev]
            print("%-16s %-5s %-26s %-26s %10.4g %10.4g %9.4f  %s%s" % (ev, "all", "%d runs" % len(m["slow"]), "%d runs" % len(m["fast"]), m["slow_mean"], m["fast_mean"],
                                                                       m["ratio"], m["word"], " (runs separated)" if m["separated"] else ""))
        ins_all = [v for v in measures[q]["ctr_instructions"]["slow"] + measures[q]["ctr_instructions"]["fast"] if v == v]
        if ins_all:
            print("instructions per 1,000 K-row reads over the %d counter runs: %.7g to %.7g (spread %.3f %%). Both W places run the same" % (
                len(ins_all), min(ins_all), max(ins_all), 100 * (max(ins_all) / min(ins_all) - 1)))
            print("instructions in a visit. So a spread shows work outside the visits inside a window (set-up, or the wait between two batches).")

    # ---- table 3: per lab thread
    print()
    print("== 3. The same per lab thread: mean of the 2 runs of a side (cycles: of the 6 runs)")
    shown = ("cycles", "l1_miss", "fb_hit", "l2_miss", "l3_miss", "stalls_l1d_miss", "addr_alias")
    res["per_thread"] = {}
    for q in qs:
        print("qsrc at %d: slow value, fast value and slow/fast per event; one line per lab CPU" % q)
        print("%-4s " % "CPU" + " ".join("%-28s" % ev for ev in shown))
        per_cpu = collections.defaultdict(lambda: collections.defaultdict(lambda: {slow: [], fast: []}))
        for n in stat:
            if not n.startswith("c-q%d-" % q):
                continue
            for tid, evs in stat[n].items():
                cpu = cpu_of.get((n, tid), -1)
                for ev in evs:
                    if ev in shown:
                        per_cpu[cpu][ev][log[n]["w1"]].append(run_value(n, ev, tid))
        for cpu in sorted(per_cpu):
            cells = []
            for ev in shown:
                d = per_cpu[cpu].get(ev)
                if not d or not d[slow] or not d[fast]:
                    cells.append("%-28s" % "-")
                    continue
                a, b = R.mean(d[slow]), R.mean(d[fast])
                cells.append("%-28s" % ("%.5g %.5g %.3f" % (a, b, R.per(a, b))))
            print("%-4d " % cpu + " ".join(cells))
        res["per_thread"][str(q)] = {str(c): {ev: {"slow": R.mean(d[slow]), "fast": R.mean(d[fast])} for ev, d in per_cpu[c].items()} for c in per_cpu}

    # ---- the sample lists
    mem, ld = {}, {}
    for n in names:
        tool = log[n]["tool"]
        if tool not in ("mem", "ld") or not n.startswith("s-"):
            continue
        path = os.path.join(folder, n + ".txt.gz")
        if not os.path.exists(path):
            problems.append("%s: no sample list" % n)
            continue
        reg, starts = regions(prog[n])
        tids = {t for (rn, t) in cpu_of if rn == n}
        stats = {}
        if tool == "mem":
            d = {"cls": collections.defaultdict(R.new_mem), "kline": collections.defaultdict(R.new_mem), "all": 0, "other_tid": 0, "no_load": 0}
            with pebs_parse.open_text(path) as fh:
                for s in pebs_parse.samples(fh, stats):
                    if tids and s["tid"] not in tids:
                        d["other_tid"] += 1
                        continue
                    w = s["period"] or 1
                    d["all"] += w
                    if s["op"] != "LOAD" or s["addr"] == 0:
                        d["no_load"] += 1
                        continue
                    c, line, _ = classify(reg, starts, s["addr"])
                    R.add_mem(d["cls"][c], s, w)
                    if c == "k":
                        R.add_mem(d["kline"][line], s, w)
            mem[n] = d
        else:
            d = {"events": {}, "other_tid": 0}
            with pebs_parse.open_text(path) as fh:
                for s in pebs_parse.samples(fh, stats):
                    if tids and s["tid"] not in tids:
                        d["other_tid"] += 1
                        continue
                    e = d["events"].setdefault(R.norm_event(s["event"]), {"n": 0, "cls": collections.Counter(), "periods": collections.Counter()})
                    e["n"] += 1
                    e["periods"][s["period"]] += 1
                    if not s["addr"]:
                        e["cls"]["no_address"] += 1
                        continue
                    e["cls"][classify(reg, starts, s["addr"])[0]] += 1
            d["period"] = {k: (list(v["periods"])[0] if len(v["periods"]) == 1 else None) for k, v in d["events"].items()}
            for k, v in d["period"].items():
                if v is None:
                    problems.append("%s: the event %s has more than one count between two samples" % (n, k))
            ld[n] = d
        stats.pop("bad_examples", None)
        d["stats"] = stats
        if stats.get("samples", 0) < 1000 or stats.get("bad", 0) * 100 >= max(1, stats.get("lines", 0)):
            note_or_problem("%s: %d samples of %d lines, %d lines not understood (need 1,000 samples and less than 1 %% not understood)" % (
                n, stats.get("samples", 0), stats.get("lines", 0), stats.get("bad", 0)), True)

    def side_runs(q, w, tool):
        return sorted(n for n in (mem if tool == "mem" else ld) if n.startswith("s-q%d-w%d-%s-" % (q, w, tool)))

    def pooled(runs, part, key):
        out = R.new_mem()
        for r in runs:
            if key in mem[r][part]:
                R.merge(out, mem[r][part][key], R.MEM_KEYS)
        return out
    print()
    print("== 4. Load samples with latency (list mem), per class of the data address; the runs of a side pooled")
    print(R.LEGEND3)
    for q in qs:
        for c, title in CLASSES.items():
            rows = []
            for w in (slow, fast):
                runs = side_runs(q, w, "mem")
                a = pooled(runs, "cls", c)
                if a["n"]:
                    rows.append("%-30s %s" % ("qsrc %d, W %d (%s), %d runs" % (q, w, side_of[w], len(runs)), R.row3(a, sum(mem[r]["all"] for r in runs))))
            if rows:
                print()
                print("%s" % title)
                print("%-30s %s" % ("", R.HEAD3))
                print("\n".join(rows))
        print()
        print("K-row loads by the cache line of the row, qsrc at %d" % q)
        print("%-30s %s" % ("", R.HEAD3))
        for line in range(4):
            for w in (slow, fast):
                runs = side_runs(q, w, "mem")
                a = pooled(runs, "kline", line)
                if a["n"]:
                    print("%-30s %s" % ("line %d, W %d (%s)" % (line, w, side_of[w]), R.row3(a, sum(mem[r]["all"] for r in runs))))
        # the sample measures of the rule
        def kvals(w, fn):
            return [fn(mem[r]["cls"]["k"]) if mem[r]["cls"].get("k", {}).get("w") else float("nan") for r in side_runs(q, w, "mem")]

        def add(name, title, fn, rel, floor, main, err):
            measure(q, name, title, kvals(slow, fn), kvals(fast, fn), rel, floor, main, kvals(slow, err), kvals(fast, err))

        def share_err(key):
            return lambda a: 100.0 * math.sqrt(max(a[key], 1)) / a["n"]

        def lat_err(sum_key, sq_key, w_key):
            return lambda a: math.sqrt(max(a[sq_key] / a[w_key] - (a[sum_key] / a[w_key]) ** 2, 0.0) / a["n"]) if a[w_key] else 0.0
        has_ins = any(mem[r]["cls"].get("k", {}).get("lat_n", 0) for w in (slow, fast) for r in side_runs(q, w, "mem"))
        add("k_not_l1", "K-row loads whose data did not come from L1, percent", lambda a: R.pct(a["w"] - a["L1"], a["w"]), 0.10, R.SHARE_FLOOR, True, share_err("c_notl1"))
        add("k_beyond_lfb", "K-row loads whose data came from L2, L3 or memory, percent", lambda a: R.pct(a["L2"] + a["L3"] + a["RAM"], a["w"]), 0.10,
            R.SHARE_FLOOR, True, share_err("c_beyond"))
        add("k_stlb_miss", "K-row loads that missed the second-level TLB, percent", lambda a: R.pct(a["tlb_miss"], a["w"]), 0.10, 0.025, False, share_err("c_tlb_miss"))
        add("k_blocked", "K-row loads that an earlier store blocked, percent", lambda a: R.pct(a["blk_data"] + a["blk_addr"], a["w"]), 0.10, 0.025, False, share_err("c_blk"))
        add("k_cache_lat", "mean cache latency of a K-row load, cycles", lambda a: R.per(a["lat"], a["w"]), 0.05, 0.25, True, lat_err("lat", "lat2", "w"))
        add("k_instr_lat", "mean instruction latency of a K-row load, cycles", lambda a: R.per(a["inslat"], a["lat_n"]), 0.05, 0.25, has_ins,
            lat_err("inslat", "inslat2", "lat_n"))
        nk = {w: sum(mem[r]["cls"].get("k", {}).get("n", 0) for r in side_runs(q, w, "mem")) for w in (slow, fast)}
        for w in (slow, fast):
            if nk[w] < 10000:
                note_or_problem("qsrc %d, W %d: the mem lists hold %d K-row loads (need 10,000)" % (q, w, nk[w]), True)

    print()
    print("== 5. Precise samples (list ld): events per 1,000 loads of the class")
    print("loads of a class (est.) = all-loads samples x their count between two samples. L1mis = loads that missed L1.")
    print("DTLBmis = loads that missed the first-level TLB and hit the second.")
    print("%-26s %-6s %14s %10s %10s %12s %12s" % ("run", "class", "loads (est.)", "L1mis smp", "DTLB smp", "L1mis/1000", "DTLBmis/1000"))

    def rate(n, ev, c):
        d = ld[n]
        a = d["events"].get("all_loads")
        e = d["events"].get(ev)
        pa, pe = d["period"].get("all_loads") or 0, d["period"].get(ev) or 0
        na = a["cls"].get(c, 0) if a else 0
        ne = e["cls"].get(c, 0) if e else 0
        base = na * pa
        if not base:
            return float("nan"), 0.0, ne, base
        v = 1000.0 * ne * pe / base
        return v, math.sqrt((1000.0 * pe * math.sqrt(max(ne, 1)) / base) ** 2 + v * v / max(na, 1)), ne, base
    for q in qs:
        pv = {ev: {slow: ([], []), fast: ([], [])} for ev in ("l1_miss", "stlb_hit_loads")}
        for w in (slow, fast):
            for n in side_runs(q, w, "ld"):
                for c in CLASSES:
                    v1, e1, n1, base = rate(n, "l1_miss", c)
                    v2, e2, n2, _ = rate(n, "stlb_hit_loads", c)
                    if c == "k":
                        pv["l1_miss"][w][0].append(v1)
                        pv["l1_miss"][w][1].append(e1)
                        pv["stlb_hit_loads"][w][0].append(v2)
                        pv["stlb_hit_loads"][w][1].append(e2)
                    if base:
                        print("%-26s %-6s %14.0f %10d %10d %12.3f %12.4f" % (n, c, base, n1, n2, v1, v2))
        measure(q, "k_l1_miss_precise", "K-row loads that missed L1 (precise samples), per 1,000 K-row loads", pv["l1_miss"][slow][0], pv["l1_miss"][fast][0],
                0.10, 10 * R.SHARE_FLOOR, True, pv["l1_miss"][slow][1], pv["l1_miss"][fast][1])
        measure(q, "k_dtlb_miss_precise", "K-row loads that missed the DTLB and hit the STLB (precise samples), per 1,000 K-row loads",
                pv["stlb_hit_loads"][slow][0], pv["stlb_hit_loads"][fast][0], 0.10, 0.25, True, pv["stlb_hit_loads"][slow][1], pv["stlb_hit_loads"][fast][1])

    # ---- table 6: the rule
    print()
    print("== 6. The measures by the rule (record intel-capture.md, sections 4.2 and 14.4)")
    print("yardstick = the larger of the relative part and the floor of the measure. 3 x error = 3 counting errors of the")
    print("difference (est.; a measure without sampling has none). no difference: the difference is below the yardstick, and")
    print("3 errors are not above the yardstick. not resolved: the difference is below 3 errors. differs: the difference")
    print("is at least the yardstick and 3 errors, and the runs of the two sides do not overlap. not decided: the rest.")
    res["verdict"] = {}
    for q in qs:
        print()
        print("qsrc at %d" % q)
        print("%-4s %-72s %-22s %-22s %9s %9s %7s %9s %9s  %s" % ("main", "measure", "slow runs", "fast runs", "slow", "fast", "ratio", "yardstick", "3 x error", "by the rule"))
        ms = measures.get(q, {})
        for name, m in ms.items():
            print("%-4s %-72s %-22s %-22s %9.4g %9.4g %7.3f %9.3g %9.3g  %s%s" % (
                "yes" if m["main"] else "", m["title"][:72], " ".join("%.4g" % v for v in m["slow"][:4]), " ".join("%.4g" % v for v in m["fast"][:4]),
                m["slow_mean"], m["fast_mean"], m["ratio"], m["yardstick"], 3 * m["error"], m["word"], ", runs separated" if m["separated"] else ""))
        main_names = [n for n, m in ms.items() if m["main"]]
        words = {n: m["word"] for n, m in ms.items()}
        higher = [n for n in main_names if words[n] == "differs, slow higher"]
        lower = [n for n in main_names if words[n] == "differs, slow lower"]
        lacking = [n for n in main_names if words[n] == "Insufficient data"]
        open_ = [n for n in main_names if words[n] != "no difference"]
        tword = timing[q]["word"] if q in timing else "Insufficient data"
        if problems:
            verdict = "NO VERDICT: the checks report problems (see below)"
        elif q in effect and tword != "differs, slow higher":
            verdict = "NO VERDICT: the comparison between processes does not show the timing effect at this qsrc place (visit time: %s, %+.2f %%)" % (
                tword, 100 * (timing[q]["ratio"] - 1))
        elif lacking:
            verdict = "Insufficient data for: %s" % ", ".join(lacking)
        elif higher or lower:
            verdict = "The Intel CPU SHOWS a difference between the slow and the fast W place in: %s" % ", ".join(
                "%s (slow %.4g, fast %.4g, %s)" % (n, ms[n]["slow_mean"], ms[n]["fast_mean"], words[n].replace("differs, ", "")) for n in higher + lower)
            rest = [n for n in open_ if n not in higher + lower]
            if rest:
                verdict += ". Not 'no difference' and not 'differs': %s" % ", ".join("%s (%s)" % (n, words[n]) for n in rest)
        elif not open_:
            verdict = "The Intel CPU shows NO difference between the slow and the fast W place in any of the %d main measures" % len(main_names)
        else:
            verdict = "NOT DECIDED: these main measures are not 'no difference': %s" % ", ".join("%s (%s)" % (n, words[n]) for n in open_)
        print("VERDICT for qsrc at %d (visit time between processes: %s, %+.2f %%): %s" % (q, tword, 100 * (timing[q]["ratio"] - 1) if q in timing else float("nan"), verdict))
        res["verdict"][str(q)] = verdict
    print()
    if notes:
        print("NOTES (desk mode): %d" % len(notes))
        for p in notes[:12]:
            print("  %s" % p)
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems[:60]:
            print("  %s" % p)
    else:
        print("PROBLEMS: none")
    res.update(problems=problems, notes=notes, measures={str(q): m for q, m in measures.items()},
               mem={n: {"cls": d["cls"], "kline": d["kline"], "all": d["all"], "other_tid": d["other_tid"], "stats": d["stats"]} for n, d in mem.items()},
               ld={n: {"events": d["events"], "period": d["period"], "other_tid": d["other_tid"], "stats": d["stats"]} for n, d in ld.items()},
               runs=log, programs={n: {k: v for k, v in p.items() if k != "A"} for n, p in prog.items()})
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
