#!/usr/bin/env python3
"""Verdict on the predictions and on the TLB rule of the K-row capture, from the JSON output of kcap_readout.py.

Record: exec/intel-amd-followup-20261203/amd-capture.md (predictions in section 3, TLB rule in section 4, both fixed
before the first run). The script prints the numbers of every prediction per run and per side, and a line
"holds" or "fails" by the text of the prediction. It adds no judgement of its own.

Words: K row = the stored key of one token for one head (256 bytes). L1 = first-level data cache, L2 = second-level
cache. TLB = the cache of the CPU for address translations (L1 TLB, L2 TLB). op window = IBS samples counted in
operations (every operation has the same chance). cycle window = IBS samples counted in clock cycles (sample shares
follow the time). bf16 operation = one count of the work counter fp_ret_sse_avx_ops.bfloat_mac_flops.

With the results folder as second argument it also reads the request lists. Then it prints, for the cycle window of
every run, the mean context length of the tokens that were generated inside the window, and the clock cycles per
token and KV page. Why: the windows start at fixed times after the load start. A slower run is then at an earlier
token of its round, so its tokens have a shorter context and need fewer calls of the attention kernel (one call per
KV page = 64 tokens of context). Cycles per token alone would hide a part of the slowdown.

usage: kcap_verdict.py READOUT.json [L2DIR]
"""
import json
import os
import sys


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def per(a, b):
    return a / b if b else float("nan")


def sep(vs, vf):
    """The values of one side do not overlap the values of the other side."""
    return bool(vs and vf and (min(vs) > max(vf) or max(vs) < min(vf)))


def window_work(l2, run, w):
    """Tokens generated inside a window and their mean context length (prompt + position), from the request list.
    est.: every request generates at its mean rate over all tokens."""
    rq = json.load(open(os.path.join(l2, run + ".json")))["requests"]
    a, b = w.get("tok_start", w["start"]), w["end"]
    toks = ctx = 0.0
    for q in rq:
        if "first_epoch" not in q or "error" in q:
            continue
        lo, hi = max(a, q["first_epoch"]), min(b, q["last_epoch"])
        if hi <= lo:
            continue
        rate = q["tps_all_tokens"]
        i0, i1 = (lo - q["first_epoch"]) * rate, (hi - q["first_epoch"]) * rate
        toks += i1 - i0
        ctx += (i1 - i0) * (q["prompt_tokens"] + (i0 + i1) / 2)
    return toks, per(ctx, toks)


def main():
    r = json.load(open(sys.argv[1]))
    l2 = sys.argv[2] if len(sys.argv) > 2 else None
    runs = r["runs"]
    side_runs = {"slow": [k for k, v in runs.items() if v["side"] == "slow"], "fast": [k for k, v in runs.items() if v["side"] == "fast"]}
    print("runs: slow %s; fast %s" % (", ".join(side_runs["slow"]), ", ".join(side_runs["fast"])))
    print("problems of the read-out: %s" % (r["problems"] or "none"))

    def cls(mode, run, c):
        return r["per_run"][mode][run]["cls"].get(c)

    def pooled(mode, side, c):
        return r["sides"][mode][side]["cls"].get(c)

    def run_vals(mode, c, fn):
        return {s: [fn(cls(mode, run, c)) for run in side_runs[s] if cls(mode, run, c)] for s in ("slow", "fast")}

    def fmt(v, f="%.3f"):
        return " ".join(f % x for x in v)

    # ---- prediction 1
    print()
    print("P1 K-row reads, share that missed L1, percent (one value per run; then the pooled sides)")
    ok1 = True
    for mode in ("ibsop", "ibscyc"):
        v = run_vals(mode, "k", lambda a: pct(a["miss"], a["n"]))
        ps, pf = pooled(mode, "slow", "k"), pooled(mode, "fast", "k")
        ms, mf = pct(ps["miss"], ps["n"]), pct(pf["miss"], pf["n"])
        ratio = per(ms, mf)
        print("   %-6s slow %s | fast %s | pooled %.3f against %.3f, ratio %.2f, runs separated: %s" % (
            mode, fmt(v["slow"]), fmt(v["fast"]), ms, mf, ratio, sep(v["slow"], v["fast"])))
        if not 1.5 <= ratio <= 2.5:
            ok1 = False
        if mode == "ibscyc" and not (7 <= ms <= 10 and 3.5 <= mf <= 5.5):
            ok1 = False
    print("   prediction: ratio 1.5 to 2.5 in both windows; cycle window 7 to 10 %% against 3.5 to 5.5 %%: %s" % ("holds" if ok1 else "fails"))

    # ---- prediction 2
    print()
    print("P2 K-row reads, waits in clock cycles per access (one value per run)")
    ok2 = True
    for mode in ("ibsop", "ibscyc"):
        for name, fn in (("DcMissLat per access", lambda a: per(a["lat"], a["n"])),
                         ("tagging to completion", lambda a: per(a["tag"] - a["comp"], a["n"])),
                         ("DcMissLat per miss", lambda a: per(a["lat"], a["miss"]))):
            v = run_vals(mode, "k", fn)
            longer = bool(v["slow"] and v["fast"] and sum(v["slow"]) / len(v["slow"]) > sum(v["fast"]) / len(v["fast"]))
            print("   %-6s %-22s slow %s | fast %s | mean longer at the slow side: %s, runs separated: %s" % (
                mode, name, fmt(v["slow"], "%.2f"), fmt(v["fast"], "%.2f"), longer, sep(v["slow"], v["fast"])))
            if name != "DcMissLat per miss" and not longer:
                ok2 = False
    print("   prediction: tagging to completion and DcMissLat per access are longer at the slow side: %s" % ("holds" if ok2 else "fails"))

    # ---- predictions 3 and 4, rules T1 and T2
    print()
    print("P3/P4 share of the accesses that missed the L1 TLB, and that also missed the L2 TLB, percent (the predictions and T1, T2 use the op window)")
    print("   %-6s %-9s %10s %10s %10s | %10s %10s %10s" % ("class", "window", "slow n", "L1 TLB %", "L2 TLB %", "fast n", "L1 TLB %", "L2 TLB %"))
    ok3 = ok4 = True
    t1 = t2 = False
    for mode in ("ibsop", "ibscyc"):
        for c in ("k", "q", "s", "sl", "ss", "fill", "v"):
            a, b = pooled(mode, "slow", c), pooled(mode, "fast", c)
            if not a or not b:
                continue
            s1, s2, f1, f2 = pct(a["l1tlb"], a["n"]), pct(a["l2tlb"], a["n"]), pct(b["l1tlb"], b["n"]), pct(b["l2tlb"], b["n"])
            print("   %-6s %-9s %10d %10.4f %10.4f | %10d %10.4f %10.4f   (L1 TLB misses: %d slow, %d fast; L2 TLB: %d, %d)" % (
                c, mode, a["n"], s1, s2, b["n"], f1, f2, a["l1tlb"], b["l1tlb"], a["l2tlb"], b["l2tlb"]))
            if mode != "ibsop":
                continue
            if c == "k":
                if max(s1, f1) > 0.1 or max(s2, f2) > 0.02:
                    ok3 = False
                t1 = s1 > 1.0 and not f1 > 1.0
            elif c in ("q", "s", "sl", "ss", "fill"):
                if max(s1, f1) > 0.1:
                    ok4 = False
                if s1 > 1.0 and not f1 > 1.0:
                    t2 = True
    print("   prediction 3 (K-row reads: L1 TLB misses 0.1 %% or less, L2 TLB misses 0.02 %% or less, both sides): %s" % ("holds" if ok3 else "fails"))
    print("   prediction 4 (classes q, s, sl, ss, fill: L1 TLB misses 0.1 %% or less, both sides): %s" % ("holds" if ok4 else "fails"))

    # ---- prediction 5, rule T3
    print()
    print("P5 counters per million bf16 operations (one value per run and engine)")
    ctr = r["counters"]
    ok5 = True
    t3 = False
    for ev, c in ctr.items():
        vs, vf = [x[2] for x in c["slow"]], [x[2] for x in c["fast"]]
        print("   %-42s counted %3.0f-%3.0f %% | slow %s | fast %s | ratio %.3f%s" % (
            ev, c["counted_percent"][0], c["counted_percent"][1], fmt(vs, "%.4g"), fmt(vf, "%.4g"), c["ratio"], " sep" if c["separated"] else ""))
        if ev == "ls_l1_d_tlb_miss.all":
            if not (all(30 <= x <= 42 for x in vs + vf) and 0.9 <= c["ratio"] <= 1.1 and not c["separated"]):
                ok5 = False
        elif ev.startswith("ls_l1_d_tlb_miss."):
            if c["separated"] and c["ratio"] > 1.2:
                ok5 = False
        elif ev in ("ls_bad_status2.stli_other", "ls_stlf"):
            if not 0.9 <= c["ratio"] <= 1.1:
                ok5 = False
        if ev.startswith("ls_l1_d_tlb_miss.") and c["separated"] and c["ratio"] > 1.2:
            t3 = True
    print("   prediction 5: %s" % ("holds" if ok5 else "fails"))

    # ---- prediction 6
    print()
    print("P6 place of the extra L1 misses of the K-row reads (op window, sides pooled)")
    ks, kf = r["sides"]["ibsop"]["slow"]["krow"], r["sides"]["ibsop"]["fast"]["krow"]
    ns, nf = sum(v["n"] for v in ks.values()), sum(v["n"] for v in kf.values())
    extra = {}
    for i in range(16):
        a, b = ks.get(str(i)), kf.get(str(i))
        if a and b:
            extra[i] = per(a["miss"], ns) - per(b["miss"], nf)
    tot = sum(extra.values())
    mid = sum(v for i, v in extra.items() if 2 <= i <= 14)

    def grp(d, rows):
        n = sum(d[str(i)]["n"] for i in rows if str(i) in d)
        m = sum(d[str(i)]["miss"] for i in rows if str(i) in d)
        return pct(m, n)
    print("   rows 0 and 1: %.2f %% missed at the slow side, %.2f %% at the fast side" % (grp(ks, (0, 1)), grp(kf, (0, 1))))
    print("   rows 2 to 14: %.2f %% slow, %.2f %% fast; row 15: %.2f %% slow, %.2f %% fast" % (
        grp(ks, range(2, 15)), grp(kf, range(2, 15)), grp(ks, (15,)), grp(kf, (15,))))
    print("   extra misses per 100 K-row reads (slow - fast): all rows %.3f, rows 2 to 14 %.3f (%.0f %% of the extra misses)" % (
        100 * tot, 100 * mid, pct(mid, tot)))
    ok6 = tot > 0 and pct(mid, tot) > 50
    print("   prediction 6 (the extra misses lie in rows 2 to 14; rows 0 and 1 miss often on both sides): %s" % (
        "holds" if ok6 else "fails"))
    print("   by block of 16 K rows (4 KiB page inside the 16 KiB span), share that missed L1, percent, one value per run:")
    for mode in ("ibsop", "ibscyc"):
        for blk in range(4):
            v = {s: [pct(r["per_run"][mode][run]["kblock"][str(blk)]["miss"], r["per_run"][mode][run]["kblock"][str(blk)]["n"])
                     for run in side_runs[s] if str(blk) in r["per_run"][mode][run]["kblock"]] for s in ("slow", "fast")}
            a, b = r["sides"][mode]["slow"]["kblock"].get(str(blk)), r["sides"][mode]["fast"]["kblock"].get(str(blk))
            if a and b:
                print("      %-6s block %d: slow %s | fast %s | pooled %.3f against %.3f, ratio %.2f, runs separated: %s" % (
                    mode, blk, fmt(v["slow"]), fmt(v["fast"]), pct(a["miss"], a["n"]), pct(b["miss"], b["n"]),
                    per(pct(a["miss"], a["n"]), pct(b["miss"], b["n"])), sep(v["slow"], v["fast"])))

    # ---- prediction 7
    print()
    v = {s: [sum(runs[run]["tps_rounds"][:2]) / 2 for run in side_runs[s] if len(runs[run]["tps_rounds"]) >= 2] for s in ("slow", "fast")}
    ms, mf = sum(v["slow"]) / len(v["slow"]), sum(v["fast"]) / len(v["fast"])
    d = 100 * (ms / mf - 1)
    print("P7 decode rate of rounds 1 and 2, tokens per second and user: slow %s | fast %s | slow against fast %+.2f %%, runs separated: %s" % (
        fmt(v["slow"], "%.2f"), fmt(v["fast"], "%.2f"), d, sep(v["slow"], v["fast"])))
    for s in ("slow", "fast"):
        print("   %s side, every round of every run: %s" % (s, "; ".join("%s: %s" % (run[-5:], fmt(runs[run]["tps_rounds"], "%.2f")) for run in side_runs[s])))
    ok7 = -3.0 <= d <= -1.5
    print("   prediction 7 (1.5 to 3 %% lower at the slow side): %s" % ("holds" if ok7 else "fails"))

    # ---- prediction 8
    print()
    cyc = r["cycles_per_token"]
    print("P8 clock cycles per generated token (cycle window), one value per run")
    ok8 = None
    for name in ("all", "program", "kernel_fn", "block", "class_k", "class_q", "class_s", "class_v", "class_sl", "class_ss", "class_fill", "kernel_os"):
        v = {s: [cyc[run][name] for run in side_runs[s] if run in cyc] for s in ("slow", "fast")}
        if not v["slow"] or not v["fast"]:
            continue
        ms, mf = sum(v["slow"]) / len(v["slow"]), sum(v["fast"]) / len(v["fast"])
        print("   %-12s slow %s | fast %s | slow against fast %+.2f %%, runs separated: %s" % (
            name, fmt(v["slow"], "%.0f"), fmt(v["fast"], "%.0f"), 100 * (per(ms, mf) - 1), sep(v["slow"], v["fast"])))
        if name == "kernel_fn":
            ok8 = 2.0 <= 100 * (per(ms, mf) - 1) <= 5.0
    print("   prediction 8 (the kernel function takes 2 to 5 %% more cycles per token at the slow side): %s" % (
        "holds" if ok8 else "fails"))
    if l2:
        print("   the same per token and KV page (KV pages = mean context length of the tokens of the window / 64):")
        work = {}
        for mode in ("ibsop", "ibscyc"):
            for s in ("slow", "fast"):
                for run in side_runs[s]:
                    w = runs[run]["windows"].get(mode)
                    if w and w.get("end"):
                        work[(mode, run)] = window_work(l2, run, w)
            v = {s: [work[(mode, run)][1] for run in side_runs[s] if (mode, run) in work] for s in ("slow", "fast")}
            if v["slow"] and v["fast"]:
                print("      %-6s mean context length of the tokens of the window: slow %s | fast %s | slow against fast %+.2f %%" % (
                    mode, fmt(v["slow"], "%.0f"), fmt(v["fast"], "%.0f"),
                    100 * (per(sum(v["slow"]) / len(v["slow"]), sum(v["fast"]) / len(v["fast"])) - 1)))
        for name in ("all", "program", "kernel_fn", "block", "class_k", "class_q", "class_s", "class_v", "class_sl", "class_ss", "class_fill"):
            v = {s: [cyc[run][name] / (work[("ibscyc", run)][1] / 64.0) for run in side_runs[s] if run in cyc and ("ibscyc", run) in work]
                 for s in ("slow", "fast")}
            if not v["slow"] or not v["fast"]:
                continue
            ms, mf = sum(v["slow"]) / len(v["slow"]), sum(v["fast"]) / len(v["fast"])
            print("      %-12s slow %s | fast %s | slow against fast %+.2f %%, runs separated: %s" % (
                name, fmt(v["slow"], "%.0f"), fmt(v["fast"], "%.0f"), 100 * (per(ms, mf) - 1), sep(v["slow"], v["fast"])))

    # ---- the TLB rule
    print()
    print("TLB rule (section 4): the capture supports a TLB cause if one of T1, T2, T3 holds at the slow side and not at the fast side")
    print("   T1 (more than 1 %% of the K-row reads miss the L1 TLB, op window): %s" % ("holds" if t1 else "fails"))
    print("   T2 (more than 1 %% of the accesses of one stack-array class miss the L1 TLB): %s" % ("holds" if t2 else "fails"))
    print("   T3 (one TLB counter per million bf16 operations is separated, ratio above 1.2): %s" % ("holds" if t3 else "fails"))
    print("   rate difference of prediction 7 in the same runs: %+.2f %% (runs separated: %s)" % (d, sep(v_rate(runs, side_runs, "slow"), v_rate(runs, side_runs, "fast"))))
    return 0


def v_rate(runs, side_runs, s):
    return [sum(runs[run]["tps_rounds"][:2]) / 2 for run in side_runs[s] if len(runs[run]["tps_rounds"]) >= 2]


if __name__ == "__main__":
    sys.exit(main())
