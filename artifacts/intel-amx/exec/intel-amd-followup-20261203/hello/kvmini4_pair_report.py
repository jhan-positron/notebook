#!/usr/bin/env python3
"""kvmini4_pair_report.py - read-out of the pair runs of kvmini4-3b35-cap.sh (record ../intel-capture.md, section
14.7): both W places in ONE process, split by the time of every sample.

Words: kvmini4.load6 = the small test program of this folder. Its 12 lab threads repeat the visit of the attention
kernel of tron (the inference program under test), while stream threads on other cores copy memory. W = the
4,096-byte array that the softmax step writes. qsrc = the 4 KiB source of the 16 query rows. Place = the offset of
an array inside its 4 KiB page. Visit = the work on one block of 64 K rows (1,024 K-row reads). Pair run = one
process that changes the W place every 1,024 visits, under perf record. Counted block = a time of 2 batches (2 x
1,024 visits per lab thread) in which one W place is active. Counting error = the statistical error of a value
that comes from samples (est., 1 standard deviation, from the number of samples).

Rule (fixed in the record before the first run):
  A run counts when the program ended with exit code 0 on 1 GiB pages, its own difference line is there, the
  sample list and the time list hold the same samples, 50 blocks of 2 batches or more were found, fewer than 1 % of
  the markers name the other place, and perf lost and throttled no sample.
  Method check per run: at a qsrc place with the stored effect the program's own difference must be +1.0 % or
  more. Otherwise the sampling removed the effect in that run, and the run gives no answer.
  A measure DIFFERS inside the process when slow minus fast has the same sign in both runs of its sample form, and
  is 3 counting errors or more in each run. Otherwise it shows no difference; the read-out then gives the smallest
  difference that the two runs together could have shown (3 counting errors of the mean of the two differences).

usage: kvmini4_pair_report.py RESULTS-FOLDER [--json FILE] [--desk] [--effect "1088"] [--post-hoc]
  --desk    for desk tests with a stand-in perf: no 1 GiB pages is a note
  --effect  the qsrc places with the stored effect (default 1088)
  --post-hoc  a look OUTSIDE the rule, for runs that the rule excludes for throttle events alone: a throttle event
            becomes a note. A run is then used only when its own difference lies inside the range that prediction 1
            names for its qsrc place (+1.0 to +2.5 % at a place with the effect, -0.8 to +0.3 % at the others).
            Otherwise the sampling changed the timing of that run. Every output of this mode says that it is
            outside the rule. It replaces no result of the rule.
"""
import collections
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "icap"))
import kvmini4_cap_report as C  # noqa: E402
import kvmini4_pair as P  # noqa: E402
import icap_readout as R  # noqa: E402

GHZ = 2.70          # clock of the lab CPUs 96-107 under full load (measured 2026-12-04, record intel-queue.md)
FORMS = ("mem", "ld", "lb", "lc")
# cost of one event in clock cycles (est., record section 4.3); the sum uses steps, so a load is not counted twice:
# an L2 miss is also an L1 miss, and an L3 miss is also an L2 miss
COST = collections.OrderedDict((("l1_miss", ("L1 miss served by L2", 12.0)), ("l2_miss", ("L2 miss, added to its L1 miss", 60.0 - 12.0)),
                                ("l3_miss", ("L3 miss, added to its L2 miss", 300.0 - 60.0)), ("stlb_hit", ("DTLB miss that hits the STLB", 8.0)),
                                ("walk_done", ("completed page walk", 100.0)), ("addr_alias", ("load blocked by a store with the same low 12 address bits", 7.0))))
TLB = ("stlb_hit", "walk_done", "stlb_hit_loads", "stlb_hit_loads_k", "k_stlb_miss")
EVENT_TITLE = {"all_loads": "loads", "l1_miss": "loads that missed L1", "stlb_hit_loads": "loads that missed the DTLB and hit the STLB (precise)",
               "fb_hit": "loads that hit a fill buffer", "l2_miss": "loads that missed L2", "l3_miss": "loads that missed L3",
               "stlb_hit": "DTLB load misses that hit the STLB", "walk_done": "completed page walks for loads",
               "addr_alias": "loads blocked by a store with the same low 12 address bits", "memld": "load samples with latency"}
MEM_MEASURES = collections.OrderedDict((
    ("k_not_l1", ("K-row loads whose data did not come from L1, percent", lambda a: R.pct(a["w"] - a["L1"], a["w"]), lambda a: 100.0 * math.sqrt(max(a["c_notl1"], 1)) / a["n"])),
    ("k_beyond_lfb", ("K-row loads whose data came from L2, L3 or memory, percent", lambda a: R.pct(a["L2"] + a["L3"] + a["RAM"], a["w"]),
                      lambda a: 100.0 * math.sqrt(max(a["c_beyond"], 1)) / a["n"])),
    ("k_stlb_miss", ("K-row loads that missed the second-level TLB, percent", lambda a: R.pct(a["tlb_miss"], a["w"]), lambda a: 100.0 * math.sqrt(max(a["c_tlb_miss"], 1)) / a["n"])),
    ("k_blocked", ("K-row loads that an earlier store blocked, percent", lambda a: R.pct(a["blk_data"] + a["blk_addr"], a["w"]), lambda a: 100.0 * math.sqrt(max(a["c_blk"], 1)) / a["n"])),
    ("k_cache_lat", ("mean cache latency of a K-row load, cycles", lambda a: R.per(a["lat"], a["w"]),
                     lambda a: math.sqrt(max(a["lat2"] / a["w"] - (a["lat"] / a["w"]) ** 2, 0.0) / a["n"]) if a["w"] else 0.0)),
    ("k_instr_lat", ("mean instruction latency of a K-row load, cycles", lambda a: R.per(a["inslat"], a["lat_n"]),
                     lambda a: math.sqrt(max(a["inslat2"] / a["lat_n"] - (a["inslat"] / a["lat_n"]) ** 2, 0.0) / a["n"]) if a["lat_n"] else 0.0))))


def judge(pairs):
    """pairs = [(slow value, fast value, slow error, fast error)] of the runs that count. The rule of section 14.7."""
    ok = [(s, f, es, ef) for s, f, es, ef in pairs if s == s and f == f]
    out = {"slow": [p[0] for p in ok], "fast": [p[1] for p in ok], "diff": [p[0] - p[1] for p in ok],
           "err": [math.sqrt(p[2] ** 2 + p[3] ** 2) for p in ok], "slow_mean": R.mean([p[0] for p in ok]), "fast_mean": R.mean([p[1] for p in ok]),
           "word": "Insufficient data", "visible": float("nan"), "differs": False}
    if len(ok) < 2:
        return out
    d, e = out["diff"], out["err"]
    same = all(x > 0 for x in d) or all(x < 0 for x in d)
    out["visible"] = 3.0 * math.sqrt(sum(x * x for x in e)) / len(e)
    if same and all(abs(x) >= 3.0 * y for x, y in zip(d, e)):
        out["word"] = "differs inside the process, slow higher" if d[0] > 0 else "differs inside the process, slow lower"
        out["differs"] = True
    else:
        out["word"] = "no difference shown"
    return out


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    folder = argv[0]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    desk = "--desk" in argv
    post_hoc = "--post-hoc" in argv
    effect = [int(x) for x in (opt("--effect", "1088") or "").split()]
    out_json = opt("--json")
    log = C.read_log(folder)
    names = sorted(n for n in log if re.match(r"p-q\d+-(mem|ld|lb|lc)-r\d+$", n))
    if not names:
        print("no pair runs (names p-q<place>-<form>-r<n>) in %s/kvcap-*.log" % folder)
        return 1
    slow, fast = log[names[0]]["w1"], log[names[0]]["w2"]
    qs = sorted({log[n]["q"] for n in names}, key=lambda q: (q not in effect, q))
    runs = collections.OrderedDict()
    for n in names:
        runs[n] = P.analyze(folder, n, slow, fast, log[n], desk, throttle_note=post_hoc)
    res = {"folder": folder, "slow": slow, "fast": fast, "qsrc": qs, "effect": effect, "runs": {}, "measures": {}, "verdict": {}, "cost": {}, "post_hoc": post_hoc}
    if post_hoc:
        print("OUTSIDE THE RULE (post hoc). The rule of the record (intel-capture.md, section 14.7) excludes every run in which perf")
        print("throttled samples. This read-out treats a throttle event as a note. It uses a run only when the program's own difference")
        print("lies inside the range of prediction 1 for its qsrc place. It replaces no result of the rule. Read every 'by the rule'")
        print("word below as 'by the rule words, applied outside the rule'.")
        print()

    print("== 0. The pair runs and their checks")
    print("W places: slow %d, fast %d, both in every process. qsrc places: %s (the stored effect is at %s)." % (slow, fast, ", ".join(map(str, qs)), ", ".join(map(str, effect))))
    print("own difference = the difference of the visit time that the process itself prints (slow - fast, 30 rounds).")
    print("%-16s %-22s %9s %8s %7s %7s %8s %8s %9s %9s  %s" % ("run", "own difference", "visit ns", "stream", "blocks", "single", "markers", "wrong", "batch ms", "prog ms", "state"))
    counted, answer = {}, {}
    for n, a in runs.items():
        pp, f = a["prog"], a["facts"]
        q = log[n]["q"]
        counted[n] = not a["problems"]
        answer[n] = counted[n] and (q not in effect or (pp["diff_pct"] is not None and pp["diff_pct"] >= 1.0))
        state = "counts" if answer[n] else ("counts, but gives no answer: the effect is not there under this sampling" if counted[n] else "DOES NOT COUNT: " + " | ".join(a["problems"]))
        if post_hoc:
            lo, hi = (1.0, 2.5) if q in effect else (-0.8, 0.3)
            inside = pp["diff_pct"] is not None and lo <= pp["diff_pct"] <= hi
            thr = (a.get("stats") or {}).get("THROTTLE", 0)
            if counted[n]:
                answer[n] = inside
                state = ("outside the rule, used" if inside else "outside the rule, NOT used: own difference outside %+.1f to %+.1f %%, the sampling changed the timing" % (lo, hi)) + "; throttle events %d" % thr
        print("%-16s %-22s %9.1f %8s %7s %7s %8s %8s %9s %9.3f  %s" % (
            n, "%+.1f ns = %+.2f %%" % (pp["diff_ns"], pp["diff_pct"]) if pp["diff_pct"] is not None else "missing", pp.get("visit", float("nan")),
            "%.2f" % pp["stream"] if pp["stream"] else "-", f.get("double", "-"), f.get("single", "-"), f.get("markers", "-"), f.get("disagree", "-"),
            "%.3f" % f["batch_ms"] if "batch_ms" in f else "-", pp.get("visit", float("nan")) * 1024 / 1e6, state))
        res["runs"][n] = {"q": q, "form": n.split("-")[2], "counts": counted[n], "answer": answer[n], "problems": a["problems"], "notes": a["notes"],
                          "diff_ns": pp["diff_ns"], "diff_pct": pp["diff_pct"], "se_pct": pp["se_pct"], "visit": pp.get("visit"), "stream": pp["stream"],
                          "facts": f, "stats": a.get("stats"), "periods": a.get("periods"),
                          "batches": {w: a["place"][sg]["batches"] for sg, w in ((1, "slow"), (-1, "fast")) if a["place"]}}
    for n, a in runs.items():
        for t in a["notes"][:1]:
            print("note %s: %s" % (n, t))

    print()
    print("== 1. Prediction 1: the effect under sampling (the program's own difference of every pair run)")
    pred1 = {}
    for q in qs:
        v = [runs[n]["prog"]["diff_pct"] for n in names if log[n]["q"] == q and counted[n] and runs[n]["prog"]["diff_pct"] is not None]
        lo, hi = (1.0, 2.5) if q in effect else (-0.8, 0.3)
        inside = [x for x in v if lo <= x <= hi]
        pred1[q] = bool(v) and len(inside) == len(v)
        print("qsrc at %4d: %d counted runs: %s %%; predicted %+.1f to %+.1f %%: %d of %d inside -> prediction %s" % (
            q, len(v), " ".join("%+.2f" % x for x in v), lo, hi, len(inside), len(v), "holds" if pred1[q] else ("FAILS" if v else "not tested")))

    print()
    print("== 2. Every event per W place, inside one process: events per 1,000 K-row reads")
    print("value = samples x count between two samples / (counted batches x 1,024 visits x lab threads x 1.024).")
    print("K rows = the samples whose data address lies in the K rows. diff = slow - fast. 3 err = 3 counting errors of that diff.")
    measures = collections.OrderedDict()

    def add(q, key, title, form, pairs, unit):
        m = judge(pairs)
        m.update(title=title, form=form, unit=unit)
        measures.setdefault(q, collections.OrderedDict())[key] = m
        return m
    for q in qs:
        print()
        print("qsrc at %d" % q)
        print("%-5s %-16s %-6s %-22s %-22s %-22s %-20s %9s  %s" % ("form", "event", "class", "slow: run 1, run 2", "fast: run 1, run 2", "diff: run 1, run 2", "3 err: run 1, run 2", "mean diff", "by the rule"))
        for form in ("ld", "lb", "lc"):
            rn = [n for n in names if log[n]["q"] == q and n.split("-")[2] == form and answer[n]]
            evs = []
            for n in rn:
                for sg in (1, -1):
                    for ev in runs[n]["place"][sg]["events"]:
                        if ev not in evs:
                            evs.append(ev)
            for ev in sorted(evs, key=lambda e: (e != "all_loads", e)):
                has_k = any("k" in runs[n]["place"][sg]["events"].get(ev, {}) for n in rn for sg in (1, -1))
                for c in ([None, "k"] if has_k else [None]):
                    pairs = []
                    for n in rn:
                        vs, es, _ = P.rate(runs[n]["place"][1], ev, c)
                        vf, ef, _ = P.rate(runs[n]["place"][-1], ev, c)
                        pairs.append((vs, vf, es, ef))
                    key = "%s_%s%s" % (form, ev, "_k" if c else "")
                    m = add(q, key, "%s%s, per 1,000 K-row reads (form %s)" % (EVENT_TITLE.get(ev, ev), ", K rows alone" if c else "", form), form, pairs, "per 1,000 K-row reads")
                    m["event"], m["class"] = ev, c or "all"
                    print("%-5s %-16s %-6s %-22s %-22s %-22s %-20s %9s  %s" % (
                        form, ev, c or "all", " ".join("%.5g" % x for x in m["slow"]), " ".join("%.5g" % x for x in m["fast"]),
                        " ".join("%+.4g" % x for x in m["diff"]), " ".join("%.3g" % (3 * x) for x in m["err"]),
                        "%+.2f %%" % (100 * (m["slow_mean"] / m["fast_mean"] - 1)) if m["fast_mean"] else "-",
                        m["word"] + (" (could show %.3g = %.2f %%)" % (m["visible"], 100 * m["visible"] / m["fast_mean"]) if (not m["differs"] and m["fast_mean"] and m["visible"] == m["visible"]) else "")))
        rn = [n for n in names if log[n]["q"] == q and n.split("-")[2] == "mem" and answer[n]]
        print("load samples with latency (form mem), K-row loads:")
        for key, (title, fn, err) in MEM_MEASURES.items():
            pairs = []
            for n in rn:
                ks, kf = runs[n]["place"][1].get("mem", {}).get("k"), runs[n]["place"][-1].get("mem", {}).get("k")
                if not ks or not kf or not ks["w"] or not kf["w"] or (key == "k_instr_lat" and not (ks["lat_n"] and kf["lat_n"])):
                    continue
                pairs.append((fn(ks), fn(kf), err(ks), err(kf)))
            m = add(q, key, title, "mem", pairs, "percent" if "percent" in title else "cycles")
            print("%-5s %-55s slow %-18s fast %-18s diff %-20s 3 err %-16s %s" % (
                "mem", title[:55], " ".join("%.4g" % x for x in m["slow"]), " ".join("%.4g" % x for x in m["fast"]), " ".join("%+.3g" % x for x in m["diff"]),
                " ".join("%.3g" % (3 * x) for x in m["err"]), m["word"] + (" (could show %.3g)" % m["visible"] if (not m["differs"] and m["visible"] == m["visible"]) else "")))
        nk = [sum(runs[n]["place"][sg].get("mem", {}).get("k", {}).get("n", 0) for n in rn) for sg in (1, -1)]
        print("      K-row load samples in the counted blocks: slow %d, fast %d (%d runs)" % (nk[0], nk[1], len(rn)))

    print()
    print("== 3. Plausibility: what the differences would cost, against the timing effect of the same runs")
    print("cost of one event in clock cycles (est.): %s." % "; ".join("%s %s%.0f" % (t, "+" if "added" in t else "", c) for t, c in COST.values()))
    print("Clock of the lab CPUs: %.2f GHz. One visit = 1,024 K-row reads. The costs are estimates: this is a plausibility check, not a proof." % GHZ)
    for q in qs:
        ms = measures.get(q, {})
        rn = [n for n in names if log[n]["q"] == q and answer[n]]
        dns = [runs[n]["prog"]["diff_ns"] for n in rn if runs[n]["prog"]["diff_ns"] is not None]
        eff = R.mean(dns) * GHZ / 1024.0 if dns else float("nan")   # cycles per K-row read
        print()
        print("qsrc at %d: timing effect of the %d pair runs: %+.1f ns per visit = %+.3f clock cycles per K-row read (est. at %.2f GHz)" % (q, len(dns), R.mean(dns) if dns else float("nan"), eff, GHZ))
        tot, tot_vis, rows = 0.0, 0.0, []
        for ev, (title, cost) in COST.items():
            key = next((k for k, m in ms.items() if m.get("event") == ev and m.get("class") == "all"), None)
            if key is None or ms[key]["word"] == "Insufficient data":
                rows.append((ev, None))
                continue
            m = ms[key]
            d = R.mean(m["diff"])
            cyc, vis = d * cost / 1000.0, m["visible"] * cost / 1000.0
            tot += cyc
            tot_vis += vis * vis
            rows.append((ev, (d, cyc, vis, m["word"])))
        for ev, r in rows:
            if r is None:
                print("   %-11s no value" % ev)
            else:
                print("   %-11s diff %+10.4g per 1,000 K-row reads -> %+8.4f cycles per K-row read (3 errors: %.4f)  [%s]" % (ev, r[0], r[1], r[2], r[3]))
        if any(r for _, r in rows):
            print("   sum of the six lines: %+.4f cycles per K-row read (3 errors of the sum: %.4f); timing effect %+.3f" % (tot, math.sqrt(tot_vis), eff))
        if "k_cache_lat" in ms and ms["k_cache_lat"]["word"] != "Insufficient data":
            m = ms["k_cache_lat"]
            print("   mean cache latency of a K-row load: %+.4f cycles (3 errors %.4f); a K-row read has 4 K-row loads, so at most %+.4f cycles per K-row read" % (
                R.mean(m["diff"]), m["visible"], 4 * R.mean(m["diff"])))
            print("   (loads overlap in time, so the sum of their latencies is an upper bound of the time they add)")
        res["cost"][str(q)] = {"effect_cycles_per_kread": eff, "effect_ns": R.mean(dns) if dns else None, "sum_cycles": tot, "sum_3err": math.sqrt(tot_vis),
                               "rows": {ev: (None if r is None else {"diff": r[0], "cycles": r[1], "visible": r[2], "word": r[3]}) for ev, r in rows}}

    print()
    print("== 4. Result lines")
    for q in qs:
        ms = measures.get(q, {})
        rn = [n for n in names if log[n]["q"] == q]
        n_count, n_ans = sum(1 for n in rn if counted[n]), sum(1 for n in rn if answer[n])
        diff = [k for k, m in ms.items() if m["differs"]]
        lack = [k for k, m in ms.items() if m["word"] == "Insufficient data"]
        tlb = [k for k, m in ms.items() if m.get("event") in TLB or k in TLB]
        tlb_diff = [k for k in tlb if ms[k]["differs"]]
        if n_ans == 0:
            line = "NO RESULT: no pair run gives an answer (%d of %d runs count)" % (n_count, len(rn))
        elif diff:
            line = "INSIDE ONE PROCESS these measures differ between the slow and the fast W place: %s" % "; ".join(
                "%s (slow %.5g, fast %.5g, %+.2f %%)" % (k, ms[k]["slow_mean"], ms[k]["fast_mean"], 100 * (ms[k]["slow_mean"] / ms[k]["fast_mean"] - 1) if ms[k]["fast_mean"] else float("nan"))
                for k in diff)
        else:
            line = "INSIDE ONE PROCESS no measure differs between the slow and the fast W place (%d measures)" % (len(ms) - len(lack))
        if lack:
            line += ". Insufficient data for: %s" % ", ".join(lack)
        print("RESULT for qsrc at %d (%d of %d runs count, %d give an answer): %s" % (q, n_count, len(rn), n_ans, line))
        print("   TLB measures at qsrc %d: %s" % (q, "; ".join("%s: slow %.5g, fast %.5g, %s" % (k, ms[k]["slow_mean"], ms[k]["fast_mean"], ms[k]["word"]) for k in tlb) or "none"))
        print("   prediction 2 (no TLB measure differs): %s" % ("not tested" if not tlb or all(ms[k]["word"] == "Insufficient data" for k in tlb) else ("FAILS: " + ", ".join(tlb_diff) if tlb_diff else "holds")))
        if q in effect:
            hyp = [k for k in diff if ms[k]["diff"][0] > 0 and (k in ("ld_l1_miss_k", "ld_l1_miss", "lb_fb_hit", "lb_fb_hit_k", "lb_l2_miss", "lb_l2_miss_k", "k_cache_lat", "k_instr_lat", "k_not_l1", "k_beyond_lfb"))]
            print("   prediction 4 (hypothesis: K-row L1 misses, fill-buffer hits, L2 misses or the K-row latency are higher at the slow place): %s" % (
                "not tested" if n_ans == 0 else ("holds for: " + ", ".join(hyp) if hyp else "NOT shown by these runs")))
        else:
            print("   prediction 3 (no measure differs at this qsrc place): %s" % ("not tested" if n_ans == 0 else ("FAILS: " + ", ".join(diff) if diff else "holds")))
        res["verdict"][str(q)] = line
        res["measures"][str(q)] = ms
    res["prediction1"] = {str(q): v for q, v in pred1.items()}
    probs = ["%s: %s" % (n, t) for n, a in runs.items() for t in a["problems"]]
    print()
    print("PROBLEMS: %s" % ("none" if not probs else len(probs)))
    for t in probs[:40]:
        print("  %s" % t)
    res["problems"] = probs
    if out_json:
        def clean(o):
            if isinstance(o, dict):
                return {str(k): clean(v) for k, v in o.items()}
            if isinstance(o, (list, tuple)):
                return [clean(v) for v in o]
            if isinstance(o, float) and (o != o or o in (float("inf"), float("-inf"))):
                return None
            return o
        json.dump(clean(res), open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
