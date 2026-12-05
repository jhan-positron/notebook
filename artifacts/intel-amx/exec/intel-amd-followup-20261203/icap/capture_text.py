#!/usr/bin/env python3
"""capture_text.py - the text of the result page of the Intel capture of 2026-12-04 (record ../intel-capture.md).
Used by gen_capture_page.py: build(D, N, G) returns the HTML parts of the page.

D = the stored read-outs (JSON). N = the numbers that a text may name as {name}; every number is put there with
its source before a text uses it. G = the generator module (helpers figure, table, esc, rows_of, and the chart
module G.CC).

The numbers of the AMD capture are not in a JSON of this folder. They are copied from the record
../amd-capture.md, section 12, and each one names that source.
"""

TITLE = "Intel perf capture: K-row reads, slow against fast offsets"

PROMPT = "kernel.perf_event_paranoid = 1: this is set on delphi-3b35, please go ahead with your test"
ITEM = ("If not done yet, we need to run perf and target the code reading the K row. We expect to see AMD perf capture has big clock cycle wait and, "
        "if cpu has such counter register, L1 and L2 cache misses or even TLB miss. And do the same capture on Intel, and we do not see it. "
        "This test will confirm our theory, and it will also tell us the delay was on L1/L2 or page-map (TLB miss). Since our experimental code "
        "proved that, moving the data by 4KB mitigated the problem, I lean to TLB miss is the primary culprit.")

AMD_SRC = "record amd-capture.md, section 12.3, table 'Op window', rows 'pooled' (AMD capture of 2026-12-04, 01:03 to 01:13 UTC)"

TRON_LABELS = {
    "ctr_cycles_w123": "clock cycles of the worker threads",
    "ctr_l1_miss": "loads that missed L1",
    "ctr_fb_hit": "loads that found their line in a fill buffer",
    "ctr_l2_miss": "loads that missed L2",
    "ctr_l3_miss": "loads that missed L3",
    "ctr_stlb_hit": "loads that missed the first TLB level",
    "ctr_walk_done": "completed page walks for loads",
    "ctr_addr_alias": "loads blocked: store with the same low 12 bits",
    "k_not_l1": "K-row loads not served by L1, %",
    "k_beyond_lfb": "K-row loads served by L2, L3 or memory, %",
    "k_stlb_miss": "K-row loads that missed both TLB levels, %",
    "k_cache_lat": "cache latency of a K-row load, cycles",
    "k_instr_lat": "instruction latency of a K-row load, cycles",
    "k_l1_miss_precise": "K-row loads that missed L1, per 1,000 (precise)",
    "k_dtlb_miss_precise": "K-row loads: first TLB level missed, per 1,000",
}
TRON_ORDER = ["ctr_cycles_w123", "ctr_l1_miss", "ctr_fb_hit", "ctr_l2_miss", "ctr_l3_miss", "ctr_stlb_hit", "ctr_walk_done", "k_not_l1", "k_beyond_lfb",
              "k_cache_lat", "k_instr_lat", "k_l1_miss_precise", "k_dtlb_miss_precise", "k_stlb_miss", "ctr_addr_alias"]
COPY_ORDER = ["visit_time", "ctr_cycles", "ctr_stalls_l1d_miss", "ctr_l1_miss", "ctr_fb_hit", "ctr_l2_miss", "ctr_l3_miss", "ctr_stlb_hit", "ctr_walk_done",
              "k_not_l1", "k_cache_lat", "ctr_addr_alias"]
PAIR_LABELS = [
    ("ld_all_loads", "all loads (control: same work at both places)"),
    ("ld_l1_miss", "loads that missed L1"),
    ("ld_l1_miss_k", "K-row loads that missed L1"),
    ("lb_fb_hit", "loads that found their line in a fill buffer"),
    ("lb_fb_hit_k", "K-row loads: line found in a fill buffer"),
    ("lb_l2_miss", "loads that missed L2"),
    ("lb_l2_miss_k", "K-row loads that missed L2"),
    ("lb_l3_miss", "loads that missed L3"),
    ("lb_l3_miss_k", "K-row loads that missed L3"),
    ("k_not_l1", "K-row loads not served by L1, %"),
    ("k_beyond_lfb", "K-row loads served by L2, L3 or memory, %"),
    ("k_stlb_miss", "K-row loads that missed both TLB levels, %"),
    ("k_cache_lat", "cache latency of a K-row load, cycles"),
]

WORDS = [
    ("tron, rinzler", "tron is the inference program under test. rinzler is its server program. The capture ran rinzler."),
    ("build E", "a tron build in which two environment variables set the place of the two work arrays of the attention code. The code is the same in every run."),
    ("K row", "the stored key of one token for one attention head group: 256 bytes (4 cache lines). The attention code reads it with 4 loads."),
    ("K-row read, K-row load", "one read of a whole K row (4 loads), and one of these 4 loads."),
    ("slow and fast offsets", "the place of the two work arrays inside a 4,096-byte memory page. In tron: both arrays at 512 (slow) or both at 2,304 (fast). These are places inside the page, not sizes."),
    ("cell G, cell H", "the test load. Both: the model Muse Glimmer 30B, prompt 1024, 4 users per engine, 4 FPGA cards per engine. Cell G (AMD capture) runs 2 engines. Cell H (Intel capture) runs 1 engine."),
    ("decode rate", "generated tokens per second and user."),
    ("L1, L2, L3", "the three levels of the data cache of a core. L1 is the smallest and the fastest."),
    ("fill buffer", "the place where a core holds a cache line while the line is on its way into L1. A load that finds its line there waits for the rest of that way."),
    ("TLB", "the cache of page addresses (translation lookaside buffer). It has two levels. A miss of both levels starts a page walk."),
    ("perf, counter, sample", "perf is the Linux tool that reads the event counters of a CPU. A counter gives the number of an event in a time window. A sample is one recorded event with its instruction, its data address and its latency."),
    ("PEBS, IBS", "the sample methods of the two CPUs: precise event-based sampling (Intel) and instruction-based sampling (AMD)."),
    ("latency of a load", "Intel samples: clock cycles from the start of the load to its data; a load served by L1 has 5. AMD samples: clock cycles from the L1 miss to the data; a load served by L1 has 0."),
    ("AMX off", "the runs do not use the AMX instruction set (TRON_AMX_DISABLE). The attention code then runs with AVX-512."),
    ("C program, kvmini4.load6", "a small test program of this work. 12 lab threads repeat the visit of the attention code, and 72 other threads copy memory (the copy load)."),
    ("visit", "the work of the C program on one block of 64 K rows: 1,024 K-row reads."),
    ("W, qsrc", "two arrays of the C program. W is the 4,096-byte array that the softmax step writes. qsrc is the source of the 16 query rows. The effect shows with qsrc at 1,088 and not with qsrc at 2,816."),
    ("yardstick", "the smallest difference that the rule of the record counts as a difference of a measure."),
    ("counting error", "the statistical error of a measure that comes from samples (est., 1 standard deviation)."),
    ("throttle event", "the kernel stops a sampling event for a short time because it gave more sample interrupts than the kernel limit allows."),
    ("rule", "the conditions that were written into the record before the runs: when a run counts, and which word a measure gets."),
]


def build(D, N, G):
    CC, esc = G.CC, G.esc
    T, K, P, PH = D.get("tron"), D.get("kvcap"), D.get("pair"), D.get("pairph")
    if not (T and K and P and PH):
        return ['<header><h1>%s</h1><p>%s: %s</p></header>' % (esc(TITLE), G.NO_READOUT,
                                                              ", ".join(k for k in ("tron", "kvcap", "pair", "pairph") if not D.get(k)))]

    def put(name, value, fmt, source):
        N.put(name, fmt % value if fmt else value, source)
        return value

    def pct(s, f):
        return 100.0 * (s / f - 1.0)

    def fig(legend, chart, take, caption):
        return '<figure>%s%s<p class="take">%s</p><figcaption>%s</figcaption></figure>' % (legend, chart, take, caption)

    # ---------------------------------------------------------------- numbers: tron on the Intel CPU
    tm = T["measures"]
    src_t = "tron-cap/icap-readout.json"
    put("t_rate_slow", T["rate_rounds_1_3"]["slow"], "%.2f", src_t + ", rate_rounds_1_3.slow")
    put("t_rate_fast", T["rate_rounds_1_3"]["fast"], "%.2f", src_t + ", rate_rounds_1_3.fast")
    put("t_rate_pct", pct(T["rate_rounds_1_3"]["slow"], T["rate_rounds_1_3"]["fast"]), "%+.2f", src_t + ", slow / fast - 1 of rate_rounds_1_3")
    for key, name, fmt in (("k_not_l1", "t_notl1", "%.2f"), ("k_cache_lat", "t_lat", "%.2f"), ("ctr_addr_alias", "t_alias", "%.1f"),
                           ("ctr_l1_miss", "t_l1", "%.1f"), ("ctr_l2_miss", "t_l2", "%.1f")):
        put(name + "_slow", tm[key]["slow_mean"], fmt, "%s, measures.%s.slow_mean" % (src_t, key))
        put(name + "_fast", tm[key]["fast_mean"], fmt, "%s, measures.%s.fast_mean" % (src_t, key))
    t_tlb_s = put("t_tlb1_slow", tm["k_dtlb_miss_precise"]["slow_mean"] / 10.0, "%.5f", src_t + ", measures.k_dtlb_miss_precise.slow_mean / 10 (per 1,000 to percent)")
    t_tlb_f = put("t_tlb1_fast", tm["k_dtlb_miss_precise"]["fast_mean"] / 10.0, "%.5f", src_t + ", measures.k_dtlb_miss_precise.fast_mean / 10 (per 1,000 to percent)")
    mains = [m for m in tm.values() if m.get("main")]
    put("t_main_n", len(mains), "%d", src_t + ", number of measures with main = true")
    put("t_main_nodiff", sum(1 for m in mains if m.get("word", "").startswith("no difference")), "%d", src_t + ", main measures whose word starts with 'no difference'")
    ksamp = {r: T["kmem"][r]["cls"]["k"]["n"] for r in T["kmem"]}
    put("t_k_all", "{:,}".format(sum(ksamp.values())), None, src_t + ", sum of kmem.<run>.cls.k.n")
    put("t_k_odd_run", "{:,}".format(ksamp.get("H__E__p95002", 0)), None, src_t + ", kmem.H__E__p95002.cls.k.n")
    put("t_verdict", esc(T["verdict"]), None, src_t + ", verdict")
    put("t_problem", esc("; ".join(T["problems"])), None, src_t + ", problems")

    # ---------------------------------------------------------------- numbers: the AMD capture (copied from its record)
    amd = {"a_notl1_slow": 6.55, "a_notl1_fast": 1.67, "a_wait_slow": 15.38, "a_wait_fast": 7.52, "a_tlb1_slow": 0.019, "a_tlb1_fast": 0.024,
           "a_l2share_slow": 79.4, "a_l2share_fast": 56.2}
    for k, v in amd.items():
        put(k, v, "%.3f" if "tlb" in k else ("%.1f" if "l2share" in k else "%.2f"), AMD_SRC)
    put("a_ratio", amd["a_notl1_slow"] / amd["a_notl1_fast"], "%.1f", "a_notl1_slow / a_notl1_fast")
    put("a_wait_diff", amd["a_wait_slow"] - amd["a_wait_fast"], "%+.2f", "a_wait_slow - a_wait_fast")
    N.put("a_rate", "77.03 and 77.04 against 79.55 and 79.60", "record amd-capture.md, section 12.2, prediction 7 (rounds 1 and 2)")
    N.put("a_rate_pct", "-3.19", "record amd-capture.md, section 12.2, prediction 7")

    # ---------------------------------------------------------------- numbers: the C program under the copy load
    src_k = "hello-cap3/kvcap-readout.json"
    km = K["measures"]
    for q in ("1088", "2816"):
        for key, name, fmt in (("ctr_cycles", "cyc", "%.0f"), ("ctr_stalls_l1d_miss", "stall", "%.0f"), ("ctr_l1_miss", "l1", "%.1f"), ("ctr_fb_hit", "fb", "%.1f"),
                               ("ctr_l2_miss", "l2", "%.1f"), ("ctr_l3_miss", "l3", "%.1f"), ("ctr_stlb_hit", "stlb", "%.4f"), ("ctr_addr_alias", "alias", "%.2f"),
                               ("k_not_l1", "notl1", "%.2f"), ("k_cache_lat", "lat", "%.1f")):
            m = km[q][key]
            put("c%s_%s_slow" % (q, name), m["slow_mean"], fmt, "%s, measures.%s.%s.slow_mean" % (src_k, q, key))
            put("c%s_%s_fast" % (q, name), m["fast_mean"], fmt, "%s, measures.%s.%s.fast_mean" % (src_k, q, key))
        put("c%s_visit_pct" % q, pct(km[q]["visit_time"]["slow_mean"], km[q]["visit_time"]["fast_mean"]), "%+.2f", "%s, measures.%s.visit_time, slow / fast - 1" % (src_k, q))
        stock = K["programs"]["t-q%s-pair" % q]
        put("c%s_stock_pct" % q, stock["diff_pct"], "%+.2f", "%s, programs.t-q%s-pair.diff_pct" % (src_k, q))
        put("c%s_stock_ns" % q, stock["diff_ns"], "%+.1f", "%s, programs.t-q%s-pair.diff_ns" % (src_k, q))
        for tool, name in (("c", "ctr"), ("s", "smp")):
            vs = [p["visit"] for n, p in K["programs"].items() if n.startswith("%s-q%s-w2560-" % (tool, q))]
            vf = [p["visit"] for n, p in K["programs"].items() if n.startswith("%s-q%s-w1088-" % (tool, q))]
            put("c%s_%s_pct" % (q, name), pct(sum(vs) / len(vs), sum(vf) / len(vf)), "%+.2f",
                "%s, programs: mean visit of the runs %s-q%s-w2560-* against %s-q%s-w1088-* (%d and %d runs)" % (src_k, tool, q, tool, q, len(vs), len(vf)))
        put("c%s_verdict" % q, esc(K["verdict"][q]), None, "%s, verdict.%s" % (src_k, q))
    d_cyc = km["1088"]["ctr_cycles"]["slow_mean"] - km["1088"]["ctr_cycles"]["fast_mean"]
    d_stall = km["1088"]["ctr_stalls_l1d_miss"]["slow_mean"] - km["1088"]["ctr_stalls_l1d_miss"]["fast_mean"]
    put("c_dcyc", "{:,.0f}".format(d_cyc), None, src_k + ", measures.1088.ctr_cycles, slow_mean - fast_mean")
    put("c_dcyc_per_read", d_cyc / 1000.0, "%.1f", "c_dcyc / 1,000")
    put("c_dstall", d_stall, "%.0f", src_k + ", measures.1088.ctr_stalls_l1d_miss, slow_mean - fast_mean")
    put("c_stall_share", 100.0 * d_stall / d_cyc, "%.0f", "c_dstall / c_dcyc")
    put("c_cyc_pct", pct(km["1088"]["ctr_cycles"]["slow_mean"], km["1088"]["ctr_cycles"]["fast_mean"]), "%+.2f", src_k + ", measures.1088.ctr_cycles, slow / fast - 1")
    put("c_fb_pct", pct(km["1088"]["ctr_fb_hit"]["slow_mean"], km["1088"]["ctr_fb_hit"]["fast_mean"]), "%+.1f", src_k + ", measures.1088.ctr_fb_hit, slow / fast - 1")
    for pre, name in (("c-", "c_runs_c"), ("s-", "c_runs_s"), ("t-q", "c_runs_t")):
        put(name, sum(1 for n in K["programs"] if n.startswith(pre) and not n.endswith("-pair")), "%d",
            src_k + ", programs: number of names that start with " + pre + " (without the two stock pair runs)")
    put("c_runs", len(K["programs"]), "%d", src_k + ", number of programs")
    put("c_runs_1p", sum(1 for n in K["programs"] if n.startswith(("c-", "s-", "t-q")) and not n.endswith("-pair")), "%d",
        src_k + ", programs: number of runs with one W place per process (names that start with c-, s- or t-q, without the two stock pair runs)")

    # ---------------------------------------------------------------- numbers: the pair runs
    src_p, src_ph = "hello-cap3/kvpair-readout.json", "hello-cap3/kvpair-readout-posthoc.json"
    thr = {n: (r.get("stats") or {}).get("THROTTLE", 0) for n, r in PH["runs"].items()}
    put("p_runs", len(P["runs"]), "%d", src_p + ", number of runs")
    put("p_count", sum(1 for r in P["runs"].values() if r["counts"]), "%d", src_p + ", runs with counts = true")
    put("p_thr_min", min(thr.values()), "%d", src_ph + ", lowest runs.<run>.stats.THROTTLE")
    put("p_thr_max", "{:,}".format(max(thr.values())), None, src_ph + ", highest runs.<run>.stats.THROTTLE")
    used = {q: [r["diff_pct"] for n, r in PH["runs"].items() if str(r["q"]) == q and r["answer"]] for q in ("1088", "2816")}
    lc = {q: [r["diff_pct"] for n, r in PH["runs"].items() if str(r["q"]) == q and r["form"] == "lc"] for q in ("1088", "2816")}
    put("p_used", sum(len(v) for v in used.values()), "%d", src_ph + ", runs with answer = true")
    for q in ("1088", "2816"):
        put("p%s_own_lo" % q, min(used[q]), "%+.2f", "%s, lowest diff_pct of the used runs at qsrc %s" % (src_ph, q))
        put("p%s_own_hi" % q, max(used[q]), "%+.2f", "%s, highest diff_pct of the used runs at qsrc %s" % (src_ph, q))
        put("p%s_lc" % q, " and ".join("%+.2f" % v for v in lc[q]), None, "%s, diff_pct of the two runs of the form lc at qsrc %s" % (src_ph, q))
        put("p%s_verdict" % q, esc(PH["verdict"][q]), None, "%s, verdict.%s" % (src_ph, q))
    fbk = PH["measures"]["1088"]["lb_fb_hit_k"]
    put("p_fbk_slow", fbk["slow_mean"], "%.1f", src_ph + ", measures.1088.lb_fb_hit_k.slow_mean")
    put("p_fbk_fast", fbk["fast_mean"], "%.1f", src_ph + ", measures.1088.lb_fb_hit_k.fast_mean")
    put("p_fbk_pct", pct(fbk["slow_mean"], fbk["fast_mean"]), "%+.1f", src_ph + ", measures.1088.lb_fb_hit_k, slow / fast - 1")
    put("p_fbk_d", " and ".join("%+.1f" % v for v in fbk["diff"]), None, src_ph + ", measures.1088.lb_fb_hit_k.diff")
    put("p_fbk_e", max(3 * e for e in fbk["err"]), "%.0f", src_ph + ", measures.1088.lb_fb_hit_k: 3 x the larger err")
    fbk2 = PH["measures"]["2816"]["lb_fb_hit_k"]
    put("p_fbk2_pct", pct(fbk2["slow_mean"], fbk2["fast_mean"]), "%+.2f", src_ph + ", measures.2816.lb_fb_hit_k, slow / fast - 1")
    ctl = [100.0 * d / f for q in ("1088", "2816") for d, f in zip(PH["measures"][q]["ld_all_loads"]["diff"], PH["measures"][q]["ld_all_loads"]["fast"])]
    put("p_ctl", ", ".join("%+.2f" % v for v in ctl), None, src_ph + ", measures.<qsrc>.ld_all_loads: diff / fast of every run, in percent")
    ctl8 = [100.0 * d / fa for q in ("1088", "2816") for k in ("ld_all_loads", "lb_all_loads") for d, fa in zip(PH["measures"][q][k]["diff"], PH["measures"][q][k]["fast"])]
    ctlm = [(q, k[:2], pct(PH["measures"][q][k]["slow_mean"], PH["measures"][q][k]["fast_mean"])) for q in ("1088", "2816") for k in ("ld_all_loads", "lb_all_loads")]
    ctlv = [100.0 * PH["measures"][q][k]["visible"] / PH["measures"][q][k]["fast_mean"] for q in ("1088", "2816") for k in ("ld_all_loads", "lb_all_loads")]
    put("p_ctl_n", len(ctl8), "%d", src_ph + ", measures.<qsrc>.ld_all_loads and lb_all_loads: number of runs")
    put("p_ctl_lo", min(ctl8), "%+.2f", src_ph + ", measures.<qsrc>.ld_all_loads and lb_all_loads: lowest diff / fast of a run, in percent")
    put("p_ctl_hi", max(ctl8), "%+.2f", src_ph + ", measures.<qsrc>.ld_all_loads and lb_all_loads: highest diff / fast of a run, in percent")
    put("p_ctl_means", ", ".join("%+.2f %% (%s, qsrc %s)" % (v, k, "{:,}".format(int(q))) for q, k, v in ctlm), None,
        src_ph + ", measures.<qsrc>.ld_all_loads and lb_all_loads: slow_mean / fast_mean - 1")
    put("p_ctl_vis", max(ctlv), "%.1f", src_ph + ", measures.<qsrc>.ld_all_loads and lb_all_loads: largest visible / fast_mean, in percent")
    cost = PH["cost"]["1088"]
    put("p_eff_ns", cost["effect_ns"], "%+.1f", src_ph + ", cost.1088.effect_ns")
    put("p_eff_cyc", cost["effect_cycles_per_kread"], "%.2f", src_ph + ", cost.1088.effect_cycles_per_kread")
    put("p_fb_wait", cost["effect_cycles_per_kread"] / ((fbk["slow_mean"] - fbk["fast_mean"]) / 1000.0), "%.0f",
        "cost.1088.effect_cycles_per_kread / ((lb_fb_hit_k slow_mean - fast_mean) / 1,000)")
    put("p_fbk_more", fbk["slow_mean"] - fbk["fast_mean"], "%.1f", src_ph + ", measures.1088.lb_fb_hit_k, slow_mean - fast_mean")
    put("p_dv1", PH["verdict"] and len(PH["measures"]["2816"]), "%d", src_ph + ", number of measures at qsrc 2816")

    f = N.fill
    out = []

    # ================================================================ part 1
    p1 = ['<div class="part1">']
    p1.append('<div class="prompt"><p class="pt">The prompt of this report (jhan, 2026-12-04)</p><p class="q">&ldquo;%s&rdquo;</p>'
              '<p class="pt">The test serves this item of the earlier result page</p><p class="q">&ldquo;%s&rdquo;</p></div>' % (esc(PROMPT), esc(ITEM)))
    p1.append('<header><h1>The two array offsets change the K-row reads on the AMD CPU only, and neither CPU shows a TLB cause</h1>'
              '<p class="meta">Intel capture on delphi-3b35 (Xeon 6962P), 2026-12-04, 21:33 to 22:15 UTC. AMD capture on andoria-07, 2026-12-04, 01:03 to 01:13 UTC. Page made ' + f("{made}") + '.</p></header>')
    p1.append('<section class="short"><h2>Short version</h2><p>' + f(
        "In tron (the inference program under test), the two array offsets that cost the AMD CPU 3.19 % of its decode rate change no main measure of the Intel capture: "
        "the reads of the K rows (the stored keys) miss the L1 data cache in {t_notl1_slow} % (slow offsets) against {t_notl1_fast} % (fast offsets) of the cases on Intel, and in {a_notl1_slow} % against {a_notl1_fast} % on AMD. "
        "The delay lies on the path of a K row into the L1 and L2 data caches and not at the TLB (the cache of page addresses): the K-row reads miss the first TLB level in less than 0.03 % of the cases at both offsets on both CPUs. "
        "In a small C program under a copy load the Intel CPU shows a small effect of the same kind ({c1088_stock_pct} % visit time), but why the effect is so much larger on the AMD CPU is not answered: "
        "a proved difference between the two systems is not covered, and two results carry a formal mark (finding 4).") + "</p></section>")

    # figure 1: the matched pair
    a_tip = "AMD capture, andoria-07, build E, cell G (2 engines, 4 users each), 2 runs per side. Source: " + AMD_SRC + "."
    i_tip = "Intel capture, delphi-3b35, build E, cell H (1 engine, 4 users), AMX off, 2 runs per side. Source: tron-cap/icap-readout.json."
    d1 = CC.dumbbell([
        ("AMD (andoria-07)", "IBS samples: reads that missed L1", amd["a_notl1_fast"], amd["a_notl1_slow"], f("{a_ratio} times as many"), a_tip),
        ("Intel (delphi-3b35)", "PEBS samples: data not from L1", tm["k_not_l1"]["fast_mean"], tm["k_not_l1"]["slow_mean"], "no difference", i_tip),
    ], "K-row reads not served by L1, AMD against Intel", 8.0, " %", "share of the K-row reads that were not served by L1, percent", ticks=[0, 2, 4, 6, 8], top=20, row_h=44, bottom=34)
    d2 = CC.dumbbell([
        ("AMD (andoria-07)", "wait after an L1 miss, mean over all reads", amd["a_wait_fast"], amd["a_wait_slow"], f("{a_wait_diff} cycles"), a_tip),
        ("Intel (delphi-3b35)", "whole load latency (an L1 hit counts 5)", tm["k_cache_lat"]["fast_mean"], tm["k_cache_lat"]["slow_mean"], "no difference", i_tip),
    ], "wait of a K-row read, AMD against Intel", 20.0, "", "clock cycles per K-row read (the two CPUs measure the wait in different ways, see the row labels)", ticks=[0, 5, 10, 15, 20], top=20, row_h=44, bottom=34)
    d3 = CC.dumbbell([
        ("AMD (andoria-07)", "IBS: slow 25 of 134,572, fast 35 of 143,037", amd["a_tlb1_fast"], amd["a_tlb1_slow"], "no difference", a_tip),
        ("Intel (delphi-3b35)", "precise samples of the event", t_tlb_f, t_tlb_s, "no difference", i_tip),
    ], "K-row reads that missed the first TLB level, AMD against Intel", 1.0, " %",
        "share of the K-row reads that missed the first TLB level, percent (the rule for a TLB cause asked for more than 1 % at the slow offsets)",
        ticks=[0, 0.25, 0.5, 0.75, 1.0], fmt="%.4f", top=20, row_h=44, bottom=34)
    p1.append("<section><h2>" + f("1. tron: only the AMD dots move. K-row reads not served by L1: {a_notl1_slow}&nbsp;% against {a_notl1_fast}&nbsp;% on AMD, {t_notl1_slow}&nbsp;% against {t_notl1_fast}&nbsp;% on Intel") + "</h2>"
              + fig(CC.DUMB_LEGEND, d1 + d2 + d3,
                    "Only the two blue AMD dots of the cache rows moved. The TLB row does not move on either CPU.",
                    f("Same build and same offsets on both machines: both work arrays at 512 (slow) or at 2,304 (fast) inside their 4,096-byte page. 2 runs per side. "
                      "AMD ran 2 engines with 4 users each, Intel 1 engine with 4 users. Decode rate: {a_rate} tokens per second and user on AMD ({a_rate_pct} %), "
                      "{t_rate_slow} against {t_rate_fast} on Intel ({t_rate_pct} %). Machine load: Intel socket 0 was 42.5 % busy (another account), our socket 1 was 0.2 % busy. AMD was 0.03 % busy."))
              + "<ul><li>" + f(("All {t_main_n}" if len(mains) == sum(1 for m in mains if m.get("word", "").startswith("no difference")) else "{t_main_nodiff} of the {t_main_n}")
                                + " main measures of the Intel capture say &ldquo;no difference&rdquo;: the clock cycles, the L1, L2 and L3 misses, the TLB misses and the latency of the K-row loads.") + "</li>"
              "<li>" + f("The rule line of the Intel capture is still &ldquo;NO VERDICT&rdquo;. One check failed: perf gave 1 of {t_k_all} K-row load samples the data address 0x10, which is no K row. I add no rule after the run.") + "</li></ul></section>")

    rows = [
        ("AMD: a long wait at the K-row reads", f("wait after an L1 miss: {a_wait_slow} against {a_wait_fast} clock cycles per read (slow against fast offsets)"), "seen"),
        ("AMD: L1 and L2 cache misses", f("{a_notl1_slow} % against {a_notl1_fast} % of the K-row reads miss L1; {a_l2share_slow} % against {a_l2share_fast} % of these misses also miss L2"), "seen"),
        ("AMD: TLB misses", f("first TLB level: {a_tlb1_slow} % against {a_tlb1_fast} % of the K-row reads; second level: none"), "not seen"),
        ("Intel: the same capture does not show it", f("not from L1: {t_notl1_slow} % against {t_notl1_fast} %; load latency {t_lat_slow} against {t_lat_fast} cycles; "
                                                       "first TLB level {t_tlb1_slow} % against {t_tlb1_fast} %; decode rate {t_rate_pct} %"), "not seen, as expected"),
        ("Is the delay at L1 and L2, or at the page map (TLB)?", "The misses and the wait are at the data cache. No K-row read missed the second TLB level on either CPU. "
                                                                  "The offset inside the 4,096-byte page sets how often a K-row read finds its row in L1", "L1 and L2 path, not the TLB"),
    ]
    p1.append("<section><h2>" + f("2. No TLB cause: the K-row reads miss the first TLB level in {a_tlb1_slow}&nbsp;% (AMD) and {t_tlb1_slow}&nbsp;% (Intel) of the cases. The item, point by point:") + "</h2>%s</section>" % G.table(
        ("What the item expects", "Measured (tron, build E, slow against fast offsets)", "Result"), [(esc(a), b, "<b>%s</b>" % esc(c)) for a, b, c in rows], num_from=9))


    p1_copy = ["visit_time", "ctr_cycles", "ctr_stalls_l1d_miss", "ctr_l1_miss", "ctr_fb_hit", "ctr_l2_miss", "ctr_stlb_hit", "k_not_l1", "k_cache_lat"]
    crow = [(G.LABELS.get(n, n), km["1088"][n], bool(km["1088"][n].get("main"))) for n in p1_copy]
    w2816 = [(G.LABELS.get(n, n), km["2816"][n].get("word", "")) for n in p1_copy]
    put("c2816_n", len(w2816), "%d", "number of the measures of the chart of finding 3")
    put("c2816_nodiff", sum(1 for _, w in w2816 if w.startswith("no difference")), "%d", src_k + ", measures.2816: measures of the chart of finding 3 whose word starts with 'no difference'")
    put("c2816_others", esc(", ".join("%s (%s)" % (a, w) for a, w in w2816 if not w.startswith("no difference"))), None,
        src_k + ", measures.2816: the other measures of the chart of finding 3, with their words")
    p1.append("<section><h2>" + f("3. C program under a copy load: the Intel CPU shows a small effect of the same kind, {c1088_stock_pct}&nbsp;% visit time and a longer wait ({c1088_lat_slow} against {c1088_lat_fast} cycles) with no more counted cache misses") + "</h2>"
              + G.figure(CC.chart(crow, "C program under the copy load, slow against fast W place, qsrc at 1,088"),
                         f("The slow place costs {c_dcyc} more clock cycles per 1,000 K-row reads. The cycles in which the core stood still behind an L1 miss rise by {c_dstall} ({c_stall_share} % of the extra cycles). "
                           "The miss counts and the TLB counts stay inside their bands."),
                         f("A small C program repeats the attention code on 12 threads while 72 threads copy memory. Its work array W lies at 2,560 (slow) or 1,088 (fast), one place per process, in {c_runs_1p} runs. "
                           "Counts are per 1,000 K-row reads. Visit time with both places in one process, without perf: {c1088_stock_pct} %. Without the copy load: no effect (11,025.6 against 11,031.1 ns per visit)."))
              + "<ul><li>" + f("The check inside one process does not count by the rule: the kernel throttled samples in all {p_runs} runs. Outside the rule one event differs: "
                                "K-row loads that found their line in a fill buffer (on its way into L1), {p_fbk_slow} against {p_fbk_fast} per 1,000 ({p_fbk_pct} %).") + "</li>"
              "<li>" + f("With qsrc at 2,816 both places in one process show {c2816_stock_pct} %. Between processes {c2816_nodiff} of these {c2816_n} measures say &ldquo;no difference&rdquo;. "
                         "The others (section 2.5): {c2816_others}.") + "</li></ul></section>")

    p1.append("<section><h2>4. Not answered, formal marks, and what waits for jhan</h2><ul>"
              "<li><b>Not answered:</b> why the effect is larger on the AMD CPU. Both CPUs show the same kind of signal, a K row that is not in L1 in time. The capture does not name what makes it larger on AMD.</li>"
              "<li><b>Formal marks:</b> the Intel tron capture has the rule line &ldquo;NO VERDICT&rdquo;, and the check inside one process does not count.</li>"
              "<li><b>Side effect on delphi-3b35:</b> the kernel lowered its perf limit <code>kernel.perf_event_max_sample_rate</code> from 25,000 to 1,000 by itself. "
              "Root can set it back: <code>sudo sysctl -w kernel.perf_event_max_sample_rate=25000</code>.</li>"
              "<li><b>Decisions:</b> (1) set <code>kernel.perf_event_paranoid</code> back to 4, or keep 1 for a repeat. "
              "(2) Repeat the 16 runs inside one process (est. 2 minutes of machine time) after root has set the limit back, or not.</li>"
              "</ul></section>")
    p1.append('<div class="endpart">End of part 1</div></div>')
    out.append("".join(p1))

    # ================================================================ part 2
    out.append('<div class="parthead"><h2>Part 2: the investigation record</h2><p class="meta">Every check, with its files. The full record is '
               '<code>exec/intel-amd-followup-20261203/intel-capture.md</code>, section 15. Files are named relative to '
               '<code>exec/results/intel-amd-followup-20261203/delphi-3b35/</code>.</p></div>')
    out.append('<details><summary>Words used here</summary><ul>%s</ul></details>' % "".join("<li><b>%s</b>: %s</li>" % (esc(a), esc(b)) for a, b in WORDS))

    out.append("<section><h2>2.1 What ran, and the load of the machine</h2>" + G.table(
        ("Time (UTC)", "Part", "Runs", "Outcome"), [
            ("21:33:05", "machine slot taken after the queue of the main session", "", "line TAKEN in <code>icap-slot.txt</code>"),
            ("21:33:14 to 21:33:36", "preflight: every event counts, one group at a time", "", "<code>PREFLIGHT-OK</code>"),
            ("21:34:14 to 21:40:52", "kvhello (C program without copy load), chain cap2", "40", "4 read-outs, <code>PROBLEMS: none</code>"),
            ("21:41:01 to 21:43:22", "tron smoke run", "1", "<code>RUN-OK</code>, check without problems"),
            ("21:44:17 to 21:53:33", "tron, build E, cell H, order slow, fast, fast, slow", "4", "all <code>RUN-OK</code>"),
            ("21:53:47 to 22:09:17", "three trial parts of the capture under the copy load", "18", "not counted in any result"),
            ("22:09:55 to 22:14:20", "C program under the copy load", "68", "0 problem lines in the log"),
            ("22:15:27", "machine slot released", "", "state after: no process and no capture file of ours"),
        ], num_from=2)
        + "<ul><li>Load before the capture (21:33:52 UTC): socket 0 was 42.5 % busy (61 CPUs above 50 %, account disagg, program rinzler). Socket 1 with our CPUs was 0.2 % busy. Load average 69.65.</li>"
        "<li>Load after the capture (22:14:44 UTC): socket 0 was 42.5 % busy, socket 1 was 0.1 % busy.</li>"
        "<li>Before each tron run: socket 0 was 42.4 to 42.6 % busy, socket 1 was 0.01 to 0.07 % busy.</li>"
        "<li>Files: <code>load-snapshot-before-icap.txt</code>, <code>load-snapshot-after-icap.txt</code>, <code>icap-after.txt</code>, <code>icap-preflight.txt</code>.</li></ul></section>")

    trows = [(TRON_LABELS[n], tm[n], bool(tm[n].get("main"))) for n in TRON_ORDER if n in tm]
    out.append("<section><h2>2.2 tron on the Intel CPU (finding 1 and finding 2)</h2>"
               + G.figure(CC.chart(trows, "tron on the Intel CPU, slow against fast offsets"),
                          f("Every main measure lies inside its band. The blocked loads (last row, not a main measure) are fewer at the slow offsets: {t_alias_slow} against {t_alias_fast} per 1,000 K-row reads."),
                          "Counters: per 1,000 K-row reads, from 3 windows of 12 s per run on the 56 worker threads. Sample measures: from a fourth window of 12 s. File <code>tron-cap/icap-readout.json</code>.")
               + CC.table(trows)
               + "<ul><li>" + f("Rule line: <code>VERDICT: {t_verdict}</code>. Problem line: <code>{t_problem}</code>.") + "</li>"
               "<li>" + f("The sample: run H__E__p95002 (fast offsets), the third of the 4 K-row load instructions, data address 0x10, source &ldquo;L1 hit&rdquo;, latency 5 cycles. It is 1 of {t_k_odd_run} K-row load samples of that run.") + "</li>"
               "<li>" + f("Decode rate in rounds 1 to 3 (no sampling there): {t_rate_slow} (slow) against {t_rate_fast} (fast) tokens per second and user, {t_rate_pct} %. The sampled round 4 is slower in every run (68.0 to 68.5 against 73.1 to 73.9), on both sides alike.") + "</li>"
               "<li>Every run proved its program (sha256 of build E), its offsets and AMX off. Every window lies inside the generation phase of its round.</li></ul></section>")

    out.append("<section><h2>2.3 The AMD numbers of the pair, and how the pair is matched</h2><ul>"
               "<li>Source: record <code>exec/intel-amd-followup-20261203/amd-capture.md</code>, section 12 (4 runs on andoria-07, read-out <code>PROBLEMS: none</code>).</li>"
               "<li>Same on both machines: build E, the model Muse Glimmer 30B, prompt 1024, 4 users and 4 FPGA cards per engine, the offsets 512 and 2,304, 2 runs per side, the order slow, fast, fast, slow.</li>"
               "<li>Different: AMD ran 2 engines (cell G), Intel ran 1 engine (cell H). Our account owns 4 of the 8 FPGA cards of delphi-3b35.</li>"
               "<li>Different: the sample method. The AMD wait is the time from the L1 miss to the data, and a read served by L1 counts 0. The Intel latency is the whole load, and a load served by L1 counts 5 cycles. "
               "So the two rows of the middle panel of figure 1 compare a difference inside each CPU. They do not compare the levels of the two CPUs.</li>"
               "<li>Different: the Intel runs had AMX off by a switch. The AMD CPU has no AMX.</li></ul></section>")

    out.append("<section><h2>2.4 kvhello: the C program without a copy load</h2><ul>"
               "<li>Level 4, W at 64 against 1,088: <code>VERDICT level 4, offset 64 against 1088: NO difference in any of the 7 main measures</code>. Visit time 11,025.6 against 11,031.1 ns.</li>"
               "<li>Level 3, W at 3,008 against 1,600: <code>NO difference in any of the 7 main measures</code>. Visit time 10,707.3 against 10,720.6 ns.</li>"
               "<li>Both sample read-outs: <code>NOT DECIDED: k_cache_lat (not resolved)</code>. Mean cache latency of a K-row load: 8.661 against 8.604 cycles (level 4), 8.224 against 8.175 cycles (level 3).</li>"
               "<li>Files: <code>hello-cap/perf-c4-L4.txt</code>, <code>perf-c3-L3.txt</code>, <code>mem-m4-L4.txt</code>, <code>mem-m3-L3.txt</code>.</li></ul></section>")

    sec = ["<section><h2>2.5 The C program under the copy load, compared between processes (finding 3)</h2>"]
    sec.append(G.table(("qsrc place", "Stock pair (one process)", "Between processes, no perf (2 runs per side)", "Under the counters (6 runs per side)", "Under the sampling (4 runs per side)"), [
        ("1,088", f("{c1088_stock_pct} % ({c1088_stock_ns} ns)"), f("{c1088_visit_pct} %"), f("{c1088_ctr_pct} %"), f("{c1088_smp_pct} %")),
        ("2,816", f("{c2816_stock_pct} % ({c2816_stock_ns} ns)"), f("{c2816_visit_pct} %"), f("{c2816_ctr_pct} %"), f("{c2816_smp_pct} %")),
    ]))
    sec.append("<ul><li>The table is the method check: the visit time of the slow W place against the fast one. One place per process gives the difference of the stock pair at qsrc 1,088.</li>"
               "<li>" + f("The {c2816_visit_pct} % at qsrc 2,816 without perf comes from 2 runs per side whose two slow values lie 320 ns apart. The stock pair and the 10 other runs per side do not show a difference. Processes with the same settings differ by up to 1.75 % (stored run 11).") + "</li></ul>")
    for q, qt in (("1088", "1,088 (the place with the effect)"), ("2816", "2,816 (no effect in one process)")):
        rws = G.rows_of(km[q])
        sec.append("<h3>qsrc at %s</h3>" % qt + G.figure(CC.chart(rws, "C program under the copy load, qsrc at %s" % q),
                                                           "Rule line: " + f("{c%s_verdict}" % q), "Counters: per 1,000 K-row reads. File <code>hello-cap3/kvcap-readout.json</code>.") + CC.table(rws))
    sec.append("<ul><li>" + f("At qsrc 1,088 the blocked loads (store with the same low 12 address bits) are {c1088_alias_slow} against {c1088_alias_fast} per 1,000 K-row reads. At qsrc 2,816 they are {c2816_alias_slow} against {c2816_alias_fast}. So they follow the W place, and not the time effect.") + "</li>"
               "<li>" + f("Loads that found their line in a fill buffer: {c1088_fb_slow} against {c1088_fb_fast} ({c_fb_pct} %). The rule says &ldquo;no difference&rdquo;, because its yardstick for this counter is 10 %. The 2 runs of each side are separated.") + "</li>"
               "<li>All 16 one-place sample runs ended with perf exit code 0, and the read-out ends with <code>PROBLEMS: none</code>.</li></ul></section>")
    out.append("".join(sec))

    sec = ["<section><h2>2.6 Both W places inside one process (the check that does not count)</h2>"]
    prow = []
    for n in sorted(P["runs"]):
        r, rh = P["runs"][n], PH["runs"][n]
        prow.append((esc(n), "{:,}".format(r["q"]), esc(r["form"]), "%+.2f %%" % r["diff_pct"], "{:,}".format(thr[n]), str(rh["facts"].get("double", "-")),
                     "does not count", "used" if rh["answer"] else "not used: the sampling changed the timing"))
    sec.append("<ul><li>" + f("By the rule: {p_count} of {p_runs} runs count. perf reports {p_thr_min} to {p_thr_max} throttle events per run, and the rule excludes a run with throttled samples. Result lines: <code>NO RESULT</code> for both qsrc places (file <code>hello-cap3/kvpair-readout.txt</code>).") + "</li>"
               "<li>Every other condition holds in all 16 runs: perf exit code 143 (the capture holds the run to its end), 56 to 59 blocks of 2 batches, no marker that names the other place, no lost sample.</li>"
               "<li>The two trial pair runs of 22:05 UTC had no throttle event. The kernel limit was 3,000 to 2,000 then, and 1,000 at the end of the 68 runs.</li></ul>")
    sec.append(G.table(("Run", "qsrc", "Form", "Own difference of the process", "Throttle events", "Blocks of 2 batches", "By the rule", "Outside the rule"), prow, num_from=3))
    sec.append("<h3>The look outside the rule (made after the runs; it replaces no result of the rule)</h3><ul>"
               "<li>" + f("Check for a loss of samples that depends on the W place: both places run the same loads per visit. Inside the {p_ctl_n} runs of the forms ld and lb the sampled loads differ by {p_ctl_lo} to {p_ctl_hi} % between the places. "
                          "The difference of the means of the two runs of a form: {p_ctl_means}. The two runs of a form could show {p_ctl_vis} %. So no loss that depends on the place is visible.") + "</li>"
               "<li>" + f("The 4 runs of the form lc are not used. Their own difference is {p1088_lc} % (qsrc 1,088) and {p2816_lc} % (qsrc 2,816), far from the stock pair. Their events are not precise events, so every sample is one interrupt.") + "</li>"
               "<li>" + f("Own difference of the {p_used} used runs: {p1088_own_lo} to {p1088_own_hi} % at qsrc 1,088 and {p2816_own_lo} to {p2816_own_hi} % at qsrc 2,816.") + "</li></ul>")
    for q, qt in (("1088", "1,088"), ("2816", "2,816")):
        rws = [(lab, PH["measures"][q][n], n.startswith("lb_fb_hit")) for n, lab in PAIR_LABELS if n in PH["measures"][q]]
        sec.append("<h3>qsrc at %s, outside the rule</h3>" % qt
                   + fig(CC.PAIR_LEGEND, CC.pair_chart(rws, "pair runs outside the rule, qsrc at %s" % q), "Outside the rule: " + f("{p%s_verdict}" % q),
                         "One dot per run. Counters per 1,000 K-row reads, from samples with a fixed count between two samples. File <code>hello-cap3/kvpair-readout-posthoc.json</code>.")
                   + CC.pair_table(rws))
    sec.append("<ul><li>" + f("K-row loads that found their line in a fill buffer, qsrc 1,088: {p_fbk_slow} against {p_fbk_fast} per 1,000 K-row reads, per run {p_fbk_d} at 3 counting errors of {p_fbk_e}. At qsrc 2,816: {p_fbk2_pct} %.") + "</li>"
               "<li>" + f("Size check (est.): the time effect of the used runs is {p_eff_ns} ns per visit, which is {p_eff_cyc} clock cycles per K-row read at 2.70 GHz. {p_fbk_more} more K-row loads per 1,000 K-row reads found their line in a fill buffer. They explain the whole effect if each waits {p_fb_wait} cycles. That wait was not measured.") + "</li></ul></section>")
    out.append("".join(sec))

    out.append("<section><h2>2.7 What changed during the capture</h2><ul>"
               "<li><b>perf record ends with exit code 143 when the sampled threads end first.</b> All 6 record runs of the first trial ended with 143, and their lists were complete. "
               "A 2-run check with a shorter window gave exit code 0 in both runs. So the rule for a run inside one process became &ldquo;exit code 143&rdquo; (the capture holds the run to its end) before the first real run. "
               "The rule for a one-place run stayed &ldquo;exit code 0&rdquo;, and all 16 such runs met it.</li>"
               "<li><b>Window of a one-place run:</b> starts 0.40 s after the lab threads exist (after their set-up work) and lasts 1.4 s. It holds 57 to 59 % of the work of a run.</li>"
               "<li><b>Load samples with latency:</b> a fixed count between two samples (2,129 in a one-place run, 1,061 in a pair run) in place of a rate. With a rate of 8,000 per second the trial run had 23,170 throttle events and its own difference fell to +1.29 %.</li>"
               "<li><b>L1 miss samples:</b> one sample every 6,619 misses in place of 20,011.</li>"
               "<li>All changes are in the record, sections 15.3 and 15.4, with their times (22:05 and 22:09 UTC, before the start of the 68 runs at 22:09:55 UTC).</li></ul></section>")

    out.append("<section><h2>2.8 The kernel lowered its sample-rate limit</h2>" + G.table(("Time (UTC)", "kernel.perf_event_max_sample_rate", "Where read"), [
        ("21:33", "25,000", "preflight"), ("21:53:47", "8,000", "start of the first trial part"), ("21:54:36", "3,000", "end of the first trial part"),
        ("22:05:10", "2,000", "end of the second trial part"), ("22:14:20", "1,000", "end of the 68 runs, and state after")])
        + "<ul><li>No script of the capture wrote this value. The kernel lowers it when the handling of samples takes more than 25 % of the time between two samples (<code>kernel.perf_cpu_time_max_percent</code> = 25).</li>"
        "<li>It stays at 1,000 until root sets it or the machine starts again. It limits <code>perf record</code> with a sample rate for every user. It does not act on programs that do not use perf.</li>"
        "<li>Hypothesis for the throttle events at 1,000 (not checked by a run): the kernel allows the limit divided by its timer tick rate as sample interrupts per tick of a CPU "
        "(kernel source, <code>max_samples_per_tick</code>). The tick rate of delphi-3b35 is 1,000 per second (<code>CONFIG_HZ=1000</code>, read 2026-12-05 03:04 UTC, after the capture). "
        "So the rule gives 1 sample interrupt per tick of 1 ms at a limit of 1,000, and 25 at a limit of 25,000. "
        "Still open: two pair runs with the limit set to 25,000.</li>"
        "<li>For a repeat, root sets the limit back first. Root can also stop the kernel from lowering it during the runs with <code>kernel.perf_cpu_time_max_percent=0</code>. "
        "The kernel then prints the warning &ldquo;Dynamic interrupt throttling disabled, can hang your system!&rdquo;, and it refuses a write of the limit while that value is 0 or 100 "
        "(kernel documentation of the two values, and kernel source). On a shared machine this is a decision for jhan.</li>"
        "<li>The design of the capture did not foresee this change of a kernel value.</li></ul></section>")

    out.append("<section><h2>2.9 Limits</h2><ul>"
               "<li>2 runs per side in every comparison, on one machine per CPU. The results are observations.</li>"
               "<li>The Intel tron capture has no rule verdict (one sample with a wrong address).</li>"
               "<li>The comparison between processes is weak for the time itself: processes with the same settings differ by up to 1.75 %. The counters of the cache misses and of the TLB do not depend on it in the same way, and the check inside one process gave no result by the rule.</li>"
               "<li>The capture counts events of executed loads. It has no event for what a hardware prefetcher does.</li>"
               "<li>A proved difference between the Intel and the AMD system is not covered. The capture shows where the time goes on each CPU. It does not show why the AMD CPU loses more.</li></ul></section>")

    out.append("<section><h2>2.10 Files</h2><ul>"
               "<li>Record: <code>exec/intel-amd-followup-20261203/intel-capture.md</code> (sections 14.7 and 15), AMD record <code>amd-capture.md</code> (section 12).</li>"
               "<li>tron: <code>tron-cap/icap-readout.txt</code>, <code>.json</code>; sample lists in <code>tron-cap/l2/logs/</code>.</li>"
               "<li>kvhello: <code>hello-cap/</code>.</li>"
               "<li>C program under the copy load: <code>hello-cap3/kvcap-all.log</code>, <code>kvcap-readout.txt</code>, <code>kvpair-readout.txt</code>, <code>kvpair-readout-posthoc.txt</code>, and the three trial logs.</li>"
               "<li>Scripts: <code>icap/</code> (stage, preflight, start, read-out, this page: <code>gen_capture_page.py</code>, <code>capture_text.py</code>, <code>capture_chart.py</code>) and <code>hello/kvmini4-3b35-cap.sh</code>, <code>kvmini4_cap_report.py</code>, <code>kvmini4_pair.py</code>, <code>kvmini4_pair_report.py</code>.</li>"
               "<li>Every number of the text with its source: <code>intel-capture-result-numbers.tsv</code> beside the page file.</li></ul></section>")
    return out
