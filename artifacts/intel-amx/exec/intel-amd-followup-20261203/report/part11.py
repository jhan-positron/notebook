#!/usr/bin/env python3
"""Update 11 of the report: the capture on the Intel CPU (item 4 of jhan's prompt: "And do the same capture on
Intel, and we do not see it"). The session muse-glimmer-e4 ran it on delphi-3b35 on 2026-12-04 and wrote the
read-outs. This module only reads them: the registry keys icap_tron (part A, tron build E), icap_tron_txt,
intel_capture_record (the capture record intel-capture.md), and the optional keys icap_hello_c4, icap_hello_c3,
icap_hello_m4, icap_hello_m3 (kvhello), icap_load, icap_load_txt, icap_pair, icap_pair_txt, icap_pair_posthoc and
icap_pair_posthoc_txt (the C program under the copy load).

A measure of a read-out is a dict {title, unit, main, slow: [one value per run], fast: [...], slow_mean,
fast_mean, ratio, yardstick, error, word}. The words come from the rule of the capture record, section 4.2:
"no difference", "not resolved", "differs, slow higher", "differs, slow lower", "not decided",
"Insufficient data"."""
import hashlib
import math
import re
import time

NOWRAP = '<span style="white-space:nowrap">%s</span>'
# The words of the rule of the capture record, as the page writes them.
WORD = {"no difference": "no difference", "not resolved": "not resolved", "not decided": "not decided",
        "differs, slow higher": "differs, higher at the slow offset", "differs, slow lower": "differs, lower at the slow offset",
        "Insufficient data": "Insufficient data"}
# Part 1 names these four measures of part A. Key of the read-out, short name, format of a value.
KEY4 = (("ctr_cycles_w123", "cycles", "%.0f"), ("k_not_l1", "notl1", "%.2f %%"), ("k_dtlb_miss_precise", "dtlb", "%.4f"), ("k_cache_lat", "lat", "%.2f cycles"))

# Plain names of measures outside the main ones (capture record, section 2.3, table of the events).
PLAIN = {"ctr_addr_alias": "reads that an earlier store with the same low 12 address bits blocked (counter <code>LD_BLOCKS.ADDRESS_ALIAS</code>)",
         "ctr_store_fwd_blk": "reads that could not take their data from an earlier store (counter <code>LD_BLOCKS.STORE_FORWARD</code>)",
         "k_blocked": "sampled K-row reads that an earlier store blocked"}
# Plain titles of the 12 main measures (capture record, sections 2.3 and 4.3). A key that is not here keeps the title of the read-out.
TITLE = {
    "ctr_cycles_w123": "Clock cycles of the worker threads, three counter windows together",
    "ctr_l1_miss": "Reads that found their line neither in the first-level cache nor in a fill buffer (counter <code>MEM_LOAD_RETIRED.L1_MISS</code>)",
    "ctr_l2_miss": "Reads that missed the second-level cache (counter <code>MEM_LOAD_RETIRED.L2_MISS</code>)",
    "ctr_l3_miss": "Reads that missed the third-level cache (counter <code>MEM_LOAD_RETIRED.L3_MISS</code>)",
    "ctr_stlb_hit": "Reads that missed the first-level TLB and hit the second level (counter <code>DTLB_LOAD_MISSES.STLB_HIT</code>)",
    "ctr_walk_done": "Reads that needed a page walk (counter <code>DTLB_LOAD_MISSES.WALK_COMPLETED</code>)",
    "k_not_l1": "Sampled K-row reads whose data did not come from the first-level cache",
    "k_beyond_lfb": "Sampled K-row reads whose data came from the second-level cache, the third-level cache or memory",
    "k_cache_lat": "Mean cache latency of a sampled K-row read",
    "k_instr_lat": "Mean instruction latency of a sampled K-row read",
    "k_l1_miss_precise": "K-row reads that the event <code>MEM_LOAD_RETIRED.L1_MISS</code> counted (precise samples)",
    "k_dtlb_miss_precise": "K-row reads that missed the first-level TLB and hit the second level (precise samples)",
}
# Two units of the read-outs differ by a factor of 4. A K row holds 4 cache lines, so the loop reads it with 4 loads.
# The counters are "per 1,000 K-row reads" in the read-outs (1 K-row read = 4 loads = one K row read once). The samples
# are single loads. This page says "K-row read" for a single load in all its sections. So it names the unit of the
# counters "K rows read (4 loads each)" and the unit of the samples "K-row reads (single loads)".
PER_READ = "for each 1,000 K rows read (4 loads each)"
PER_LOAD = "for each 1,000 K-row reads (single loads)"
PCT_LOADS = "% of the sampled K-row reads (single loads)"
UNIT = {"per 1,000 K-row reads": PER_READ, "per 1,000 K-row loads": PER_LOAD, "% of the K-row loads": PCT_LOADS}
# Short names of the six main counter measures of the tron capture, for a sentence.
SHORT = {"ctr_cycles_w123": "the clock cycles", "ctr_l1_miss": "the first-level cache misses", "ctr_l2_miss": "the second-level cache misses",
         "ctr_l3_miss": "the third-level cache misses", "ctr_stlb_hit": "the first-level TLB misses", "ctr_walk_done": "the page walks"}
# The other parts of the capture: registry key, what ran. The page quotes their verdict lines word for word.
OTHER_PARTS = (("icap_hello_c4", "Level 4, counters, W at offset 64 against 1,088"),
               ("icap_hello_c3", "Level 3, counters, W at offset 3,008 against 1,600"),
               ("icap_hello_m4", "Level 4, load samples, W at offset 64 against 1,088"),
               ("icap_hello_m3", "Level 3, load samples, W at offset 3,008 against 1,600"))

# ---- The capture of the C program under the copy load (registry keys icap_load, icap_pair, icap_pair_posthoc). ----
# The two places of the query row source: key of the read-out, text of the page.
LOAD_Q = (("1088", "1,088"), ("2816", "2,816"))
# Measures that the sentences of the page name: key of the read-out, short name of the number, format of a value.
LOAD_KEYS = (("ctr_cycles", "cyc", lambda v: "{:,.0f}".format(v)), ("ctr_stalls_l1d_miss", "stall", lambda v: "{:,.0f}".format(v)),
             ("k_not_l1", "notl1", lambda v: "%.2f %%" % v), ("k_cache_lat", "lat", lambda v: "%.1f" % v), ("ctr_addr_alias", "alias", lambda v: "%.2f" % v),
             ("ctr_fb_hit", "fb", lambda v: "%.1f" % v), ("ctr_l1_miss", "l1m", lambda v: "%.1f" % v))
# The TLB measures of that read-out (counters and samples).
LOAD_TLB = ("ctr_stlb_hit", "ctr_walk_done", "ctr_walk_active", "k_stlb_miss", "k_dtlb_miss_precise")
# The fixed sentences of the page on this capture were checked against these read-outs (registry key: first 16 digits of the sha256).
LOAD_SHA = {"icap_load": "46207d861c7a8e26", "icap_load_txt": "466a560ead569acd", "icap_pair": "c7a7da76977f473b", "icap_pair_txt": "bc8e839faa70f31c",
            "icap_pair_posthoc": "8612a3fc714c802b", "icap_pair_posthoc_txt": "acacc75f9b4533ea"}
# Plain title and unit of every measure of that read-out (capture record, sections 2.3 and 14.4).
LOAD_TITLE = {
    "visit_time": ("Visit time without the capture tool, one W place for each process", "ns"),
    "ctr_cycles": ("Clock cycles of the lab threads", PER_READ),
    "ctr_instructions": ("Instructions of the lab threads", PER_READ),
    "ctr_l1_hit": ("Reads that hit the first-level cache (counter <code>MEM_LOAD_RETIRED.L1_HIT</code>)", PER_READ),
    "ctr_l1_miss": ("Reads that found their line neither in the first-level cache nor in a fill buffer (counter <code>MEM_LOAD_RETIRED.L1_MISS</code>)", PER_READ),
    "ctr_fb_hit": ("Reads that missed the first-level cache and found their line in a fill buffer (counter <code>MEM_LOAD_RETIRED.FB_HIT</code>)", PER_READ),
    "ctr_l2_miss": ("Reads that missed the second-level cache (counter <code>MEM_LOAD_RETIRED.L2_MISS</code>)", PER_READ),
    "ctr_l3_miss": ("Reads that missed the third-level cache (counter <code>MEM_LOAD_RETIRED.L3_MISS</code>)", PER_READ),
    "ctr_bound_on_loads": ("Cycles in which the core executed nothing while a read was not finished (counter <code>EXE_ACTIVITY.BOUND_ON_LOADS</code>)", PER_READ),
    "ctr_stlb_hit": ("Reads that missed the first-level TLB and hit the second level (counter <code>DTLB_LOAD_MISSES.STLB_HIT</code>)", PER_READ),
    "ctr_walk_done": ("Reads that needed a page walk (counter <code>DTLB_LOAD_MISSES.WALK_COMPLETED</code>)", PER_READ),
    "ctr_walk_active": ("Cycles in which a page walk for a read was running (counter <code>DTLB_LOAD_MISSES.WALK_ACTIVE</code>)", PER_READ),
    "ctr_stalls_total": ("Cycles in which the core executed nothing (counter <code>CYCLE_ACTIVITY.STALLS_TOTAL</code>)", PER_READ),
    "ctr_addr_alias": ("Reads that an earlier store with the same low 12 address bits blocked (counter <code>LD_BLOCKS.ADDRESS_ALIAS</code>)", PER_READ),
    "ctr_store_fwd_blk": ("Reads that could not take their data from an earlier store (counter <code>LD_BLOCKS.STORE_FORWARD</code>)", PER_READ),
    "ctr_stalls_l1d_miss": ("Cycles in which the core executed nothing while a read waited for a line that was not in the first-level cache (counter "
                            "<code>MEMORY_ACTIVITY.STALLS_L1D_MISS</code>)", PER_READ),
    "ctr_fb_full": ("Cycles in which a request waited for a free fill buffer (counter <code>L1D_PEND_MISS.FB_FULL</code>)", PER_READ),
    "ctr_cycles_mem_any": ("Cycles with an unfinished read (counter <code>CYCLE_ACTIVITY.CYCLES_MEM_ANY</code>)", PER_READ),
    "k_not_l1": ("Sampled K-row reads whose data did not come from the first-level cache", PCT_LOADS),
    "k_beyond_lfb": ("Sampled K-row reads whose data came from the second-level cache, the third-level cache or memory", PCT_LOADS),
    "k_stlb_miss": ("Sampled K-row reads that missed the second-level TLB", PCT_LOADS),
    "k_blocked": ("Sampled K-row reads that an earlier store blocked", PCT_LOADS),
    "k_cache_lat": ("Mean cache latency of a sampled K-row read", "cycles"),
    "k_instr_lat": ("Mean instruction latency of a sampled K-row read", "cycles"),
    "k_l1_miss_precise": ("K-row reads that the event <code>MEM_LOAD_RETIRED.L1_MISS</code> counted (precise samples)", PER_LOAD),
    "k_dtlb_miss_precise": ("K-row reads that missed the first-level TLB and hit the second level (precise samples)", PER_LOAD),
}
# The tron read-out names 20 more measures. The ones with a key of the table above take its title. The rest:
TITLE.update({"ctr_instructions_w123": "Instructions of the worker threads, three counter windows together",
              "cycles_w4": "Clock cycles of the worker threads in window 4 (the window with sampling)"})
for _i in (1, 2, 3):
    TITLE["ctr_cycles_kstat%d" % _i] = "Clock cycles of the worker threads, counter window %d" % _i
    TITLE["ctr_instructions_kstat%d" % _i] = "Instructions of the worker threads, counter window %d" % _i


def fmt(v, unit=""):
    """A value of a measure with 4 significant digits."""
    if v is None or v != v:
        return "no value"
    a = abs(v)
    if a >= 1000:
        s = "{:,.0f}".format(v)
    elif a >= 1 or a == 0:
        s = ("%.1f" % v) if a >= 100 else ("%.2f" % v) if a >= 10 else ("%.3f" % v) if a >= 1 else "0"
    else:
        s = "%.*f" % (min(9, 3 - int(math.floor(math.log10(a)))), v)
    return s + ((" " + unit) if unit else "")


def clean(m):
    """One measure with a mean for both sides, or None."""
    if not m or m.get("slow_mean") is None or m.get("fast_mean") is None:
        return None
    if m["slow_mean"] != m["slow_mean"] or m["fast_mean"] != m["fast_mean"]:
        return None
    return m


def br(t):
    """Doubles the braces of a text of a read-out, so that the number filler of the page leaves it as it is."""
    return str(t).replace("{", "{{").replace("}", "}}")


def pct_small(x):
    """A share in percent with two decimals. A share below 0.005 % keeps its first two digits, and zero prints as 0 %."""
    if not x:
        return "0 %"
    if abs(x) >= 0.005:
        return "%.2f %%" % x
    return "%.*f %%" % (min(8, 1 - int(math.floor(math.log10(abs(x))))), x)


def run_rates(d):
    """Mean decode rate of the rounds 1 to 3 of each run of the tron capture, by side, in run order."""
    out = {"slow": [], "fast": []}
    for r, v in sorted((d.get("runs") or {}).items()):
        t = [x for x in (v.get("tps_all_rounds") or [])[:3] if isinstance(x, (int, float))]
        if len(t) == 3 and v.get("side") in out:
            out[v["side"]].append(sum(t) / 3.0)
    return out


def counter_spread(main):
    """The main measures without a counting error (the counters) whose two runs of one side lie farther apart than the
    yardstick: [(key, largest spread inside a side / yardstick)]."""
    out = []
    for key, m in main:
        if m.get("error") or not m.get("yardstick") or len(m.get("slow") or []) < 2 or len(m.get("fast") or []) < 2:
            continue
        sp = max(max(v) - min(v) for v in (m["slow"], m["fast"]))
        if sp > m["yardstick"]:
            out.append((key, sp / m["yardstick"]))
    return out


def tlb3_same(E):
    """True when the three TLB measures of the tron capture (capture record, section 4.4) have the word "no difference"."""
    M = (E.get("d") or {}).get("measures") or {}
    return all((M.get(k) or {}).get("word") == "no difference" for k in ("ctr_stlb_hit", "ctr_walk_done", "k_dtlb_miss_precise"))


def tlb_all_same(E):
    """True when every TLB measure of the tron read-out, main or not, has the word "no difference"."""
    M = (E.get("d") or {}).get("measures") or {}
    keys = [k for k in M if "tlb" in k or "walk" in k]
    return bool(keys) and all((M[k] or {}).get("word") == "no difference" for k in keys)


def hello_facts(I):
    """The read-outs of the long C program kvhello on the Intel CPU: one dict for each part of OTHER_PARTS that has a
    read-out. verdict, problems = its lines word for word. odd = the measures outside the main ones that its section
    "By the rule" names with the word "differs" (counter read-outs). lat = the row of the cache latency (sample
    read-outs): slow mean, fast mean, yardstick, 3 counting errors, word."""
    out = []
    for key, what in OTHER_PARTS:
        txt = I.text(key) if key in I.spec else None
        if not txt:
            continue
        h = {"key": key, "what": what, "verdict": " ".join(x.strip() for x in txt.split("\n") if x.startswith("VERDICT")),
             "problems": " ".join(x.strip() for x in txt.split("\n") if x.startswith("PROBLEMS")), "odd": [], "lat": None, "main": None}
        m = re.search(r"^By the rule: the main measures \(([^)]*)\)", txt, re.M)
        h["main"] = [x.strip() for x in m.group(1).split(",")] if m else None
        for x in re.finditer(r"^(\S+(?: \S+)*)\s+offset\s+(\d+) against (\d+): .*? mean (\S+) against (\S+), ratio (\S+), yardstick (\S+): (differs.*)$", txt, re.M):
            if h["main"] is not None and x.group(1) not in h["main"]:
                h["odd"].append({"name": x.group(1), "at": int(x.group(2)), "ref": int(x.group(3)), "a": float(x.group(4)), "b": float(x.group(5).rstrip(",")),
                                 "word": x.group(8).strip()})
        m = re.search(r"^yes\s+mean cache latency of a K-row load, cycles\s+\S+ \S+\s+\S+ \S+\s+(\S+)\s+(\S+)\s+\S+\s+(\S+)\s+(\S+)\s+(.*)$", txt, re.M)
        if m:
            h["lat"] = {"slow": float(m.group(1)), "fast": float(m.group(2)), "yard": float(m.group(3)), "err3": float(m.group(4)), "word": m.group(5).strip()}
        out.append(h)
    return out


def numbers(P, N, I, D, G):
    """Declares the numbers of the Intel capture and leaves its data in D["p11"]."""
    E = D["p11"] = {"state": "none"}
    d = I.json("icap_tron")
    if not d or not d.get("measures"):
        for name in ("ic_runs_slow", "ic_runs_fast", "ic_main_n", "ic_main_nodiff", "ic_k_samples", "ic_day", "ic_sha", "ic_rate_diff", "ic_problems_n", "ic_rate_abs",
                     "ic_limit_before", "ic_limit_after", "ic_limit_time",
                     "ic_rate_slow", "ic_rate_fast", "ic_rate_spread_slow", "ic_rate_spread_fast", "ic_tlbn_slow", "ic_tlbn_fast", "ic_dtlbpct_slow", "ic_dtlbpct_fast"):
            P(name, None, "icap_tron", "the read-out is not there yet")
        for key, short, _ in KEY4:
            for side in ("slow", "fast"):
                P("ic_%s_%s" % (short, side), None, "icap_tron", "the read-out is not there yet")
            P("ic_%s_ratio" % short, None, "icap_tron", "the read-out is not there yet")
        load_numbers(P, I, D, G)
        return
    E["d"] = d
    runs = d.get("runs") or {}
    side_runs = {s: sorted(r for r, v in runs.items() if v.get("side") == s) for s in ("slow", "fast")}
    E["side_runs"] = side_runs
    M = d["measures"]
    main = [(k, m) for k, m in M.items() if m.get("main")]
    E["main"] = main
    words = [m.get("word") for _, m in main]
    E["words"] = words
    E["verdict"] = d.get("verdict") or ""
    E["problems"] = d.get("problems") or []
    both = bool(side_runs["slow"]) and bool(side_runs["fast"])
    E["state"] = ("problems" if E["problems"] or E["verdict"].startswith("NO VERDICT") else "done") if both and all(clean(m) for _, m in main) else "one-side"
    P("ic_runs_slow", G.f_int(len(side_runs["slow"])), "icap_tron", "runs: count of the runs with side slow")
    P("ic_runs_fast", G.f_int(len(side_runs["fast"])), "icap_tron", "runs: count of the runs with side fast")
    P("ic_main_n", G.f_int(len(main)), "icap_tron", "measures: count of the measures with main = true")
    P("ic_main_nodiff", G.f_int(sum(1 for w in words if w == "no difference")), "icap_tron", "measures with main = true: count of the word \"no difference\"")
    ks = sum(((v.get("cls") or {}).get("k") or {}).get("n", 0) for v in (d.get("kmem") or {}).values())
    P("ic_k_samples", G.f_int(ks) if ks else None, "icap_tron", "kmem.*.cls.k.n: load samples at the K-row instructions, all runs")
    starts = [w["start"] for r in runs.values() for w in (r.get("windows") or {}).values() if isinstance(w, dict) and w.get("start")]
    P("ic_day", time.strftime("%Y-%m-%d", time.gmtime(min(starts))) if starts else None, "icap_tron", "runs.*.windows.*.start: the day (UTC) of the earliest window")
    P("ic_sha", d.get("sha"), "icap_tron", "sha: sha256 of the server program, first 16 digits")
    rr = d.get("rate_rounds_1_3") or {}
    P("ic_rate_diff", G.f_pct(100.0 * (rr["slow"] - rr["fast"]) / rr["fast"]) if rr.get("slow") and rr.get("fast") else None, "icap_tron",
      "rate_rounds_1_3: slow against fast, in percent of fast")
    for key, short, f in KEY4:
        m = clean(M.get(key))
        for side in ("slow", "fast"):
            P("ic_%s_%s" % (short, side), (f % m[side + "_mean"]) if m else None, "icap_tron", "measures.%s.%s_mean" % (key, side))
        P("ic_%s_ratio" % short, ("%.3f" % m["ratio"]) if m and m.get("ratio") is not None else None, "icap_tron", "measures.%s.ratio (slow / fast)" % key)
    P("ic_problems_n", G.f_int(len(E["problems"])), "icap_tron", "problems: count of the problem lines of the read-out")
    dr = 100.0 * (rr["slow"] - rr["fast"]) / rr["fast"] if rr.get("slow") and rr.get("fast") else None
    P("ic_rate_abs", ("%.2f %%" % abs(dr)) if dr is not None else None, "icap_tron", "rate_rounds_1_3: slow against fast, in percent of fast, without its sign")
    E["rate_dir"] = None if dr is None else ("lower" if dr < 0 else "higher")
    rates = E["run_rates"] = run_rates(d)
    md = clean(M.get("k_dtlb_miss_precise"))
    E["tlbn"] = {}
    for side in ("slow", "fast"):
        v = rates[side]
        P("ic_rate_%s" % side, ("%.2f" % rr[side]) if rr.get(side) else None, "icap_tron", "rate_rounds_1_3.%s: tokens for each second and user" % side)
        P("ic_rate_spread_%s" % side, ("%.2f %%" % (100.0 * (max(v) - min(v)) / (sum(v) / len(v)))) if len(v) >= 2 else None, "icap_tron",
          "runs.*.tps_all_rounds, rounds 1 to 3: the largest minus the smallest run mean of the %s side, in percent of their mean" % side)
        tn = sum(((((d.get("kld") or {}).get(r) or {}).get("events") or {}).get("stlb_hit_loads") or {}).get("cls", {}).get("k", 0) for r in side_runs[side])
        E["tlbn"][side] = tn
        P("ic_tlbn_%s" % side, G.f_int(tn), "icap_tron", "kld.*.events.stlb_hit_loads.cls.k: precise samples of a first-level TLB miss at the K-row instructions, %s runs" % side)
        P("ic_dtlbpct_%s" % side, ("%.5f %%" % (md[side + "_mean"] / 10.0)) if md else None, "icap_tron",
          "measures.k_dtlb_miss_precise.%s_mean (for each 1,000 single loads), divided by 10" % side)
    sec = md_section(I.text("intel_capture_record") or "", r"^### 15\.10 The kernel lowered .*$") or ""
    rows = re.findall(r"^\| ([0-9:]+) \| ([0-9,]+) \| ([^|]+) \|$", sec, re.M)
    E["limit"] = {"before": int(rows[0][1].replace(",", "")), "after": int(rows[-1][1].replace(",", "")), "time": rows[-1][0][:5]} if len(rows) >= 2 else {}
    P("ic_limit_before", G.f_int(E["limit"]["before"]) if E["limit"] else None, "intel_capture_record", "section 15.10, table: the value in its first row")
    P("ic_limit_after", G.f_int(E["limit"]["after"]) if E["limit"] else None, "intel_capture_record", "section 15.10, table: the value in its last row")
    P("ic_limit_time", E["limit"]["time"] if E["limit"] else None, "intel_capture_record", "section 15.10, table: the time of its last row")
    load_numbers(P, I, D, G)


def load_numbers(P, I, D, G):
    """Declares the numbers of the capture of the C program under the copy load and leaves its data in D["p11"]["load"].
    State "done": the read-out between processes has its measures and its two verdict lines."""
    E = D["p11"]
    L = E["load"] = I.json("icap_load") if "icap_load" in I.spec else None
    txt = E["load_txt"] = (I.text("icap_load_txt") if "icap_load_txt" in I.spec else None) or ""
    ok = bool(L and L.get("measures") and L.get("verdict") and all(q in L["measures"] and q in L["verdict"] for q, _ in LOAD_Q))
    # A read-out without its text form, its run list, its sample data or the measure of part 1 counts as no read-out.
    ok = ok and bool(txt) and bool(L.get("programs")) and bool(L.get("mem")) and clean(L["measures"]["1088"].get("k_not_l1")) is not None
    E["load_state"] = "done" if ok else "none"
    gone = [k for k in sorted(LOAD_SHA) if k not in I.spec or not I.path(k)]
    if gone or not ok:
        G.warn("The capture of the C program under the copy load on the Intel CPU: a read-out is missing or incomplete (%s). Section 6 then has no sub-section "
               "for this capture or prints numbers as pending, and the sentences on it in part 1 and in sections 7 and 10 are fall-back texts." % (
                   ", ".join("registry key " + k for k in gone) if gone else "registry key icap_load"))
    new = [k for k in sorted(LOAD_SHA) if k not in gone and hashlib.sha256(open(I.path(k), "rb").read()).hexdigest()[:16] != LOAD_SHA[k]]
    if new:
        G.warn("The capture of the C program under the copy load on the Intel CPU: %d of its %d read-outs changed since the fixed sentences of sections 6, 7, 10 "
               "and 11 were checked against them (%s). Check these sentences against the new read-outs." % (
                   len(new), len(LOAD_SHA), ", ".join("registry key " + k for k in new)))
    E["load_pct"] = {}       # the four time comparisons of the method check, in percent: {place: {pair, visit, counters, sampling}}
    for q, _ in LOAD_Q:
        M = ((L or {}).get("measures") or {}).get(q) or {}
        t = clean(M.get("visit_time")) if ok else None
        E["load_pct"][q] = {"visit": 100.0 * (t["ratio"] - 1.0) if t and t.get("ratio") else None}
        P("icl_visit_%s" % q, G.f_pct(100.0 * (t["ratio"] - 1.0)) if t and t.get("ratio") else None, "icap_load",
          "measures.%s.visit_time: visit time without perf, one W place for each process, slow mean against fast mean" % q)
        m = re.search(r"^qsrc at %s, stock pair: W \d+ against \d+: ([+-][0-9.]+) ns = ([+-][0-9.]+) %%" % q, txt, re.M) if ok else None
        P("icl_pair_%s" % q, G.f_pct(float(m.group(2))) if m else None, "icap_load_txt", "section 1, line \"qsrc at %s, stock pair\": percent of the visit time" % q)
        E["load_pct"][q]["pair"] = float(m.group(2)) if m else None
        for kind, word in (("counters", "under the counters"), ("sampling", "under the sampling")):
            m2 = re.search(r"^qsrc at %s, one place per process.*\n(?:(?!qsrc at ).*\n)*? +%s: slow mean [0-9.]+ ns \(\d+ runs.*?\), fast mean [0-9.]+ ns \(\d+ runs.*?\): ([+-][0-9.]+) %%"
                           % (q, word), txt, re.M) if ok else None
            P("icl_%s_%s" % (kind, q), G.f_pct(float(m2.group(1))) if m2 else None, "icap_load_txt",
              "section 1, line \"%s\" below \"qsrc at %s, one place per process\"" % (word, q))
            E["load_pct"][q][kind] = float(m2.group(1)) if m2 else None
        for key, short, f in LOAD_KEYS:
            c = clean(M.get(key)) if ok else None
            for side in ("slow", "fast"):
                P("icl_%s_%s_%s" % (short, q, side), f(c[side + "_mean"]) if c else None, "icap_load", "measures.%s.%s.%s_mean" % (q, key, side))
    c1 = clean((((L or {}).get("measures") or {}).get("1088") or {}).get("ctr_cycles")) if ok else None
    P("icl_cyc_1088_diff", G.f_int(c1["slow_mean"] - c1["fast_mean"]) if c1 else None, "icap_load", "measures.1088.ctr_cycles: slow_mean minus fast_mean")
    s1 = clean((((L or {}).get("measures") or {}).get("1088") or {}).get("ctr_stalls_l1d_miss")) if ok else None
    P("icl_stall_1088_diff", G.f_int(s1["slow_mean"] - s1["fast_mean"]) if s1 else None, "icap_load", "measures.1088.ctr_stalls_l1d_miss: slow_mean minus fast_mean")
    f1, l1 = (clean((((L or {}).get("measures") or {}).get("1088") or {}).get(k)) if ok else None for k in ("ctr_fb_hit", "ctr_l1_miss"))
    P("icl_fb_1088_diff", ("%+.1f" % (f1["slow_mean"] - f1["fast_mean"])) if f1 else None, "icap_load", "measures.1088.ctr_fb_hit: slow_mean minus fast_mean")
    P("icl_l1m_1088_diff", ("%+.1f" % (l1["slow_mean"] - l1["fast_mean"])) if l1 else None, "icap_load", "measures.1088.ctr_l1_miss: slow_mean minus fast_mean")
    for q, _ in LOAD_Q:
        Mq = ((L or {}).get("measures") or {}).get(q) or {}
        fq, lq = (clean(Mq.get(k)) if ok else None for k in ("ctr_fb_hit", "ctr_l1_miss"))
        for side in ("slow", "fast"):
            P("icl_sum_%s_%s" % (q, side), ("%.1f" % (fq[side + "_mean"] + lq[side + "_mean"])) if fq and lq else None, "icap_load",
              "measures.%s: ctr_l1_miss.%s_mean plus ctr_fb_hit.%s_mean" % (q, side, side))
        P("icl_sum_%s_diff" % q, ("%+.1f" % (fq["slow_mean"] + lq["slow_mean"] - fq["fast_mean"] - lq["fast_mean"])) if fq and lq else None, "icap_load",
          "measures.%s: the slow sum of ctr_l1_miss and ctr_fb_hit minus the fast sum" % q)
    tl = [c_[side + "_mean"] for q, _ in LOAD_Q for side in ("slow", "fast")
          for c_ in [clean((((L or {}).get("measures") or {}).get(q) or {}).get("ctr_stlb_hit")) if ok else None] if c_]
    P("icl_stlb_rng", ("%.4f to %.4f" % (min(tl), max(tl))) if len(tl) == 4 else None, "icap_load",
      "measures.*.ctr_stlb_hit: the lowest and the highest of the 4 means (2 places of the query row source, 2 W places)")
    progs = (L.get("programs") or {}) if ok else {}
    P("icl_runs", G.f_int(len(progs)) if ok else None, "icap_load", "programs: count of all runs of the run list")
    one_place = [k for k in progs if re.match(r"[cst]-q\d+-w\d+-", k)]
    P("icl_runs_1p", G.f_int(len(one_place)) if ok else None, "icap_load",
      "programs: count of the runs with one W place for each process (names that start with c-, s- or t- and hold a W place)")
    E["load_kinds"] = ({p: sum(1 for k in one_place if k.startswith(p + "-")) for p in "cst"}, sum(1 for k in progs if k.endswith("-pair")),
                       sum(1 for k in progs if k.startswith("cal-")))
    sv = [v.get("stream") for v in progs.values() if isinstance(v.get("stream"), (int, float))]
    P("icl_stream_rng", ("%.2f to %.2f GB/s" % (min(sv), max(sv))) if sv else None, "icap_load",
      "programs.*.stream: the lowest and the highest run value (each is the mean of the copy threads of one run)")
    # the sentence on the difference of the clock cycles prints one decimal, so that the printed pair gives the printed difference
    for side in ("slow", "fast"):
        P("icl_cyc1_1088_%s" % side, "{:,.1f}".format(c1[side + "_mean"]) if c1 else None, "icap_load", "measures.1088.ctr_cycles.%s_mean, one decimal" % side)
    P("icl_cyc1_1088_diff", "{:,.1f}".format(c1["slow_mean"] - c1["fast_mean"]) if c1 else None, "icap_load", "measures.1088.ctr_cycles: slow_mean minus fast_mean, one decimal")
    # The clock cycles by counter group. The 6 values of a side are stored in the order group 1 pass 1, group 1 pass 2, group 2 pass 1, ... (checked against the
    # raw counter files of 6 runs on 2026-12-04). Group 3 is the group that also counts the stall cycles with a miss of the first-level cache outstanding.
    g3 = None
    if c1 and len(c1.get("slow") or []) == 6 and len(c1.get("fast") or []) == 6:
        g3 = [(c1["slow"][2 * i] + c1["slow"][2 * i + 1]) / 2.0 - (c1["fast"][2 * i] + c1["fast"][2 * i + 1]) / 2.0 for i in range(3)]
    E["load_cyc_groups"] = g3
    E["load_cyc_diff"] = (c1["slow_mean"] - c1["fast_mean"]) if c1 else None
    E["load_stall_diff"] = (s1["slow_mean"] - s1["fast_mean"]) if s1 else None
    P("icl_cyc_1088_g3", G.f_int(g3[2]) if g3 else None, "icap_load",
      "measures.1088.ctr_cycles: mean of the slow values 5 and 6 minus mean of the fast values 5 and 6 (the runs of counter group 3)")
    pr = E["pair"] = I.json("icap_pair") if "icap_pair" in I.spec else None
    E["pair_posthoc"] = I.json("icap_pair_posthoc") if "icap_pair_posthoc" in I.spec else None
    runs = (pr or {}).get("runs") or {}
    P("icl_pair_runs", G.f_int(len(runs)) if runs else None, "icap_pair", "runs: count of the pair runs")
    P("icl_pair_count", G.f_int(sum(1 for r in runs.values() if r.get("counts"))) if runs else None, "icap_pair", "runs: count of the runs with counts = true")


def load_tlb_same(E):
    """True when every TLB measure of the capture under the copy load has the word "no difference" at both places of the query row source."""
    M = (E.get("load") or {}).get("measures") or {}
    return all(((M.get(q) or {}).get(k) or {}).get("word") == "no difference" for q, _ in LOAD_Q for k in LOAD_TLB)


def load_word(E, q, key):
    return ((((E.get("load") or {}).get("measures") or {}).get(q) or {}).get(key) or {}).get("word") or ""


def load_main_diff(E, q="1088"):
    """(count of the main measures with a word "differs ...", count of the main measures) at one place of the query row
    source in the capture under the copy load."""
    M = ((E.get("load") or {}).get("measures") or {}).get(q) or {}
    main = [m for m in M.values() if m.get("main")]
    return sum(1 for m in main if (m.get("word") or "").startswith("differs")), len(main)


def load_waits(E):
    """True when the capture under the copy load shows the longer wait at the place with the effect: more sampled K-row
    reads not from the first-level cache and a higher cache latency, both with the word "differs, slow higher"."""
    return E.get("load_state") == "done" and all(load_word(E, "1088", k).startswith("differs, slow higher") for k in ("k_not_l1", "k_cache_lat"))


def load_line(E):
    """The sentences of part 1 on the capture of the C program under the copy load, or None. They name the measure, the
    two values at the place of the query row source with the place effect, and the word of the rule."""
    if E.get("load_state") != "done":
        return None
    m = (((E.get("load") or {}).get("measures") or {}).get("1088") or {}).get("k_not_l1") or {}
    n_runs = len(m.get("slow") or [])
    s = ("C program under the copy load of Figure 2 (%d runs for each place of W): {icl_notl1_1088_slow} against "
         "{icl_notl1_1088_fast}" % n_runs + (
             ", a difference by the capture rule" if (m.get("word") or "").startswith("differs") else
             " (no difference by the rule)" if m.get("word") == "no difference" else " (word of the rule: %s)" % (m.get("word") or "no word")) + ".")
    return s + (" The TLB measures cover reads only. None of them differs." if load_tlb_same(E) else " The TLB measures do not all read \"no difference\" ([[P2:6]]).")


# A later read of the two kernel values (record README.md, row "State of delphi-3b35 at the release of the machine slot"). Set by report_text.
KERNEL_LATER = ""


def kernel_values(E):
    """Part 2, section 11: the two kernel values of delphi-3b35 that wait for jhan's commands as root."""
    lim = E.get("limit") or {}
    t = ("Two kernel values of delphi-3b35 wait for your commands as root. Both hold for every account of the machine, and another account uses it. (1) "
         "<code>kernel.perf_event_paranoid</code> is 1. This value opens the CPU counters to every account. jhan set it on {ic_day} for the capture on the Intel CPU "
         "(section 6). The value before was {paranoid_after}. Command: <code>sudo sysctl -w kernel.perf_event_paranoid={paranoid_after}</code>.")
    if lim.get("before") and lim.get("after"):
        t += (" (2) <code>kernel.perf_event_max_sample_rate</code> is {ic_limit_after}. It limits the sample rate of the perf tool. It was {ic_limit_before} before "
              "the capture, and the kernel lowered it by itself while perf took samples. It stays until root sets it or the machine starts again (capture record, "
              "section 15.10). Command: <code>sudo sysctl -w kernel.perf_event_max_sample_rate=%d</code>. Both values were read at the end of the capture "
              "({ic_limit_time} UTC)." % lim["before"]) + KERNEL_LATER
        if E.get("pair") and not any(r.get("counts") for r in ((E.get("pair") or {}).get("runs") or {}).values()):
            t += (" Decide first whether the pair runs of the capture are repeated. They gave no result by their rule (section 6). A repeat needs the first value at "
                  "1, and the second value set back before the runs. The kernel can lower the second value again during the runs. The capture record names two ways to "
                  "handle that and leaves the choice to you (its section 15.10). Neither way was tried on the machine. A counter test of the cache hypothesis for the "
                  "arrays S, Q and W (section 7, the place of the query row source) would also need the first value at 1.")
    return t


def reference(I, G):
    """The reference entry of the capture on the Intel CPU."""
    nm = lambda k: G.code(I.name(k)) if k in I.spec else None
    tron = [nm(k) for k in ("icap_tron_txt", "icap_tron") if nm(k)]
    hello = [nm(k) for k, _ in OTHER_PARTS if nm(k)]
    load = [nm(k) for k in ("icap_load_txt", "icap_load", "icap_pair_txt", "icap_pair", "icap_pair_posthoc_txt", "icap_pair_posthoc") if nm(k)]
    md = I.text("intel_capture_record") or ""
    link = re.search(r"Link: (https://claude\.ai/artifact/[A-Za-z0-9]+)", md)
    return ("The capture on the Intel CPU (session muse-glimmer-e4): record " + (nm("intel_capture_record") or "not found") + " (design and limits in section 2, "
            "predictions in section 3, rule in section 4, changes in sections 12 and 14, results in section 15)." +
            (" Read-out of the runs of tron: " + " and ".join(tron) + "." if tron else "") +
            (" Read-outs of the long C program: " + ", ".join(hello) + "." if hello else "") +
            (" Read-outs of the C program under the copy load: " + ", ".join(load) + "." if load else "") +
            (" The capture session has a result page of its own: " + G.esc(link.group(1)) + "." if link else "") +
            " The list of events that Intel publishes for this CPU model (version 1.21, 399 events): " +
            G.code("~/workspace/ai-runs/intel-perfmon-events-20261204/gnr-core/graniterapids_core.json") + ". The events that the capture used: " +
            G.code("exec/intel-amd-followup-20261203/icap/events-gnr.txt") + ".")


def summary(E):
    """Counts of the words of the main measures: (n, no difference, differs, not resolved, not decided, other)."""
    w = E.get("words") or []
    nd = sum(1 for x in w if x == "no difference")
    df = sum(1 for x in w if x and x.startswith("differs"))
    nr = sum(1 for x in w if x == "not resolved")
    de = sum(1 for x in w if x == "not decided")
    return len(w), nd, df, nr, de, len(w) - nd - df - nr - de


def problem_words(E):
    """A short phrase for the problem lines of the read-out (part 1). Part 2 prints the lines word for word."""
    ps = [str(x) for x in (E.get("problems") or [])]
    ms = [re.search(r"kmem: (\d+) K-row loads whose row start is not a multiple of 256", x) for x in ps]
    if ps and all(ms):
        k = sum(int(m.group(1)) for m in ms)
        return "%d of {ic_k_samples} K-row samples %s a data address that fits no K row" % (k, "has" if k == 1 else "have")
    return "%d %s of the runs failed" % (len(ps), "check" if len(ps) == 1 else "checks")


def problem_short(E):
    """The problem lines of the read-out in a few words, for answer row 4 (finding 3 and part 2 give the detail)."""
    ps = [str(x) for x in (E.get("problems") or [])]
    ms = [re.search(r"kmem: (\d+) K-row loads whose row start is not a multiple of 256", x) for x in ps]
    if ps and all(ms):
        k = sum(int(m.group(1)) for m in ms)
        return "%d wrong %s in {ic_k_samples}" % (k, "sample" if k == 1 else "samples")
    return "%d failed %s" % (len(ps), "check" if len(ps) == 1 else "checks")


def main_words(E):
    """What the words of the main measures say, as one clause."""
    n, nd, df, nr, de, other = summary(E)
    if nd == n:
        return "no main measure differs"
    if df:
        return "%d of {ic_main_n} main measures %s" % (df, "differs" if df == 1 else "differ")
    return "no main measure differs by its rule ({ic_main_nodiff} of {ic_main_n} show no difference)"


def row4(E):
    """The Intel part of answer row 4 in part 1, or None while the capture on tron has no complete read-out."""
    if E.get("state") not in ("done", "problems"):
        return None
    n, nd, df, nr, de, other = summary(E)
    tron = "0 of {ic_main_n} main measures differ" if nd == n else main_words(E)
    if E["state"] == "problems":
        tron += " (\"NO VERDICT\" in the read-out: " + problem_short(E) + ")"
    s = "Intel CPU: done. tron: " + tron
    if E.get("load_state") != "done":
        return s + " (finding 3)."
    s += ". C program under a copy load: " + ("K-row reads wait longer at the slow place" if load_waits(E) else "its read-out stands in part 2, section 6") + "."
    return s + (" No TLB measure of the reads differs (finding 3)." if tlb_all_same(E) and load_tlb_same(E) else " The TLB measures: finding 3.")


def finding3(E):
    """The bullet of finding 3 on the capture on the Intel CPU, or None."""
    if E.get("state") not in ("done", "problems"):
        return None
    n, nd, df, nr, de, other = summary(E)
    w = main_words(E)
    s = ("Intel CPU, sampled K-row reads not from the first-level cache. tron (same build and offsets, AMX off, 4 users where the AMD capture had 8, "
         "{ic_runs_slow} runs for each offset): {ic_notl1_slow} against {ic_notl1_fast}, and {ic_dtlbpct_slow} against {ic_dtlbpct_fast} missed the first-level "
         "TLB." + ("" if nd == n else " " + w[0].upper() + w[1:] + "."))
    more = load_line(E)
    return s + ((" " + more) if more else "")


def pointer3(E):
    """The pointer of finding 3 to part 2. With a problem line in the read-out it names the sample behind "NO VERDICT"."""
    ps = [str(x) for x in (E.get("problems") or [])]
    if E.get("state") == "problems" and ps and all(re.search(r"kmem: \d+ K-row loads whose row start", x) for x in ps):
        return "Charts and the sample behind \"NO VERDICT\": [[P2:6]]."
    if E.get("state") == "problems":
        return "Charts and the problem lines behind \"NO VERDICT\": [[P2:6]]."
    return "Charts: [[P2:6]]."


def head3(E):
    """The tail of the heading of finding 3 on the Intel capture ("" while the capture on tron has no complete read-out)."""
    if E.get("state") not in ("done", "problems"):
        return ""
    n, nd, df, nr, de, other = summary(E)
    tron = ("no main measure differs in tron" if nd == n else
            ("in tron %d of {ic_main_n} main measures %s" % (df, "differs" if df == 1 else "differ")) if df else
            "in tron {ic_main_nodiff} of {ic_main_n} main measures show no difference by the rule")
    if E.get("load_state") == "done" and tlb_all_same(E) and load_tlb_same(E):
        return ". Intel CPU: " + tron + ", and no TLB measure of the reads differs in tron or in the C program under a copy load"
    return ". Intel CPU: " + tron


def states_line(E):
    """The Intel line under the table of the four load states of the AMD CPU (part 2, section 6)."""
    return ("Intel CPU: in the capture on tron " + main_words(E) + " between the two offsets (below, The capture on the Intel CPU). The decode rate of its "
            "rounds without sampling is {ic_rate_abs} " + (E.get("rate_dir") or "away") + " at the slow offset (the two runs of one offset lie {ic_rate_spread_slow} and "
            "{ic_rate_spread_fast} apart). "
            "In the C program the Intel CPU shows a place effect in another state: other cores copy memory, W stands at 2,560 against 1,088, and the query row source "
            "stands at 1,088." + (
                " In a capture of that state {icl_notl1_1088_slow} against {icl_notl1_1088_fast} of the sampled K-row reads did not come from the first-level "
                "cache. The mean cache latency of a sampled K-row read is {icl_lat_1088_slow} against {icl_lat_1088_fast} cycles. No TLB measure of the reads "
                "differs. These are observations from 2 runs for each side and measure, compared between processes (below, The C program under the copy "
                "load)." if E.get("load_state") == "done" and load_tlb_same(E) and
                load_word(E, "1088", "k_not_l1").startswith("differs, slow higher") else
                " A capture of that state has a read-out (below, The C program under the copy load)." if E.get("load_state") == "done" else ""))


def md_section(md, head_rx):
    """The lines of one section of a markdown text, from its heading to the next heading of the same or a higher level."""
    m = re.search(head_rx, md or "", re.M)
    if not m:
        return None
    level = len(re.match(r"#+", m.group(0)).group(0))
    rest = md[m.end():]
    n = re.search(r"^#{1,%d} " % level, rest, re.M)
    return md[m.start():m.end() + (n.start() if n else len(rest))].strip("\n")


def chart_cpus(G, D, E, width=None):
    """Three panels, one for each kind of measure that jhan's prompt names (cache misses, TLB misses, wait). In each:
    one row for the AMD CPU and one for the Intel CPU, with a ring at the fast offset and a dot at the slow offset,
    and the two values as direct labels. Each panel has its own scale, from 0. A panel compares the two offsets
    within one CPU: the caption says why the two rows of a panel are not compared with each other."""
    width = width or G.W
    M = (E.get("d") or {}).get("measures") or {}
    kc = D.get("kc_a") or {}
    both = bool(kc.get("slow") and kc.get("fast") and kc["slow"].get("n") and kc["fast"].get("n"))
    amd = lambda f: (f(kc["slow"]), f(kc["fast"])) if both else None
    intel = lambda key, scale=1.0: (clean(M.get(key))["slow_mean"] * scale, clean(M.get(key))["fast_mean"] * scale) if clean(M.get(key)) else None
    tn = E.get("tlbn") or {}
    counts = [("AMD %s and %s" % (G.f_int(kc["slow"]["l1tlb"]), G.f_int(kc["fast"]["l1tlb"]))) if both else None,
              ("Intel %s and %s" % (G.f_int(tn["slow"]), G.f_int(tn["fast"]))) if "slow" in tn and "fast" in tn else None]
    wait_ok = both and kc["slow"].get("wait") is not None and kc["fast"].get("wait") is not None
    # title, unit, second unit line or None, width of the label area, (AMD values, format), (Intel values, format)
    panels = [
        ("K-row reads not from the first-level cache", "percent of the sampled K-row reads", None, 70,
         (amd(lambda x: 100.0 * x["miss"] / x["n"]), "%.2f %%"), (intel("k_not_l1"), "%.2f %%")),
        ("K-row reads that missed the first-level TLB", "percent of the sampled K-row reads",
         ("samples: " + ", ".join(x for x in counts if x)) if any(counts) else None, 86,
         (amd(lambda x: 100.0 * x["l1tlb"] / x["n"]), "%.3f %%"), (intel("k_dtlb_miss_precise", 0.1), "%.5f %%")),
        ("Mean wait of a K-row read for its data", "clock cycles", "AMD: a hit counts 0. Intel: a hit counts 5", 70,
         (amd(lambda x: x["wait"]) if wait_ok else None, "%.1f"), (intel("k_cache_lat"), "%.1f")),
    ]
    left, gap, top, row_h = 8.0, 22.0, 52.0, 30.0
    pw = (width - left - gap * (len(panels) - 1) - 6) / len(panels)
    h = top + 2 * row_h + 34
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    for i, (title, unit, unit2, lab, a, c) in enumerate(panels):
        x0 = left + i * (pw + gap)
        b.append(G.text(x0, 12, title, 10.4, "start", G.INK, 600))
        b.append(G.text(x0, 25, unit, 9.4, "start", G.MUTED))
        if unit2:
            b.append(G.text(x0, 37, unit2, 9.4, "start", G.MUTED))
        vals = [v for pair, _ in (a, c) if pair for v in pair]
        hi = max(vals) * 1.18 if vals and max(vals) > 0 else 1.0
        xa, xb = x0 + 62, x0 + pw - lab
        X = lambda v, xa=xa, xb=xb, hi=hi: xa + (xb - xa) * max(0.0, min(hi, v)) / hi
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (xa, top - 6, xa, top + 2 * row_h - 8, G.MUTED))
        b.append(G.text(xa, top + 2 * row_h + 4, "0", 9.2, "middle", G.MUTED))
        for j, (name, (pair, f), col) in enumerate((("AMD CPU", a, G.ORANGE), ("Intel CPU", c, G.BLUE))):
            y = top + j * row_h + 8
            b.append(G.text(x0, y + 3.5, name, 10, "start", G.INK, 600))
            if not pair:
                b.append(G.text(xa + 8, y + 3.5, "no value", 9.6, "start", G.MUTED))
                continue
            sl, fa = pair
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>' % (X(min(sl, fa)), y, X(max(sl, fa)), y, col))
            b.append('<circle cx="%.1f" cy="%.1f" r="6.4" fill="#ffffff" stroke="%s" stroke-width="1.8"/>' % (X(fa), y, col))
            b.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s" stroke="#ffffff" stroke-width="0.8"/>' % (X(sl), y, col))
            b.append(G.text(X(max(sl, fa)) + 9, y - 2, "slow " + (f % sl), 9.6, "start", G.INK, 600))
            b.append(G.text(X(max(sl, fa)) + 9, y + 10, "fast " + (f % fa), 9.6, "start", G.MUTED))
            b.append(G.hit(xa, y - 12, xb - xa + lab, 24, "%s, %s: slow offset %s, fast offset %s" % (name, title, f % sl, f % fa)))
    return G.svg(h, b, "Sampled K-row reads at the slow and at the fast offset on the AMD CPU and on the Intel CPU: cache misses, TLB misses and wait", width)


def err3(key, m):
    """The cell "3 counting errors": a counter has none. A sample measure (key k_...) with an error of 0 prints 0."""
    if m.get("error"):
        return fmt(3.0 * m["error"])
    return "0" if key.startswith("k_") and m.get("error") == 0 else "none"


def sample_gap(M, place):
    """One paragraph on the two kinds of samples that sort the K-row reads by the place of their data: the precise samples of the event
    MEM_LOAD_RETIRED.L1_MISS and the load samples. M = the measures of one table. place = the word for a side ("offset" or "W place").
    Returns "" when a value is missing."""
    b, p, n = clean(M.get("k_beyond_lfb")), clean(M.get("k_l1_miss_precise")), clean(M.get("k_not_l1"))
    sides = ("slow_mean", "fast_mean")
    if not (b and p and n) or not all(x.get(s) for x in (b, p, n) for s in sides):
        return ""
    b10, n10, pp = [10.0 * b[s] for s in sides], [10.0 * n[s] for s in sides], [p[s] for s in sides]
    r = sorted(pp[i] / b10[i] for i in (0, 1))
    times = ("%.1f times" % r[0]) if "%.1f" % r[0] == "%.1f" % r[1] else ("%.1f to %.1f times" % (r[0], r[1]))
    same = all(x.get("word") == "no difference" for x in (b, p))
    return ("Two sample rows of this table do not agree. The row of the precise samples holds the K-row reads that the event <code>MEM_LOAD_RETIRED.L1_MISS</code> "
            "counted: %.1f and %.1f for each 1,000 K-row reads (slow and fast %s). The counter of this event leaves out the reads that found their line in a fill "
            "buffer. The load samples have a row that leaves them out too, the reads with data from the second-level cache, the third-level cache or memory: "
            "%.3f %% and %.3f %%, which is %.1f and %.1f for each 1,000. So the precise samples give %s the value of the load samples. With the reads that found "
            "their line in a fill buffer, the load samples give %.1f and %.1f for each 1,000. The capture record gives no reason for this gap, and this page "
            "checked none.%s" % (pp[0], pp[1], place, b["slow_mean"], b["fast_mean"], b10[0], b10[1], times, n10[0], n10[1],
                                " Both rows have the word <q>no difference</q>." if same else ""))


def measure_rows(G, items):
    rows = []
    for key, m in items:
        c = clean(m)
        one = lambda vs: " ".join(fmt(v) for v in vs) if vs else "none"
        rows.append([TITLE.get(key) or (LOAD_TITLE.get(key) or ("",))[0] or G.esc(m.get("title") or key), G.esc(UNIT.get(m.get("unit"), m.get("unit") or "")),
                     one(m.get("slow")), one(m.get("fast")),
                     fmt(m["slow_mean"]) if c else "no value", fmt(m["fast_mean"]) if c else "no value",
                     ("%.3f" % m["ratio"]) if c and m.get("ratio") is not None else "no value",
                     fmt(m["yardstick"]) if m.get("yardstick") is not None else "none", err3(key, m),
                     NOWRAP % G.esc(WORD.get(m.get("word"), m.get("word") or "no word"))])
    return rows


def record_quote(md, rx):
    """One sentence group of the capture record, word for word, or None."""
    m = re.search(rx, md or "")
    return m.group(0) if m else None


def part2(I, N, D, G, f2, li, ref, ref_amd=""):
    """Part 2, the section "The capture on the Intel CPU". Returns HTML, or None while no read-out exists.
    ref = the reference mark of the capture on the Intel CPU, ref_amd = the mark of the AMD capture (the AMD row of the chart)."""
    E = D.get("p11") or {}
    if E.get("state") in (None, "none"):
        return None
    d = E["d"]
    out = []
    n, nd, df, nr, de, other = summary(E)
    runs = d.get("runs") or {}
    md = I.text("intel_capture_record") or ""
    H = hello_facts(I)
    late = E.get("load_state") == "done" and load_word(E, "1088", "k_not_l1").startswith("differs, slow higher")
    # ---- the results first ----
    out.append("<p>%s</p>" % f2("jhan's prompt: <q>And do the same capture on Intel, and we do not see it.</q> The results first:"))
    first = [f2("tron ({ic_runs_slow} runs for each offset, AMX off, no copy load): " + (
        "none of the {ic_main_n} main measures differs between the two offsets by the rule" if nd == n else main_words(E) + " between the two offsets") + (
        ", and the three TLB measures among them show no difference. " if tlb3_same(E) else ". ") + (
        "The verdict line of the read-out is <q>NO VERDICT</q>: " + problem_words(E) + "." if E["state"] == "problems" else ""))]
    if H:
        c_nd, c_un = sum(1 for h in H if "NO difference" in h["verdict"]), sum(1 for h in H if "NOT DECIDED" in h["verdict"])
        first.append(f2("Long C program kvhello with no load threads on other cores: " + (
            "%d of its %d read-outs end with <q>NO difference</q> in every main measure, and %d end with <q>NOT DECIDED</q> for the cache latency." % (c_nd, len(H), c_un)
            if c_nd + c_un == len(H) and all((h["lat"] or {}).get("word", "").startswith("not resolved") for h in H if "NOT DECIDED" in h["verdict"]) else
            "the verdict lines of its %d read-outs stand below." % len(H))))
    if E.get("load_state") == "done":
        first.append(f2("C program under a copy load, the state in which the Intel CPU shows a place effect: " + (
            "more K-row reads wait for their data at the slow place ({icl_notl1_1088_slow} against {icl_notl1_1088_fast} did not come from the first-level cache), and no "
            "TLB measure differs (below, The C program under the copy load)." if late and load_tlb_same(E) else
            "its read-out stands below (The C program under the copy load).")))
    first.append(f2("Limit of the TLB measures on the Intel CPU: every one of them looks at reads only. TLB misses of stores and of instructions were not counted. The one small "
                    "TLB difference of the AMD capture stands at stores, the stores that fill the score array (above in this section). A test of both needs "
                    "new runs. Intel publishes a list of the events that this CPU model can count (version 1.21)" + ref + ". For the stores that list has the counters "
                    "<code>DTLB_STORE_MISSES.STLB_HIT</code> and "
                    "<code>DTLB_STORE_MISSES.WALK_COMPLETED</code>. They count the TLB misses of all stores together, not of one group of stores. On the AMD CPU the "
                    "counters of all reads and stores did not show the difference (ratios {kc_a_t3_rng}). It stands in the samples of the stores that fill the "
                    "score array ({kc_a_t2_n}). So a counter run may not show a difference of that kind. The list also has two precise events that give "
                    "samples at stores: <code>MEM_INST_RETIRED.STLB_HIT_STORES</code> and <code>MEM_INST_RETIRED.STLB_MISS_STORES</code>. For the "
                    "instructions it has the counters <code>ITLB_MISSES.STLB_HIT</code> and "
                    "<code>ITLB_MISSES.WALK_COMPLETED</code>."))
    first.append(f2("Not answered by the capture: why the AMD loss is larger. The capture names no part and no setting of either CPU as the cause, and it holds no counter "
                    "of a hardware prefetcher. A proved difference between the two systems is not covered by it (capture record, section 15.11)."))
    out.append(li(first))
    out.append("<p>%s</p>" % f2(
        "Another session of the coding agent (its name: muse-glimmer-e4) ran the capture on delphi-3b35 on {ic_day}, after jhan had opened the CPU counters there for "
        "every account (<code>kernel.perf_event_paranoid</code> = 1). Its record holds the design, the predictions and the rule" + ref + ". The texts for tron were fixed "
        "before the first run. The record names three later changes: other levels and offsets for the long C program (its section 12), the capture under the copy load "
        "(section 14), and, after trial runs that are not counted, one condition of the rule for the pair runs and the sample settings (sections 15.3 and 15.4)."))
    # ---- what ran ----
    items = [
        f2("What ran: tron build E with AMX off. Build E is a probe build (local commit <code>311138e0c6</code>, not merged): its engine reads the offsets of the two "
           "work arrays from its environment. It is not probe build Y (commit <code>8ea3868a3f</code>), the build that this page calls the probe build in "
           "section 5 (item 3). It is the build of the AMD capture (sha256 starts with {ic_sha}). One engine (one server process with 4 FPGA cards) served "
           "4 users, each with a prompt of 1,024 tokens and 1,536 generated tokens. {ic_runs_slow} runs had the two work arrays of the dot-product loop at offset 512 (slow on the AMD CPU), and "
           "{ic_runs_fast} runs had both at offset 2,304 (fast). Each run has 4 rounds. In a round all 4 users send one request at the same time. The capture measures one "
           "window of 12 s inside each round: counters in the rounds 1 to 3, and load samples, precise samples and one more counter group in round 4."),
        f2("Load samples at the 4 instructions that read the K rows: {ic_k_samples} in all runs."),
    ]
    sp = [E.get("run_rates", {}).get(s_, []) for s_ in ("slow", "fast")]
    items.append(f2(
        "Decode rate of the rounds 1 to 3 (round 4 holds the sampling): {ic_rate_slow} tokens for each second and user at the slow offset against {ic_rate_fast} at the "
        "fast offset. The slow offset is {ic_rate_abs} " + (E.get("rate_dir") or "away") + ". The rule has no word for the rate." + (
            " The two runs of one offset lie {ic_rate_spread_slow} (slow) and {ic_rate_spread_fast} (fast) apart, so this value is no difference that the runs can show."
            if all(len(v) >= 2 for v in sp) else "")))
    items.append(
        f2("The rule gives each measure one word (capture record, section 4.2). It compares the difference of the two means with the yardstick of the measure and with 3 "
           "counting errors (the last two number columns of the tables). The conditions apply in this order:") +
        "<ul>" + "".join("<li>%s</li>" % f2(x) for x in (
            "<i>No difference</i>: the difference is below the yardstick, and 3 counting errors are not above the yardstick.",
            "<i>Not resolved</i>: the difference is below 3 counting errors. The samples cannot show a difference this small.",
            "<i>Differs</i>: the difference is at least the yardstick and at least 3 counting errors, and both runs of one offset lie above both runs of the other offset.",
            "<i>Not decided</i>: the rest.")) + "</ul>" +
        f2("The yardstick is the larger of a relative part of the fast mean and a floor of the measure. The relative part is 1.17 % for the clock cycles, 10 % for "
           "the 5 counters of events, for the two rows of precise samples and for the two main rows whose unit is percent, and 5 % for the two latencies. The rows "
           "that count cycles of waiting are not main measures, and they take the yardstick of the cycles row. The floor is the smallest difference that the rule "
           "counts. For each of these 5 counters, a difference below its floor costs at most about 15 clock cycles for each 1,000 K rows read (est. of the capture "
           "record, section 4.3). For the two main rows whose unit is percent the floor is 0.4 percentage points. That is about one tenth of the difference in "
           "earlier AMD samples that the capture record cites: 3.7 to 4.6 percentage points between offset 512 and offset 3,968 (its sections 1 and 3). A counter "
           "has no counting error."))
    loads = [re.findall(r"(busy_all|busy_node0|busy_node1)=([0-9.]+)%", str(v.get("load_before") or "")) for v in runs.values()]
    loads = [dict((a, float(b)) for a, b in x) for x in loads if len(x) == 3]
    if loads and len(loads) == len(runs):
        rng = lambda key: "%.1f to %.1f %%" % (min(x[key] for x in loads), max(x[key] for x in loads))
        items.append(f2("Machine load in the 5 s before each run: %s of all CPUs busy, %s of the CPUs of socket 0 (the half of the other accounts) and %s of the CPUs "
                        "of socket 1 (our half)." % (rng("busy_all"), rng("busy_node0"), rng("busy_node1"))))
    else:
        items.append(f2("Machine load before the runs: Insufficient data (the read-out holds no load line for %d of %d runs)." % (len(runs) - len(loads), len(runs))))
    items.append(f2(
        "Limits of the runs of tron. AMX is off, so that both CPUs run the same loop code. The production runs of the Intel CPU have AMX on. The cells differ: the AMD "
        "capture ran 2 engines with 8 users, and this capture ran 1 engine with 4 users. Besides the engine no load ran on our half of the machine. The capture looked "
        "at a state in which the Intel machine shows no loss in time (the rate above). So it can show that the signs of the AMD delay are absent in that state. It "
        "cannot show what the Intel CPU does in a state with a loss: the capture under the copy load looks at such a state. The test is small: {ic_runs_slow} runs for "
        "each offset on one machine. Its result is an observation. It is not a proof."))
    out.append(li(items))
    # ---- the chart ----
    ch = chart_cpus(G, D, E)
    kc = D.get("kc_a") or {}
    gap = None
    if kc.get("slow") and kc.get("fast") and kc["slow"].get("n") and kc["fast"].get("n"):
        p1, p2 = kc["slow"]["l1tlb"] / kc["slow"]["n"], kc["fast"]["l1tlb"] / kc["fast"]["n"]
        se = math.sqrt(p1 * (1 - p1) / kc["slow"]["n"] + p2 * (1 - p2) / kc["fast"]["n"])
        gap = abs(p1 - p2) / se if se else None
    take = ("Insufficient data: one side has no run." if E["state"] == "one-side" else
            "On the Intel CPU none of the three values differs between the two offsets by the rule." + (
                " On the AMD CPU the slow offset has more cache misses and a longer wait." if gap is not None else "") + (
                " The TLB values of the AMD CPU rest on %s and %s samples, and their gap is %.1f counting errors (est., 1 standard deviation from the sample counts)." % (
                    G.f_int(kc["slow"]["l1tlb"]), G.f_int(kc["fast"]["l1tlb"]), gap) if gap is not None else "") if nd == n else
            "The table below gives the word of the rule for each Intel measure.")
    out.append(G.figure(ch, f2(take), f2(
        "Figure 57. Ring: fast offset (2,304). Dot: slow offset (512). AMD CPU: the capture on tron on andoria-07 (IBS samples, 2 engines with 8 users)" + ref_amd +
        ". Intel CPU: the capture on tron on delphi-3b35 (load samples and precise samples, 1 engine with 4 users)" + ref + ". The same build and the same two offsets on "
        "both machines. Each panel compares the two offsets within one CPU: the loads differ, and the two CPUs report their samples in different ways. Second panel, "
        "Intel CPU: reads that missed the first-level TLB and hit the second level. Third panel: the AMD samples report the wait after a miss of the first-level "
        "cache, as a mean over all sampled reads (a hit counts 0). The Intel samples report the cache latency of every read (a hit counts about 5 cycles).")))
    # ---- the verdict line ----
    out.append("<p>%s</p>" % f2("The verdict line of the read-out, word for word: <q>%s</q>" % br(G.esc(E["verdict"]))))
    if E["problems"]:
        ps = [str(x) for x in E["problems"]]
        named = [x.split(":")[0] for x in ps]
        sides = [(runs.get(x) or {}).get("side") for x in named]
        known = all(re.search(r"kmem: \d+ K-row loads whose row start is not a multiple of 256", x) for x in ps)
        t = ("The read-out script prints that line when one of its checks reports a problem. It reports {ic_problems_n}: <q>" + "</q>, <q>".join(br(G.esc(x)) for x in ps) + "</q>.")
        if known:
            if len(ps) == 1 and sides[0] in ("slow", "fast"):
                t += " <code>%s</code> is the name of one of the runs at the %s offset." % (G.esc(named[0]), sides[0])
            t += (" <code>kmem</code> is the list of the load samples. A K row holds 256 bytes in 4 cache lines of 64 bytes, and each of the 4 instructions reads one of "
                  "these lines. For each sample the check takes the data address and subtracts the place of that line in the row (0, 64, 128 or 192 bytes). The result "
                  "must be a multiple of 256 bytes (the start of a K row).")
            q = record_quote(md, r"A data address of 16 is not a place in the K rows\.\s+So perf gave this one sample a wrong data address\.")
            if q:
                t += " The capture record says about the sample that fails (its section 15.6): <q>%s</q>" % br(G.esc(" ".join(q.split())))
            t += (" The sample stays in the measures. The list of the conditions for a run that counts (record, section 4.1) does not name this check. The read-out "
                  "script has it as one more check, and every problem line gives <q>NO VERDICT</q>. The capture session keeps that line as the result of its rule and adds "
                  "no rule after the run.")
        out.append("<p>%s</p>" % f2(t + (" The words of the measures below do not depend on the verdict line." if known else
                                         " By the rule of the record a run with a problem does not count. The words below are shown for the record.")))
    # ---- the main measures ----
    head = ["Measure", "Unit", "Slow offset, one value for each run", "Fast offset, one value for each run", "Slow mean", "Fast mean", "Slow / fast", "Yardstick",
            "3 counting errors (est.)", "Word of the rule"]
    n_ctr = sum(1 for k_, m in E["main"] if not k_.startswith("k_"))
    out.append("<p>%s</p>" % f2(
        "The rule names {ic_main_n} main measures. Only they decide the verdict line. Two units need care. A K row holds 4 cache lines, so the loop reads it with 4 "
        "loads. The %d counter rows are for each 1,000 K rows read. The %d sample rows count single loads of K-row data, which this page calls K-row reads: 4 of them "
        "read one K row. The counter rows count the events of all user-mode code of the worker threads (the threads of the engine that run the dot-product loop). The "
        "read-out divides each count by a work counter of the same window (512-bit arithmetic instructions) and converts it to K rows read with one factor for all "
        "runs:" % (n_ctr, len(E["main"]) - n_ctr)))
    out.append(G.table(head, measure_rows(G, E["main"]), num_from=2))
    sg = sample_gap(d["measures"], "offset")
    if sg:
        out.append("<p>%s</p>" % f2(sg))
    wide = counter_spread(E["main"])
    if wide:
        out.append("<p>%s</p>" % f2(
            "The %d counter rows have no counting error, so their word rests on the %s values for each offset alone. In %d of them (%s) the two runs of one offset lie "
            "%.2f to %.2f yardsticks apart. So these rows can show a difference that is clearly larger than the yardstick. They cannot exclude a difference of the size "
            "of the yardstick." % (n_ctr, "{ic_runs_slow}", len(wide), ", ".join(SHORT.get(k, k) for k, _ in wide), min(r for _, r in wide), max(r for _, r in wide))))
    rest = [(k, m) for k, m in d["measures"].items() if not m.get("main")]
    odd = [(k, m) for k, m in rest if clean(m) and (m.get("word") or "").startswith("differs")]
    M = d["measures"]
    if len(odd) == 1 and odd[0][0] == "ctr_addr_alias":
        m = odd[0][1]
        lo = m["slow_mean"] < m["fast_mean"]
        alls = [clean(M.get(k)) for k in ("ctr_l1_hit", "ctr_l1_miss", "ctr_fb_hit")]
        share = (lambda side: 100.0 * m[side + "_mean"] / sum(a[side + "_mean"] for a in alls)) if all(alls) else None
        kb, cyc = clean(M.get("k_blocked")), clean(M.get("ctr_cycles_w123"))
        t = ("One measure outside the main ones differs by the rule: the counter <code>LD_BLOCKS.ADDRESS_ALIAS</code>. It counts reads that the CPU held back. The cause "
             "is an earlier store with the same low 12 address bits (the same place inside a 4 KiB page). The slow offset has %s of them: %s against %s for each 1,000 K "
             "rows read (ratio %.3f, the runs of the two offsets do not overlap)." % ("fewer" if lo else "more", fmt(m["slow_mean"]), fmt(m["fast_mean"]), m["ratio"]))
        if share:
            t += (" The counter covers all reads of the worker threads: the two values are %.2f %% and %.2f %% of them (est. from the three counters that split the reads: hit in the "
                  "first-level cache, line found in a fill buffer, neither)." % (share("slow"), share("fast")))
        if kb:
            t += " At the K-row reads the samples resolve no difference (%.3f %% against %.3f %%, word <q>%s</q>)." % (
                kb["slow_mean"], kb["fast_mean"], G.esc(WORD.get(kb.get("word"), kb.get("word") or "no word")))
        if cyc and cyc.get("yardstick"):
            cost = 7.0 * abs(m["slow_mean"] - m["fast_mean"])
            t += (" The cycles row cannot show a cost of this size: at 7 cycles for each event (est., the value of the capture record, section 15.8) the difference is "
                  "about %s cycles for each 1,000 K rows read (est.), which is %.0f %% of the yardstick of the cycles (ratio of the cycles: {ic_cycles_ratio})." % (
                      G.f_int(round(cost, -1)), 100.0 * cost / cyc["yardstick"]))
        h3 = [o for h in H for o in h["odd"] if o["name"] == "addr_alias"]
        if h3 or E.get("load_state") == "done":
            t += " The same counter differs in other parts of the capture:"
            if h3:
                t += " in the long C program at level 3 (%s at offset %s against %s at %s)" % (fmt(h3[0]["a"]), G.f_int(h3[0]["at"]), fmt(h3[0]["b"]), G.f_int(h3[0]["ref"]))
            if E.get("load_state") == "done" and load_word(E, "1088", "ctr_addr_alias").startswith("differs"):
                t += (", and " if h3 else " ") + "under the copy load, where the slow W place has more of them ({icl_alias_1088_slow} against {icl_alias_1088_fast})"
            t += ". So it follows the place of the arrays and not a time effect (capture record, section 15.8)."
        out.append("<p>%s</p>" % f2(t))
    elif odd:
        one = lambda k, m: "%s: %s at the slow offset against %s at the fast offset (%s)" % (
            PLAIN.get(k) or G.esc(m.get("title") or k), fmt(m["slow_mean"]), fmt(m["fast_mean"]), G.esc(UNIT.get(m.get("unit"), m.get("unit") or "no unit")))
        out.append("<p>%s</p>" % f2(
            ("One measure outside the main ones differs by the rule. " if len(odd) == 1 else "%d measures outside the main ones differ by the rule. " % len(odd)) +
            ". ".join(x[0].upper() + x[1:] for x in (one(k, m) for k, m in odd)) + ". The ratio of the cycles of the worker threads is {ic_cycles_ratio} (table above)."))
    if rest:
        out.append('<details><summary>The %d other measures of the read-out (shown, not main)</summary><p>%s</p>%s</details>' % (
            len(rest), f2("The rows that count cycles of waiting have the yardstick of the cycles row: 1.17 % of the cycles of the worker threads."),
            G.table(head, measure_rows(G, rest), num_from=2)))
    # where the data of the K-row loads came from, both sides pooled over their runs
    km = d.get("kmem") or {}
    shead, srows = source_rows(G, [([side + " offset"], [((km.get(r) or {}).get("cls") or {}).get("k") for r in E["side_runs"][side]]) for side in ("slow", "fast")])
    if srows:
        out.append("<p>%s</p>" % f2("Where the data of the sampled K-row reads came from. The samples of the runs of a side are pooled, and each sample is weighted by "
                                    "the count of loads between two samples:"))
        out.append(G.table(["Side"] + shead, srows, num_from=1))
    # ---- the long C program without load threads ----
    if H:
        out.append("<p>%s</p>" % f2(
            "The capture also ran the long C program kvhello on the Intel CPU, in %d parts, with no load threads on other cores. In each part the array W (the array that "
            "the softmax step writes) stands at an offset that is slow on the AMD CPU, against an offset that is fast there. Level 4 holds tron's exact step after the row "
            "loop. The read-out of each part ends with these lines, word for word:" % len(H)))
        out.append(li("%s. <q>%s</q> <q>%s</q>" % (h["what"], G.esc(h["verdict"] or "no verdict line"), G.esc(h["problems"] or "no line on problems")) for h in H))
        notes = []
        mains = [h["main"] for h in H if h["main"]]
        if mains and all(x == mains[0] for x in mains) and mains[0] == ["visit time", "cycles", "l1_miss", "l2_miss", "l3_miss", "stlb_hit", "walk_done"]:
            notes.append("The 7 main measures of the counter read-outs are the visit time, the clock cycles, the misses of the first-level, the second-level and the "
                         "third-level cache, the misses of the first-level TLB that hit the second level, and the page walks.")
        lats = [h for h in H if h["lat"] and "NOT DECIDED" in h["verdict"] and "k_cache_lat" in h["verdict"]]
        if lats:
            notes.append("<code>k_cache_lat</code> is the mean cache latency of a sampled K-row read. " + " ".join(
                "%s: %.2f against %.2f cycles, and 3 counting errors (%.2f cycles) lie above the yardstick (%.2f cycles)." % (
                    h["what"].split(",")[0], h["lat"]["slow"], h["lat"]["fast"], h["lat"]["err3"], h["lat"]["yard"]) for h in lats) +
                " So the rule cannot say <q>no difference</q> there. The two means lie %.1f %% apart at most." % max(
                    100.0 * abs(h["lat"]["slow"] / h["lat"]["fast"] - 1.0) for h in lats))
        for h in H:
            for o in h["odd"]:
                notes.append("%s: one measure outside the main ones differs by the rule, %s. It reads %s at offset %s against %s at %s, for each 1,000 K rows read." % (
                    h["what"].split(",")[0], "the counter <code>LD_BLOCKS.ADDRESS_ALIAS</code> (see above)" if o["name"] == "addr_alias" else "<code>%s</code>" % G.esc(o["name"]),
                    fmt(o["a"]), G.f_int(o["at"]), fmt(o["b"]), G.f_int(o["ref"])))
        if notes:
            out.append(li(f2(x) for x in notes))
    # ---- the predictions and the limits of the record ----
    P10 = G.load_text("part10")
    lim = md_section(md, r"^### 2\.9 What the capture can show, and what it cannot$")
    pred = md_section(md, r"^## 3\. Predictions, fixed .*$")
    for title, block in (("Predictions of the capture record for the runs of tron, word for word (fixed before the first run)", pred),
                         ("What the capture can show, and what it cannot (capture record, word for word)", lim)):
        if block:
            body = "\n".join(x for x in block.split("\n") if not x.startswith("#"))
            body = re.sub(r"^(\d+)\. ", r"- \1. ", body, flags=re.M)
            body = re.sub(r"\[Ref (\d+)\]", r"[record Ref \1]", body)
            out.append('<details><summary>%s</summary><p>%s</p>%s</details>' % (title, f2(
                "Words of the record: L1 = first-level cache. DTLB = first level of the TLB for data. STLB = its second level. Part A = the capture on tron. Part B = the "
                "capture on the long C program. fp512 = the work counter (512-bit arithmetic instructions). kmem = the list of the load samples. bf16 = the 16-bit number format of the K rows. A K-row read of the record is one K row read once (4 loads). A K-row load of the record "
                "is one of these loads, which this page calls a K-row read. A mark [record Ref n] names a reference of the record, not of this page."),
                P10.md_html(G, body)))
    oc = outcomes(E, H)
    if oc and pred:
        out.append("<p>%s</p>%s" % (f2("Outcome of the 7 predictions for the runs of tron, read by the main session from the read-outs (the capture record gives no list of "
                                       "outcomes):"), li(f2(x) for x in oc)))
    # ---- the C program under the copy load (after the texts on tron and on the long C program) ----
    out.append(load_part2(I, D, G, f2, li, ref) or "")
    return "".join(out)


def new6(H):
    """The outcome of the prediction that replaced prediction 6 (capture record, section 12), from the read-outs of the long C program."""
    if not H:
        return ""
    n_odd, n_und = sum(len(h["odd"]) for h in H), sum(1 for h in H if "NOT DECIDED" in h["verdict"])
    counters_same = all("NO difference" in h["verdict"] for h in H if h["main"])
    t = " By the read-outs above no main measure of the counters differs." if counters_same else " The verdict lines above give the words of the counters."
    if n_odd:
        t += " %d %s outside the main ones %s by the rule, so the new prediction did not hold as written." % (
            n_odd, "measure" if n_odd == 1 else "measures", "differs" if n_odd == 1 else "differ")
    elif counters_same and not n_und:
        t += " It held."
    if n_und:
        t += " The cache latency of the samples is not resolved in %d read-outs." % n_und
    return t


def outcomes(E, H):
    """The outcome of each of the 7 predictions of the capture record, section 3, from the read-out of the tron capture.
    Returns None when a needed value is missing."""
    M = (E.get("d") or {}).get("measures") or {}
    need = {k: clean(M.get(k)) for k in ("ctr_cycles_w123", "k_not_l1", "k_cache_lat", "k_instr_lat")}
    rr = (E.get("d") or {}).get("rate_rounds_1_3") or {}
    if not all(need.values()) or not rr.get("slow") or not rr.get("fast"):
        return None
    held = lambda ok: "It held" if ok else "It failed"
    dr = 100.0 * (rr["slow"] - rr["fast"]) / rr["fast"]
    cy = 100.0 * (need["ctr_cycles_w123"]["ratio"] - 1.0)
    pts = need["k_not_l1"]["slow_mean"] - need["k_not_l1"]["fast_mean"]
    lat = [100.0 * (need[k]["ratio"] - 1.0) for k in ("k_cache_lat", "k_instr_lat")]
    out = [
        "1 (decode rate within 0.5 %%): %+.2f %%. %s." % (dr, held(abs(dr) < 0.5)),
        "2 (cycles within 1.17 %%): %+.2f %%. %s." % (cy, held(abs(cy) < 1.17)),
        "3 (K-row reads not from the first-level cache within 0.4 percentage points): %+.3f points. %s." % (pts, held(abs(pts) < 0.4)),
        "4 (no TLB measure differs): the three TLB measures " + ("have the word <q>no difference</q>. It held." if tlb3_same(E) else
                                                                "do not all have the word <q>no difference</q>. It failed."),
        "5 (cache latency and instruction latency within 5 %%): %+.1f %% and %+.1f %%. %s." % (lat[0], lat[1], held(all(abs(x) < 5.0 for x in lat))),
        "6 (long C program at level 1 and level 2): not tested. The record replaced that part before the first run (its section 12) and fixed a new prediction: no "
        "measure differs between the two W offsets at level 4 and at level 3." + new6(H),
        "7 (verdict lines): the prediction names the line <q>NO difference ... in any of the 12 main measures</q> for tron, and a line for the part of the long C "
        "program that the record replaced. " + (
            "The read-out printed <q>NO VERDICT</q>, so it failed as written. All {ic_main_n} main measures have the word <q>no difference</q>."
            if E.get("state") == "problems" else "The read-out printed: <q>%s</q>." % (E.get("verdict") or "no line")),
    ]
    return out


def failed_predictions(E, I):
    """The predictions of the capture record that failed, for the list of part 2, section 9: [(what was predicted, the
    outcome, which starts with "failed")]. The capture session wrote these predictions before its runs. The outcomes are
    read by the main session from the read-outs (the record gives no list of outcomes)."""
    out = []
    if E.get("state") not in ("done", "problems"):
        return out
    n, nd, df, nr, de, other = summary(E)
    who = "Capture on the Intel CPU (prediction of the capture session), "
    if E["state"] == "problems":
        out.append((who + "tron, prediction 7: the read-out ends with the verdict line \"NO difference ... in any of the 12 main measures\"",
                    "failed as written. The read-out printed \"NO VERDICT\" (" + problem_words(E) + ")." + (
                        " All {ic_main_n} main measures have the word \"no difference\"" if nd == n else " " + main_words(E)[0].upper() + main_words(E)[1:])))
    H = hello_facts(I)
    odd = [(h, o) for h in H for o in h["odd"]]
    if odd:
        out.append((who + "long C program, the prediction that replaced prediction 6: no measure differs between the two W offsets at level 4 and at level 3",
                    "failed as written. %s outside the main ones %s by the rule: %s" % (
                        "One measure" if len(odd) == 1 else "%d measures" % len(odd), "differs" if len(odd) == 1 else "differ", ", ".join(
                            "%s at %s (%s at offset %s against %s at %s, for each 1,000 K rows read)" % (
                                "the reads that an earlier store with the same low 12 address bits blocked" if o["name"] == "addr_alias" else o["name"],
                                h["what"].split(",")[0].lower(), fmt(o["a"]), "{:,}".format(o["at"]), fmt(o["b"]), "{:,}".format(o["ref"])) for h, o in odd))))
    if E.get("load_state") == "done":
        b = (E.get("load_pct") or {}).get("2816") or {}
        if b.get("visit") is not None and abs(b["visit"]) >= 0.6:
            out.append((who + "C program under the copy load, prediction 2, second half: with the query row source at 2,816 the two W places differ by less than "
                        "0.6 % between processes",
                        "failed in the runs without the capture tool ({icl_visit_2816}, 2 runs for each side). The runs under the capture tool show "
                        "{icl_counters_2816} and {icl_sampling_2816}"))
        M2 = ((E.get("load") or {}).get("measures") or {}).get("2816") or {}
        dif = [k for k, m in M2.items() if m.get("main") and (m.get("word") or "").startswith("differs")]
        if dif:
            d_, n_ = load_main_diff(E, "2816")
            out.append((who + "C program under the copy load, prediction 4: with the query row source at 2,816 no main measure differs",
                        "failed. %d of the %d main measures %s there" % (d_, n_, "differs" if d_ == 1 else "differ") + (
                            ": the reads that an earlier store with the same low 12 address bits blocked ({icl_alias_2816_slow} against {icl_alias_2816_fast} for "
                            "each 1,000 K rows read)" if dif == ["ctr_addr_alias"] else "")))
    return out


def load_rows(G, M, keys):
    """Table rows of the capture under the copy load: the measures with the given keys, with plain titles and units."""
    rows = []
    for key in keys:
        m = M.get(key)
        if not m:
            continue
        c = clean(m)
        title, unit = LOAD_TITLE.get(key) or (G.esc(m.get("title") or key), "")
        one = lambda vs: " ".join(fmt(v) for v in vs) if vs else "none"
        rows.append([title, unit, one(m.get("slow")), one(m.get("fast")), fmt(m["slow_mean"]) if c else "no value", fmt(m["fast_mean"]) if c else "no value",
                     ("%.3f" % m["ratio"]) if c and m.get("ratio") is not None else "no value",
                     fmt(m["yardstick"]) if m.get("yardstick") is not None else "none", err3(key, m),
                     NOWRAP % G.esc(WORD.get(m.get("word"), m.get("word") or "no word")).replace("offset", "place")])
    return rows


def source_rows(G, groups):
    """Rows of a table "where the data of the sampled K-row reads came from". groups = [(first cells, [cls.k dicts of the
    sample runs of a side])]. Returns (header tail, rows). A run without samples is not in the list of a side, and the
    column "Runs" says how many runs a row holds. The column "Other source" shows only when a row has such samples."""
    accs = []
    for first, parts in groups:
        parts = [a for a in parts if a and a.get("w")]
        acc = {}
        for a in parts:
            for key, v in a.items():
                if isinstance(v, (int, float)):
                    acc[key] = acc.get(key, 0) + v
        if acc.get("w"):
            accs.append((first, len(parts), acc))
    other = any(100.0 * a.get("other", 0) / a["w"] >= 0.005 for _, _, a in accs)
    rows = []
    for first, n_runs, acc in accs:
        pct = lambda key: pct_small(100.0 * acc.get(key, 0) / acc["w"])
        # the tool prints the cache latency as the weighted sum over all samples divided by the weight of all samples
        rows.append(first + [str(n_runs), G.f_int(acc["n"]), pct("L1"), pct("LFB"), pct("L2"), pct("L3"), pct("RAM")] + ([pct("other")] if other else []) +
                    [pct("tlb_miss"), "%.2f" % (acc.get("lat", 0) / acc["w"])])
    head = (["Runs", "Samples", "First-level cache", "Line on its way into the first-level cache (fill buffer)", "Second-level cache", "Third-level cache", "Memory"] +
            (["Other source"] if other else []) + ["Missed the second-level TLB", "Mean cache latency, cycles"])
    return head, rows


def load_outcomes(E):
    """The outcome of each of the 5 predictions of the capture record, section 14.3, from the read-outs of the capture
    under the copy load. Returns None when a needed value is missing. The ranges are the ones of the record."""
    pc = E.get("load_pct") or {}
    M = (E.get("load") or {}).get("measures") or {}
    if not all(pc.get(q) and all(pc[q].get(k) is not None for k in ("pair", "visit", "counters", "sampling")) for q, _ in LOAD_Q):
        return None
    a, b = pc["1088"], pc["2816"]
    held = lambda ok: "It held" if ok else "It failed"
    out = ["1 (stock program: +1.5 to +2.1 %% of the visit time with the source at 1,088, and -0.6 to +0.1 %% at 2,816): %+.2f %% and %+.2f %%. %s." % (
        a["pair"], b["pair"], held(1.5 <= a["pair"] <= 2.1 and -0.6 <= b["pair"] <= 0.1))]
    ok_a, ok_b = 1.0 <= a["visit"] <= 2.5, abs(b["visit"]) < 0.6
    out.append("2 (between processes: +1.0 to +2.5 %% at 1,088, and less than 0.6 %% at 2,816): %+.2f %% at 1,088 in the runs without the capture tool. %s there. At "
               "2,816 these runs differ by %+.2f %%. %s there. Under the capture tool the values at 2,816 are %+.2f %% (counters) and %+.2f %% (sampling)." % (
                   a["visit"], held(ok_a), b["visit"], held(ok_b), b["counters"], b["sampling"]))
    out.append("3 (no TLB measure differs at either place of the source): " + (
        "all %d TLB measures have the word <q>no difference</q> at both places. It held." % len(LOAD_TLB) if load_tlb_same(E) else
        "the TLB measures do not all have the word <q>no difference</q>. It failed."))
    main = [(k, m) for k, m in (M.get("2816") or {}).items() if m.get("main")]
    dif = [k for k, m in main if (m.get("word") or "").startswith("differs")]
    nres = [k for k, m in main if m.get("word") in ("not resolved", "not decided")]
    name = lambda k: (LOAD_TITLE.get(k) or (k,))[0].split(" (counter")[0]
    t4 = "4 (source at 2,816: no main measure differs): "
    if not dif:
        t4 += "no main measure has the word <q>differs</q>. It held."
    else:
        t4 += "%d of the %d main measures %s: %s. It failed." % (len(dif), len(main), "differs" if len(dif) == 1 else "differ",
                                                             ", ".join(name(k)[0].lower() + name(k)[1:] for k in dif))
    if nres:
        t4 += " %d more %s not resolved (%s)." % (len(nres), "is" if len(nres) == 1 else "are", ", ".join(name(k)[0].lower() + name(k)[1:] for k in nres))
    out.append(t4)
    M1 = M.get("1088") or {}
    w = lambda k: (M1.get(k) or {}).get("word") or "no word"
    pct = lambda k: (100.0 * (M1[k]["ratio"] - 1.0)) if clean(M1.get(k)) and M1[k].get("ratio") else None
    if all(pct(k) is not None for k in ("ctr_stalls_l1d_miss", "k_cache_lat", "ctr_fb_hit", "ctr_l1_miss")):
        yes = [x for x, k in (("the cycles in which the core executed nothing while a read waited for a line that was not in the first-level cache (%+.1f %%)" % pct("ctr_stalls_l1d_miss"),
                               "ctr_stalls_l1d_miss"), ("the mean cache latency of a sampled K-row read (%+.1f %%)" % pct("k_cache_lat"), "k_cache_lat")) if w(k).startswith("differs, slow higher")]
        no = [x for x, k in (("the reads that found their line in a fill buffer (%+.1f %%)" % pct("ctr_fb_hit"), "ctr_fb_hit"),
                             ("the reads that found their line neither in the first-level cache nor in a fill buffer (%+.1f %%)" % pct("ctr_l1_miss"), "ctr_l1_miss")) if not w(k).startswith("differs")]
        out.append("5 (a hypothesis, with no predicted value: more reads wait for their cache line at the slow place. The record names four signs that would show it): " +
                   ("with the source at 1,088 the rule gives <q>differs</q> for " + " and for ".join(yes) + "." if yes else "no sign differs by the rule.") +
                   (" It gives <q>no difference</q> for " + " and for ".join(no) + "." if no else ""))
    return out


def load_part2(I, D, G, f2, li, ref):
    """Part 2: the capture of the C program under the copy load (the state in which the Intel CPU shows a place
    effect). Returns HTML, or None while its read-out is not there."""
    E = D.get("p11") or {}
    if E.get("load_state") != "done":
        return None
    L = E["load"]
    md = I.text("intel_capture_record") or ""
    P10 = G.load_text("part10")
    kinds, n_pair, n_cal = E.get("load_kinds") or ({}, 0, 0)
    trial = [int(x) for x in re.findall(r"^\| [0-9: to]+ \| Part trial\d? [^|]*?\((\d+) runs", md_section(md, r"^### 15\.5 State rows after .*$") or "", re.M)]
    out = ["<h4>The C program under the copy load: the state in which the Intel CPU shows a place effect</h4>"]
    out.append("<p>%s</p>" % f2(
        "The runs of tron and of kvhello above have no copy load. So they capture a state in which the Intel CPU shows no place effect. The session "
        "muse-glimmer-e4 also captured the C program kvmini4 (lab copy load6) in the state of the Intel curve of Figure 2: other cores copy memory with "
        "ordinary stores. The predictions and the rule of this capture for the comparison between processes were written before the first run (capture record, "
        "sections 14.3 and 14.4)" + ref + ". " + ("After %d trial runs, which count in no result, the session" % sum(trial) if trial else "After trial runs, which count in no result, the session") +
        " changed the capture window, the sample counts and one condition of the rule for the pair runs (record, sections 15.3 and 15.4). The test is small. Each "
        "measure has 2 runs for each side, on one machine. The capture tool counts the events in 3 groups and takes the samples in 2 forms. A group is the set of events that the "
        "tool counts together in one run. Each group and each form has its own 2 runs for each side. The clock cycles and the instructions are in all 3 groups, so "
        "they have 6 runs for each side. The result of the test is an observation. It is not a proof."))
    out.append(li([
        f2("What ran: 12 lab threads on the CPUs 96 to 107. 72 copy threads run on the 36 cores 108 to 143, 2 hardware threads on each core. Each copy thread reads "
           "64 bytes and writes them with an ordinary store ({icl_stream_rng} for each thread, as the mean of the copy threads of a run). The softmax array W starts "
           "at offset 2,560 of its 4 KiB page (slow place) or at offset 1,088 (fast place). The query row source starts at offset 1,088 or at offset 2,816 of a 4 KiB "
           "page. At 1,088 the scan of Figure 2 gave a place effect of {q_i_at_1088} for each visit. At 2,816 the effect of that scan lies inside {q_i_zero_us}. The "
           "K rows and the V rows lie on pages of 1 GiB."),
        f2("One W place for each process. The stock program changes the W place every 1,024 visits, so a counter cannot be split by place inside one process. "
           "Each measured process therefore keeps one W place, and the two places are compared between processes: {icl_runs_1p} runs (%d under the counters, %d under "
           "the sampling, %d without the capture tool). The run list holds {icl_runs} runs: these, %d runs of the stock program and %d calibration runs without copy "
           "threads." % (kinds.get("c", 0), kinds.get("s", 0), kinds.get("t", 0), n_pair, n_cal)),
        f2("The capture tool is perf, the Linux tool that counts events and takes samples. It is attached to the 12 lab threads only. Each count is divided by a "
           "work counter of the same thread and the same window. The work counter is the count of 512-bit arithmetic instructions. One visit reads a K row 1,024 times (64 K rows, 16 query rows), with 4 loads each time. The counter rows are for each 1,000 K rows read. "
           "The sample rows count single loads, which this page calls K-row reads."),
    ]))
    # the method check
    pc = E.get("load_pct") or {}
    if E.get("load_txt") and all(pc.get(q) and all(pc[q].get(k) is not None for k in ("pair", "visit", "counters", "sampling")) for q, _ in LOAD_Q):
        rows = [[qt, "{icl_pair_%s}" % q, "{icl_visit_%s}" % q, "{icl_counters_%s}" % q, "{icl_sampling_%s}" % q] for q, qt in LOAD_Q]
        out.append("<p>%s</p>" % f2("First the record checks its method: does a comparison between processes show the place effect that one process shows? The table gives "
                                    "the visit time with W at 2,560 against W at 1,088, in percent of the fast side."))
        out.append(G.table(["Place of the query row source", "Stock program (both places inside one process)", "Between processes, without the capture tool (2 runs "
                            "for each side)", "Between processes, under the counters (6 runs for each side)", "Between processes, under the sampling (4 runs for each side)"],
                           [[f2(c) for c in r] for r in rows], num_from=1))
        a, b = pc["1088"], pc["2816"]
        rest = [b[k] for k in ("pair", "counters", "sampling")]
        v28 = clean((L["measures"].get("2816") or {}).get("visit_time"))
        out.append("<p>%s</p>" % f2(
            ("With the source at 1,088 all four comparisons show the slow place %s to %s slower." % (G.f_pct(min(a.values())), G.f_pct(max(a.values())))
             if min(a.values()) > 0 else "With the source at 1,088 the four comparisons do not all show the slow place slower.") +
            " With the source at 2,816 the 2 runs for each side without the capture tool differ by {icl_visit_2816}." + (
                " There the 2 slow runs lie %s ns apart, and the means of the two sides lie %s ns apart." % (
                    G.f_int(abs(v28["slow"][0] - v28["slow"][1])), G.f_int(abs(v28["slow_mean"] - v28["fast_mean"])))
                if v28 and len(v28.get("slow") or []) == 2 else "") +
            " The stock program and the 10 other runs for each "
            "side lie within %s to %s there. The capture record reads the value of the 2 runs as a difference between processes with the same settings (its section "
            "15.8)." % (G.f_pct(min(rest)), G.f_pct(max(rest))) + (
                " The rule gives the comparison of the runs without the capture tool the word <q>differs, slow higher</q> at both places of the source%s." % (
                    (" (its yardstick is %.1f %% of the fast mean)" % (100.0 * v28["yardstick"] / v28["fast_mean"])) if v28 and v28.get("yardstick") else "")
                if all((((L["measures"].get(q) or {}).get("visit_time") or {}).get("word") or "").startswith("differs, slow higher") for q, _ in LOAD_Q) else "")))
    v = L.get("verdict") or {}
    out.append("<p>%s</p>" % f2("The two verdict lines of the read-out, word for word (its last line: <q>PROBLEMS: %s</q>):" % (
        "none" if not L.get("problems") else br(G.esc("; ".join(str(x) for x in L["problems"]))))))
    vt = {q: re.search(r"^VERDICT for qsrc at %s .*$" % q, E.get("load_txt") or "", re.M) for q, _ in LOAD_Q}
    out.append(li(["<q>%s</q>" % G.esc(vt[q].group(0) if vt[q] else "VERDICT for qsrc at %s: %s" % (q, v.get(q, "no line"))) for q, _ in LOAD_Q]))
    quoted = " ".join([vt[q].group(0) for q, _ in LOAD_Q if vt[q]] + [x for key in ("icap_pair_txt", "icap_pair_posthoc_txt") if key in I.spec
                                                                    for x in (I.text(key) or "").split("\n") if x.startswith("RESULT for qsrc at")])
    named = [k for k in LOAD_TITLE if re.search(r"\b%s\b" % re.escape(k), quoted)]
    if named:
        out.append("<p>Words of the quoted lines of this part: qsrc = the query row source. %s</p>" % " ".join(
            "<code>%s</code> = %s." % (k, LOAD_TITLE[k][0][0].lower() + LOAD_TITLE[k][0][1:]) for k in named))
    c3 = [clean(L["measures"]["1088"].get(k)) for k in ("ctr_l1_hit", "ctr_fb_hit", "ctr_l1_miss")]
    if all(c3) and c3[1]["slow_mean"] > c3[2]["slow_mean"] and c3[1]["fast_mean"] > c3[2]["fast_mean"]:
        out.append("<p>%s</p>" % f2(
            "Three counters of the tables sort the reads of the lab threads by the place where a read found its line: the first-level cache, a fill buffer, or neither of "
            "the two (counter <code>MEM_LOAD_RETIRED.L1_MISS</code>). The third counter does not hold the second: the second is "
            "the larger one. With the source at 1,088 the three together give %s against %s for each 1,000 K rows read (slow W place against fast W place)." % (
                "{:,.1f}".format(sum(c["slow_mean"] for c in c3)), "{:,.1f}".format(sum(c["fast_mean"] for c in c3)))))
    head = ["Measure", "Unit", "Slow place, one value for each run", "Fast place, one value for each run", "Slow mean", "Fast mean", "Slow / fast", "Yardstick",
            "3 counting errors (est.)", "Word of the rule"]
    for q, qt in LOAD_Q:
        M = L["measures"][q]
        main = [k for k, m in M.items() if m.get("main")]
        shown = [k for k in ("visit_time", "ctr_stalls_l1d_miss", "ctr_bound_on_loads", "ctr_stalls_total", "ctr_cycles_mem_any") if k in M]
        rest = [k for k in M if k not in main and k not in shown]
        # The method check of the rule (capture record, section 14.4) uses the visit time at the place of the source with the stored effect: 1,088.
        check = ("The visit time is the measure of the method check of the rule (capture record, section 14.4). With the source at 1,088 its word must be "
                 "<q>differs, higher at the slow place</q> (in the read-out: <q>differs, slow higher</q>). Otherwise the verdict line of this place is "
                 "<q>NO VERDICT</q>. " if q == "1088" and "visit_time" in shown else "With the source at %s none of them decides the verdict line. " % qt)
        cyc, vis = M.get("ctr_cycles") or {}, M.get("visit_time") or {}
        cyc_rows = [k for k in shown if k != "visit_time"]
        # the counters of cycles among the other measures: the read-out gives them the yardstick of the clock cycles (no relative part of their own)
        cyc_rest = [k for k in rest if k.startswith("ctr_") and cyc.get("yardstick") and not M[k].get("rel") and
                    abs((M[k].get("yardstick") or 0.0) - cyc["yardstick"]) < 1e-6 * cyc["yardstick"]]
        tron_rel = ((((E.get("d") or {}).get("measures") or {}).get("ctr_cycles_w123")) or {}).get("rel")
        yard = ""
        if cyc.get("rel") and cyc.get("yardstick") and vis.get("rel") == cyc["rel"] and cyc_rows and all(
                abs((M[k].get("yardstick") or 0.0) - cyc["yardstick"]) < 1e-6 * cyc["yardstick"] for k in cyc_rows):
            yard = ("In this capture the rule uses %.1f %%%s (capture record, section 14.4). The yardstick of the clock cycles and of every counter of cycles is "
                    "%.1f %% of the fast mean of the clock cycles. This table has %d such counters%s. The yardstick of the visit time is %.1f %% of its "
                    "fast mean. " % (
                        100.0 * cyc["rel"], (" where the runs of tron use %.2f %%" % (100.0 * tron_rel)) if tron_rel else "",
                        100.0 * cyc["rel"], len(cyc_rows), (", and the table of the %d other measures has %d more" % (len(rest), len(cyc_rest))) if cyc_rest else "",
                        100.0 * vis["rel"]))
        else:
            G.warn("capture under the copy load, source at %s: the yardsticks of the cycle rows do not follow one relative part, so the page has no sentence "
                   "on them" % qt)
        out.append("<p>%s</p>" % f2(
            "Query row source at %s. Rows 1 to %d are the main measures of the rule. Rows %d to %d are not main measures: the visit time and %d counters of "
            "cycles. " % (qt, len(main), len(main) + 1, len(main) + len(shown), len(shown) - (1 if "visit_time" in shown else 0)) + check +
            "The columns Yardstick and 3 counting errors are in the unit of their row (percentage points in the percent rows). " + yard +
            "In the column of the counting errors, none means that the row does not rest on samples: a counter and the visit time have no counting error."))
        out.append(G.table(head, load_rows(G, M, main + shown), num_from=2))
        sg = sample_gap(M, "W place")
        if sg:
            out.append("<p>%s</p>" % f2(sg))
        if rest:
            out.append('<details><summary>Query row source at %s: the %d other measures of the read-out</summary>%s</details>' % (
                qt, len(rest), G.table(head, load_rows(G, M, rest), num_from=2)))
    # where the data of the K-row reads came from, the sample runs of a side together
    km = L.get("mem") or {}
    groups = []
    for q, qt in LOAD_Q:
        for w, side in (("2560", "slow"), ("1088", "fast")):
            groups.append(([qt, "W at %s (%s)" % (G.f_int(int(w)), side)],
                           [(vv.get("cls") or {}).get("k") for run, vv in sorted(km.items()) if run.startswith("s-q%s-w%s-mem-" % (q, w))]))
    shead, srows = source_rows(G, groups)
    if srows:
        out.append("<p>%s</p>" % f2("Where the data of the sampled K-row reads came from. The samples of the runs of a side are pooled, and each sample is weighted by "
                                    "the count of loads between two samples. So a last digit can differ from the mean of the run values in the tables above:"))
        out.append(G.table(["Place of the query row source", "Side"] + shead, srows, num_from=2))
    M1, M2 = L["measures"].get("1088") or {}, L["measures"].get("2816") or {}
    word = lambda M, k: (M.get(k) or {}).get("word") or ""
    late = word(M1, "k_not_l1").startswith("differs, slow higher")
    g = E.get("load_cyc_groups")
    reads = []
    if word(M1, "ctr_cycles").startswith("differs, slow higher"):
        reads.append(f2(
            "With the source at 1,088 the slow W place costs {icl_cyc1_1088_diff} more clock cycles for each 1,000 K rows read ({icl_cyc1_1088_slow} against "
            "{icl_cyc1_1088_fast}, 6 runs for each side). That is about 1 cycle for each K row read, or 0.25 cycles for each of its 4 loads. A second counter gives "
            "the cycles in which the core executed nothing while a read waited for a line that was not in the first-level cache. It differs by {icl_stall_1088_diff} for each 1,000 K rows read. Only 2 of the 6 runs for each side counted it." + (
                " In these 2 runs the clock cycles differ by {icl_cyc_1088_g3}, and in the two other pairs of runs by %s and %s. The capture record relates the cycles "
                "of the second counter to the difference of all 6 runs (%.0f %%, its section 15.8). Related to the same 2 runs they are %.0f %% of the difference of the clock cycles." % (
                    G.f_int(g[0]), G.f_int(g[1]), 100.0 * E["load_stall_diff"] / E["load_cyc_diff"], 100.0 * E["load_stall_diff"] / g[2])
                if g and E.get("load_stall_diff") and E.get("load_cyc_diff") and g[2] else "")))
    cache_same = all(word(M1, k) == "no difference" for k in ("ctr_l1_miss", "ctr_l2_miss", "ctr_l3_miss"))
    if late:
        reads.append(f2(
            ("Three counters show no difference by the rule: the reads that found their line neither in the first-level cache nor in a fill buffer, the reads "
             "that missed the second-level cache, and the reads that missed the third-level cache. " if cache_same else "") +
            "More sampled K-row reads did not find their data in the first-level cache: {icl_notl1_1088_slow} against {icl_notl1_1088_fast}. Nearly all of these found "
            "their line on its way into the first-level cache (fill buffer, table above). The mean cache latency of a sampled K-row read is {icl_lat_1088_slow} against "
            "{icl_lat_1088_fast} cycles. So at the slow place more K-row reads arrive while their line is still on its way, and the mean wait is longer."))
    else:
        reads.append(f2("The share of the sampled K-row reads that did not come from the first-level cache is {icl_notl1_1088_slow} against {icl_notl1_1088_fast}."))
    fb1, fb2 = clean(M1.get("ctr_fb_hit")), clean(M2.get("ctr_fb_hit"))
    if fb1 and fb2 and fb1.get("ratio"):
        sep = min(fb1["slow"]) > max(fb1["fast"]) or max(fb1["slow"]) < min(fb1["fast"])
        reads.append(f2(
            "With the source at 1,088 the counter of the reads that found their line in a fill buffer shows {icl_fb_1088_slow} against {icl_fb_1088_fast} for each "
            "1,000 K rows read (%+.1f %%). The word of the rule is <q>%s</q>. The yardstick of this counter is 10 %% of the fast value.%s With the source at 2,816 "
            "the values are "
            "{icl_fb_2816_slow} against {icl_fb_2816_fast}." % (100.0 * (fb1["ratio"] - 1.0), G.esc(WORD.get(fb1.get("word"), fb1.get("word") or "no word")),
                                                              " The runs of the two sides do not overlap. With 2 runs for each side that happens by chance in 1 of 3 cases "
                                                              "(capture record, section 4.2)." if sep else "")))
    reads.append(f2("No TLB measure differs at either place of the source. Every TLB measure of this capture looks at reads only. As a mean of the runs of a side, "
                    "{icl_stlb_rng} reads for each 1,000 K rows "
                    "read missed the first-level TLB and hit the second level%s. The K rows and the V rows lie on "
                    "pages of 1 GiB. Not counted: TLB misses of stores and of instructions." % (
                        ", and no sampled K-row read missed the second-level TLB" if all(
                            (clean(M.get("k_stlb_miss")) or {}).get(s) == 0 for M in (M1, M2) for s in ("slow_mean", "fast_mean")) else "")) if load_tlb_same(E) else
                 f2("The TLB measures do not all read <q>no difference</q> (tables above)."))
    al = [word(M, "ctr_addr_alias").startswith("differs") for M in (M1, M2)]
    if all(al):
        reads.append(f2(
            "The reads that an earlier store with the same low 12 address bits blocked differ at both places of the source: {icl_alias_1088_slow} against "
            "{icl_alias_1088_fast} for each 1,000 K rows read with the source at 1,088, and {icl_alias_2816_slow} against {icl_alias_2816_fast} at 2,816." + (
                " The clock cycles differ at 1,088 only (2,816: {icl_cyc_2816_slow} against {icl_cyc_2816_fast}, word <q>no difference</q>). So this counter follows "
                "the W place and not the time effect (capture record, section 15.8)."
                if word(M1, "ctr_cycles").startswith("differs") and word(M2, "ctr_cycles") == "no difference" else "")))
    main2 = [(k, m) for k, m in M2.items() if m.get("main")]
    d2 = [k for k, m in main2 if (m.get("word") or "").startswith("differs")]
    n2 = [k for k, m in main2 if m.get("word") == "not resolved"]
    if d2 == ["ctr_addr_alias"] and sorted(n2) == ["k_cache_lat", "k_instr_lat"]:
        reads.append(f2("With the source at 2,816 no other main measure differs by the rule. The cache latency and the instruction latency are not resolved there."))
    else:
        reads.append(f2("With the source at 2,816 the verdict line above names the measures that differ and the ones that are not resolved."))
    out.append("<p>%s</p>" % f2("What the tables show. These are observations from 2 runs for each side in every counter group and sample form (6 runs for the clock "
                                "cycles), compared between processes on one machine:"))
    out.append(li(reads))
    # the pair runs
    pr, ph = E.get("pair") or {}, E.get("pair_posthoc") or {}
    lines_of = lambda key: [x.strip() for x in ((I.text(key) if key in I.spec else None) or "").split("\n") if x.startswith("RESULT for qsrc at")]
    quote = lambda ls: " ".join("<q>%s</q>" % br(G.esc(x)) for x in ls)
    if pr.get("verdict") and lines_of("icap_pair_txt"):
        thr = sorted(int(x) for r in (pr.get("runs") or {}).values() for p_ in (r.get("problems") or []) for x in re.findall(r"\bTHROTTLE (\d+)", p_))
        n_thr = sum(1 for r in (pr.get("runs") or {}).values() if any(re.search(r"\bTHROTTLE \d+", str(p_)) for p_ in (r.get("problems") or [])))
        lim = E.get("limit") or {}
        out.append("<p>%s</p>" % f2(
            "<b>Both W places inside one process ({icl_pair_runs} pair runs).</b> By the rule of the capture record these runs give no result. The result lines "
            "of the read-out, word for word: " + quote(lines_of("icap_pair_txt")) + " {icl_pair_count} of the {icl_pair_runs} runs count." + (
                " The capture tool reports throttle events in %s (%s to %s for each of them). The rule excludes such a run." % (
                    "every run" if n_thr == len(pr.get("runs") or {}) else "%d of the runs" % n_thr, G.f_int(thr[0]), G.f_int(thr[-1]))
                if thr else "") + (
                " During the capture the kernel had lowered its limit of the sample rate (<code>kernel.perf_event_max_sample_rate</code>) from {ic_limit_before} to "
                "{ic_limit_after} samples for each second. The capture record names this limit as the cause of the throttle events. Its text on the mechanism is a "
                "hypothesis that it did not check on the machine (capture record, sections 15.9 and 15.10)." if thr and lim.get("before") and lim.get("after") else "")))
    if ph.get("verdict") and lines_of("icap_pair_posthoc_txt"):
        t = ("<b>The same pair runs, looked at outside the rule.</b> The session muse-glimmer-e4 made a second read-out after the runs. It treats a throttle event "
             "as a note, and it replaces no result of the rule. In its lines a run counts when it passes the other checks of the rule. Its statements are "
             "observations. Its result lines, word for word: " +
             quote(lines_of("icap_pair_posthoc_txt")) +
             " The two measures that it names count the reads that found their line in a fill buffer, for each 1,000 K rows read: all reads of the lab threads "
             "(<code>lb_fb_hit</code>) and the reads of K-row data (<code>lb_fb_hit_k</code>).")
        runs = ph.get("runs") or {}
        by = {}
        for q, qt in LOAD_Q:
            mine = [r for _, r in sorted(runs.items()) if r.get("q") == int(q) and isinstance(r.get("diff_pct"), (int, float))]
            by[q] = ([r["diff_pct"] for r in mine if r.get("answer")], [(r.get("form"), r["diff_pct"]) for r in mine if not r.get("answer")])
        forms = sorted({str(f) for q in by for f, _ in by[q][1]})
        if all(by[q][0] and by[q][1] for q in by) and len(forms) == 1:
            u1, l1, u2, l2 = by["1088"][0], by["1088"][1], by["2816"][0], by["2816"][1]
            rng = {q: re.search(r"^qsrc at %s: \d+ counted runs: .*; predicted ([+-][0-9.]+) to ([+-][0-9.]+) %%" % q, I.text("icap_pair_posthoc_txt") or "", re.M)
                   for q, _ in LOAD_Q}
            t += (" That read-out uses a run only when the difference of the visit time that the program itself prints lies inside the range that the record "
                  "predicted for the pair runs%s. It "
                  "leaves out the runs of one sample form (code name %s): there the program prints %s with the source at 1,088 and %s at 2,816, so the sampling "
                  "itself changed the timing. The runs that it uses print %s to %s at 1,088 (%d runs) and %s to %s at 2,816 (%d runs)." % (
                      (" (%s to %s %% with the source at 1,088, and %s to %s %% at 2,816: capture record, section 14.7)" % (
                          rng["1088"].groups() + rng["2816"].groups())) if all(rng.values()) else "",
                      G.esc(forms[0]), " and ".join(G.f_pct(x) for _, x in l1), " and ".join(G.f_pct(x) for _, x in l2),
                      G.f_pct(min(u1)), G.f_pct(max(u1)), len(u1), G.f_pct(min(u2)), G.f_pct(max(u2)), len(u2)))
        pm = (ph.get("measures") or {}).get("1088") or {}
        kn, kl = pm.get("k_not_l1") or {}, pm.get("k_cache_lat") or {}
        if all(isinstance(x.get(s), (int, float)) for x in (kn, kl) for s in ("slow_mean", "fast_mean")):
            t += (" Inside one process, with the source at 1,088, %.2f %% against %.2f %% of the sampled K-row reads did not come from the first-level cache, and "
                  "their mean cache latency is %.1f against %.1f cycles (%d runs). That read-out gives %s. So the comparison "
                  "inside one process does not confirm the size of these two differences between processes ({icl_notl1_1088_slow} against {icl_notl1_1088_fast}, and "
                  "{icl_lat_1088_slow} against {icl_lat_1088_fast} cycles)." % (
                      kn["slow_mean"], kn["fast_mean"], kl["slow_mean"], kl["fast_mean"], len(kn.get("slow") or []),
                      ("the word <q>%s</q> for both" % G.esc(kn.get("word") or "no word")) if kn.get("word") == kl.get("word") else
                      ("the words <q>%s</q> and <q>%s</q> for them" % (G.esc(kn.get("word") or "no word"), G.esc(kl.get("word") or "no word")))))
        out.append("<p>%s</p>" % f2(t))
    # the predictions of this part and their outcomes
    pred = md_section(md, r"^### 14\.3 Predictions, fixed .*$")
    if pred:
        body = "\n".join(x for x in pred.split("\n") if not x.startswith("#"))
        body = re.sub(r"^(\d+)\. ", r"- \1. ", body, flags=re.M)
        body = re.sub(r"\[Ref (\d+)\]", r"[record Ref \1]", body)
        out.append('<details><summary>Predictions of the capture record for the capture under the copy load, word for word (its section 14.3)</summary><p>%s</p>%s'
                   '</details>' % (f2("Words of the record: qsrc = the query row source. Stock pair = the stock program, which has both W places inside one process. L1 = "
                                      "first-level cache. A K-row read of the record is one K row read once (4 loads). Run 11 = a run block of the C program on the "
                                      "Intel machine (section 7). A mark [record Ref n] names a reference of the record, not of this page."), P10.md_html(G, body)))
    oc = load_outcomes(E)
    if oc and pred:
        out.append("<p>%s</p>%s" % (f2("Outcome of the 5 predictions for the capture under the copy load, read by the main session from the read-outs (the capture record "
                                       "gives no list of outcomes):"), li(f2(x) for x in oc)))
    ans = md_section(md, r"^### 15\.11 What the capture answers, and what it does not$")
    if ans:
        body = "\n".join(x for x in ans.split("\n") if not x.startswith("#"))
        body = re.sub(r"\[Ref (\d+)\]", r"[record Ref \1]", body)
        out.append('<details><summary>What the capture answers, and what it does not (capture record, section 15.11, word for word)</summary><p>%s</p>%s</details>' % (
            f2("Words of the record: a section number in this block is a section of the capture record. L1, L2, L3 = first-level, second-level and third-level cache. "
               "In this block a K-row read and a K-row load are both one sampled load."),
            P10.md_html(G, body)))
        out.append("<p>%s</p>" % f2("The record calls the Intel effect under the copy load the same kind as the AMD effect in one respect. This page leaves open "
                                    "whether both are one effect (finding 2)."))
        kn = clean(L["measures"]["1088"].get("k_not_l1"))
        if kn and kn.get("ratio") and "counted L1, L2 and L3 misses do not rise" in body and "sampled L1 misses rise" in body:
            out.append("<p>%s</p>" % f2(
                "The quoted sentence on the misses compares two unlike measures. The Intel counters leave out the reads that found their line in a fill buffer. "
                "The AMD value is the share of the sampled K-row reads that missed the first-level cache, and it includes the reads that found a fill of their "
                "line in work (AMD capture record, section 12.3). By the sampled share on both CPUs: the Intel CPU shows {icl_notl1_1088_slow} against "
                "{icl_notl1_1088_fast} in the C program under the copy load (%.2f times), and the AMD CPU {kc_a_slow_miss} against {kc_a_fast_miss} in tron "
                "({kc_a_miss_ratio}). The two programs differ, so the two factors are not a matched pair." % kn["ratio"]))
    return "".join(out)
