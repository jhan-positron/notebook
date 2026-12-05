#!/usr/bin/env python3
"""Read-out of the load samples of mem-kv-intel.sh: kvhello on an Intel CPU (part B of ../intel-capture.md).

Words used here
  kvhello   the small test program of this folder that imitates the attention kernel of tron (tron = the
            inference program under test).
  kv block  32 KiB of the large buffer: 64 K rows of 256 bytes, then 64 V rows of 256 bytes.
  K-row load  a load whose data address lies in the K half of a kv block (first 16 KiB of every 32 KiB).
  offset    the start of the work arrays S, Q and W modulo 4096 (option -s of kvhello).
  PEBS      precise event-based sampling of Intel CPUs: for a sampled load the CPU stores the instruction
            address, the data address, the source of the data and latencies in clock cycles.
  list mem  load samples with latency (event mem-loads): weight = cache latency, ins_lat = instruction latency.
  list ld   precise samples: all retired loads, loads that missed L1, loads that missed the first-level data TLB
            and hit the second level. Each event has a fixed count between two samples.
  L1, L2, L3  the first-level, second-level and third-level cache. LFB = the fill buffer. TLB = the table of the
            CPU that translates addresses. DTLB = its first level, STLB = its second level.

Input per capture: BASE.mem.txt and BASE.ld.txt (the program output of the two runs: it gives the address range of
the kv blocks and the CPUs of the threads), BASE.mem.txt.gz and BASE.ld.txt.gz (the sample lists).
The script keeps the samples on the CPUs of the kvhello threads and sorts every load by its data address.

Tables: 0 checks, 1 the loads per class from list mem (as table 3 of icap_readout.py), 2 the K-row loads by their
place (row inside the 4 KiB page, cache line of the row, block of 16 rows inside the visit), 3 the precise events
per 1,000 K-row loads, 4 the measures by the rule of the record (the same rule as icap_readout.py).

usage: mem_kv_intel_report.py --slow BASE[,BASE...] --fast BASE[,BASE...] [--json OUT]
  BASE = the path of one capture without its kind, for example <results>/hello-cap/mem-m1a-L1-o512
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "icap"))
sys.path.insert(0, HERE)
import icap_readout as R  # noqa: E402
import pebs_parse  # noqa: E402
from perf_kv_intel_report import read_program  # noqa: E402

KV = 32768
KHALF = 16384
CLASSES = collections.OrderedDict((("k", "K-row loads"), ("v", "V-row loads"), ("other", "other loads (the arrays S, Q, W, the stack)")))


def place(prog, addr):
    """Returns (class, row place inside the 4 KiB page, cache line of the row, block of 16 rows) of a data address."""
    if prog["lo"] is not None and prog["lo"] + prog["kvoff"] <= addr < prog["hi"]:
        rel = (addr - prog["lo"] - prog["kvoff"]) % KV
        if rel < KHALF:
            return "k", (addr % 4096) // 256, (rel % 256) // 64, (rel // 256) // 16
        return "v", 0, 0, 0
    return "other", 0, 0, 0


def read_mem(base):
    prog = read_program(base + ".mem.txt")
    cpus = set(prog["cpus"])
    out = {"prog": prog, "tot": collections.Counter(), "cls": collections.defaultdict(R.new_mem), "krow": collections.defaultdict(R.new_mem),
           "kline": collections.defaultdict(R.new_mem), "kblock": collections.defaultdict(R.new_mem), "stats": {}}
    with pebs_parse.open_text(base + ".mem.txt.gz") as fh:
        for s in pebs_parse.samples(fh, out["stats"]):
            w = s["period"] or 1
            out["tot"]["all_n"] += 1
            if s["cpu"] not in cpus:
                out["tot"]["other_cpu"] += 1
                continue
            out["tot"]["all"] += w
            if s["op"] != "LOAD" or s["addr"] == 0:
                out["tot"]["no_load"] += 1
                continue
            c, row, line, blk = place(prog, s["addr"])
            R.add_mem(out["cls"][c], s, w)
            if c == "k":
                R.add_mem(out["krow"][row], s, w)
                R.add_mem(out["kline"][line], s, w)
                R.add_mem(out["kblock"][blk], s, w)
    out["stats"].pop("bad_examples", None)
    return out


def read_ld(base):
    prog = read_program(base + ".ld.txt")
    cpus = set(prog["cpus"])
    ev = {}
    stats = {}
    other_cpu = 0
    with pebs_parse.open_text(base + ".ld.txt.gz") as fh:
        for s in pebs_parse.samples(fh, stats):
            if s["cpu"] not in cpus:
                other_cpu += 1
                continue
            e = ev.setdefault(R.norm_event(s["event"]), {"n": 0, "cls": collections.Counter(), "krow": collections.Counter(),
                                                         "kline": collections.Counter(), "periods": collections.Counter()})
            e["n"] += 1
            e["periods"][s["period"]] += 1
            if not s["addr"]:
                e["cls"]["no_address"] += 1
                continue
            c, row, line, _ = place(prog, s["addr"])
            e["cls"][c] += 1
            if c == "k":
                e["krow"][row] += 1
                e["kline"][line] += 1
    stats.pop("bad_examples", None)
    period = {k: (list(v["periods"])[0] if len(v["periods"]) == 1 else None) for k, v in ev.items()}
    return {"prog": prog, "events": ev, "period": period, "stats": stats, "other_cpu": other_cpu}


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    sides = collections.OrderedDict((("slow", [b for b in (opt("--slow") or "").split(",") if b]),
                                     ("fast", [b for b in (opt("--fast") or "").split(",") if b])))
    if not sides["slow"] or not sides["fast"]:
        print(__doc__)
        return 2
    out_json = opt("--json")
    R.load_event_titles()
    order = [b for bs in sides.values() for b in bs]
    side_of = {b: s for s, bs in sides.items() for b in bs}
    label = {b: os.path.basename(b) for b in order}
    mem, ld, problems = {}, {}, []

    # ---- table 0
    print("== 0. Checks of the captures")
    for b in order:
        probs = []
        for kind, reader, store in (("mem", read_mem, mem), ("ld", read_ld, ld)):
            if not (os.path.exists("%s.%s.txt" % (b, kind)) and os.path.exists("%s.%s.txt.gz" % (b, kind))):
                probs.append("%s: the program output or the sample list is missing" % kind)
                continue
            store[b] = d = reader(b)
            p, st = d["prog"], d["stats"]
            if p["lo"] is None or not p["cpus"]:
                probs.append("%s: the program output has no address range of the kv blocks or no thread line" % kind)
            if not p["visits"]:
                probs.append("%s: the program output has no R line" % kind)
            if st.get("bad", 0) * 100 >= max(1, st.get("lines", 0)):
                probs.append("%s: %d of %d lines of the list were not understood" % (kind, st.get("bad", 0), st.get("lines", 0)))
        print("capture %s (%s side)" % (label[b], side_of[b]))
        if b in mem:
            d = mem[b]
            nk = d["cls"]["k"]["n"] if "k" in d["cls"] else 0
            print("   list mem: %d samples, %d of them on other CPUs than the %d CPUs of the threads; K-row loads %d; visit time %.1f ns (%s)" % (
                d["tot"]["all_n"], d["tot"]["other_cpu"], len(d["prog"]["cpus"]), nk, d["prog"]["visit_ns"], (d["prog"]["head"] or "")[:90]))
            if nk < 10000:
                probs.append("mem: %d K-row loads (the rule needs 10,000)" % nk)
        if b in ld:
            d = ld[b]
            print("   list ld: visit time %.1f ns; samples on other CPUs %d" % (d["prog"]["visit_ns"], d["other_cpu"]))
            for e in R.LD_EVENTS:
                x = d["events"].get(e)
                if not x:
                    probs.append("ld: no sample of event %s" % e)
                    continue
                print("      event %-15s %7d samples (K-row loads %d); count between two samples: %s" % (
                    e, x["n"], x["cls"].get("k", 0), ", ".join("%s (%d samples)" % kv for kv in sorted(x["periods"].items(), key=lambda kv: -kv[1])[:3])))
                if not d["period"].get(e):
                    probs.append("ld: the samples of event %s do not have one count between two samples" % e)
        for p in probs:
            print("   PROBLEM %s" % p)
            problems.append("%s: %s" % (label[b], p))

    def pooled(runs, part, key):
        out = R.new_mem()
        for r in runs:
            if r in mem and key in mem[r][part]:
                R.merge(out, mem[r][part][key], R.MEM_KEYS)
        return out

    def total_w(runs):
        return sum(mem[r]["tot"]["all"] for r in runs if r in mem)

    # ---- table 1
    print()
    print("== 1. Load samples with latency (list mem), per class of data address")
    print(R.LEGEND3.replace("load samples at the instructions of the class", "load samples of the class"))
    for c, title in CLASSES.items():
        print()
        print(title)
        print("%-34s %s" % ("", R.HEAD3))
        for b in order:
            if b in mem and c in mem[b]["cls"]:
                print("%-34s %s" % ("%s %s" % (side_of[b], label[b]), R.row3(mem[b]["cls"][c], mem[b]["tot"]["all"])))
        for side, runs in sides.items():
            a = pooled(runs, "cls", c)
            if a["n"]:
                print("%-34s %s" % ("%s side, captures pooled" % side, R.row3(a, total_w(runs))))

    def ld_events(runs, ev, part, key):
        tot = 0
        for r in runs:
            x = ld.get(r, {}).get("events", {}).get(ev)
            period = ld.get(r, {}).get("period", {}).get(ev)
            if x and period:
                tot += x[part].get(key, 0) * period
        return tot

    def ld_samples(run, ev, part, key):
        x = ld.get(run, {}).get("events", {}).get(ev)
        return x[part].get(key, 0) if x else 0

    # ---- table 2
    for part, title, keys, with_ld in (("krow", "the place of the K row inside its 4 KiB page (0 = first 256 bytes)", range(16), True),
                                       ("kline", "the cache line of the K row", range(4), True),
                                       ("kblock", "the block of 16 rows inside the visit (0 = rows 0 to 15)", range(4), False)):
        print()
        print("== 2. K-row loads by %s, captures of a side pooled" % title)
        if with_ld:
            print("last two columns: list ld, events per 1,000 K-row loads of the same place (L1 misses, first-level TLB misses)")
        print("%-16s %s%s" % ("", R.HEAD3, " | %9s %9s" % ("L1mis/k", "DTLBmis/k") if with_ld else ""))
        for key in keys:
            for side, runs in sides.items():
                a = pooled(runs, part, key)
                if not a["n"]:
                    continue
                tail = ""
                if with_ld:
                    base = ld_events(runs, "all_loads", part, key)
                    tail = " | %9.3f %9.4f" % (1000.0 * R.per(ld_events(runs, "l1_miss", part, key), base),
                                               1000.0 * R.per(ld_events(runs, "stlb_hit_loads", part, key), base))
                print("%-16s %s%s" % ("%s place %2d" % (side, key), R.row3(a, total_w(runs)), tail))

    # ---- table 3
    def rate(run, ev, c):
        base = ld_events([run], "all_loads", "cls", c)
        n_a, n_e = ld_samples(run, "all_loads", "cls", c), ld_samples(run, ev, "cls", c)
        p_e = ld.get(run, {}).get("period", {}).get(ev) or 0
        if not base:
            return float("nan"), 0.0, n_e, base
        v = 1000.0 * n_e * p_e / base
        return v, math.sqrt((1000.0 * p_e * math.sqrt(max(n_e, 1)) / base) ** 2 + v * v / max(n_a, 1)), n_e, base
    print()
    print("== 3. Precise samples (list ld): events per 1,000 loads of the class")
    print("loads of a class (est.) = all-loads samples at its addresses x their count between two samples.")
    print("%-34s %-5s %14s %10s %10s %12s %12s" % ("capture", "class", "loads (est.)", "L1mis smp", "DTLB smp", "L1mis/1000", "DTLBmis/1000"))
    pv = {"l1_miss": ({}, {}), "stlb_hit_loads": ({}, {})}
    for b in order:
        if b not in ld:
            continue
        for c in CLASSES:
            v1, e1, n1, base = rate(b, "l1_miss", c)
            v2, e2, n2, _ = rate(b, "stlb_hit_loads", c)
            if c == "k":
                pv["l1_miss"][0][b], pv["l1_miss"][1][b] = v1, e1
                pv["stlb_hit_loads"][0][b], pv["stlb_hit_loads"][1][b] = v2, e2
            print("%-34s %-5s %14.0f %10d %10d %12.3f %12.4f" % ("%s %s" % (side_of[b], label[b]), c, base, n1, n2, v1, v2))

    # ---- table 4: the rule
    measures = collections.OrderedDict()

    def measure(name, title, values, rel, floor, main, errors):
        m = {"title": title, "rel": rel, "floor": floor, "main": main,
             "slow": [values.get(r, float("nan")) for r in sides["slow"]], "fast": [values.get(r, float("nan")) for r in sides["fast"]]}
        es, ef = [errors.get(r, 0.0) for r in sides["slow"]], [errors.get(r, 0.0) for r in sides["fast"]]
        m.update(R.judge(m["slow"], m["fast"], rel, floor, es, ef))
        measures[name] = m

    def kval(fn):
        return {r: fn(mem[r]["cls"]["k"]) for r in order if r in mem and "k" in mem[r]["cls"] and mem[r]["cls"]["k"]["w"]}

    def share_err(key):
        return kval(lambda a: 100.0 * math.sqrt(max(a[key], 1)) / a["n"])

    def lat_err(sum_key, sq_key, w_key):
        def fn(a):
            w = a[w_key]
            return math.sqrt(max(a[sq_key] / w - (a[sum_key] / w) ** 2, 0.0) / a["n"]) if w else 0.0
        return kval(fn)
    measure("k_not_l1", "K-row loads whose data did not come from L1, percent", kval(lambda a: R.pct(a["w"] - a["L1"], a["w"])),
            0.10, R.SHARE_FLOOR, True, share_err("c_notl1"))
    measure("k_beyond_lfb", "K-row loads whose data came from L2, L3 or memory, percent", kval(lambda a: R.pct(a["L2"] + a["L3"] + a["RAM"], a["w"])),
            0.10, R.SHARE_FLOOR, True, share_err("c_beyond"))
    measure("k_stlb_miss", "K-row loads that missed the second-level TLB, percent", kval(lambda a: R.pct(a["tlb_miss"], a["w"])),
            0.10, 0.025, False, share_err("c_tlb_miss"))
    measure("k_blocked", "K-row loads that an earlier store blocked, percent", kval(lambda a: R.pct(a["blk_data"] + a["blk_addr"], a["w"])),
            0.10, 0.025, False, share_err("c_blk"))
    measure("k_cache_lat", "mean cache latency of a K-row load, cycles", kval(lambda a: R.per(a["lat"], a["w"])), 0.05, 0.25, True,
            lat_err("lat", "lat2", "w"))
    # When no list holds an instruction latency (perf printed no field ins_lat), the measure is not a main measure.
    has_ins = any(mem[r]["cls"].get("k", {}).get("lat_n", 0) for r in mem)
    if mem and not has_ins:
        print("note: no list holds an instruction latency (perf printed no field ins_lat). The measure k_instr_lat is not a main measure in this read-out.")
    measure("k_instr_lat", "mean instruction latency of a K-row load, cycles", kval(lambda a: R.per(a["inslat"], a["lat_n"])), 0.05, 0.25, has_ins,
            lat_err("inslat", "inslat2", "lat_n"))
    measure("k_l1_miss_precise", "K-row loads that missed L1, per 1,000 K-row loads", pv["l1_miss"][0], 0.10, 10 * R.SHARE_FLOOR, True, pv["l1_miss"][1])
    measure("k_dtlb_miss_precise", "K-row loads that missed the first-level TLB, per 1,000 K-row loads", pv["stlb_hit_loads"][0], 0.10, 0.25, True,
            pv["stlb_hit_loads"][1])
    vt = {}
    for b in order:
        v = [d[b]["prog"]["visit_ns"] for d in (mem, ld) if b in d]
        if v:
            vt[b] = R.mean(v)
    measure("visit_ns", "visit time under sampling, ns (mean of the two runs of a capture)", vt, 0.01, 0.0, False, {})
    print()
    print("== 4. The measures by the rule (the rule and its words: table 6 of icap_readout.py)")
    print("%-4s %-66s %-20s %-20s %9s %9s %7s %9s %9s  %s" % ("main", "measure", "slow captures", "fast captures", "slow", "fast", "ratio", "yardstick", "3 x error", "by the rule"))
    for name, m in measures.items():
        print("%-4s %-66s %-20s %-20s %9.4g %9.4g %7.3f %9.3g %9.3g  %s%s" % (
            "yes" if m["main"] else "", m["title"][:66], " ".join("%.4g" % v for v in m["slow"]), " ".join("%.4g" % v for v in m["fast"]),
            m["slow_mean"], m["fast_mean"], m["ratio"], m["yardstick"], 3 * m["error"], m["word"], ", captures separated" if m["separated"] else ""))
    main_names = [n for n, m in measures.items() if m["main"]]
    higher = [n for n in main_names if measures[n]["word"] == "differs, slow higher"]
    lacking = [n for n in main_names if measures[n]["word"] == "Insufficient data"]
    open_ = [n for n in main_names if measures[n]["word"] != "no difference"]
    if problems:
        verdict = "NO VERDICT: the checks report problems (see below)"
    elif lacking:
        verdict = "Insufficient data for: %s" % ", ".join(lacking)
    elif higher:
        verdict = "kvhello on the Intel CPU SHOWS a difference, higher at the slow offset, in: %s" % ", ".join(
            "%s (slow %.4g, fast %.4g)" % (n, measures[n]["slow_mean"], measures[n]["fast_mean"]) for n in higher)
    elif not open_:
        verdict = "kvhello on the Intel CPU shows NO difference between the two offsets in any of the %d main measures" % len(main_names)
    else:
        verdict = "NOT DECIDED: these main measures are not 'no difference': %s" % ", ".join("%s (%s)" % (n, measures[n]["word"]) for n in open_)
    print()
    print("VERDICT: %s" % verdict)
    print()
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems:
            print("  %s" % p)
    else:
        print("PROBLEMS: none")
    if out_json:
        def clean(o):
            if isinstance(o, dict):
                return {str(k): clean(v) for k, v in o.items()}
            if isinstance(o, (list, tuple)):
                return [clean(v) for v in o]
            if isinstance(o, float) and o != o:
                return None
            return o
        res = {"sides": sides, "measures": measures, "verdict": verdict, "problems": problems,
               "mem": {label[b]: {"tot": mem[b]["tot"], "cls": mem[b]["cls"], "krow": mem[b]["krow"], "kline": mem[b]["kline"],
                                  "kblock": mem[b]["kblock"], "stats": mem[b]["stats"], "visit_ns": mem[b]["prog"]["visit_ns"]} for b in mem},
               "ld": {label[b]: {"events": ld[b]["events"], "period": ld[b]["period"], "stats": ld[b]["stats"],
                                 "visit_ns": ld[b]["prog"]["visit_ns"]} for b in ld}}
        json.dump(clean(res), open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
