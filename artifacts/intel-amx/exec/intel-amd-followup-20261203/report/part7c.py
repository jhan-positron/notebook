"""Update 7c of the report page: the numbers, the chart and the tables for the cache-ways test (run 9 on delphi-3b35,
run 14 on andoria-07) and for the control of the copy load (run 10 on delphi-3b35, run 15 on andoria-07).
gen_report.py loads this file beside itself. No measured number is typed here: every value comes from a read-out."""
import re

# (mode of the program, the words of the chart row, the words of the text)
CODES = (("cpnt", "load 64 bytes, then a non-temporal store", "copy with non-temporal stores"),
         ("cploop", "load 64 bytes, then an ordinary store", "copy with ordinary stores"),
         ("movsb", "rep movsb", "copy with rep movsb"))
NEW = (("i9", "load3_run9_intel"), ("a14", "load3_run14_amd"), ("i10", "load5_run10_intel"), ("a15", "load5_run15_amd"),
       ("i11", "load6_run11_intel"), ("a16", "load6_run16_amd"))
WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
NO_DELAY = 5.0   # a cache group "shows no delay" when both of its lab threads stay below this pair value (percent)
SHOWS_NS = 190.0   # the Intel effect "shows" in a step when the mean of the lab threads is +0.19 us or more (rule of the note for update 7d)
THR_LOW = 0.8    # the lower mark for the thread values of the Intel pair steps (percent)


def v1088(s):
    """The visit of the side of a step that has W at 1,088 (ns)."""
    if s.get("visit_1088") is not None:
        return s["visit_1088"]
    return s["f_visit"] if s["f_off"] == 1088 else (s["s_visit"] if s["s_off"] == 1088 else None)


def row1088(s):
    """The row loop of the side of a step that has W at 1,088 (ns)."""
    return s["f_row"] if s["f_off"] == 1088 else (s["s_row"] if s["s_off"] == 1088 else None)


def dns(s):
    return s["d_ns"] if s.get("d_ns") is not None else s["s_visit"] - s["f_visit"]


def extra_steps(steps):
    """{number of extra arrays: [steps of the build load4 under the copy load, without the prefetch request]}"""
    out = {}
    for s in steps:
        m = re.search(r"load4 extra (\d+)", s["label"])
        if m and s["str"] > 1 and "prefetch" not in s["label"]:
            out.setdefault(int(m.group(1)), []).append(s)
    return out


def groups_of(s):
    """The pair values of the lab threads of a step, two for each cache group, in the order of the CPUs."""
    v = [x[1] for x in s["thr"]]
    return [v[i:i + 2] for i in range(0, len(v), 2)]


def numbers(P, N, I, D, G):
    L3, L3K = D["l3"], D["l3_keys"]
    f_int, f_rng, warn = G.f_int, G.f_rng, G.warn
    for k, v in NEW:
        L3K[k] = v
        L3[k] = I.json(v)
        f = L3.get(k) or {}
        for s_ in f.get("steps", []):     # the read-out of load6_read.py gives one record for each thread
            if s_.get("thr") and isinstance(s_["thr"][0], dict):
                s_["thr_d"], s_["thr"] = s_["thr"], [[t["cpu"], t["d_pct"]] for t in s_["thr"]]
        bad = [s["label"] for s in f.get("steps", []) if s.get("problem")]
        if bad:
            warn("The read-out %s marks %d steps with a problem: %s." % (v, len(bad), "; ".join(bad[:4])))
        P(k + "_steps", f_int(len(f["steps"])) if f else None, v, "count of the steps")
        m = re.search(r"^load average ([\d.]+)", I.text(v + "_txt") or "", re.M)
        P(k + "_load", m.group(1) if m else None, v + "_txt", "head line \"load average\": the first value")
        m = re.search(r"^start (\S+) host", I.text(v + "_txt") or "", re.M)
        P(k + "_start", (m.group(1)[11:19] + " UTC") if m else None, v + "_txt", "head line \"start\": the time")
        for n, r in sorted((f.get("reference_visit_ns") or {}).items()):
            P("%s_ref_%s" % (k, n), f_int(r) + " ns", v, "reference_visit_ns.%s: visit of %s lab threads without stream threads, W at the reference place" % (n, n))
    st = lambda k: (L3.get(k) or {}).get("steps", [])
    S = lambda k, label: next((s for s in st(k) if s["label"] == label), None)
    M = lambda k, rx: [s for s in st(k) if re.search(rx, s["label"])]
    num = lambda name: float(re.search(r"[-+]?\d+(?:\.\d+)?", str(N[name]).replace(",", "")).group(0))
    two = lambda v, d, unit: (("%%+.%df and %%+.%df" % (d, d)) % tuple(v)) + unit
    lohi = lambda v, form, unit: (form + " to " + form) % (min(v), max(v)) + unit
    C7 = D["c7"] = {}

    # ---- the control of the copy load: the pair W 2,560 against 1,088 under each copy code, two starts on each machine
    pair = lambda k, mode: [s for s in (S(k, ("B: %s 4 groups, W 2560 against 1088" if k == "a15" else "N: %s 72, W 2560 against 1088") % mode + t) for t in ("", ", repeat")) if s]
    A = {m: pair("a15", m) for m in ("cpnt", "cploop", "movsb", "copy")}
    Ii = {m: pair("i10", m) for m in ("cpnt", "cploop", "movsb", "copy")}
    ok = all(len(A[m]) == 2 and len(Ii[m]) == 2 for m in A)
    C7["A"], C7["I"], C7["ok"] = A, Ii, ok
    if not ok:
        warn("The control of the copy load has no read-out for one or more pair steps. Its numbers print as pending.")
    hA, hI = "steps \"B: %s 4 groups, W 2560 against 1088\" and its repeat", "steps \"N: %s 72, W 2560 against 1088\" and its repeat"
    lows, highs = [], []
    for m in ("cpnt", "cploop", "movsb", "copy"):
        a, i = A[m], Ii[m]
        full = len(a) == 2 and len(i) == 2
        P("c_a_%s_us" % m, two([dns(s) / 1000.0 for s in a], 1, " us") if full else None, "load5_run15_amd", hA % m + ": d_ns")
        P("c_a_%s_pct" % m, two([s["d_pct"] for s in a], 0, " %") if full else None, "load5_run15_amd", hA % m + ": d_pct")
        P("c_i_%s_us" % m, two([dns(s) / 1000.0 for s in i], 2, " us") if full else None, "load5_run10_intel", hI % m + ": d_ns")
        P("c_i_%s_pct" % m, two([s["d_pct"] for s in i], 2, " %") if full else None, "load5_run10_intel", hI % m + ": d_pct")
        lo = min(dns(s) for s in a) / max(dns(s) for s in i) if full else None
        hi = max(dns(s) for s in a) / min(dns(s) for s in i) if full else None
        P("c_x_%s" % m, ("%.0f to %.0f times" % (lo, hi)) if full else None, "load5_run15_amd",
          hA % m + " against " + hI % m + " of load5_run10_intel: lowest AMD d_ns divided by the highest Intel d_ns, and highest divided by lowest")
        if full and m != "copy":
            lows.append(lo)
            highs.append(hi)
    P("c_x_all", ("%.0f to %.0f times" % (min(lows), max(highs))) if len(lows) == 3 else None, "load5_run15_amd",
      "the three copy codes cpnt, cploop and movsb: the lowest and the highest ratio of the AMD d_ns to the Intel d_ns (W 2,560 against 1,088, two starts each)")
    P("c_x_all_n", ("%.0f to %.0f" % (min(lows), max(highs))) if len(lows) == 3 else None, "load5_run15_amd", "the same two ratios without the word times")
    i8s = [s for m in ("cpnt", "cploop", "movsb", "copy") for s in Ii[m]]
    a6s = [s for m in ("cpnt", "cploop", "movsb") for s in A[m]]
    a8s = [s for m in ("cpnt", "cploop", "movsb", "copy") for s in A[m]]
    P("c_i10_n", WORD.get(len(i8s)) if i8s else None, "load5_run10_intel", "count of the pair steps W 2,560 against 1,088 under the four copy codes")
    P("c_i10_us_rng", lohi([dns(s) / 1000.0 for s in i8s], "%+.2f", " us") if i8s else None, "load5_run10_intel", "the eight pair steps: d_ns, lowest and highest")
    P("c_i10_pct_rng", lohi([s["d_pct"] for s in i8s], "%+.1f", " %") if i8s else None, "load5_run10_intel", "the eight pair steps: d_pct, lowest and highest")
    P("c_i10_pct_rng2", lohi([s["d_pct"] for s in i8s], "%+.2f", " %") if i8s else None, "load5_run10_intel", "the eight pair steps: d_pct, lowest and highest")
    P("c_a15_us_rng", lohi([dns(s) / 1000.0 for s in a6s], "%+.1f", " us") if a6s else None, "load5_run15_amd", "the six pair steps under cpnt, cploop and movsb: d_ns, lowest and highest")
    P("c_a15_pct_rng", lohi([s["d_pct"] for s in a6s], "%+.0f", " %") if a6s else None, "load5_run15_amd", "the six pair steps under cpnt, cploop and movsb: d_pct, lowest and highest")
    P("c_i10_lab", f_int(i8s[0]["lab"]) if i8s else None, "load5_run10_intel", "pair steps: count of the lab threads")
    P("c_i10_str", f_int(i8s[0]["str"]) if i8s else None, "load5_run10_intel", "pair steps: count of the stream threads")
    P("c_a15_lab", f_int(a6s[0]["lab"]) if a6s else None, "load5_run15_amd", "pair steps: count of the lab threads")
    P("c_a15_str", f_int(a6s[0]["str"]) if a6s else None, "load5_run15_amd", "pair steps: count of the stream threads")
    # the earlier build of the lab program (kvmini4.load3) in the same state on the Intel machine
    EARLY = [("i7", "F: copy 72, W 2560 against 1088"), ("i7", "J: scan copy 72, W 2560 against 1088"), ("i8", "K: copy 72, W 2560 against 1088"),
             ("i8", "K: copy 72, W 2560 against 1088, repeat"), ("i9", "M: load3, copy 72, W 2560 against 1088"), ("i10", "N: load3 copy 72, W 2560 against 1088")]
    e = [s for s in (S(k, x) for k, x in EARLY) if s]
    hE = "the build kvmini4.load3 with 72 copy threads, W 2,560 against 1,088, in run 7 (two steps), run 8 (two), run 9 and run 10 (one each)"
    P("c_ie_n", WORD.get(len(e)) if e else None, "load5_run10_intel", hE + ": count of the starts")
    P("c_ie_pct_rng", lohi([s["d_pct"] for s in e], "%+.2f", " %") if e else None, "load5_run10_intel", hE + ": d_pct, lowest and highest")
    P("c_ie_us_rng", lohi([dns(s) / 1000.0 for s in e], "%+.2f", " us") if e else None, "load5_run10_intel", hE + ": visit difference, lowest and highest")
    both = e + i8s
    P("c_i_us_all", lohi([dns(s) / 1000.0 for s in both], "%+.2f", " us") if e and i8s else None, "load5_run10_intel",
      "the eight pair steps of run 10 and the six starts of the earlier build: visit difference, lowest and highest")
    P("c_i_pct_all", lohi([s["d_pct"] for s in both], "%+.1f", " %") if e and i8s else None, "load5_run10_intel",
      "the eight pair steps of run 10 and the six starts of the earlier build: d_pct, lowest and highest")
    b3 = S("i10", "N: load3 copy 72, W 2560 against 1088")
    P("c_i10_load3", ("%+.2f %%" % b3["d_pct"]) if b3 else None, "load5_run10_intel", "step \"N: load3 copy 72, W 2560 against 1088\": d_pct")
    P("c_i10_memcpy1", ("%+.1f %%" % max(s["d_pct"] for s in Ii["copy"])) if Ii["copy"] else None, "load5_run10_intel", "the two pair steps under the mode copy of the build load5: the higher d_pct")
    # controls, swapped pairs, no stream threads, row loop share, thread values (Intel)
    c = M("i10", r"control W 1088 against 1088$")
    P("c_i10_ctl", f_rng(min(s["d_pct"] for s in c), max(s["d_pct"] for s in c)) if c else None, "load5_run10_intel", "the four control steps (W at 1,088 on both sides): d_pct, lowest and highest")
    sw = M("i10", r"pair swapped")
    P("c_i10_swap", two([s["d_pct"] for s in sw], 2, " %") if len(sw) == 2 else None, "load5_run10_intel", "the two steps with the pair swapped (cploop, movsb): d_pct")
    C7["i10_swap_all"] = bool(sw) and all(x[1] < 0 for s in sw for x in s["thr"])
    swa = M("a15", r"pair swapped")
    P("c_a15_swap", two([s["d_pct"] for s in swa], 2, " %") if len(swa) == 2 else None, "load5_run15_amd", "the two steps with the pair swapped (cploop, movsb): d_pct")
    none = [s for s in (S("i8", x) for x in ("K: 12 lab threads, no stream threads", "K: no stream threads, W 0 against 1088", "K: no stream threads, W 2560 against 1088",
                                             "K: 12 lab threads, no stream threads, at the end")) if s] + M("i10", r"^N: 12 lab threads, no stream threads")
    P("c_i_none_rng", f_rng(min(s["d_pct"] for s in none), max(s["d_pct"] for s in none)) if none else None, "load5_run10_intel",
      "steps without stream threads of run 8 (W at 64 twice, W at 0, W at 2,560) and of run 10 (W at 64 twice): d_pct, lowest and highest")
    sh = [100.0 * (s["s_row"] - s["f_row"]) / (s["s_visit"] - s["f_visit"]) for s in i8s]
    P("c_i10_row_share", ("%.0f to %.0f %%" % (min(sh), max(sh))) if sh else None, "load5_run10_intel", "the eight pair steps: (s_row - f_row) / (s_visit - f_visit), lowest and highest")
    thr = [x[1] for s in i8s for x in s["thr"]]
    P("c_i10_thr_n", f_int(len(thr)) if thr else None, "load5_run10_intel", "the eight pair steps: count of the thread values (field thr)")
    P("c_i10_thr_in", f_int(sum(1 for x in thr if x >= THR_LOW)) if thr else None, "load5_run10_intel", "the eight pair steps: count of the thread values at or above +%.1f %%" % THR_LOW)
    P("c_i10_thr_max", ("%+.1f %%" % max(thr)) if thr else None, "load5_run10_intel", "the eight pair steps: the highest thread value")
    P("c_i10_thr_low", ", ".join("%+.2f" % x for x in sorted(thr) if x < THR_LOW) + " %" if thr else None, "load5_run10_intel", "the eight pair steps: the thread values below +%.1f %%" % THR_LOW)
    sf = [s["s_soft"] / s["f_soft"] for s in i8s]
    P("c_i10_soft", ("%.3f to %.3f" % (min(sf), max(sf))) if sf else None, "load5_run10_intel", "the eight pair steps: s_soft / f_soft, lowest and highest")
    # the lab threads of the AMD machine by cache group
    tn = [x[1] for s in A["cpnt"] for x in s["thr"]]
    P("c_a15_cpnt_thr", lohi(tn, "%+.0f", " %") if tn else None, "load5_run15_amd", "the two pair steps under cpnt: field thr, lowest and highest value of a lab thread")
    C7["a15_cpnt_all"] = bool(tn) and min(tn) > NO_DELAY
    gl = [groups_of(s) for s in A["cploop"]]
    if len(gl) == 2 and all(len(g) == 4 for g in gl):
        mean = [sum(gl[0][j] + gl[1][j]) / 4.0 for j in range(4)]
        order = sorted(range(4), key=lambda j: -mean[j])
        g1, g2, rest = order[0], order[1], order[2:]
        vals = lambda j, src: [x for g in src for x in g[j]]
        gm = [groups_of(s) for s in A["movsb"]]
        P("c_a15_g1", lohi(vals(g1, gl), "%+.0f", " %"), "load5_run15_amd", "the two pair steps under cploop: field thr, the two lab threads of the cache group with the highest mean")
        P("c_a15_g2", lohi(vals(g2, gl), "%+.0f", " %"), "load5_run15_amd", "the two pair steps under cploop: field thr, the two lab threads of the cache group with the second mean")
        rv = [x for j in rest for x in vals(j, gl + gm)]
        P("c_a15_rest", f_rng(min(rv), max(rv), 1), "load5_run15_amd", "the pair steps under cploop and movsb: field thr, the four lab threads of the other two cache groups")
        cpus = [x[0] for x in A["cploop"][0]["thr"]]
        C7["a15_groups"] = {"cpus": cpus, "g1": cpus[2 * g1:2 * g1 + 2], "g2": cpus[2 * g2:2 * g2 + 2]}
        P("c_a15_carry", ("%d to %d" % (min(sum(1 for x in s_ if x > NO_DELAY) for s_ in ([x[1] for x in s["thr"]] for s in A["cploop"] + A["movsb"])),
                                        max(sum(1 for x in s_ if x > NO_DELAY) for s_ in ([x[1] for x in s["thr"]] for s in A["cploop"] + A["movsb"])))), "load5_run15_amd",
          "the pair steps under cploop and movsb: count of the lab threads with a pair value above +%.0f %%, lowest and highest" % NO_DELAY)
    else:
        for n_ in ("c_a15_g1", "c_a15_g2", "c_a15_rest", "c_a15_carry"):
            P(n_, None, "load5_run15_amd", "field thr of the pair steps under cploop")
    sha = [100.0 * (s["s_row"] - s["f_row"]) / (s["s_visit"] - s["f_visit"]) for s in a8s]
    P("c_a15_row_share", ("%.0f to %.0f %%" % (min(sha), max(sha))) if sha else None, "load5_run15_amd", "the eight pair steps: (s_row - f_row) / (s_visit - f_visit), lowest and highest")
    P("c_a15_row_mean", ("%.0f %%" % (sum(sha) / len(sha))) if sha else None, "load5_run15_amd", "the eight pair steps: (s_row - f_row) / (s_visit - f_visit), mean")
    sfa = [100.0 * (s["s_soft"] / s["f_soft"] - 1.0) for s in a8s]
    P("c_a15_soft", ("%.0f to %.0f %%" % (min(sfa), max(sfa))) if sfa else None, "load5_run15_amd", "the eight pair steps: s_soft / f_soft - 1, lowest and highest")

    # ---- the prefetch request in software ----------------------------------------------------------------------------
    rq = M("i8", r"copy 72, W \d+ against 1088, prefetch request") + M("i10", r"W 2560 against 1088, prefetch request")
    P("c_i_pf_rng", f_rng(min(s["d_pct"] for s in rq), max(s["d_pct"] for s in rq)) if rq else None, "load5_run10_intel",
      "steps with the prefetch request under 72 copy threads, a pair of two places: run 8 (W at 2,560 twice, W at 0, W at 64) and run 10 (cploop, movsb): d_pct, lowest and highest")
    P("c_i_pf_n", f_int(len(rq)) if rq else None, "load5_run10_intel", "the same steps: count")
    cuts = {}
    def cut(name, part, whole, key, how, est=False):
        ok_ = part is not None and whole
        v = [100.0 * (1.0 - part / w) for w in (whole if isinstance(whole, list) else [whole])] if ok_ else []
        if v:
            cuts[name] = v
        txt = ("%.0f %%" % v[0]) if len(v) == 1 else (("%.0f to %.0f %%" % (min(v), max(v))) if v else None)
        P(name, (("est. " if est else "") + txt) if txt else None, key, how)
    dp = lambda s: s["d_pct"] if s else None
    a13p64, a13w64 = S("a13", "C: copy 4 groups, W 64 against 1088, prefetch request 8 rows ahead"), S("a13", "C: copy 4 groups, W 64 against 1088")
    a13p0 = S("a13", "C: copy 4 groups, W 0 against 1088, prefetch request 8 rows ahead")
    a13w, a13p = S("a13", "C: copy 4 groups, W 2560 against 1088"), S("a13", "C: copy 4 groups, W 2560 against 1088, prefetch request 8 rows ahead")
    cut("c_cut_a13_2560", dp(a13p), dp(a13w), "load3_run13_amd", "W 2,560 against 1,088: 1 - d_pct with the prefetch request / d_pct without it (first start)")
    cut("c_cut_a13_64", dp(a13p64), dp(a13w64), "load3_run13_amd", "W 64 against 1,088: 1 - d_pct with the prefetch request / d_pct without it")
    P("c_a13_w64", ("%+.1f %%" % dp(a13w64)) if a13w64 else None, "load3_run13_amd", "step \"C: copy 4 groups, W 64 against 1088\": d_pct")
    P("c_a13_pf_w64", ("%+.1f %%" % dp(a13p64)) if a13p64 else None, "load3_run13_amd", "the same pair with the prefetch request: d_pct")
    P("c_a13_pf_w0", ("%+.1f %%" % dp(a13p0)) if a13p0 else None, "load3_run13_amd", "step \"C: copy 4 groups, W 0 against 1088, prefetch request 8 rows ahead\": d_pct")
    sc0 = ((D.get("scan") or {}).get("amd_C") or {})
    sc0 = sc0.get(0, sc0.get("0"))
    cut("c_cut_a13_0", dp(a13p0), dp(sc0), "load3_run13_amd", "W 0 against 1,088: 1 - d_pct with the prefetch request (run 13) / d_pct of the scan step of run 12 without it", est=True)
    for m in ("cploop", "movsb"):
        p = next(iter(M("a15", r"^B: %s 4 groups, W 2560 against 1088, prefetch request" % m)), None)
        P("c_a15_pf_%s" % m, ("%+.1f %%" % dp(p)) if p else None, "load5_run15_amd", "step with the prefetch request under %s, W 2,560 against 1,088: d_pct" % m)
        cut("c_cut_a15_%s" % m, dp(p), [dp(s) for s in A[m]] if len(A[m]) == 2 else None, "load5_run15_amd",
            "%s, W 2,560 against 1,088: 1 - d_pct with the prefetch request / d_pct of each of the two starts without it" % m)
    try:
        rd_w, rd_p = num("ld_pct2"), num("ld_pf_pct")
    except Exception:
        rd_w = rd_p = None
    P("c_rd_pf", ("%+.1f %%" % rd_p) if rd_p is not None else None, N.how["ld_pf_pct"][0] if "ld_pf_pct" in N.how else "record", "the number ld_pf_pct of this page with one decimal")
    cut("c_cut_read", rd_p, rd_w, N.how["ld_pf_pct"][0] if "ld_pf_pct" in N.how else "record",
        "reading threads on 6 cache groups (run 10 on andoria-07): 1 - pair value with the prefetch request / pair value without it (numbers ld_pf_pct and ld_pct2)")
    allc = [x for v in cuts.values() for x in v]
    # how much the request shortens the visit with W at 1,088
    def less(sets):
        lo = min(1.0 - max(w) / min(o) for w, o in sets)
        hi = max(1.0 - min(w) / max(o) for w, o in sets)
        return "%.1f to %.1f %%" % (100.0 * lo, 100.0 * hi)
    def wo(k, mode, n):
        sel = [s for s in st(k) if s["mode"] == mode and s["str"] == n and "load3" not in s["label"] and "extra" not in s["label"] and "samples" not in s["label"]]
        return ([v1088(s) for s in sel if "prefetch" in s["label"]], [v1088(s) for s in sel if "prefetch" not in s["label"]])
    us_r = lambda v: ("%.1f us" % (min(v) / 1000.0)) if "%.1f" % (min(v) / 1000.0) == "%.1f" % (max(v) / 1000.0) else "%.1f to %.1f us" % (min(v) / 1000.0, max(v) / 1000.0)
    si = [x for x in (wo("i8", "copy", 72), wo("i10", "cploop", 72), wo("i10", "movsb", 72)) if x[0] and x[1]]
    sa13 = [x for x in (wo("a13", "copy", 16),) if x[0] and x[1]]
    sa15 = [x for x in (wo("a15", "cploop", 16), wo("a15", "movsb", 16)) if x[0] and x[1]]
    hw = "visit of the side with W at 1,088, steps with the prefetch request against steps without it under the same load"
    P("c_i_pf_less", less(si) if len(si) == 3 else None, "load5_run10_intel", hw + " (run 8: memcpy copy; run 10: cploop, movsb): lowest and highest cut")
    P("c_i_pf_us", us_r([x for w, o in si for x in w]) if len(si) == 3 else None, "load5_run10_intel", hw + ": the visits with the request")
    P("c_i_nopf_us", us_r([x for w, o in si for x in o]) if len(si) == 3 else None, "load5_run10_intel", hw + ": the visits without the request")
    P("c_a_pf_less", less(sa13 + sa15) if len(sa13 + sa15) == 3 else None, "load5_run15_amd", hw + " (run 13: memcpy copy; run 15: cploop, movsb): lowest and highest cut")
    P("c_a13_pf_us", us_r([x for w, o in sa13 for x in w]) if sa13 else None, "load3_run13_amd", hw + ": the visits with the request")
    P("c_a13_nopf_us", us_r([x for w, o in sa13 for x in o]) if sa13 else None, "load3_run13_amd", hw + ": the visits without the request")
    P("c_a15_pf_us", us_r([x for w, o in sa15 for x in w]) if len(sa15) == 2 else None, "load5_run15_amd", hw + " (cploop, movsb): the visits with the request")
    P("c_a15_nopf_us", us_r([x for w, o in sa15 for x in o]) if len(sa15) == 2 else None, "load5_run15_amd", hw + " (cploop, movsb): the visits without the request")

    # ---- the cache-ways test ---------------------------------------------------------------------------------------
    ea, ei = extra_steps(st("a14")), extra_steps(st("i9"))
    C7["extra"] = {"a14": ea, "i9": ei}
    def ratio(e_, n, fn):
        if not e_.get(0) or not all(e_.get(x) for x in n):
            return None
        base = [fn(s) for s in e_[0]]
        v = [fn(s) for x in n for s in e_[x]]
        return min(v) / max(base), max(v) / min(base)
    def PR(name, e_, n, fn, form, key, how):
        r = ratio(e_, n, fn)
        P(name, (form % r) if r else None, key, how)
    hx = "build load4 under the copy load, steps without the prefetch request, side with W at 1,088: "
    PR("c_a14_v1", ea, (1,), v1088, "%.2f to %.2f times", "load3_run14_amd", hx + "visit with 1 extra array / visit with none, lowest and highest")
    PR("c_a14_v24", ea, (2, 4), v1088, "%.1f to %.1f times", "load3_run14_amd", hx + "visit with 2 or 4 extra arrays / visit with none, lowest and highest")
    PR("c_a14_row", ea, (1, 2, 4), row1088, "%.1f to %.1f times", "load3_run14_amd", hx + "row loop with 1, 2 or 4 extra arrays / row loop with none, lowest and highest")
    ni = tuple(sorted(x for x in ei if x > 0))
    PR("c_i9_row", ei, ni, row1088, "%.2f to %.2f times", "load3_run9_intel", hx + "row loop with 1 to 8 extra arrays / row loop with none, lowest and highest")
    r1, r8 = ratio(ei, (1,), v1088), ratio(ei, (8,), v1088)
    P("c_i9_v1", ("%.1f to %.1f %%" % (100 * (r1[0] - 1), 100 * (r1[1] - 1))) if r1 else None, "load3_run9_intel", hx + "visit with 1 extra array / visit with none - 1, lowest and highest")
    P("c_i9_v8", ("%.0f to %.0f %%" % (100 * (r8[0] - 1), 100 * (r8[1] - 1))) if r8 else None, "load3_run9_intel", hx + "visit with 8 extra arrays / visit with none - 1, lowest and highest")
    pa = lambda n, t="": S("a14", "A: load4 extra %d, copy 4 groups, W 2560 against 1088%s" % (n, t))
    pi = lambda n, t="": S("i9", "M: load4 extra %d, copy 72, W 2560 against 1088%s" % (n, t))
    a0, i0 = [s for s in (pa(0), pa(0, ", at the end")) if s], [s for s in (pi(0), pi(0, ", at the end")) if s]
    P("c_a14_p0", lohi([s["d_pct"] for s in a0], "%+.0f", " %") if len(a0) == 2 else None, "load3_run14_amd", "build load4 without extra arrays, W 2,560 against 1,088, at the start and at the end: d_pct")
    P("c_a14_p0_2", two([s["d_pct"] for s in a0], 2, " %") if len(a0) == 2 else None, "load3_run14_amd", "the same two steps: d_pct")
    P("c_i9_p0_2", two([s["d_pct"] for s in i0], 2, " %") if len(i0) == 2 else None, "load3_run9_intel", "build load4 without extra arrays, W 2,560 against 1,088, at the start and at the end: d_pct")
    for n in (1, 2, 4):
        P("c_a14_p%d" % n, ("%+.0f %%" % pa(n)["d_pct"]) if pa(n) else None, "load3_run14_amd", "step \"A: load4 extra %d, copy 4 groups, W 2560 against 1088\": d_pct" % n)
    P("c_i9_p1", ("%+.2f %%" % pi(1)["d_pct"]) if pi(1) else None, "load3_run9_intel", "step \"M: load4 extra 1, copy 72, W 2560 against 1088\": d_pct")
    rows = D.get("record_rows") or []
    dz = next((d for w, t, d in rows if t.startswith("Design: test of the cache-ways hypothesis")), "")
    mr = re.search(r"Intel W 2,560 against 1,088 (\+[\d.]+ to \+[\d.]+ %) for both, AMD (\+[\d.]+ to \+[\d.]+ %) for both", dz)
    P("c_pv_rule_i", mr.group(1) if mr else None, "record", "state row \"Design: test of the cache-ways hypothesis ...\": the range written for the Intel machine (prediction Pv)")
    P("c_pv_rule_a", mr.group(2) if mr else None, "record", "state row \"Design: test of the cache-ways hypothesis ...\": the range written for the AMD machine (prediction Pv)")

    # ---- kinds of load on the AMD machine (run 11), for finding 1 ---------------------------------------------------
    def by_groups(mode):
        out = []
        for s in st("a11"):
            m = re.match(r"load3 %s, (\d) groups: \d+ lab threads, \d+ stream threads$" % mode, s["label"])
            if m:
                out.append((int(m.group(1)), s))
        return [s for _, s in sorted(out, key=lambda x: x[0])]
    fl, cp, nt = by_groups("fill"), by_groups("copy"), by_groups("nt")
    lst = lambda v: ", ".join("%+.0f" % s["d_pct"] for s in v) + " %"
    P("c_a11_fill_all", lst(fl) if len(fl) == 4 else None, "load3_run11_amd", "steps \"load3 fill, N groups\" with N = 3, 4, 5, 6: d_pct")
    P("c_a11_fill_rng", lohi([s["d_pct"] for s in fl], "%+.0f", " %") if len(fl) == 4 else None, "load3_run11_amd",
      "steps \"load3 fill, N groups\" with N = 3, 4, 5, 6: d_pct, lowest and highest")
    P("c_a11_copy_all", lst(cp) if len(cp) == 4 else None, "load3_run11_amd", "steps \"load3 copy, N groups\" with N = 3, 4, 5, 6: d_pct")
    P("c_a11_copy_rng", lohi([s["d_pct"] for s in cp], "%+.0f", " %") if len(cp) == 4 else None, "load3_run11_amd",
      "steps \"load3 copy, N groups\" with N = 3, 4, 5, 6: d_pct, lowest and highest")
    quiet = [s for s in fl + cp if any(max(g) < NO_DELAY for g in groups_of(s))]
    P("c_a11_quiet_n", WORD.get(len(quiet), str(len(quiet))) if fl and cp else None, "load3_run11_amd",
      "the eight steps under fill and copy with 3 to 6 loaded cache groups: count of the steps where both lab threads of one or more cache groups stay below +%.0f %%" % NO_DELAY)
    P("c_a11_states_n", WORD.get(len(fl + cp)) if fl and cp else None, "load3_run11_amd", "count of the steps under fill and copy with 3 to 6 loaded cache groups")
    P("c_a11_nt_n", f_int(len(nt)) if nt else None, "load3_run11_amd", "count of the steps \"load3 nt, N groups\"")
    r4, r6 = S("a11", "load3 read, 4 groups: 8 lab threads, 16 stream threads"), S("a11", "load3 read, 6 groups: 12 lab threads, 24 stream threads")
    P("c_a11_read6_0", ("%+.0f %%" % r6["d_pct"]) if r6 else None, "load3_run11_amd", "step \"load3 read, 6 groups: 12 lab threads, 24 stream threads\": d_pct")
    rd = [s for s in (r4, S("a11", "load3 read, 5 groups: 10 lab threads, 20 stream threads"), r6) if s]
    P("c_a11_read_m1", lohi([s["M1"] for s in rd], "%.1f", " times") if len(rd) == 3 and all(s.get("M1") for s in rd) else None, "load3_run11_amd",
      "reading threads on 4, 5 and 6 cache groups: M1, lowest and highest")
    P("c_a11_read_m2", lohi([s["M2"] for s in rd], "%.2f", "") if len(rd) == 3 and all(s.get("M2") for s in rd) else None, "load3_run11_amd",
      "reading threads on 4, 5 and 6 cache groups: M2, lowest and highest")
    P("c_a11_read_456", ", ".join("%+.1f %%" % s["d_pct"] if abs(s["d_pct"]) < 1 else "%+.0f %%" % s["d_pct"] for s in rd) if len(rd) == 3 else None, "load3_run11_amd",
      "reading threads on 4, 5 and 6 cache groups: d_pct")

    # ---- the Intel machine without the copy load, and the load that our cores reach there -----------------------------
    quiet_i = [s for k in ("i6", "i7", "i8", "i9", "i10") for s in st(k)
               if s["s_off"] != s["f_off"] and "prefetch" not in s["label"] and "samples" not in s["label"] and not re.search(r"extra [1-9]", s["label"])
               and (s["str"] == 0 or (s["mode"] == "read" and s["str"] > 1))]
    P("c_i_quiet_rng", f_rng(min(s["d_pct"] for s in quiet_i), max(s["d_pct"] for s in quiet_i)) if quiet_i else None, "load5_run10_intel",
      "runs 6 to 10 on delphi-3b35: steps without stream threads and steps with reading threads (no extra arrays, no prefetch request, two different places): d_pct, lowest and highest")
    P("c_i_quiet_n", f_int(len(quiet_i)) if quiet_i else None, "load5_run10_intel", "the same steps: count")
    rd72 = next(iter(M("i6", r"^B: 12 lab threads, 72 stream threads")), None)
    P("c_i_read_m1", ("%.2f times" % rd72["M1"]) if rd72 and rd72.get("M1") else None, "load3_run6_intel", "step with 72 reading threads: M1")
    fi = [s for s in st("i7") if s["mode"] == "fill" and s["str"] > 1 and s.get("M1")]
    P("c_i_fill_m1", lohi([s["M1"] for s in fi], "%.1f", " times") if fi else None, "load3_run7_intel", "steps with threads that write with ordinary stores: M1, lowest and highest")
    f3 = S("a11", "load3 fill, 3 groups: 6 lab threads, 12 stream threads")
    ref8 = ((L3.get("a11") or {}).get("reference_visit_ns") or {}).get("8")
    P("c_a11_fill3_m1", ("est. %.1f times" % (v1088(f3) / ref8)) if f3 and ref8 else None, "load3_run11_amd",
      "est.: visit with W at 1,088 under threads that write with ordinary stores on 3 cache groups (6 lab threads), divided by the reference visit of 8 lab threads without stream threads")
    P("c_a11_read6_m1", ("%.1f times" % r6["M1"]) if r6 and r6.get("M1") else None, "load3_run11_amd", "step \"load3 read, 6 groups: 12 lab threads, 24 stream threads\": M1")
    # the Intel scan at the offsets that keep the memory page of W (below 1,600)
    sI = (D.get("scan") or {}).get("intel_C") or {}
    keep = [(int(o), s["d_pct"]) for o, s in sI.items() if int(o) < 1600 and int(o) != 1088]
    if keep:
        o_, v_ = max(keep, key=lambda x: x[1])
        P("c_i_keep_max", "%+.1f %%" % v_, "load3_run7_intel", "scan under the copy load, offsets below 1,600 (W stays on the memory page that it has at 1,088): the highest d_pct")
        P("c_i_keep_at", f_int(o_), "load3_run7_intel", "the same scan: the offset of that value")
    else:
        P("c_i_keep_max", None, "load3_run7_intel", "scan under the copy load")
        P("c_i_keep_at", None, "load3_run7_intel", "scan under the copy load")
    # failed predictions of the control of the copy load, and the scan expectation of run 12
    two_codes = Ii["cploop"] + Ii["cpnt"]
    P("c_i10_two_codes", lohi([s["d_pct"] for s in two_codes], "%+.2f", " %") if len(two_codes) == 4 else None, "load5_run10_intel", "the four pair steps under cploop and cpnt: d_pct, lowest and highest")
    for nm_, key in (("amd_R", "load3_run12_amd"), ("amd_C", "load3_run12_amd")):
        sc = (D.get("scan") or {}).get(nm_) or {}
        g = lambda o: (sc.get(o) or sc.get(str(o)) or {}).get("d_pct")
        near = [g(o) for o in (768, 896, 1024, 1152, 1280) if g(o) is not None]
        up = [g(o) for o in (1408, 1536) if g(o) is not None]
        P("c_%s_near" % nm_, f_rng(min(near), max(near)) if near else None, key, "scan %s: d_pct at the offsets 768, 896, 1,024, 1,152 and 1,280, lowest and highest" % nm_)
        P("c_%s_up" % nm_, two(up, 2, " %") if len(up) == 2 else None, key, "scan %s: d_pct at the offsets 1,408 and 1,536" % nm_)
    # ---- more numbers for part 1 -----------------------------------------------------------------------------------
    i6s = [s for m in ("cpnt", "cploop", "movsb") for s in Ii[m]]
    ab = {"%+.1f" % (dns(s) / 1000.0) for s in i6s}
    P("c_i10_us_about", (ab.pop() + " us") if len(ab) == 1 else (lohi([dns(s) / 1000.0 for s in i6s], "%+.1f", " us") if i6s else None), "load5_run10_intel",
      "the six pair steps under cpnt, cploop and movsb: d_ns with one decimal")
    P("c_thr_mark", "%+.1f %%" % THR_LOW, "load5_run10_intel", "the lower mark that this page uses for the thread values of the Intel pair steps (a rule of the page, not a measurement)")
    quiet_v = [s["d_pct"] for s in quiet_i] + list(D.get("i_read_vals") or [])
    P("c_i_quiet_all", f_rng(min(quiet_v), max(quiet_v)) if quiet_i and D.get("i_read_vals") else None, "load5_run10_intel",
      "runs 6 to 10 on delphi-3b35 (steps without stream threads and steps with reading threads, no extra arrays, no prefetch request, two different places) and the "
      "values behind the number i_read_rng (72 reading threads, run 5 and run 6): d_pct, lowest and highest")
    # instruction samples of the stream threads
    def samples(key, test):
        j = I.json(key) or {}
        tot = hit_ = 0
        for tid, v in j.items():
            if not isinstance(v, dict) or "by_instruction" not in v:
                continue
            lib = [x for x in v["by_instruction"] if test(x)]
            if lib:
                tot += v["readings"]
                hit_ += sum(x[0] for x in lib)
        return ("%d of %d" % (hit_, tot)) if tot else None
    P("c_ip_amd", samples("ip_copy_amd_json", lambda x: x[1] == "libc"), "ip_copy_amd_json",
      "mode copy on andoria-07: readings of the threads that were seen in the C library, and how many of them lie in the C library")
    P("c_ip_intel", samples("ip_copy_intel_json", lambda x: x[1] == "libc" and "rep movsb" in x[3]), "ip_copy_intel_json",
      "mode copy on delphi-3b35: readings of the threads that were seen at a rep movsb instruction of the C library, and how many of them lie there")
    P("c_ip_amd_movsb", samples("ip_movsb_amd_json", lambda x: x[2] == "stream_thread" and "rep movsb" in x[3]), "ip_movsb_amd_json",
      "mode movsb on andoria-07: readings of the stream threads, and how many lie at the rep movsb instruction of the program")
    P("c_ip_intel_movsb", samples("ip_movsb_intel_json", lambda x: x[2] == "stream_thread" and "rep movsb" in x[3]), "ip_movsb_intel_json",
      "mode movsb on delphi-3b35: readings of the stream threads, and how many lie at the rep movsb instruction of the program")
    la = (I.json("ip_copy_amd_json") or {}).get("libc_listing")
    C7["ip_amd_nt"] = bool(la) and "vmovntdq" in str(la) and "rep movs" not in str(la)
    # starts of the earlier build on the Intel machine under 72 copy threads, by the place of W
    cnt = {}
    for k in ("i6", "i7", "i8", "i9", "i10"):
        for s in st(k):
            if s["mode"] == "copy" and s["str"] == 72 and s["f_off"] == 1088 and s["s_off"] != 1088 and "prefetch" not in s["label"] and "samples" not in s["label"] \
                    and "load4" not in s["label"] and (k in ("i6", "i7", "i8") or "load3" in s["label"]):
                cnt[s["s_off"]] = cnt.get(s["s_off"], 0) + 1
    many = sorted((o for o in cnt if cnt[o] > 1), key=lambda o: (-cnt[o], -o))
    P("c_ie_starts", (", ".join("W at %s %s" % (f_int(o), WORD.get(cnt[o], str(cnt[o]))) for o in many) + ", the other offsets one") if many else None, "load3_run7_intel",
      "runs 6 to 10 on delphi-3b35, build kvmini4.load3, 72 copy threads, W at one offset against 1,088, without the prefetch request: count of the starts for each offset")
    # the counters of the four load states for each visit (est.: for each 1,000 stores, times the ratio of the stores)
    def per_visit(req_name, st_name):
        try:
            return num(req_name) * (1.0 + num(st_name) / 100.0)
        except Exception:
            return None
    for nm_, a_, b_ in (("c_s4_read_req_visit", "s4_read_req", "p7a_stores_pct"), ("c_s4_fill_req_visit", "s4_fill_req", "p8f_stores_pct"),
                        ("c_s4_read_dem_visit", "s4_read_dem", "p7a_stores_pct"), ("c_s4_fill_dem_visit", "s4_fill_dem", "p8f_stores_pct")):
        v = per_visit(a_, b_)
        P(nm_, ("est. %.2f" % v) if v is not None and "dem" not in nm_ else (("est. %.1f" % v) if v is not None else None), "counters_p7a" if "read" in nm_ else "counters_p8f",
          "est.: the number %s (for each 1,000 stores) times (1 + the number %s), the ratio for each visit" % (a_, b_))

    # the row loop of the two machines without stream threads
    rn_i, rn_a = S("i10", "N: 12 lab threads, no stream threads"), S("a15", "B: 8 lab threads, no stream threads")
    P("c_row_x_none", ("%.1f times" % (row1088(rn_i) / row1088(rn_a))) if rn_i and rn_a and row1088(rn_i) and row1088(rn_a) else None, "load5_run10_intel",
      "steps without stream threads of run 10 (delphi-3b35, 12 lab threads) and of run 15 (andoria-07, 8 lab threads): row loop of the side with W at 1,088, "
      "Intel value divided by AMD value")
    # the scans of 34 offsets under the memcpy copy on both machines (the figure of the scans in part 2)
    scn = D.get("scan") or {}
    val = lambda name: {int(o): s for o, s in (scn.get(name) or {}).items()}
    ic, ac = val("intel_C"), val("amd_C")
    okc = len(ic) > 5 and len(ac) > 5 and set(ic) == set(ac)
    ki, ka = L3K.get("i7"), L3K.get("a12")
    offs = lambda v: (", ".join(f_int(o) for o in v[:-1]) + " and " + f_int(v[-1])) if len(v) > 1 else "".join(f_int(o) for o in v)
    pcts = lambda d, v, form="%+.2f": ((", ".join(form % d[o]["d_pct"] for o in v[:-1]) + " and ") if len(v) > 1 else "") + (form % d[v[-1]]["d_pct"]) + " %"
    if okc:
        top5 = sorted(ic, key=lambda o: -ic[o]["d_pct"])[:5]
        mean_i, mean_a = sum(s["d_pct"] for s in ic.values()) / len(ic), sum(s["d_pct"] for s in ac.values()) / len(ac)
        atop = sorted(ac, key=lambda o: -ac[o]["d_pct"])[:8]
        low = sorted(o for o in atop if ic[o]["d_pct"] < mean_i)
        only = sorted(o for o in top5 if ac[o]["d_pct"] < mean_a)
        pi_, pa_ = max(ic, key=lambda o: ic[o]["d_pct"]), max(ac, key=lambda o: ac[o]["d_pct"])
        C7["scan"] = {"top5": top5, "low": low, "only": only, "peak_i": pi_, "peak_a": pa_}
    P("c_sc_i_top5", offs(top5) if okc else None, ki, "scan of the offsets of W under 72 copy threads: the five offsets with the largest pair values, largest first")
    P("c_sc_i_top5_v", pcts(ic, top5) if okc else None, ki, "the pair values at these five offsets")
    P("c_sc_a_at_top5", pcts(ac, top5, "%+.0f") if okc else None, ka, "scan under the copy threads on andoria-07: the pair values at the five offsets of the number c_sc_i_top5")
    P("c_sc_i_mean", ("%+.2f %%" % mean_i) if okc else None, ki, "scan under 72 copy threads: mean of the pair values over all offsets")
    P("c_sc_low_offs", (offs(low) if low else "none") if okc else None, ka,
      "the eight offsets with the largest pair values of the AMD copy scan: those whose Intel pair value lies below the mean of the Intel scan")
    P("c_sc_low_a", pcts(ac, low, "%+.0f") if okc and low else None, ka, "AMD copy scan: the pair values at the offsets of the number c_sc_low_offs")
    P("c_sc_low_i", pcts(ic, low) if okc and low else None, ki, "Intel copy scan: the pair values at the offsets of the number c_sc_low_offs")
    P("c_sc_only_offs", (offs(only) if only else "none") if okc else None, ki,
      "the five offsets with the largest Intel pair values: those whose AMD pair value lies below the mean of the AMD copy scan")
    P("c_sc_only_a", pcts(ac, only, "%+.0f") if okc and only else None, ka, "AMD copy scan: the pair values at the offsets of the number c_sc_only_offs")
    P("c_sc_a_mean", ("%+.0f %%" % mean_a) if okc else None, ka, "AMD copy scan: mean of the pair values over all offsets")
    P("c_sc_x_pct", ("%.0f times" % (ac[pa_]["d_pct"] / ic[pi_]["d_pct"])) if okc else None, ka, "largest pair value of the AMD copy scan divided by the largest of the Intel copy scan")
    P("c_sc_x_time", ("%.0f times" % (dns(ac[pa_]) / dns(ic[pi_]))) if okc else None, ka,
      "the same two steps: difference of the visit time in ns, AMD value divided by Intel value")
    P("c_sc_i_visit", ("%.1f us" % (v1088(ic[pi_]) / 1000.0)) if okc else None, ki, "the step with the largest pair value of the Intel copy scan: visit of the side with W at 1,088")
    P("c_sc_a_visit", ("%.1f us" % (v1088(ac[pa_]) / 1000.0)) if okc else None, ka, "the step with the largest pair value of the AMD copy scan: visit of the side with W at 1,088")
    P("c_sc_visit_x", ("%.1f times" % (v1088(ic[pi_]) / v1088(ac[pa_]))) if okc else None, ki, "these two visits: Intel value divided by AMD value")
    P("c_sc_peak_i", f_int(pi_) if okc else None, ki, "offset of W with the largest pair value of the Intel copy scan")
    P("c_sc_peak_a", f_int(pa_) if okc else None, ka, "offset of W with the largest pair value of the AMD copy scan")

    # ---- update 7d: the place of the query row source (lab copy kvmini4.load6; Intel run 11, AMD run 16) ---------------
    KI, KA = "load6_run11_intel", "load6_run16_amd"
    def qscan(k, lead):
        first, rep = {}, {}
        for s in st(k):
            m = re.match(r"Q: " + lead + r", qsrc at (\d+), W 2560 against 1088(, repeat)?$", s["label"])
            if m:
                (rep if m.group(2) else first)[int(m.group(1))] = s
        return first, rep
    qi, qir = qscan("i11", "cploop 72")
    qa, qar = qscan("a16", "cpnt 4 groups")
    okq = len(qi) >= 10 and set(qi) == set(qa)
    places = sorted(qi)
    Qd = C7["q"] = {"i": qi, "ir": qir, "a": qa, "ar": qar, "ok": okq, "zero": [], "i_movsb": qscan("i11", "movsb 72")[0], "a_cploop": qscan("a16", "cploop 4 groups")[0]}
    both = lambda d, r, sel: [dns(s) for p in sel for s in (d.get(p), r.get(p)) if s]
    bothp = lambda d, r, sel: [s["d_pct"] for p in sel for s in (d.get(p), r.get(p)) if s]
    span = lambda sel: ("%s to %s" % (f_int(min(sel)), f_int(max(sel)))) if sel and [p for p in places if min(sel) <= p <= max(sel)] == sorted(sel) else None
    us2 = lambda v: lohi([x / 1000.0 for x in v], "%+.2f", " us")
    us1 = lambda v: lohi([x / 1000.0 for x in v], "%+.1f", " us")
    hiset = zero = []
    if okq:
        top = max(dns(qi[p]) for p in places)
        hiset = [p for p in places if dns(qi[p]) >= 0.9 * top]
        zero = [p for p in places if all(abs(x) <= 50.0 for x in both(qi, qir, [p]))]
        Qd["zero"], Qd["hi"] = zero, hiset
    hq = "scan steps \"Q: cploop 72, qsrc at N, W 2560 against 1088\" (first starts and repeats): "
    ha = "scan steps \"Q: cpnt 4 groups, qsrc at N, W 2560 against 1088\" (first starts and repeats): "
    P("q_places_n", f_int(len(places)) if okq else None, KI, hq + "count of the places")
    P("q_i_hi_span", span(hiset) if okq else None, KI, hq + "the places whose value is 90 % or more of the largest value, first and last")
    P("q_i_hi_us", us2(both(qi, qir, hiset)) if okq and hiset else None, KI,
      hq + "d_ns at the places whose value is 90 % or more of the largest value, lowest and highest")
    P("q_i_hi_pct", lohi(bothp(qi, qir, hiset), "%+.1f", " %") if okq and hiset else None, KI,
      hq + "d_pct at the places whose value is 90 % or more of the largest value, lowest and highest")
    P("q_i_zero_span", span(zero) if okq and zero else None, KI, hq + "the places where every start lies inside -50 to +50 ns, first and last")
    P("q_i_zero_us", us2(both(qi, qir, zero)) if okq and zero else None, KI,
      hq + "d_ns at the places where every start lies inside -50 to +50 ns, lowest and highest")
    P("q_i_rep_max", ("%.2f us" % (max(abs(dns(qir[p]) - dns(qi[p])) for p in qir) / 1000.0)) if okq and qir else None, KI, hq + "largest difference of the two starts at one place")
    mal_i = M("i11", r"^Q: cploop 72, qsrc where malloc puts it")
    mal_a = M("a16", r"^Q: cpnt 4 groups, qsrc where malloc puts it")
    P("q_i_rank", two([s["rank"] for s in mal_i], 2, "") if len(mal_i) == 2 else None, KI, "steps \"Q: cploop 72, qsrc where malloc puts it ...\": field rank (rank correlation of the thread values with the places)")
    P("q_a_rank", two([s["rank"] for s in mal_a], 2, "") if len(mal_a) == 2 else None, KA, "steps \"Q: cpnt 4 groups, qsrc where malloc puts it ...\": field rank")
    P("q_i_at_64", ("%+.2f us" % (dns(qi[64]) / 1000.0)) if okq and 64 in qi else None, KI, "step \"Q: cploop 72, qsrc at 64, W 2560 against 1088\": d_ns")
    P("q_i_at_1088", ("%+.2f us" % (dns(qi[1088]) / 1000.0)) if okq and 1088 in qi else None, KI, "step \"Q: cploop 72, qsrc at 1088, W 2560 against 1088\": d_ns")
    P("q_a_scan_us", us1(both(qa, qar, places)) if okq else None, KA, ha + "d_ns, lowest and highest")
    P("q_a_scan_pct", lohi(bothp(qa, qar, places), "%+.0f", " %") if okq else None, KA, ha + "d_pct, lowest and highest")
    P("q_a_at_zero", us1(both(qa, qar, zero)) if okq and zero else None, KA, ha + "d_ns at the places of the number q_i_zero_span")
    P("q_a_rep_max", ("%.1f us" % (max(abs(dns(qar[p]) - dns(qa[p])) for p in qar) / 1000.0)) if okq and qar else None, KA, ha + "largest difference of the two starts at one place")
    P("q_a_span", ("%.1f us" % ((max(dns(qa[p]) for p in places) - min(dns(qa[p]) for p in places)) / 1000.0)) if okq else None, KA, ha + "first starts, highest minus lowest")
    P("q_a_span_x", ("%.2f times" % (max(dns(qa[p]) for p in places) / min(dns(qa[p]) for p in places))) if okq else None, KA, ha + "first starts, highest divided by lowest")
    P("q_a_rep_x", ("%.2f times" % max(max(dns(qar[p]), dns(qa[p])) / min(dns(qar[p]), dns(qa[p])) for p in qar)) if okq and qar else None, KA,
      ha + "largest ratio of the two starts at one place")
    P("q_a15_rep_x", ("%.2f times" % (max(dns(s) for s in A["cpnt"]) / min(dns(s) for s in A["cpnt"]))) if len(A["cpnt"]) == 2 else None, "load5_run15_amd",
      "the two starts of the state cpnt of run 15: larger d_ns divided by smaller d_ns")
    P("q_a15_cpnt_pts", ("%.0f points" % abs(A["cpnt"][0]["d_pct"] - A["cpnt"][1]["d_pct"])) if len(A["cpnt"]) == 2 else None, "load5_run15_amd",
      "the two starts of the state cpnt of run 15: difference of d_pct")
    # the largest Intel value of any run, and the AMD range under the three copy codes of the program
    CP = ("copy", "cpnt", "cploop", "movsb")
    plain = lambda s: s.get("str") and "prefetch" not in s["label"] and "samples" not in s["label"] and not re.search(r"extra [1-9]", s["label"])
    i_all = [s for k in ("i7", "i8", "i9", "i10", "i11") for s in st(k) if s.get("mode") in CP and plain(s) and s["f_off"] == 1088 and s["s_off"] != 1088]
    i_top = max(i_all, key=dns) if i_all else None
    P("q_i_max_us", ("%+.2f us" % (dns(i_top) / 1000.0)) if i_top else None, "load3_run7_intel",
      "runs 7 to 11 on delphi-3b35, every step under a copy load with W at 1,088 as the second place, no prefetch request, no extra arrays: the largest d_ns (step \"%s\")" % (i_top["label"] if i_top else ""))
    P("q_i_max_pct", ("%+.1f %%" % i_top["d_pct"]) if i_top else None, "load3_run7_intel", "the same step: d_pct")
    pr = lambda k, modes: [s for s in st(k) if s.get("mode") in modes and plain(s) and s["f_off"] == 1088 and s["s_off"] == 2560]
    a_codes = [s for k in ("a15", "a16") for s in pr(k, ("cpnt", "cploop", "movsb"))]
    P("q_a_us_rng", us1([dns(s) for s in a_codes]) if a_codes and okq else None, KA,
      "runs 15 and 16 on andoria-07, every step under cpnt, cploop or movsb with W at 2,560 against 1,088 and no prefetch request: d_ns, lowest and highest")
    P("q_a_pct_rng", lohi([s["d_pct"] for s in a_codes], "%+.0f", " %") if a_codes and okq else None, KA, "the same steps: d_pct, lowest and highest")
    xr_ = []
    for code, imodes in (("cpnt", ("cpnt",)), ("cploop", ("cploop",)), ("movsb", ("movsb", "copy"))):
        av = [dns(s) for k in ("a15", "a16") for s in pr(k, (code,))]
        iv = [dns(s) for k in ("i7", "i8", "i9", "i10", "i11") for s in pr(k, imodes) if dns(s) >= SHOWS_NS]
        if av and iv:
            xr_.append((code, min(av) / max(iv), max(av) / min(iv)))
    Qd["x"] = xr_
    P("q_x_rng", ("%.0f to %.0f times" % (min(x[1] for x in xr_), max(x[2] for x in xr_))) if len(xr_) == 3 else None, KA,
      "for each copy code (cpnt, cploop, rep movsb with the memcpy runs of the Intel machine): AMD d_ns of runs 15 and 16 divided by Intel d_ns of runs 7 to 11 "
      "where the Intel value is +0.19 us or more, W at 2,560 against 1,088: lowest and highest ratio over the three codes")
    for code, lo_, hi_ in xr_:
        P("q_x_" + code, "%.1f to %.1f times" % (lo_, hi_), KA, "the same ratios for the copy code %s" % code)
    # without load threads and under reading threads on the Intel machine, with run 11
    qv = list(quiet_v) + [s["d_pct"] for s in st("i11") if not s.get("str") and s["f_off"] != s["s_off"]]
    P("q_i_quiet_all", f_rng(min(qv), max(qv)) if quiet_i and D.get("i_read_vals") and st("i11") else None, KI,
      "the values of the number c_i_quiet_all and the steps without stream threads of run 11: d_pct, lowest and highest")
    # the prefetch request on the Intel machine
    ipf = []
    for k in ("i8", "i10", "i11"):
        for p in st(k):
            if "prefetch" not in p["label"] or not p.get("str") or p["f_off"] != 1088 or p["s_off"] == 1088:
                continue
            base = [s for s in st(k) if s is not p and "prefetch" not in s["label"] and s.get("mode") == p.get("mode") and s.get("str") == p.get("str")
                    and s["f_off"] == p["f_off"] and s["s_off"] == p["s_off"] and s.get("qsrc") == p.get("qsrc")
                    and not re.search(r"load3|load5|extra|samples|malloc", s["label"])]
            ipf.append((k, p, (1.0 - dns(p) / (sum(dns(s) for s in base) / len(base))) if base else None))
    Qd["ipf"] = ipf
    okp = len(ipf) >= 8
    icut = [x[2] for x in ipf if x[2] is not None]
    P("q_i_pf_lo_hi", f_rng(min(x[1]["d_pct"] for x in ipf), max(x[1]["d_pct"] for x in ipf)) if okp else None, KI,
      "every step with the prefetch request under a copy load on delphi-3b35 (runs 8, 10, 11), W at one place against 1,088: d_pct, lowest and highest")
    P("q_i_pf_n", f_int(len(ipf)) if okp else None, KI, "count of these steps")
    P("q_i_pf_cut_lo", ("%d %%" % int(100.0 * min(icut))) if len(icut) >= 6 else None, KI,
      "those of the steps with the prefetch request under a copy load on delphi-3b35 (runs 8, 10, 11) that have steps without the request in the same run and "
      "state (%d steps): 1 - d_ns with the request / mean d_ns without it; the lowest "
      "value, rounded down" % len(icut))
    p11 = next(iter(M("i11", r"^Q: cploop 72, qsrc at 1088, W 2560 against 1088, prefetch request")), None)
    P("q_i_pf_stay", ("%+.2f us" % (dns(p11) / 1000.0)) if p11 else None, KI, "step with the prefetch request, query row source at 1,088: d_ns")
    Qd["pf_all_thr"] = bool(p11) and all(t["d_ns"] > 0 for t in p11.get("thr_d") or [{"d_ns": -1}])
    P("q_i_pf_thr", lohi([t["d_ns"] for t in p11["thr_d"]], "%+.0f", " ns") if p11 and p11.get("thr_d") else None, KI, "the same step: d_ns of the lab threads, lowest and highest")
    # the prefetch request on the AMD machine in run 16
    apf = {p: next(iter(M("a16", r"^Q: cpnt 4 groups, qsrc at %d, W 2560 against 1088, prefetch request" % p)), None) for p in (64, 1088)}
    for p, s_ in apf.items():
        cut("c_cut_a16_%d" % p, dp(s_), [dp(x) for x in (qa.get(p), qar.get(p)) if x] or None, KA,
            "cpnt, query row source at %s, W 2,560 against 1,088: 1 - d_pct with the prefetch request / d_pct of each start without it" % f_int(p))
    okap = all(apf.values())
    P("q_a16_pf_pct", two([apf[p]["d_pct"] for p in (64, 1088)], 1, " %") if okap else None, KA, "the two steps with the prefetch request under cpnt (query row source at 64 and at 1,088): d_pct")
    P("q_a16_pf_us", two([dns(apf[p]) / 1000.0 for p in (64, 1088)], 2, " us") if okap else None, KA, "the same steps: d_ns")
    c16 = cuts.get("c_cut_a16_64", []) + cuts.get("c_cut_a16_1088", [])
    P("q_a16_pf_cut", ("%.0f to %.0f %%" % (min(c16), max(c16))) if c16 else None, KA, "the cuts of the numbers c_cut_a16_64 and c_cut_a16_1088: lowest and highest")
    allc = [x for v in cuts.values() for x in v]
    P("c_pf_cut_rng", ("%.0f to %.0f %%" % (min(allc), max(allc))) if len(cuts) == 8 else None, KA,
      "the cuts of the pair value by the prefetch request on the AMD machine (run 13: W at 2,560, 64 and 0; run 15: cploop and movsb; run 10: reading threads; "
      "run 16: cpnt at two places of the query row source): lowest and highest")
    # the split of the cache groups under the copy with ordinary stores, run 16
    acl = M("a16", r"^Q: cploop 4 groups, qsrc ")
    g1, rest, gid = [], [], set()
    for s in acl:
        by = {}
        for t in s.get("thr_d") or []:
            by.setdefault(t["cpu"] // 8, []).append(t)
        if by:
            g = max(by, key=lambda x: sum(t["d_ns"] for t in by[x]))
            gid.add(g)
            g1 += by[g]
            rest += [t for x in by if x != g for t in by[x]]
    Qd["a16_one_group"] = len(gid) == 1
    P("q_a16_cploop_n", WORD.get(len(acl), str(len(acl))) if acl else None, KA, "count of the steps \"Q: cploop 4 groups, qsrc ...\"")
    P("q_a16_g1_us", us1([t["d_ns"] for t in g1]) if g1 else None, KA, "steps \"Q: cploop 4 groups, qsrc ...\": d_ns of the lab threads of the cache group with the largest sum, lowest and highest")
    P("q_a16_g1_pct", lohi([t["d_pct"] for t in g1], "%+.0f", " %") if g1 else None, KA, "the same threads: d_pct")
    P("q_a16_rest_us", us2([t["d_ns"] for t in rest]) if rest else None, KA, "the same steps: d_ns of the lab threads of the other cache groups, lowest and highest")
    P("q_a16_rest_n", f_int(len(rest) // len(acl)) if acl and rest else None, KA, "count of these other lab threads in one step")
    P("q_a16_cploop_pct", lohi([s["d_pct"] for s in acl], "%+.0f", " %") if acl else None, KA, "the same steps: d_pct of the mean of the lab threads")
    # the addresses that the lab copy prints
    ad_i = [a_["qsrc_in_page"] for s in mal_i[:1] for a_ in s.get("addr") or []]
    ad_a = [a_["qsrc_in_page"] for s in mal_a[:1] for a_ in s.get("addr") or []]
    pools = {a_["pool_in_page"] for k in ("i11", "a16") for s in st(k) for a_ in s.get("addr") or []}
    P("q_i_malloc_list", ", ".join(f_int(x) for x in ad_i) if ad_i else None, KI, "first step \"Q: cploop 72, qsrc where malloc puts it ...\": field addr, qsrc_in_page of the lab threads in CPU order")
    P("q_i_malloc_span", ("between %s and %s" % (f_int(min(ad_i)), f_int(max(ad_i)))) if ad_i else None, KI, "the same list: lowest and highest")
    P("q_a_malloc_list", ", ".join(f_int(x) for x in ad_a) if ad_a else None, KA, "first step \"Q: cpnt 4 groups, qsrc where malloc puts it ...\": field addr, qsrc_in_page of the lab threads in CPU order")
    P("q_pool", f_int(pools.pop()) if len(pools) == 1 else None, KI, "field addr of every step of run 11 and run 16: pool_in_page (one value in all of them)")
    # values of the threads with the place set, and the link to the lab copy before
    tx = lambda s: (max(t["d_ns"] for t in s["thr_d"]) / min(t["d_ns"] for t in s["thr_d"])) if s and s.get("thr_d") and min(t["d_ns"] for t in s["thr_d"]) > 0 else None
    for p in (64, 1088):
        v = [tx(qi.get(p)), tx(qir.get(p))]
        P("q_thr_x_%d" % p, ("%.1f and %.1f times" % tuple(v)) if all(v) else None, KI,
          "steps with the query row source at %s (first start and repeat): largest d_ns of a lab thread divided by the smallest" % f_int(p))
    l5i, l5a = M("i11", r"^Q: load5 cploop 72"), M("a16", r"^Q: load5 cpnt 4 groups")
    for nm_, v, key in (("q_i_malloc_pct", mal_i, KI), ("q_i_load5_pct", l5i, KI), ("q_a_malloc_pct", mal_a, KA), ("q_a_load5_pct", l5a, KA)):
        P(nm_, two([s["d_pct"] for s in v], 1 if "q_a" in nm_ else 2, " %") if len(v) == 2 else None, key, "the two steps of this kind (place left to malloc): d_pct")
    z = [abs(a_["d_pct"] - b_["d_pct"]) / ((a_["se"] ** 2 + b_["se"] ** 2) ** 0.5) for a_, b_ in zip(mal_a, l5a)] if len(mal_a) == 2 and len(l5a) == 2 else []
    P("q5_z_a", ("%.1f and %.1f" % tuple(z)) if z else None, KA, "kvmini4.load6 against kvmini4.load5 on andoria-07, first and second start: difference of d_pct divided by the root of the sum of the squared standard errors")
    for nm_, k, rx in (("q_i_ctl", "i11", r"control W 1088 against 1088"), ("q_i_none", "i11", r"^Q: no stream threads, qsrc at"), ("q_i_swap", "i11", r"pair swapped"),
                       ("q_a_ctl", "a16", r"control W 1088 against 1088"), ("q_a_none", "a16", r"^Q: no stream threads, qsrc at"), ("q_a_swap", "a16", r"pair swapped")):
        v = [s["d_pct"] for s in M(k, rx)]
        P(nm_, (", ".join("%+.2f" % x for x in v) + " %") if v else None, KI if k == "i11" else KA, "steps that match \"%s\": d_pct" % rx)
    mv = Qd["i_movsb"]
    P("q_i_movsb", two([dns(mv[p]) / 1000.0 for p in sorted(mv)], 2, " us") if len(mv) == 2 else None, KI, "steps \"Q: movsb 72, qsrc at N, W 2560 against 1088\" (N = 64 and 1,088): d_ns")
    # total rates of the stream threads on the AMD machine, 6 loaded cache groups (run 11 on andoria-07)
    for nm_, mode in (("q_a11_fill_rate", "fill"), ("q_a11_read_rate", "read")):
        s = S("a11", "load3 %s, 6 groups: 12 lab threads, 24 stream threads" % mode)
        P(nm_, ("%.1f GB/s" % (s["rate"] * s["str"])) if s and s.get("rate") else None, L3K.get("a11"), "step \"load3 %s, 6 groups: 12 lab threads, 24 stream threads\": rate of one stream thread times the count of the stream threads" % mode)


def chart_codes(G, D, width=720):
    """Figure 2 of part 1: the loss for each visit with W at 2,560 against 1,088 under three copy codes that the program
    fixes, the two starts of each machine as dots on one time axis, and the ratio of the two machines for each code."""
    C7 = D.get("c7") or {}
    A, Ii = C7.get("A") or {}, C7.get("I") or {}
    text, seg, mark, hit = G.text, G.seg, G.mark, G.hit
    top, row_h = 17.0, 26.0
    y_end = top + 3 * row_h
    h = y_end + 14
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    x0, x1, hi = 236.0, 540.0, 10.0
    X = lambda us: x0 + (x1 - x0) * max(0.0, min(hi, us)) / hi
    b.append(text(2, 10, "Same copy instructions on both machines: loss for each visit, W at 2,560 against 1,088", 9.6, "start", G.INK, 600))
    b.append(mark(456, 6.8, "filled", G.BLUE, 3.2))
    b.append(text(463, 10, "Intel machine", 9.2))
    b.append(mark(536, 6.8, "filled", G.ORANGE, 3.6))
    b.append(text(543, 10, "AMD machine", 9.2))
    b.append(text(width - 4, 10, "AMD against Intel", 9.2, "end", G.MUTED))
    v = 0.0
    while v <= hi + 1e-9:
        b.append(seg(X(v), top - 1, X(v), y_end, G.MUTED if v == 0 else G.RULE))
        b.append(text(X(v), y_end + 10, "0" if v == 0 else "%.0f us" % v, 8.8, "middle", G.MUTED))
        v += 2.0
    b.append(text(x0 - 10, y_end + 10, "loss for each visit (us: microseconds)", 8.8, "end", G.MUTED))
    for i, (mode, row, _) in enumerate(CODES):
        cy = top + i * row_h + row_h / 2
        if i:
            b.append(seg(0, cy - row_h / 2, width - 4, cy - row_h / 2))
        a, n = A.get(mode) or [], Ii.get(mode) or []
        b.append(text(2, cy + 3.3, row, 9.2))
        if len(a) != 2 or len(n) != 2:
            b.append(text(x0 + 6, cy + 3.3, G.NO_READOUT, 9.4, "start", G.MUTED))
            continue
        av, iv = [dns(s) / 1000.0 for s in a], [dns(s) / 1000.0 for s in n]
        b.append(seg(X(max(iv)), cy, X(min(av)), cy, G.MUTED, 1.0, "2 2"))
        if max(av) - min(av) > 0.05:
            b.append(seg(X(min(av)), cy, X(max(av)), cy, G.ORANGE, 2.2))
        for x in iv:
            b.append(mark(X(x), cy, "filled", G.BLUE, 3.2))
        for x in av:
            b.append(mark(X(x), cy, "filled", G.ORANGE, 3.6))
        lab = "%+.1f and %+.1f us (%+.0f and %+.0f %%)" % (av[0], av[1], a[0]["d_pct"], a[1]["d_pct"])
        if X(max(av)) + 8 + 4.9 * len(lab) > width - 96:
            b.append(text(X(max(av)) + 4, cy - 6.0, lab, 9.2, "end"))    # no room at the right: above the line
        else:
            b.append(text(X(max(av)) + 8, cy + 3.3, lab, 9.2))
        b.append(text(X(max(iv)) - 2, cy + 11.2, "%+.2f and %+.2f us" % tuple(iv), 8.8))
        ratio = "%.0f to %.0f times" % (min(av) / max(iv), max(av) / min(iv))
        b.append(text(width - 4, cy + 3.3, ratio, 10.2, "end", G.INK, 700))
        b.append(hit(0, cy - row_h / 2, width, row_h, "%s: Intel machine %+.2f and %+.2f us (%+.2f and %+.2f %%), AMD machine %s, %s" % (
            row, iv[0], iv[1], n[0]["d_pct"], n[1]["d_pct"], lab, ratio)))
    return G.svg(h, b, "Paired dots for three copy codes: the loss for each visit on the Intel machine stays near 0.3 microseconds, the loss on the AMD machine "
                 "lies between 2.3 and 9.3 microseconds.", width)


def chart_qsrc(G, D, width=400):
    """Figure 2 of part 1: the loss for each visit (W at 2,560 against 1,088) by the place of the query row source. Top panel:
    both machines on one axis. Bottom panel: the Intel values alone on a finer axis."""
    Q = (D.get("c7") or {}).get("q") or {}
    text, seg, mark, hit = G.text, G.seg, G.mark, G.hit
    qi, qir, qa, qar = Q.get("i") or {}, Q.get("ir") or {}, Q.get("a") or {}, Q.get("ar") or {}
    t1, h1 = 24.0, 58.0
    t2, h2 = t1 + h1 + 18.0, 60.0
    y_end = t2 + h2
    h = y_end + 25
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    if not Q.get("ok"):
        b.append(text(8, 40, G.NO_READOUT, 9.6, "start", G.MUTED))
        return G.svg(h, b, "No read-out yet.", width)
    x0, x1 = 34.0, width - 10.0
    X = lambda p: x0 + (x1 - x0) * p / 4096.0
    us = lambda s: dns(s) / 1000.0
    top_hi, bot_lo = 10.0, -0.1
    bot_hi = max(0.4, 0.1 * int(10 * max(us(s) for d in (qi, qir, Q.get("i_movsb") or {}) for s in d.values()) + 1))
    Y1 = lambda v: t1 + h1 * (1.0 - v / top_hi)
    Y2 = lambda v: t2 + h2 * (1.0 - (v - bot_lo) / (bot_hi - bot_lo))
    places = sorted(qi)
    zero = Q.get("zero") or []
    if zero:
        for t_, h_ in ((t1, h1), (t2, h2)):
            b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (X(min(zero)) - 7, t_, X(max(zero)) - X(min(zero)) + 14, h_, G.BAND))
    b.append(text(2, 10, "Loss for each visit by the place of the second array", 9.6, "start", G.INK, 600))
    for v in (0.0, 5.0, 10.0):
        b.append(seg(x0, Y1(v), x1, Y1(v), G.MUTED if v == 0 else G.RULE))
        b.append(text(x0 - 4, Y1(v) + 3, "0" if v == 0 else "%.0f us" % v, 8.6, "end", G.MUTED))
    v = 0.0
    while v <= bot_hi + 1e-9:
        b.append(seg(x0, Y2(v), x1, Y2(v), G.MUTED if v == 0 else G.RULE))
        b.append(text(x0 - 4, Y2(v) + 3, "0" if v == 0 else "%.1f us" % v, 8.6, "end", G.MUTED))
        v += 0.2
    for p in (0, 1024, 2048, 3072, 4032):
        b.append(seg(X(p), y_end, X(p), y_end + 3, G.MUTED))
        b.append(text(X(p), y_end + 11, G.f_int(p), 8.6, "middle", G.MUTED))
    b.append(text((x0 + x1) / 2, y_end + 22, "place of the query row source in its 4 KiB page, bytes", 8.8, "middle", G.MUTED))
    line = lambda pts, col, Yf: '<polyline points="%s" fill="none" stroke="%s" stroke-width="1.3"/>' % (" ".join("%.1f,%.1f" % (X(p), Yf(v_)) for p, v_ in pts), col)
    a_pts, i_pts = [(p, us(qa[p])) for p in places], [(p, us(qi[p])) for p in places]
    # top panel: both machines on one axis
    b.append(line(a_pts, G.ORANGE, Y1))
    b.append(line(i_pts, G.BLUE, Y1))
    for p, s in sorted(qar.items()):
        b.append(mark(X(p), Y1(us(s)), "hollow", G.ORANGE, 2.8))
    for p, v_ in a_pts:
        b.append(mark(X(p), Y1(v_), "filled", G.ORANGE, 2.5))
    for p, v_ in i_pts:
        b.append(mark(X(p), Y1(v_), "filled", G.BLUE, 2.0))
    av = [us(s) for d in (qa, qar) for s in d.values()]
    b.append(mark(x0 + 9, Y1(5.6) - 3, "filled", G.ORANGE, 2.5))
    b.append(text(x0 + 15, Y1(5.6), "AMD machine: %+.1f to %+.1f us at every place" % (min(av), max(av)), 9.0))
    b.append(mark(x0 + 9, Y1(1.9) - 3, "filled", G.BLUE, 2.0))
    b.append(text(x0 + 15, Y1(1.9), "Intel machine on the same axis", 9.0))
    # bottom panel: the Intel values alone
    factor = (top_hi / h1) / ((bot_hi - bot_lo) / h2)
    b.append(text(x0, t2 - 5, "The same Intel values, y axis %.0f times finer" % factor, 9.0, "start", G.INK, 600))
    b.append(line(i_pts, G.BLUE, Y2))
    for p, s in sorted((Q.get("i_movsb") or {}).items()):
        b.append('<rect x="%.1f" y="%.1f" width="5.6" height="5.6" fill="#ffffff" stroke="%s" stroke-width="1.2"/>' % (X(p) - 2.8, Y2(us(s)) - 2.8, G.BLUE))
    for p, s in sorted(qir.items()):
        b.append(mark(X(p), Y2(us(s)), "hollow", G.BLUE, 2.8))
    for p, v_ in i_pts:
        b.append(mark(X(p), Y2(v_), "filled", G.BLUE, 2.3))
    if 1088 in qi:
        b.append(text(X(1088) + 7, Y2(us(qi[1088])) - 3, "%+.2f us" % us(qi[1088]), 9.0))
    if 64 in qi:
        b.append(text(X(64) + 6, Y2(us(qi[64])) + 11, "%+.2f us" % us(qi[64]), 9.0))
    if zero:
        b.append(text((X(min(zero)) + X(max(zero))) / 2, Y2(0.19), "none", 9.0, "middle", G.INK, 600))
    for p in places:
        tip = "query row source at %s: Intel machine %+.2f us (%+.2f %%)" % (G.f_int(p), us(qi[p]), qi[p]["d_pct"])
        if p in qir:
            tip += ", second start %+.2f us" % us(qir[p])
        tip += ". AMD machine %+.1f us (%+.0f %%)" % (us(qa[p]), qa[p]["d_pct"])
        if p in qar:
            tip += ", second start %+.1f us" % us(qar[p])
        b.append(hit(X(p) - 6, t1, 12, y_end - t1, tip))
    return G.svg(h, b, "Two panels over the place of the query row source. The AMD values lie between 7.8 and 9.3 microseconds at every place. The Intel values lie "
                 "between zero and 0.33 microseconds and reach zero at the places 2,560 to 3,072.", width)
