"""Update 8 of the report page (the fixes after the final check of the page version of 2026-12-04 06:59 UTC): the numbers
that the new texts of part 1 need, the new part 1, and the last pass over the page (numbers and ids of the subsections,
links, figure numbers in page order). gen_report.py and report_text.py load this file beside themselves. No measured
number is typed here: every value comes from a read-out."""
import html
import re

WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
# the words of the read-out rule: what the record writes -> what the page writes
VERDICT = {"open": "undecided", "same": "no difference of the size that counts", "no loss of the yardstick size": "no loss of the size that counts"}
# the four loads with similar names, by stream mode of the lab copies
LOAD = {"cpnt": "threads that copy with non-temporal stores", "cploop": "threads that copy with ordinary stores",
        "fill": "threads that only write with ordinary stores", "nt": "threads that only write with non-temporal stores",
        "movsb": "threads that copy with rep movsb", "copy": "threads that copy with memcpy", "read": "reading threads"}
CODE = (("copy", "memcpy"), ("cploop", "ordinary stores"), ("cpnt", "non-temporal stores"), ("movsb", "rep movsb"))


def thread_ns(text):
    """{step label: [(CPU, difference of the visit in ns)]} from the result text of a kvmini4 run. A step starts with a
    line "== label". Each lab thread has one line "T n cpu N slice n : ... : difference ns  percent %"."""
    out, cur = {}, None
    for line in (text or "").splitlines():
        m = re.match(r"== (.*)", line)
        if m:
            cur = out.setdefault(m.group(1).strip(), [])
            continue
        m = re.match(r"T\s+\d+ cpu\s+(\d+) slice\s+\d+ :.*:\s*([+-][\d.]+) ns\s+[+-][\d.]+ %", line)
        if m and cur is not None:
            cur.append((int(m.group(1)), float(m.group(2))))
    return out


def vword(w):
    return VERDICT.get(w, w)


def numbers(P, N, I, D, G):
    """The numbers of update 8. Called at the end of gen_report.build_numbers()."""
    P7 = G.load_text("part7c")
    dns, v1088 = P7.dns, P7.v1088
    L3 = D.get("l3") or {}
    st = lambda k: (L3.get(k) or {}).get("steps", [])
    f_int, f_rng, f_pct, warn = G.f_int, G.f_rng, G.f_pct, G.warn
    lohi = lambda v, form, unit: (form + " to " + form) % (min(v), max(v)) + unit
    us1 = lambda v: lohi([x / 1000.0 for x in v], "%+.1f", " us")
    us2 = lambda v: lohi([x / 1000.0 for x in v], "%+.2f", " us")
    C7 = D.get("c7") or {}
    Q = C7.get("q") or {}
    E = D["p8"] = {}
    rows_ = D.get("record_rows") or []

    # ---- answer row 5: every start of the 489-line program under reading threads on 6 cache groups ----------------
    LD = D.get("ld") or {}
    r10 = [s for s in (LD.get("r10") or {}).get("sections", []) if s.get("kind") == "pt" and s["title"].startswith("clean frame") and "6 groups" in s["title"]
           and s.get("lab_n") == 12 and s.get("stream_n") == 24 and not s.get("prefetch") and [w["off"] for w in s["w"]] == [64, 1088]]
    a11 = [s for s in st("a11") if s["label"].startswith("load2 (reference program), 6 groups") and s["s_off"] == 64 and s["f_off"] == 1088]
    v = [s["diff_pct"] for s in r10] + [s["d_pct"] for s in a11]
    ok = bool(r10) and bool(a11)
    h5 = ("the program kvmini4.load2 with 12 lab threads and 24 reading threads on 6 cache groups, W at 64 against 1,088, no prefetch request: the %d sections "
          "\"clean frame ... 6 groups\" of run 10 and the step \"load2 (reference program), 6 groups\" of run 11 (load3_run11_amd)" % len(r10))
    P("p8_r5_rng", ("%+.0f to %+.0f %%" % (min(v), max(v))) if ok else None, "kvmini4_run10_amd", h5 + ": pair value, lowest and highest")
    P("p8_r5_list", (", ".join("%+.2f" % x for x in v) + " %") if ok else None, "kvmini4_run10_amd", h5 + ": pair values")
    P("p8_r5_n", WORD.get(len(v), str(len(v))) if ok else None, "kvmini4_run10_amd", h5 + ": count of the starts")
    first = [s["diff_pct"] for k in ("r9", "r10") for s in (LD.get(k) or {}).get("sections", []) if s.get("kind") == "pt" and not s["title"].startswith("clean frame")
             and "6 groups" in s["title"] and s.get("lab_n") == 12 and s.get("stream_n") == 24 and not s.get("prefetch") and [w["off"] for w in s["w"]] == [64, 1088]]
    P("p8_r5_first_rng", ("%+.0f to %+.0f %%" % (min(first), max(first))) if first else None, "kvmini4_run9_amd",
      "the first form of the program (kvmini4.load) in the same state, run 9 and the sections \"first frame\" of run 10 (%d starts): pair value, lowest and highest" % len(first))
    P("p8_r5_first_n", f_int(len(first)) if first else None, "kvmini4_run9_amd", "the same starts of the first form: count")

    # ---- finding 1: tron at the second slow place of the C program ------------------------------------------------------
    second = D.get("h4_second") or []
    es = D.get("es_pct") or {}
    at = sorted(o for o in es if second and min(second) <= o <= max(second))
    P("p8_es_at", " and ".join(f_int(o) for o in at) if at else None, "tron_scan_es", "the rows of tron's scan inside the range of the number h4_peak2_at")

    # ---- finding 4: the comparisons of the Intel queue -------------------------------------------------------------------
    fq = D.get("fq") or {}
    key = D.get("fq_key") or "fq"
    p1 = fq.get("part1") or {}
    conds = ("T_on", "X_on", "T_off", "X_off")
    good = lambda c, q: bool(D.get("fq_valid") and c.get("complete") and "mean" in (c.get(q) or {}))
    for q in ("layer", "rate"):
        full = all(k in p1 and good(p1[k], q) for k in conds)
        m = [p1[k][q]["mean"] for k in conds] if full else []
        P("p8_fq_%s_rng" % q, f_rng(min(m), max(m)) if m else None, key, "part1, %s: the means of the four conditions, lowest and highest" % q)
        for k in conds:
            x = (p1.get(k) or {}).get(q) or {}
            P("p8_fq_%s_%s_iv" % (k, q), f_rng(x["lo"], x["hi"]) if full else None, key, "part1.%s.%s: lo and hi (the interval of the rule)" % (k, q))
    p2 = fq.get("part2") or {}
    for c in ("T", "X"):
        c2 = p2.get(c) or {}
        con = (c2.get("contrasts") or {}).get("A0-B0") or {}
        for q in ("layer", "rate"):
            x = con.get(q) or {}
            okx = bool(D.get("fq_valid") and c2.get("complete") and "mean" in x)
            for f in ("mean", "lo", "hi"):
                P("p8_fq2_%s_%s_%s" % (c, q, f), f_pct(x[f]) if okx else None, key, "part2.%s.contrasts.A0-B0.%s.%s" % (c, q, f))

    # ---- finding 2 ---------------------------------------------------------------------------------------------------------
    A, Ii = C7.get("A") or {}, C7.get("I") or {}
    a_cp, i_cp = [dns(s) for s in A.get("cpnt", [])], [dns(s) for s in Ii.get("cpnt", [])]
    P("p8_a_cpnt_rng", us1(a_cp) if len(a_cp) == 2 else None, "load5_run15_amd", "steps \"B: cpnt 4 groups, W 2560 against 1088\" and its repeat: d_ns, lowest and highest")
    P("p8_i_cpnt_rng", us2(i_cp) if len(i_cp) == 2 else None, "load5_run10_intel", "steps \"N: cpnt 72, W 2560 against 1088\" and its repeat: d_ns, lowest and highest")
    acl = [s for s in st("a16") if re.match(r"Q: cploop 4 groups, qsrc ", s["label"])]
    other = [dns(s) for m in ("cploop", "movsb") for s in A.get(m, [])] + [dns(s) for s in acl]
    P("p8_a_other_rng", us1(other) if len(other) >= 8 else None, "load5_run15_amd",
      "the pair steps under cploop and movsb of run 15 (two starts each) and the %d steps \"Q: cploop 4 groups, qsrc ...\" of run 16 (load6_run16_amd), W at 2,560 against 1,088: "
      "d_ns of the mean of the lab threads, lowest and highest" % len(acl))
    plain = lambda s: s.get("str") and "prefetch" not in s["label"] and "samples" not in s["label"] and not re.search(r"extra [1-9]", s["label"])
    pr = lambda k, modes: [s for s in st(k) if s.get("mode") in modes and plain(s) and s["f_off"] == 1088 and s["s_off"] == 2560]
    a_codes = [s for k in ("a15", "a16") for s in pr(k, ("cpnt", "cploop", "movsb"))]
    P("p8_a_up", ("%+.1f us" % (max(dns(s) for s in a_codes) / 1000.0)) if a_codes and Q.get("ok") else None, "load6_run16_amd",
      "runs 15 and 16 on andoria-07, every step under cpnt, cploop or movsb with W at 2,560 against 1,088 and no prefetch request: the largest d_ns")
    mal = [s for s in st("i11") if re.match(r"Q: (load5 cploop 72|cploop 72, qsrc where malloc puts it), W 2560 against 1088(, repeat)?$", s["label"])]
    thr = [t["d_ns"] for s in mal for t in s.get("thr_d") or []]
    hm = "the %d steps of run 11 under cploop with the query row source where malloc puts it (lab copies load5 and load6, two starts each): " % len(mal)
    P("p8_i11_thr_rng", us2(thr) if len(mal) == 4 and thr else None, "load6_run11_intel", hm + "d_ns of the lab threads, lowest and highest")
    P("p8_i11_thr_n", f_int(len(mal[0].get("thr_d") or [])) if mal else None, "load6_run11_intel", hm + "count of the lab threads of a step")
    E["i11_all_lose"] = bool(thr) and min(thr) > 0
    car = [sum(1 for x in s["thr"] if x[1] > P7.NO_DELAY) for s in acl]
    P("p8_a16_carry", (f_int(car[0]) if len(set(car)) == 1 else "%d to %d" % (min(car), max(car))) if car else None, "load6_run16_amd",
      "the steps \"Q: cploop 4 groups, qsrc ...\" of run 16: count of the lab threads with a pair value above +%.0f %%" % P7.NO_DELAY)
    P("p8_a16_lab", f_int(acl[0]["lab"]) if acl else None, "load6_run16_amd", "the same steps: count of the lab threads")
    qc = Q.get("a_cploop") or {}
    P("p8_q_a_cploop_rng", us1([dns(s) for s in qc.values()]) if len(qc) >= 3 else None, "load6_run16_amd",
      "steps \"Q: cploop 4 groups, qsrc at N, W 2560 against 1088\" (N = %s): d_ns, lowest and highest" % ", ".join(f_int(p) for p in sorted(qc)))
    P("p8_q_a_cploop_n", f_int(len(qc)) if qc else None, "load6_run16_amd", "the same steps: count of the places")
    zero = Q.get("zero") or []
    qz = [dns(qc[p]) for p in zero if p in qc]
    P("p8_q_a_cploop_zero", ("%+.1f us" % (qz[0] / 1000.0)) if len(qz) == 1 else None, "load6_run16_amd",
      "the one step \"Q: cploop 4 groups, qsrc at N, W 2560 against 1088\" whose place lies in the range of the number q_i_zero_span: d_ns")
    P("p8_q_a_cploop_zero_at", f_int([p for p in zero if p in qc][0]) if len(qz) == 1 else None, "load6_run16_amd", "the place of that step")
    qi, qir, mv = Q.get("i") or {}, Q.get("ir") or {}, Q.get("i_movsb") or {}
    sc_i = [dns(s) for d in (qi, qir) for s in d.values()]
    P("p8_q_i_scan_max", ("%+.2f us" % (max(sc_i) / 1000.0)) if sc_i else None, "load6_run11_intel",
      "scan steps \"Q: cploop 72, qsrc at N, W 2560 against 1088\" (first starts and repeats): the largest d_ns")
    P("p8_q_i_movsb_max", ("%+.2f us" % (max(dns(s) for s in mv.values()) / 1000.0)) if mv else None, "load6_run11_intel",
      "steps \"Q: movsb 72, qsrc at N, W 2560 against 1088\": the larger d_ns")

    # the prefetch request: the share of the loss in time that it removes (1 - d_ns with the request / mean d_ns without it, same run and load)
    cuts = []
    hl, pf = G.pt_sec(LD.get("r10"), (D.get("ld_titles") or {}).get("hl", "")), G.pt_sec(LD.get("r10"), (D.get("ld_titles") or {}).get("pf", ""))
    if hl and pf and hl.get("diff_ns"):
        cuts.append(("run 10, reading threads on 6 cache groups, W at 64", 1.0 - pf["diff_ns"] / hl["diff_ns"]))
    for w_ in (2560, 64):
        base = [s for s in st("a13") if re.match(r"C: copy 4 groups, W %d against 1088(, repeat)?$" % w_, s["label"])]
        for p in [s for s in st("a13") if re.match(r"C: copy 4 groups, W %d against 1088, prefetch request" % w_, s["label"])]:
            if base:
                cuts.append(("run 13, memcpy (non-temporal stores), W at %s%s" % (f_int(w_), ", second start" if "repeat" in p["label"] else ""),
                             1.0 - dns(p) / (sum(dns(s) for s in base) / len(base))))
    for m, words in (("cploop", "copy with ordinary stores"), ("movsb", "rep movsb")):
        p = next((s for s in st("a15") if re.match(r"B: %s 4 groups, W 2560 against 1088, prefetch request" % m, s["label"])), None)
        if p and len(A.get(m, [])) == 2:
            cuts.append(("run 15, %s" % words, 1.0 - dns(p) / (sum(dns(s) for s in A[m]) / 2.0)))
    for place in (64, 1088):
        p = next((s for s in st("a16") if re.match(r"Q: cpnt 4 groups, qsrc at %d, W 2560 against 1088, prefetch request" % place, s["label"])), None)
        for base, wd in (((Q.get("a") or {}).get(place), "first start"), ((Q.get("ar") or {}).get(place), "second start")):
            if p and base:
                cuts.append(("run 16, copy with non-temporal stores, query row source at %s, against the %s" % (f_int(place), wd), 1.0 - dns(p) / dns(base)))
    E["a_cuts"] = cuts
    full = len(cuts) >= 10
    hc = ("the share of the loss in time that the prefetch request removes on the AMD machine: 1 - d_ns with the request / mean d_ns without it in the same run and under the "
          "same load (run 10: reading threads; run 13: memcpy, W at 2,560 and at 64; run 15: cploop and movsb; run 16: cpnt at two places of the query row source, against "
          "each start without the request): ")
    P("p8_a_cut_rng", ("%.0f to %.0f %%" % (100.0 * min(c for _, c in cuts), 100.0 * max(c for _, c in cuts))) if full else None, "load6_run16_amd", hc + "lowest and highest")
    P("p8_a_cut_rng1", ("%.1f to %.1f %%" % (100.0 * min(c for _, c in cuts), 100.0 * max(c for _, c in cuts))) if full else None, "load6_run16_amd", hc + "lowest and highest, one decimal")
    a13p0 = next((s for s in st("a13") if s["label"] == "C: copy 4 groups, W 0 against 1088, prefetch request 8 rows ahead"), None)
    sc0 = ((D.get("scan") or {}).get("amd_C") or {})
    sc0 = sc0.get(0, sc0.get("0"))
    P("p8_a_cut_w0", ("est. %.1f %%" % (100.0 * (1.0 - dns(a13p0) / dns(sc0)))) if a13p0 and sc0 else None, "load3_run13_amd",
      "W at 0 against 1,088 under memcpy: 1 - d_ns with the prefetch request (run 13) / d_ns of the scan step of run 12 without it (est.: the two steps come from two runs)")
    ic = [(k, p, c) for k, p, c in (Q.get("ipf") or []) if c is not None]
    E["i_cuts"] = ic
    P("p8_i_cut_rng1", ("%.1f to %.1f %%" % (100.0 * min(c for _, _, c in ic), 100.0 * max(c for _, _, c in ic))) if len(ic) >= 6 else None, "load6_run11_intel",
      "the share of the Intel effect in time that the prefetch request removes (runs 8, 10 and 11, the %d steps with steps without the request in the same run and state): "
      "lowest and highest, one decimal" % len(ic))

    # the six starts of the earlier lab copy on the Intel machine, in ns
    EARLY = [("i7", "F: copy 72, W 2560 against 1088"), ("i7", "J: scan copy 72, W 2560 against 1088"), ("i8", "K: copy 72, W 2560 against 1088"),
             ("i8", "K: copy 72, W 2560 against 1088, repeat"), ("i9", "M: load3, copy 72, W 2560 against 1088"), ("i10", "N: load3 copy 72, W 2560 against 1088")]
    e = [(k, next((s for s in st(k) if s["label"] == x), None)) for k, x in EARLY]
    e = [(k, s) for k, s in e if s]
    hE = "the lab copy kvmini4.load3 with 72 copy threads, W 2,560 against 1,088, in run 7 (two steps), run 8 (two), run 9 and run 10 (one each)"
    P("p8_ie_ns_rng", lohi([dns(s) for _, s in e], "%+.1f", " ns") if len(e) == 6 else None, "load5_run10_intel", hE + ": d_ns, lowest and highest")
    for k, name in (("i9", "p8_ie_r9"), ("i10", "p8_ie_r10")):
        s = next((s for kk, s in e if kk == k), None)
        P(name, ("%+.1f ns" % dns(s)) if s else None, (D.get("l3_keys") or {}).get(k, "record"), "the step of this lab copy in that run: d_ns")

    # limits of finding 2: the Intel machine under reading threads (run 5 and run 6)
    il = D.get("il") or []
    heavy = [(s, f) for s, f in il if s.get("lab_n") == 12 and s.get("stream_n") == 72 and s.get("qrows") == 16 and s["w"][0]["off"] != s["w"][1]["off"]]
    pv, fac = [s["diff_pct"] for s, _ in heavy], [f for _, f in heavy if f]
    r6 = next((s for s in st("i6") if re.match(r"B: 12 lab threads, 72 stream threads", s["label"]) and s.get("mode") == "read"), None)
    if r6:
        pv.append(r6["d_pct"])
        if r6.get("M1"):
            fac.append(r6["M1"])
    okl = bool(heavy) and bool(r6)
    hl_ = ("12 lab threads, 72 reading threads and 16 query rows, two different places of W: the %d sections of run 5 and the step \"B: 12 lab threads, 72 stream threads ..., mode "
           "read\" of run 6 (load3_run6_intel)" % len(heavy))
    P("p8_il_rng", f_rng(min(pv), max(pv)) if okl else None, "kvmini4_run5_intel", hl_ + ": pair value, lowest and highest")
    P("p8_il_n", f_int(len(pv)) if okl else None, "kvmini4_run5_intel", hl_ + ": count of the starts")
    P("p8_il_m1", ("%.2f to %.2f times" % (min(fac), max(fac))) if okl and fac else None, "kvmini4_run5_intel",
      hl_ + ": visit with W at 1,088 divided by the visit without reading threads (run 5: load factor of the section; run 6: M1), lowest and highest")
    sc = D.get("scan") or {}
    top = {}
    for name in ("intel_C", "amd_R", "amd_C"):
        v_ = sc.get(name) or {}
        if v_:
            o = max(v_, key=lambda x: v_[x]["d_pct"])
            top[name] = (int(o), v_[o]["d_pct"])
    E["scan_top"] = top
    for name, k_ in (("intel_C", "load3_run7_intel"), ("amd_R", "load3_run12_amd"), ("amd_C", "load3_run12_amd")):
        P("p8_top_%s" % name, f_int(top[name][0]) if name in top else None, k_, "scan %s: the offset of W with the highest pair value" % name)
        P("p8_top_%s_pct" % name, ("%+.2f %%" % top[name][1]) if name in top else None, k_, "scan %s: the highest pair value" % name)

    # ---- finding 3 ----------------------------------------------------------------------------------------------------------
    kc = D.get("kc_a") or {}
    for side in ("slow", "fast"):
        a = kc.get(side)
        P("p8_kc_%s1" % side, ("%.1f %%" % (100.0 * a["miss"] / a["n"])) if a else None, "tron_capture_amd", "summary_op.k.%s: miss / n, one decimal" % side)
    rd = next((x for x in D.get("states4") or [] if x["key"] == "read"), None)
    P("p8_req_slow", ("%.1f" % rd["req"][0]) if rd and rd["ok"] else None, "counters_" + (rd["p"] if rd else "p7a"), "events.l2_pf_miss_l2_l3.all for each 1,000 stores: W at the slow place")
    P("p8_req_fast", ("%.1f" % rd["req"][1]) if rd and rd["ok"] else None, "counters_" + (rd["p"] if rd else "p7a"), "events.l2_pf_miss_l2_l3.all for each 1,000 stores: W at the fast place")

    # ---- open point 4: how much the loads slow the visit (M1) ------------------------------------------------------------------
    def m1(keys, n_lab, n_str, mode):
        return [s["M1"] for k in keys for s in st(k) if s.get("mode") == mode and s.get("lab") == n_lab and s.get("str") == n_str and s.get("M1")
                and "prefetch" not in s["label"] and "samples" not in s["label"] and not re.search(r"extra [1-9]", s["label"])]
    alli, alla = [], []
    for mode, words in CODE:
        vi, va = m1(("i8", "i10", "i11"), 12, 72, mode), m1(("a15", "a16"), 8, 16, mode)
        alli += vi
        alla += va
        P("p8_m1_i_%s" % mode, ("%.2f to %.2f" % (min(vi), max(vi))) if vi else None, "load5_run10_intel",
          "runs 8, 10 and 11 on delphi-3b35, every step with 12 lab threads and 72 copy threads in the mode %s (%s), no prefetch request (%d steps): M1, lowest and highest" % (mode, words, len(vi)))
        P("p8_m1_a_%s" % mode, ("%.2f to %.2f" % (min(va), max(va))) if va else None, "load5_run15_amd",
          "runs 15 and 16 on andoria-07, every step with 8 lab threads and 16 copy threads in the mode %s (%s), no prefetch request (%d steps): M1, lowest and highest" % (mode, words, len(va)))
    P("p8_m1_i_all", ("%.1f to %.1f times" % (min(alli), max(alli))) if alli else None, "load5_run10_intel", "the same steps of the four copy codes on delphi-3b35: M1, lowest and highest")
    P("p8_m1_a_all", ("%.1f to %.1f times" % (min(alla), max(alla))) if alla else None, "load5_run15_amd", "the same steps of the four copy codes on andoria-07: M1, lowest and highest")
    r4 = next((s for s in st("a11") if s["label"] == "load3 read, 4 groups: 8 lab threads, 16 stream threads"), None)
    P("p8_a11_read4_m1", ("%.2f times" % r4["M1"]) if r4 and r4.get("M1") else None, "load3_run11_amd", "step \"load3 read, 4 groups: 8 lab threads, 16 stream threads\": M1")
    P("p8_a11_read4_pct", ("%+.2f %%" % r4["d_pct"]) if r4 else None, "load3_run11_amd", "the same step: d_pct")
    ntv = [s["M1"] for s in st("i6") if s.get("mode") == "nt" and s.get("str", 0) > 1 and s.get("M1")]
    P("p8_i_nt_m1", ("%.1f to %.1f times" % (min(ntv), max(ntv))) if ntv else None, "load3_run6_intel",
      "run 6 on delphi-3b35, every step with threads that only write with non-temporal stores (more than one stream thread, %d steps): M1, lowest and highest" % len(ntv))

    # ---- part 2: the layout without added threads, the pair-value basis, the predictions of the last tests -----------------------
    i24 = [s["diff_pct"] for s, _ in il if s.get("lab_n") == 24 and not s.get("stream_n") and s.get("qrows") == 16 and s["w"][0]["off"] != s["w"][1]["off"]]
    P("p8_i24_none", f_rng(min(i24), max(i24)) if len(i24) >= 2 else None, "kvmini4_run5_intel",
      "the %d sections of run 5 with 24 lab threads, 16 query rows and no stream load (W at 64 against 1,088): pair value, lowest and highest" % len(i24))

    def quiet(keys, n_lab):
        return [s["d_pct"] for k in keys for s in st(k) if s.get("lab") == n_lab and not s.get("str") and s.get("s_off") != s.get("f_off")
                and "prefetch" not in s["label"] and "samples" not in s["label"] and not re.search(r"extra [1-9]", s["label"])]
    a8, i12 = quiet(("a13", "a15", "a16"), 8), quiet(("i6", "i7", "i8", "i10", "i11"), 12)
    P("p8_a8_none_rng", f_rng(min(a8), max(a8)) if a8 else None, "load6_run16_amd",
      "runs 13, 15 and 16 on andoria-07, every step with 8 lab threads and no stream threads, two different places of W, no prefetch request (%d steps): pair value, lowest and highest" % len(a8))
    P("p8_i12_none_rng", f_rng(min(i12), max(i12)) if i12 else None, "load6_run11_intel",
      "runs 6, 7, 8, 10 and 11 on delphi-3b35, every step with 12 lab threads and no stream threads, two different places of W, no prefetch request (%d steps): pair value, lowest and highest" % len(i12))
    icp = []
    for k_, p, _ in Q.get("ipf") or []:
        base = [s for s in st(k_) if s is not p and "prefetch" not in s["label"] and s.get("mode") == p.get("mode") and s.get("str") == p.get("str")
                and s["f_off"] == p["f_off"] and s["s_off"] == p["s_off"] and s.get("qsrc") == p.get("qsrc") and not re.search(r"load3|load5|extra|samples|malloc", s["label"])]
        if base:
            icp.append(1.0 - p["d_pct"] / (sum(s["d_pct"] for s in base) / len(base)))
    P("p8_i_cut_pct_lo", ("%d %%" % int(100.0 * min(icp))) if len(icp) >= 6 else None, "load6_run11_intel",
      "the same %d steps on the basis of the pair value: 1 - d_pct with the request / mean d_pct without it; the lowest value, rounded down" % len(icp))
    P("p8_i_cut_n", f_int(len(ic)) if ic else None, "load6_run11_intel", "count of the steps with the prefetch request that have steps without it in the same run and state")
    E["i_cut_over"] = bool(ic) and max(c for _, _, c in ic) > 1.0
    cons = [n_ for c in ("T", "X") for n_ in ((p2.get(c) or {}).get("contrasts") or {})]
    P("p8_fq2_off_n", f_int(sum(1 for n_ in cons if n_ == "A0-B0")) if cons else None, key, "part2: count of the contrasts A0-B0 (slow offset against fast offset, no request)")
    P("p8_fq2_req_n", f_int(sum(1 for n_ in cons if n_ != "A0-B0")) if cons else None, key, "part2: count of the contrasts A8-A0 and B8-B0 (with the prefetch request against without it)")
    # the sampler on the copy threads of the AMD machine (mode copy)
    ipj = I.json("ip_copy_amd_json") or {}
    lst = ipj.get("libc_listing") or []
    thr_ = {t: v for t, v in ipj.items() if isinstance(v, dict) and "by_function" in v}
    cpt = {t: v for t, v in thr_.items() if not any(f in ("binary:run", "binary:batch") for f in v["by_function"])}
    addr = [int(x[3].split(":")[0], 16) for v in cpt.values() for x in v["by_instruction"] if x[1] == "libc" for _ in range(x[0])]
    n_read = sum(v["readings"] for v in cpt.values())
    back = []
    for _, a, t in lst:
        mj = re.match(r"j\w+ ([0-9a-f]+)", t)
        if mj and int(mj.group(1), 16) < int(a, 16):
            back.append((int(mj.group(1), 16), int(a, 16)))
    loop = next(((lo, hi) for lo, hi in back if addr and all(lo <= x <= hi for x in addr)), None)
    E["ip_amd_ok"] = bool(loop) and len(addr) == n_read and any("vmovntdq" in t for _, a, t in lst if loop[0] <= int(a, 16) <= loop[1])
    hs = "mode copy on andoria-07: the threads without a reading in the functions run and batch of the program (the copy threads)"
    P("p8_ip_amd_thr", f_int(len(cpt)) if cpt else None, "ip_copy_amd_json", hs + ": count")
    P("p8_ip_amd_n", f_int(n_read) if cpt else None, "ip_copy_amd_json", hs + ": readings. All of them lie in one loop of the C library listing (a backward jump closes it) that holds the instruction vmovntdq")
    # the predictions of the cache-ways test and of the control of the copy load
    dz = G.row_part(rows_, "Design: test of the cache-ways hypothesis", None, None) or ""
    for name, rx, how in (("p8_pw_min", r"is at least (\+\d+ %)", "prediction Pw: the lowest value that supports the hypothesis"),
                          ("p8_pw_no", r"Largest value below (\+\d+ %)", "reading rule: the value below which the hypothesis is not supported"),
                          ("p8_pa_min", r"at least ([\d.]+ times) the visit without extra arrays", "prediction Pa: the lowest ratio")):
        mm = re.search(rx, dz)
        P(name, mm.group(1) if mm else None, "record", "state row \"Design: test of the cache-ways hypothesis ...\", " + how)
    dc = G.row_part(rows_, "Design of the control of the copy load", None, None) or ""
    for name, a_, b_, rx, how in (("p8_x3_min", r"X3:", r"X4:", r"above (\+[\d.]+ %)", "expectation X3: the lowest pair value"),
                                 ("p8_x4_max", r"X4:", r"X5:", r"less than (\+[\d.]+ %)", "expectation X4: the highest pair value under cploop and cpnt"),
                                 ("p8_x4_rng", r"X4:", r"X5:", r"place effect of (\+[\d.]+ to \+[\d.]+ %)", "expectation X4: the range under movsb and copy")):
        mm = re.search(rx, G.row_part(rows_, "Design of the control of the copy load", a_, b_) or "")
        P(name, mm.group(1) if mm else None, "record", "state row \"Design of the control of the copy load ...\", " + how)
    mm = re.search(r"by less than ([\d.]+ times)", G.row_part(rows_, "Design: the place of the query row source", r"Q4 \(AMD\):", r"Q5 \(both\):") or "")
    P("p8_q4_limit", mm.group(1) if mm else None, "record", "state row \"Design: the place of the query row source ...\", expectation Q4: the limit")
    tq_ = G.row_part(rows_, "Design: the place of the query row source", r"EXPECTATIONS, fixed before the runs", None) or ""
    for name, rx, how in (("p8_q1_min", r"rank correlation above (\+[\d.]+)", "expectation Q1: the lowest rank correlation"),
                          ("p8_q2_max", r"at most ([\d.]+ times) the smallest", "expectation Q2: the highest ratio of the largest to the smallest thread value"),
                          ("p8_q2_exp64", r"about (\+[\d,]+ ns) at 64", "expectation Q2: the expected mean with the source at 64"),
                          ("p8_q2_exp1088", r"about (\+[\d,]+ ns) at 1,088", "expectation Q2: the expected mean with the source at 1,088"),
                          ("p8_q3_max", r"difference above (\+[\d,]+ ns) for each visit", "expectation Q3: the limit"),
                          ("p8_q5_se", r"within (\d+) standard errors", "expectation Q5: the limit in standard errors")):
        mm = re.search(rx, tq_)
        P(name, mm.group(1) if mm else None, "record", "state row \"Design: the place of the query row source ...\", " + how)
    for name, title, rx, how in (
            ("p8_q5_i_se", "RESULT Intel run11", r"Q5 held on this machine \(([\d.]+ and [\d.]+) standard errors", "outcome of Q5: standard errors between the two lab copies"),
            ("p8_q5_a_se", "RESULT AMD run16", r"\(([\d.]+ and [\d.]+) standard errors apart\)", "outcome of Q5: standard errors between the two lab copies")):
        mm = re.search(rx, G.row_part(rows_, title, None, None) or "")
        P(name, mm.group(1) if mm else None, "record", "state row \"%s ...\", %s" % (title, how))
    for k_, name, kk in (("i9", "p8_i9_l3", "load3_run9_intel"), ("a14", "p8_a14_l3", "load3_run14_amd")):
        s3 = [s for s in st(k_) if re.search(r"load3,? copy .*W 2560 against 1088$", s["label"])]
        P(name, ("%+.2f %%" % s3[0]["d_pct"]) if len(s3) == 1 else None, kk, "the step of the lab copy kvmini4.load3 under the copy load in this run, W 2,560 against 1,088: d_pct")
    sc4 = [s["d_pct"] for s in st("i9") if re.search(r"scan load4 extra 4, copy .*W \d+ against 1088$", s["label"])]
    P("p8_i9_scan4_rng", f_rng(min(sc4), max(sc4)) if sc4 else None, "load3_run9_intel", "the scan steps of kvmini4.load4 with 4 extra arrays under the copy load: d_pct, lowest and highest")
    P("p8_i9_scan4_n", f_int(len(sc4)) if sc4 else None, "load3_run9_intel", "the same steps: count of the offsets")
    ea = P7.extra_steps(st("a14"))
    if ea.get(0) and ea.get(2):
        b0, v2 = [v1088(s) for s in ea[0]], [v1088(s) for s in ea[2]]
        P("p8_a14_v2", "%.1f to %.1f times" % (min(v2) / max(b0), max(v2) / min(b0)), "load3_run14_amd",
          "build load4 under the copy load, steps without the prefetch request, side with W at 1,088: visit with 2 extra arrays / visit with none, lowest and highest")
    else:
        P("p8_a14_v2", None, "load3_run14_amd", "visit with 2 extra arrays / visit with none")

    def inside(name, rule):
        v = [float(x) for x in re.findall(r"[+-][\d.]+", str(N.get(name, "")))]
        r = [float(x) for x in re.findall(r"[+-][\d.]+", str(N.get(rule, "")))]
        return (sum(1 for x in v if r[0] <= x <= r[1]), len(v)) if len(r) == 2 and v else None
    for mach, name, rule, kk in (("i", "c_i9_p0_2", "c_pv_rule_i", "load3_run9_intel"), ("a", "c_a14_p0_2", "c_pv_rule_a", "load3_run14_amd")):
        r = inside(name, rule)
        P("p8_pv_in_" + mach, ("%d of the %d" % r) if r else None, kk, "the values of the number %s that lie inside the range of the number %s" % (name, rule))
    for mode in ("copy", "movsb"):
        v = [s["d_pct"] for s in Ii.get(mode, [])]
        P("p8_i10_%s_pct" % mode, ("%+.2f and %+.2f %%" % tuple(v)) if len(v) == 2 else None, "load5_run10_intel", "steps \"N: %s 72, W 2560 against 1088\" and its repeat: d_pct" % mode)

    # ---- section 12: the counts of the final check, from the coordinator's text file ---------------------------------------------
    spec = I.text("update8_spec") or ""
    m = re.search(r"^FINAL-CHECK-COUNTS \(added[^\n]*\n(?:[^\n>][^\n]*\n)*\n((?:> [^\n]*\n?)+)", spec, re.M)
    E["final_counts"] = re.sub(r"\s+", " ", re.sub(r"^> ?", "", m.group(1), flags=re.M)).strip() if m else None
    m6 = re.search(r"^## 6\.[^\n]*\n\n((?:> [^\n]*\n)+)", spec, re.M)
    para6 = " ".join(re.sub(r"^> ?", "", m6.group(1), flags=re.M).split()) if m6 else None
    E["s12_text"] = para6.replace("FINAL-CHECK-COUNTS.", E["final_counts"] or "The counts follow.") if para6 else None
    m = re.search(r"about ([\d,]+) step cells and ([\d,]+) thread values", re.sub(r"\n> ?", " ", spec))
    P("p8_chk_cells", m.group(1) if m else None, "update8_spec", "section 6: count of the compared step cells")
    P("p8_chk_thr", m.group(2) if m else None, "update8_spec", "section 6: count of the compared thread values")
    m = re.search(r"\(est\. (\d+ minutes)\)", spec)
    P("p8_next_min", m.group(1) if m else None, "update8_spec", "section 2.8, point 6: the estimate of the machine time")

    # ---- update 9: the fixes after the third check of part 1 -------------------------------------------------------------------------
    # finding 1, bullet 3: tron's own scan at the second slow place of the C program, against its rows beside the fast place of W
    esr = D.get("es") or {}
    fw = int(re.sub(r"\D", "", str(N.get("ld_fast_w") or "")) or 0)
    below, above = [o for o in esr if o <= fw], [o for o in esr if o >= fw]
    beside = sorted({max(below), min(above)}) if fw and below and above else []
    rel = lambda offs: [100.0 * (esr[o]["loop"] / esr[b_]["loop"] - 1.0) for o in offs for b_ in beside]
    slowest = sorted(sorted(esr, key=lambda o: esr[o]["loop"])[-2:]) if len(esr) > 4 else []
    names = lambda offs: " and ".join(f_int(o) for o in offs)
    he = "tron's scan of the place of its softmax array, column \"loop ticks per ready visit\": "
    for name, offs, words in (("p9_es_beside", at, "the rows at %s" % names(at)), ("p9_es_first", at[:1], "the row at %s" % names(at[:1])),
                              ("p9_es_slowest", slowest, "the two rows with the highest value (%s)" % names(slowest))):
        v = rel(offs) if offs and len(beside) == 2 else []
        P(name, ("%+.1f to %+.1f %%" % (min(v), max(v))) if v else None, "tron_scan_es",
          he + "%s against the two rows beside the offset of the number ld_fast_w (%s), lowest and highest of the %d ratios" % (words, names(beside), len(v)))
    P("p9_es_beside_at", names(beside) if len(beside) == 2 else None, "tron_scan_es", "the two rows of tron's scan beside the offset of the number ld_fast_w")
    P("p9_es_slowest_at", names(slowest) if slowest else None, "tron_scan_es", he + "the offsets of the two rows with the highest value")
    P("p9_es_n", f_int(len(esr)) if esr else None, "tron_scan_es", "count of the rows (offsets) of tron's scan")

    # finding 1, bullet 4: every start with W at 64 against 1,088 under a copy with non-temporal stores
    A_RUNS = ("a11", "a12", "a13", "a14", "a15", "a16")
    plain9 = lambda s: (s.get("str") or 0) > 1 and "prefetch" not in s["label"] and "samples" not in s["label"] and not re.search(r"extra [1-9]", s["label"])
    c64 = [(k, s) for k in A_RUNS for s in st(k) if s.get("mode") in ("copy", "cpnt") and plain9(s) and s.get("s_off") == 64 and s.get("f_off") == 1088]
    n_mem, n_nt = sum(1 for _, s in c64 if s["mode"] == "copy"), sum(1 for _, s in c64 if s["mode"] == "cpnt")
    h64 = ("andoria-07, every step with more than one copy thread, W at 64 against 1,088, no prefetch request and no extra arrays, under memcpy (%d steps of the runs %s) or "
           "under the copy with non-temporal stores that the program sets itself (%d step): " % (n_mem, ", ".join(str(r) for r in sorted({int(k[1:]) for k, _ in c64})), n_nt))
    P("p9_copy64_rng", ("%+.0f to %+.0f %%" % (min(s["d_pct"] for _, s in c64), max(s["d_pct"] for _, s in c64))) if n_mem >= 4 and n_nt else None, "load3_run13_amd",
      h64 + "pair value, lowest and highest")
    P("p9_copy64_n", f_int(len(c64)) if c64 else None, "load3_run13_amd", h64 + "count of the steps")
    o64 = [s["d_pct"] for s in st("a15") if s.get("mode") in ("cploop", "movsb") and plain9(s) and s.get("s_off") == 64 and s.get("f_off") == 1088]
    P("p9_oth64", ("%+.0f %% and %+.0f %%" % tuple(o64)) if len(o64) == 2 else None, "load5_run15_amd",
      "steps \"B: cploop 4 groups, W 64 against 1088\" and \"B: movsb 4 groups, W 64 against 1088\": pair value")

    # finding 2, bullet 1 and part 2: the starts of the two values of the heading, and the largest AMD mean of all copy runs
    P("p9_cpnt_starts", WORD.get(len(a_cp)) if len(a_cp) == len(i_cp) == 2 else None, "load5_run15_amd",
      "count of the steps \"... cpnt ..., W 2560 against 1088\" without the prefetch request in run 15 on andoria-07 and in run 10 on delphi-3b35 (the same count on both machines)")
    acp = [(dns(s), k, s) for k in A_RUNS for s in st(k) if s.get("mode") in ("copy", "cpnt", "cploop", "movsb") and plain9(s) and s.get("s_off") == 2560 and s.get("f_off") == 1088]
    topa = max(acp, key=lambda x: x[0]) if acp else None
    P("p9_a_copy_max", ("%+.2f us" % (topa[0] / 1000.0)) if topa else None, (D.get("l3_keys") or {}).get(topa[1], "record") if topa else "record",
      "andoria-07, runs 11 to 16: every step under a copy load (memcpy or one of the three copy codes of the program) with more than one copy thread, W at 2,560 against "
      "1,088, no prefetch request and no extra arrays (%d steps): the largest d_ns%s" % (len(acp), (" (run %s, step \"%s\")" % (topa[1][1:], topa[2]["label"])) if topa else ""))
    E["a_copy_max"] = (int(topa[1][1:]), topa[2]["label"], topa[2]["mode"]) if topa else None

    # finding 2, bullet 2: every start under the two other copy codes, and the lab threads one by one
    oth = [(k, s) for k in ("a15", "a16") for s in st(k) if s.get("mode") in ("cploop", "movsb") and plain9(s) and {s.get("s_off"), s.get("f_off")} == {2560, 1088}]
    turn = lambda s: -1.0 if s["s_off"] == 1088 else 1.0
    tns = {}
    for k in ("a15", "a16"):
        kt = (D.get("l3_keys") or {}).get(k, "") + "_txt"
        tns[k] = thread_ns(I.text(kt) if kt in I.spec else None)
    rows9, ok9 = [], len(oth) >= 8
    for k, s in oth:
        tv = tns[k].get(s["label"]) or []
        base = v1088(s)
        if len(tv) != s.get("lab") or not base:
            ok9 = False
        for t_ in s.get("thr_d") or []:
            if not any(c == t_["cpu"] and abs(d - t_["d_ns"]) < 0.06 for c, d in tv):
                ok9 = False
        rows9.append({"run": int(k[1:]), "label": s["label"], "mode": s["mode"], "swapped": turn(s) < 0, "mean": turn(s) * dns(s),
                      "lim": P7.NO_DELAY / 100.0 * (base or 0.0), "thr": [(c, turn(s) * d) for c, d in tv]})
    if oth and not ok9:
        warn("Finding 2, bullet 2: the thread values of the steps under the two other copy codes could not be read from the result texts of run 15 and run 16.")
    cpus = sorted({c for r in rows9 for c, _ in r["thr"]})
    lost = {c: [d for r in rows9 for cc, d in r["thr"] if cc == c and d > r["lim"]] for c in cpus}
    cls = {"always": [c for c in cpus if len(lost[c]) == len(rows9)], "some": [c for c in cpus if 0 < len(lost[c]) < len(rows9)], "never": [c for c in cpus if not lost[c]]}
    vals = lambda cs: [d for r in rows9 for c, d in r["thr"] if c in cs]
    cn = lambda cs: ", ".join(str(c) for c in cs)
    h9 = ("andoria-07: the %d steps of run 15 (load5_run15_amd) and run 16 (load6_run16_amd) under the copy with ordinary stores or under rep movsb, with more than one copy "
          "thread, W at 2,560 and at 1,088, no prefetch request. A swapped pair (W at 1,088 against 2,560) counts with its sign turned. " % len(rows9))
    hr = h9 + ("Thread values: the lines \"T ... cpu N ...\" of the result texts, difference of the visit in ns. A thread has the loss in a step when its difference is above "
               "%.0f %% of the visit with W at 1,088 of that step (mean of the lab threads). " % P7.NO_DELAY)
    k15 = "load5_run15_amd"
    P("p9_thr_rule", "%.0f %%" % P7.NO_DELAY, k15, "the rule of this page for a thread without the delay (constant NO_DELAY of part7c.py)")
    P("p9_oth_n", f_int(len(rows9)) if ok9 else None, k15, h9 + "Count of the steps")
    P("p9_oth_rng", us1([r["mean"] for r in rows9]) if ok9 else None, k15, h9 + "d_ns of the mean of the lab threads, lowest and highest")
    P("p9_thr_always_n", f_int(len(cls["always"])) if ok9 and cls["always"] else None, k15, hr + "Count of the threads with the loss in every step (CPUs %s)" % cn(cls["always"]))
    P("p9_thr_always_rng", us1(vals(cls["always"])) if ok9 and cls["always"] else None, k15, hr + "The threads with the loss in every step: their differences in all steps, lowest and highest")
    P("p9_thr_some_n", f_int(len(cls["some"])) if ok9 and cls["some"] else None, k15, hr + "Count of the threads with the loss in some steps and not in all (CPUs %s)" % cn(cls["some"]))
    ns_ = sorted({len(lost[c]) for c in cls["some"]})
    P("p9_thr_some_starts", (f_int(ns_[0]) if len(ns_) == 1 else "%d to %d" % (ns_[0], ns_[-1])) if ok9 and ns_ else None, k15,
      hr + "The threads with the loss in some steps: count of the steps with the loss")
    sv = [d for c in cls["some"] for d in lost[c]]
    P("p9_thr_some_rng", us1(sv) if ok9 and sv else None, k15, hr + "The threads with the loss in some steps: their differences in the steps with the loss, lowest and highest")
    nv = vals(cls["never"])
    P("p9_thr_never_n", f_int(len(cls["never"])) if ok9 and nv else None, k15, hr + "Count of the threads without the loss in any step (CPUs %s)" % cn(cls["never"]))
    P("p9_thr_never_us", us1(nv) if ok9 and nv else None, k15, hr + "The threads without the loss in any step: their differences in all steps, lowest and highest, in us")
    P("p9_thr_never_rng", ("%+.0f to %+.0f ns" % (min(nv), max(nv))) if ok9 and nv else None, k15, hr + "The threads without the loss in any step: their differences, lowest and highest")
    E["oth_rows"], E["oth_cls"] = (rows9 if ok9 else []), cls

    # finding 2, bullet 4: the shares of the prefetch request by load state
    cc = [c for w, c in cuts if "reading threads" not in w and "W at 64" not in w]
    c64p = [c for w, c in cuts if "W at 64" in w and "reading threads" not in w]
    crd = [c for w, c in cuts if "reading threads" in w]
    hcc = ("the share of the loss in time that the prefetch request removes on the AMD machine (1 - d_ns with the request / mean d_ns without it in the same run and under "
           "the same load) ")
    hcp = hcc + ("in the %d steps under a copy load with W at 2,560 (run 13: memcpy; run 15: cploop and movsb; run 16: cpnt at two places of the query row source, against each "
                 "start without the request): lowest and highest" % len(cc))
    okc = full and len(cc) >= 8
    P("p9_a_cut_copy", ("%.0f to %.0f %%" % (100.0 * min(cc), 100.0 * max(cc))) if okc else None, "load6_run16_amd", hcp)
    P("p9_a_cut_copy1", ("%.1f to %.1f %%" % (100.0 * min(cc), 100.0 * max(cc))) if okc else None, "load6_run16_amd", hcp + ", one decimal")
    P("p9_a_cut_w64", ("%.1f %%" % (100.0 * c64p[0])) if len(c64p) == 1 else None, "load3_run13_amd", hcc + "in the step of run 13 under memcpy with W at 64")
    P("p9_a_cut_read1", ("%.1f %%" % (100.0 * crd[0])) if len(crd) == 1 else None, "kvmini4_run10_amd", hcc + "in run 10 under reading threads with W at 64")

    # finding 3 and the words list: tron's offsets in the capture and the long C program. Finding 4: the cases.
    offs = (D.get("kc_a") or {}).get("offsets") or {}
    for side in ("slow", "fast"):
        o = sorted({x for pair in offs.get(side) or [] for x in pair})
        P("p9_kc_%s_off" % side, f_int(o[0]) if len(o) == 1 else None, "tron_capture_amd",
          "offsets.%s: the offset of tron's two work arrays in the capture runs at the %s place (one value for both arrays in every run)" % (side, side))
    src = I.text("hello_src") if "hello_src" in I.spec else None
    P("p9_hello_lines", f_int(len(src.rstrip("\n").split("\n"))) if src else None, "hello_src", "count of the lines of the file kvhello.c")
    mlev = re.search(r"-L(\d)\.json$", (I.spec.get("samples_i6") or {}).get("file", ""))
    P("p9_cap_level", mlev.group(1) if mlev else None, "samples_i6", "the level of kvhello in its capture: the mark \"L4\" in the name of the read-out file")
    P("p9_fq_cases", f_int(sum(1 for k_ in conds if k_ in p1)) if p1 else None, key, "part1: count of the cases (AMX on or off, with 4 or 16 users)")

    # section 12: the text of the main session on the third check, from its note for update 9
    spec9 = (I.text("update9_spec") if "update9_spec" in I.spec else None) or ""
    m = re.search(r"^THIRD-CHECK-COUNTS:[ \t]*(\S[^\n]*)$", spec9, re.M)
    E["third_counts"] = " ".join(m.group(1).split()) if m else None
    m4 = re.search(r"^## 4\.[^\n]*\n\n((?:> [^\n]*\n)+)", spec9, re.M)
    para4 = " ".join(re.sub(r"^> ?", "", m4.group(1), flags=re.M).split()) if m4 else None
    no_counts = "The verdicts of one skeptic were not complete when this version was made."
    E["s12_text9"] = re.sub(r"THIRD-CHECK-COUNTS\.?", lambda _: E["third_counts"] or no_counts, para4) if para4 else None
    old12 = "The fixes themselves were read by the main session, and no further full check ran on this version."
    if E.get("s12_text") and E["s12_text9"]:
        if old12 not in E["s12_text"]:
            warn("Section 12: the sentence that update 9 replaces was not found in the text of update 8.")
        E["s12_text"] = " ".join(E["s12_text"].replace(old12, "").split())


# ---- Figure 2 of part 1 ---------------------------------------------------------------------------------------------
def chart_qsrc(G, D, width=380):
    """Figure 2 of part 1: the loss for each visit (W at 2,560 against 1,088) by the place of the query row source. Top
    panel: both machines on one axis, with the AMD points under the copy with ordinary stores. Bottom panel: the Intel
    values alone on a finer axis. The drawing is as wide as its column in print, so a label of 9.5 units prints at 7 pt."""
    P7 = G.load_text("part7c")
    dns = P7.dns
    Q = (D.get("c7") or {}).get("q") or {}
    text, seg, mark, hit = G.text, G.seg, G.mark, G.hit
    qi, qir, qa, qar, qc = Q.get("i") or {}, Q.get("ir") or {}, Q.get("a") or {}, Q.get("ar") or {}, Q.get("a_cploop") or {}
    F = 9.5
    t1, h1 = 18.0, 104.0      # 104 units: with 102 the check below finds no room for the labels of the diamonds, and they are not drawn
    t2, h2 = t1 + h1 + 22.0, 44.0
    y_end = t2 + h2
    h = y_end + 27
    b = ['<rect x="0" y="0" width="%d" height="%.0f" fill="#ffffff"/>' % (width, h)]
    if not Q.get("ok"):
        b.append(text(8, 40, G.NO_READOUT, F, "start", G.MUTED))
        return G.svg(h, b, "No read-out yet.", width)
    x0, x1 = 36.0, width - 8.0
    X = lambda p: x0 + (x1 - x0) * p / 4096.0
    us = lambda s: dns(s) / 1000.0
    top_hi, bot_lo = 10.0, -0.1
    bot_hi = 0.1 + max(0.4, 0.1 * int(10 * max(us(s) for d in (qi, qir, Q.get("i_movsb") or {}) for s in d.values()) + 1))
    Y1 = lambda v: t1 + h1 * (1.0 - v / top_hi)
    Y2 = lambda v: t2 + h2 * (1.0 - (v - bot_lo) / (bot_hi - bot_lo))
    places = sorted(qi)
    zero = Q.get("zero") or []
    if zero:
        for t_, h_ in ((t1, h1), (t2, h2)):
            b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (X(min(zero)) - 7, t_, X(max(zero)) - X(min(zero)) + 14, h_, G.BAND))
    b.append(text(2, 10, "Loss for each visit by the place of the query row source", F + 0.3, "start", G.INK, 600))
    for v in (0.0, 5.0, 10.0):
        b.append(seg(x0, Y1(v), x1, Y1(v), G.MUTED if v == 0 else G.RULE))
        b.append(text(x0 - 4, Y1(v) + 3.3, "0" if v == 0 else "%.0f us" % v, F, "end", G.MUTED))
    v = 0.0
    while v <= bot_hi - 0.1 + 1e-9:
        b.append(seg(x0, Y2(v), x1, Y2(v), G.MUTED if v == 0 else G.RULE))
        b.append(text(x0 - 4, Y2(v) + 3.3, "0" if v == 0 else "%.1f us" % v, F, "end", G.MUTED))
        v += 0.2
    for p in (0, 1024, 2048, 3072, 4032):
        b.append(seg(X(p), y_end, X(p), y_end + 3, G.MUTED))
        b.append(text(X(p), y_end + 12, G.f_int(p), F, "middle", G.MUTED))
    b.append(text((x0 + x1) / 2, y_end + 24, "place of the query row source in its 4 KiB page, bytes", F, "middle", G.MUTED))
    line = lambda pts, col, Yf: '<polyline points="%s" fill="none" stroke="%s" stroke-width="1.3"/>' % (" ".join("%.1f,%.1f" % (X(p), Yf(v_)) for p, v_ in pts), col)
    diamond = lambda x, y, col, r=3.6: '<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="#ffffff" stroke="%s" stroke-width="1.3"/>' % (
        x, y - r, x + r, y, x, y + r, x - r, y, col)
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
    lx = x0 + 16
    ya = Y1(min(av)) + 13.5
    b.append(mark(x0 + 9, ya - 3.2, "filled", G.ORANGE, 2.5))
    b.append(text(lx, ya, "AMD machine, other cores copy with non-temporal stores:", F))
    b.append(text(lx, ya + 10.5, "%+.1f to %+.1f us at every place" % (min(av), max(av)), F, "start", G.INK, 600))
    cv = [us(s) for s in qc.values()]
    drawn = False
    if cv:
        yc = Y1(max(cv)) - 4.0 - 6.0      # the second label line ends above the diamonds
        yi = (Y1(min(cv)) + 4.0 + Y1(max(v_ for _, v_ in i_pts)) - 2.3) / 2.0 + 3.4     # one line between the diamonds and the Intel dots
        room = (Y1(max(v_ for _, v_ in i_pts)) - 2.3) - (Y1(min(cv)) + 4.0)
        if yc - 10.5 - 7.5 > ya + 10.5 + 3.0 and room >= 10.5:
            drawn = True
            for p, s in sorted(qc.items()):
                b.append(diamond(X(p), Y1(us(s)), G.ORANGE))
            carry = [sum(1 for x in s["thr"] if x[1] > P7.NO_DELAY) for s in qc.values()]
            lab = next(iter(qc.values()))["lab"]
            b.append(diamond(x0 + 9, yc - 13.7, G.ORANGE, 3.2))
            b.append(text(lx, yc - 10.5, "AMD, copy with ordinary stores: %+.1f to %+.1f us as a mean," % (min(cv), max(cv)), F))
            b.append(text(lx, yc, "the loss is in %s of the %d threads" % (("%d" % carry[0]) if len(set(carry)) == 1 else "%d to %d" % (min(carry), max(carry)), lab), F))
            b.append(mark(x0 + 9, yi - 3.2, "filled", G.BLUE, 2.0))
            b.append(text(lx, yi, "Intel machine, copy with ordinary stores", F))
    if not drawn:
        b.append(mark(x0 + 9, Y1(1.9) - 3.2, "filled", G.BLUE, 2.0))
        b.append(text(lx, Y1(1.9), "Intel machine, copy with ordinary stores", F))
    D["p8"]["fig2_cploop_drawn"] = drawn
    # bottom panel: the Intel values alone
    factor = (top_hi / h1) / ((bot_hi - bot_lo) / h2)
    b.append(text(x0, t2 - 7, "The same Intel values, y axis %.0f times finer" % factor, F, "start", G.INK, 600))
    b.append(line(i_pts, G.BLUE, Y2))
    for p, s in sorted((Q.get("i_movsb") or {}).items()):
        b.append('<rect x="%.1f" y="%.1f" width="5.6" height="5.6" fill="#ffffff" stroke="%s" stroke-width="1.2"/>' % (X(p) - 2.8, Y2(us(s)) - 2.8, G.BLUE))
    for p, s in sorted(qir.items()):
        b.append(mark(X(p), Y2(us(s)), "hollow", G.BLUE, 2.8))
    for p, v_ in i_pts:
        b.append(mark(X(p), Y2(v_), "filled", G.BLUE, 2.3))
    if 1088 in qi:
        b.append(text(X(1088) + 8, Y2(us(qi[1088])) - 5, "%+.2f us" % us(qi[1088]), F))
    if 64 in qi:
        b.append(text(X(64) + 6, Y2(us(qi[64])) + 12, "%+.2f us" % us(qi[64]), F))
    if zero:
        zv = [us(s) for d in (qi, qir) for p, s in d.items() if p in zero]
        b.append(text((X(min(zero)) + X(max(zero))) / 2, t2 + 9.5, "inside %+.2f to %+.2f us" % (min(zv), max(zv)), F, "middle", G.INK, 600))
    for p in places:
        tip = "query row source at %s: Intel machine %+.2f us (%+.2f %%)" % (G.f_int(p), us(qi[p]), qi[p]["d_pct"])
        if p in qir:
            tip += ", second start %+.2f us" % us(qir[p])
        tip += ". AMD machine, copy with non-temporal stores %+.1f us (%+.0f %%)" % (us(qa[p]), qa[p]["d_pct"])
        if p in qar:
            tip += ", second start %+.1f us" % us(qar[p])
        if p in qc:
            tip += ". AMD machine, copy with ordinary stores %+.1f us" % us(qc[p])
        b.append(hit(X(p) - 6, t1, 12, y_end - t1, tip))
    return G.svg(h, b, "Two panels over the place of the query row source. Under the copy with non-temporal stores the AMD values lie between %.1f and %.1f microseconds at every "
                 "place. The Intel values under the copy with ordinary stores lie between %.2f and %.2f microseconds and cross zero at the places %s to %s." % (
                     min(av), max(av), min(v_ for _, v_ in i_pts), max(v_ for _, v_ in i_pts), G.f_int(min(zero)) if zero else "?", G.f_int(max(zero)) if zero else "?"), width)


# ---- part 1 after the final check -----------------------------------------------------------------------------------
# What part 1 holds. The first four switches are the cuts of the coordinator's text (section 1, rule 3), False = cut:
# (a) the open point "Next tests", (b) bullet 3 of finding 3, (c) the two examples of the wrong predictions, (d) bullet 4
# of finding 1 down to its first sentence. With these four cuts the texts still needed about 2,315 px at a body type of
# 11.5 px, and two printed pages hold 1,830 px. The switches after them are the cuts beyond that rule, True = cut. No
# sentence that starts with "Limit" is cut. Every piece that is cut here stands in part 2: D["p8"]["full"] holds the full
# texts, and part2() below prints them.
FIT8 = {"next_tests": False, "f3_requests": False, "wrong_examples": False, "f1_b4_full": False,
        "sub5_short": True, "sub2_short": True, "row4_short": False, "row5_short": True, "f1_lean": True, "f2_b3_short": True, "f2_b5_pointer": True,
        "f2_cap_short": True, "f3_lean": True, "f4_lean": True, "open_lean": True, "f4_test2": "night", "f4_test2_lean": True, "f4_limit_lean": True, "f4_test1_line": True, "open4_line": True,
        "f1_beside": 3, "f2_beside": 5, "break_before": "f2", "table_widths": (26, 74),
        # Update 9. True = the form of the main session stands in part 1, False = the tested form of the skeptic (update9.md, section 2, steps a to f).
        # Update 9b (update9.md, section 6): f2_b4_note True = bullet 4 of finding 2 in five lines, False = its fallback in four lines without the share under reading threads.
        "f2_b4_note": False, "f2_cap_max": True, "f2_b1_counts": True, "f2_b2_exact": True, "f1_b3_scale": False, "f1_b4_less": True,
        # form e has three places: answer row 4, the heading of finding 3, and bullet 2 of finding 3 ("kvhello" = with the name, "short" = without it, None = tested text)
        "long_c_row4": True, "long_c_h3": True, "long_c_b2": "short",
        # Update 9, the three ways to free lines (section 2, step 3), True = used.
        "f2_b2_no_intel": True, "open5_short": True, "f2_h_two": True,
        # Update 11 (the capture on the Intel CPU): True = the line on the wrong predictions without the words "of the last ... tests" and "of earlier versions".
        "wrong_short": True}
# TEST ONLY: the environment word REPORT_FIT8="name=1,name=0" sets levers for a trial page. A published page is built without it.
import os as _os
for _kv in filter(None, _os.environ.get("REPORT_FIT8", "").split(",")):
    _k, _v = _kv.split("=")
    assert _k in FIT8, _k
    FIT8[_k] = bool(int(_v))
CUT_WORDS = {
    "next_tests": "the open point \"Next tests that need no input\"",
    "f3_requests": "bullet 3 of finding 3, the requests of the hardware prefetcher",
    "wrong_examples": "the two examples in \"Wrong predictions and withdrawn statements\"",
    "f1_b4_full": "bullet 4 of finding 1 down to its first sentence",
    "sub5_short": "the quote of item 5 above finding 1, shortened to one line",
    "sub2_short": "the line \"Behind the items\" above finding 2, shortened to one line",
    "row4_short": "answer row 4: the words \"and waits for one command of yours\"",
    "row5_short": "answer row 5: the sentence \"Reading threads on other cores made the loss large\"",
    "f1_lean": "finding 1: \"with 16 dot products each\" in bullet 1, and the control sentence of bullet 2 (Figure 1 shows the control)",
    "f2_b3_short": "finding 2, bullet 3: the three sentences with the values that Figure 2 shows",
    "f2_b5_pointer": "finding 2, bullet 5 \"Not answered\": reduced to a pointer (the heading names the two questions)",
    "f2_cap_short": "caption of Figure 2: the sentence on the diamonds (the chart labels them) and \"W at 2,560 against 1,088\" (bullet 1 says it)",
    "f3_lean": "finding 3: the first two sentences of bullet 1 (the heading says them), and \"Intel CPU: no capture yet\" (answer row 4 says it)",
    "f4_lean": "finding 4: the eight values of bullet 1 and the two layer time values of bullet 3 (the heading gives their ranges and values). The limits of item 1 "
               "and of item 3 stand in one bullet, with all their sentences",
    "open_lean": "open points 2 and 4: the memory read rates of the two AMD machines and the slow-downs of the visit",
    "f1_b3_median": "finding 1, bullet 3: tron's value at the second slow place of the C program against the median of its scan",
    "f2_b1_max": "finding 2, bullet 1: the largest Intel mean of all runs (under rep movsb, an earlier lab copy)",
    "f2_b4_read": "finding 2, bullet 4: the share that the prefetch request removes under reading threads",
    "f2_b2_intel": "finding 2, bullet 2: the sentence on the Intel lab threads under the copy with ordinary stores",
    "open5_list": "open point 5: the list of its points",
    "wrong_short": "the line on the wrong predictions: the words \"of earlier versions\", and the sentence that part 2 gives each case with its reason",
    "f4_test2_lean": "finding 4, test 2: the mean of the two scan passes of the placement with the highest mean, the values of the first 6 pairs of the layout of "
                     "the nightly build at two stack positions, and the word of each comparison (one sentence gives the word for all)",
    "f4_limit_lean": "finding 4, limits of item 3: the sentence on what the scan excludes (a true difference of 1.17 % at each placement, 95 % for each one)",
    "f2_cap_max": "caption of Figure 2: the sentence on the largest Intel value of the scan and its value under rep movsb (the chart labels the largest value)",
    "f2_h_two": "the heading of finding 2: the words \"and a proved difference is not covered\" (the answer row above the findings and the Short version "
                "say them) and \"While other cores copy with non-temporal stores\" (\"Same copy instructions\" stands in its place, and the bullet beside "
                "Figure 2 names the copy)",
}


def part1(I, N, D, G, f1, T):
    """The sections of part 1 from the Short version to the open points (the caller adds the title, the prompt and the
    end rule). T holds the helpers and the states of report_text.build()."""
    ref, li, mini, quote, ask_cut = T["ref"], T["li"], T["mini"], T["quote"], T["ask_cut"]
    st1, st3, opens, cond, qn = T["st1"], T["st3"], T["opens"], T["cond"], T["qn"]
    E = D["p8"]
    rule3 = ("next_tests", "f3_requests", "wrong_examples", "f1_b4_full")
    E["cut"] = [k for k in rule3 if not FIT8[k]]
    E["cut2"] = [k for k in CUT_WORDS if k not in rule3 and FIT8.get(k)]
    E["cut_words"] = dict(CUT_WORDS)
    F = E["full"] = {}
    E["T"] = {k_: T[k_] for k_ in ("items", "st1", "st3", "opens", "cond", "qn", "kci", "li")}
    out = []
    one = len(opens) == 1
    und = ("{fq_open_n} comparison is undecided" if one else "{fq_open_n} comparisons are undecided")
    n_old, n_ctr = 5, 1       # the places of two open points in the list at the end of part 1 (the code of that list checks them)
    # what update 9 took out of part 1 (part 2, section 12 lists these pieces)
    E["cut9"] = (["f1_b3_median"] + (["f2_b1_max"] if FIT8["f2_b1_counts"] else []) + ([] if FIT8["f2_b4_note"] else ["f2_b4_read"]) +
                 (["f2_b2_intel"] if FIT8["f2_b2_no_intel"] else []) + (["open5_list"] if FIT8["open5_short"] else []))

    # ---- Short version ---------------------------------------------------------------------------------------------
    fix = {"pending": "On the Intel CPU the run of the proposed prefetch fix is not complete ({fq_runs_done} of {fq_runs_total} runs).",
           "noisy": "On the Intel CPU the runs of the proposed prefetch fix gave no valid result.",
           "noloss": "On the Intel CPU the proposed prefetch fix shows no loss of the size that counts in all {fq_cmp_n} comparisons.",
           "loss": "On the Intel CPU the proposed prefetch fix shows a loss in one comparison or more (finding 4).",
           "open": "On the Intel CPU the proposed prefetch fix shows no loss of the size that counts in {fq_noloss_n} of {fq_cmp_n} comparisons, and " + und + "."}[st1]
    short = ["A C program of {ld_lines} lines reproduces the delay of tron (the inference program under test) on the AMD CPU: while other cores read memory, one visit of a "
             "data block takes {ld_slow_us} (microseconds) with a work array at a slow place of its memory page and {ld_fast_us} at a fast place.",
             fix,
             "Why the delay shows on the AMD CPU only is answered in part, and a proved difference between the two systems is not covered: while other cores copy with the "
             "same instructions, the Intel machine loses {p8_i_cpnt_rng} for each visit and the AMD machine {p8_a_cpnt_rng}, and the cause of the larger AMD loss is not named."]
    out.append('<section class="short runin"><h2>Short version</h2><p>%s</p></section>' % " ".join(f1(s) for s in short))
    # The print keeps the list folded: its line then names the printed copy at the start of part 2 (report_text.build() prints that copy).
    out.append('<details><summary><span class="scr">Words used here (click to open)</span><span class="prn">Words used here: printed at the start of part 2</span></summary>'
               '<ul>%s</ul></details>' % "".join("<li><b>%s</b>: %s</li>" % (G.esc(a), G.esc(f1(b))) for a, b in T["WORDS"]))

    # ---- the answer for each item ------------------------------------------------------------------------------------
    a1 = {"pending": "Not complete: {fq_runs_done} of {fq_runs_total} runs done.",
          "noisy": "No valid result: the reference runs of the queue span more than the yardstick.",
          "noloss": "Measured, and all runs are complete. All {fq_cmp_n} comparisons show no loss of the size that counts (finding 4). The measured fix is a draft and is not merged.",
          "loss": "Measured, and all runs are complete. One comparison or more shows a loss (finding 4). The measured fix is a draft and is not merged.",
          "open": "Measured, and all runs are complete. {fq_noloss_n} of {fq_cmp_n} comparisons show no loss of the size that counts, and {fq_open_n} " +
                  ("is" if one else "are") + " undecided (finding 4). The measured fix is a draft and is not merged."}[st1]
    rate3 = {(c, n): (v.get("rate") or {}).get("word") for c, n, v in T["con2"] if n == "A0-B0"}
    und3_ = bool(rate3) and all(w == "open" for w in rate3.values())
    a3 = {"pending": "The runs with AMX on are pending.", "noisy": "The runs with AMX on gave no valid result.",
          "same": "Tested in part. The runs moved an array of the dot-product loop only. With AMX on, that loop handles about {amx_loop_share} of the key tokens. The AMX code handles the rest with arrays of its own, and no run moved those. The layer time shows no offset effect of the size that counts" +
                  (", and the decode rate is undecided (finding 4)." if und3_ else " (finding 4)."),
          "other": "Tested in part. With AMX on, the layer time comparisons of the two offsets do not all show \"no difference of the size that counts\" (finding 4)."}[st3]
    # update 10: the second test of item 3 (the five work arrays of the AMX code). Its texts apply when its queue is complete and valid.
    P10 = G.load_text("part10")
    E10 = D.get("p10") or {}
    r3 = P10.row3(E10, st3 == "same", und3_)
    if r3:
        a3 = r3
    longc4 = "long C program" if FIT8["long_c_row4"] else "C program"
    open1 = "(open point %d)" % n_ctr if FIT8["long_c_row4"] else "(first open point)"
    a4_amd = ("AMD CPU: done on tron and on the " + longc4 + ". At the slow place more K-row reads miss the first-level cache, and the TLB misses at these reads do not differ "
              "(finding 3). " if T["kc"] else "AMD CPU: pending. ")
    # The capture on the Intel CPU (update 11): its own module writes the Intel sentences once its read-out is complete.
    P11 = G.load_text("part11")
    E11 = D.get("p11") or {}
    i4 = P11.row4(E11) or ("Intel CPU: done (finding 3)." if T["kci"] else None)
    if P11.row4(E11) and T["kc"]:
        a4_amd = "AMD CPU: done on tron and on the " + longc4 + ". K-row reads at the slow place: more first-level cache misses, no extra TLB misses. "
    a4_full = a4_amd + (i4 or "Intel CPU: not run. The counter access is closed there and waits for one command of yours " + open1 + ".")
    a4 = a4_amd + (i4 or "Intel CPU: not run. The counter access is closed there " + open1 + ".") if FIT8["row4_short"] else a4_full
    a5_full = ("Reproduced on the AMD CPU: {p8_r5_rng} for each visit in {p8_r5_n} starts of the program while other cores read memory. The simplest form (one sum for each K "
               "row) showed no slow offset. The form with tron's visit steps showed {km4_all_rng} as a mean of {km4_threads} threads. Reading threads on other cores made the "
               "loss large (finding 1).")
    a5 = ("Reproduced on the AMD CPU: {p8_r5_rng} for each visit in {p8_r5_n} starts while other cores read memory (finding 1). Two simpler forms came first: no slow "
          "offset, then {km4_all_rng}.") if FIT8["row5_short"] else a5_full
    a6 = ("Answered in part. A proved difference between the two systems: NOT covered. No part and no setting of either system is named and tested as the cause "
          "(finding 2).")
    F["row4"], F["row5"] = a4_full, a5_full
    F["rows"] = {1: a1, 3: a3, 4: a4_full, 5: a5_full}
    rows_a = [("<b>1.</b> " + quote("please measure this prefetch fix on Intel"), a1),
              ("<b>2.</b> " + quote("on-going tasks?"),
               "No task was running. \"exploring\" was a class label of the records. On disk the old page has your pick. Its published version is not changed (open point "
               "%d). The skill has both sentences" % n_old + ref(9) + "."),
              ("<b>3.</b> " + quote("Not tested. AMX", "this is a worthy test"), a3),
              ("<b>4.</b> " + quote("we need to run perf", "I lean to TLB miss"), a4),
              ("<b>5.</b> " + quote("A hello-world experiment"), a5),
              ("<b>Why only on the AMD CPU</b> (the question behind the items)", a6)]
    out.append('<section class="item"><h2>The answer for each item of your prompt</h2>%s</section>' % mini(None, [(a, f1(b)) for a, b in rows_a], FIT8["table_widths"]))

    # ---- finding 1 -----------------------------------------------------------------------------------------------------
    h = ("Finding 1. A C program of {ld_lines} lines reproduces the delay on the AMD CPU: while other cores of the socket read memory, a visit takes {ld_slow_us} with the "
         "array W at the slow place against {ld_fast_us} at the fast place ({ld_pct})")
    b4_first = ("Which load gives the delay: threads that read, and in lab copies threads that only write with ordinary stores ({c_a11_fill_rng}) and threads that copy "
                "with non-temporal stores ({p9_copy64_rng}).")
    b4_full = b4_first + (" Threads that copy with ordinary stores or with rep movsb give less ({p9_oth64} with W at 64). Threads that only write with non-temporal stores "
                          "do not give it. Reading threads on 4 cache groups in place of 6 give none ({ld_g4_pct} and {a11_read4_1} in two runs). Why is not known "
                          "([[P2:7|Kinds of stream load on the AMD CPU]]).")
    b4 = b4_full if FIT8["f1_b4_full"] else b4_first + (" Less or none" if FIT8["f1_b4_less"] else " The loads that do not give it") + ": [[P2:7|Kinds of stream load on the AMD CPU]]."
    b1 = ("The program (kvmini4_load2.c) runs {ld_lab_n} lab threads. Each repeats tron's attention visit: a row loop over {h4_rows} K rows with 16 dot products each, "
          "then the softmax step and the V sums. {ld_stream_n} reading threads read their own memory on other cores of the same cache groups" + ref(13) + ".")
    b2 = ("One thing differs between the two sides of a pair: the place of the softmax array W inside its 4 KiB page (offset {ld_slow_w} against {ld_fast_w}, where tron's "
          "own arrays are slow and fast). The control with W at {ld_fast_w} on both sides gives {ld_ctl_pct}.")
    # bullet 3: the form with the scale of tron's value (main session) and the tested form. Part 2 prints the full form.
    b3_a = "Limit: W at 2,560 is slow in the C program too ({ld1_w2560_pct}, first form of the program)."
    b3_sc = b3_a + " In tron the loop is {p9_es_first} slower there than beside {ld_fast_w} (its slowest offsets: {p9_es_slowest}). Finding 2 uses 2,560."
    b3_fb = b3_a + " tron's row loop is {p9_es_beside} slower at {p8_es_at} than beside {ld_fast_w}. Finding 2 uses 2,560."
    b3 = b3_sc if FIT8["f1_b3_scale"] else b3_fb
    b3_full = (b3_a + " In tron's own scan the time of the row loop at {p8_es_at} lies {p9_es_beside} above its rows beside {ld_fast_w} ({p9_es_beside_at}). The "
               "two slowest offsets of that scan ({p9_es_slowest_at}) lie {p9_es_slowest} above these rows. Against the median of the {p9_es_n} offsets of that scan the rows "
               "at {p8_es_at} lie {es_peak2} higher. Finding 2 uses 2,560.")
    F["f1"] = [b1, b2, b3_full, b4_full]
    if FIT8["f1_lean"]:
        b1 = b1.replace(" with 16 dot products each,", ",")
        b2 = b2.replace(" The control with W at {ld_fast_w} on both sides gives {ld_ctl_pct}.", "")
    b = [b1, b2, b3, b4]
    take = "Only the row with the reading threads and the slow place is slow. A prefetch request removes {ld_pf_cut} of the loss."
    fig = G.figure(G.chart_fig1(D, curves=False, big=True), f1(take), f1(
        "Figure 1. Machine andoria-07" + ref(13) + ". Exact values: [[P2:7|The single program]]."), inline=True)
    if FIT8["sub5_short"]:
        quote5 = ask_cut("Item 5.", ["A hello-world experiment:", "move a thread local variable between fast and slow locations."], tail=True)
    else:
        quote5 = ask_cut("Item 5.", ["A hello-world experiment: – write a simple C code almost like hello-world, and move a thread local variable between fast and slow "
                                     "locations."], tail=True)
    k = FIT8["f1_beside"]
    out.append('<section class="item%s">%s<h2>%s</h2><div class="split">%s%s</div>%s</section>' % (
        " pagebreak" if FIT8["break_before"] == "f1" else "", quote5, f1(h), fig, li(f1(x) for x in b[:k]), li(f1(x) for x in b[k:]) if b[k:] else ""))

    # ---- finding 2 -----------------------------------------------------------------------------------------------------
    sub2_full = ("Why does the delay show on the AMD CPU only? (jhan's rule of 2026-12-02: a problem that shows on one system only needs a proved difference between the two "
                 "systems.)")
    if FIT8["sub2_short"]:
        sub2 = ('<blockquote class="ask"><span class="pt">Behind the items</span> (jhan\'s rule of 2026-12-02): a problem that shows on one system only needs a proved '
                'difference between the two systems.</blockquote>')
    else:
        sub2 = '<blockquote class="ask"><span class="pt">Behind the items.</span> %s</blockquote>' % G.esc(sub2_full)
    F["sub2"] = sub2_full
    h3_ = ("Finding 2. Why only on the AMD CPU: answered in part, and a proved difference is not covered. While other cores copy with non-temporal stores, the Intel machine "
           "loses {p8_i_cpnt_rng} for each visit and the AMD machine {p8_a_cpnt_rng}. Not answered: whether both are one effect, and why the AMD loss is larger")
    h2_ = ("Finding 2. Why only on the AMD CPU: answered in part. Same copy instructions: the Intel machine loses {p8_i_cpnt_rng} for each visit, the AMD machine "
           "{p8_a_cpnt_rng}. Not answered: whether both are one effect, and why the AMD loss is larger")
    h = h2_ if FIT8["f2_h_two"] else h3_
    top = E.get("scan_top") or {}
    chosen = ("it gives the highest value of the scans on both machines" if all(top.get(n, (None,))[0] == 2560 for n in ("intel_C", "amd_R", "amd_C")) else
              "it gives the highest value in two of the three scans under load (not in the AMD scan under threads that copy with non-temporal stores: highest at {p8_top_amd_C})" if all(top.get(n, (None,))[0] == 2560 for n in ("intel_C", "amd_R")) else "it gives a high value in the scans")
    if not E.get("i11_all_lose"):
        G.warn("Finding 2, bullet 2 says that all Intel lab threads lose under the copy with ordinary stores. The thread values of run 11 do not all show it.")
    # bullet 1: the form with the thread counts (main session) and the tested form. Part 2 prints both pieces.
    b1_a = "The two values of the heading come from the same copy instructions on both machines (non-temporal stores"
    b1_cnt = b1_a + " set in a lab copy of the program, {p9_cpnt_starts} starts each), with {c_i10_str} copy threads on the Intel machine and {c_a15_str} on the AMD machine."
    b1_fb = b1_a + ", set in a lab copy of the program, {p9_cpnt_starts} starts each)."
    b1_mid = " The AMD loss is {c_x_cpnt} the Intel loss. W stands at 2,560 against 1,088 in all values under the copy loads."
    b1_max = " The largest Intel mean of all runs is {q_i_max_us} (rep movsb, an earlier lab copy, {c_ie_n} starts)."
    b1 = b1_cnt + b1_mid if FIT8["f2_b1_counts"] else b1_fb + b1_mid + b1_max
    # bullet 2: the form with every start and every thread (main session) and the tested form
    b2_a = "Limit: under the two other copy codes (copy with ordinary stores, copy with rep movsb) the AMD value is "
    b2_ex = b2_a + ("{p9_oth_rng} as a mean of {c_a15_lab} lab threads in {p9_oth_n} starts. {p9_thr_always_n} threads have the loss in every start ({p9_thr_always_rng}), "
                    "{p9_thr_some_n} more have it in part or in full in {p9_thr_some_starts} starts, and {p9_thr_never_n} stay inside {p9_thr_never_us}.")
    b2_fb = b2_a + ("{p8_a_other_rng} as a mean of {c_a15_lab} lab threads. {c_a15_carry} of these threads have the whole loss ({q_a16_g1_us} in the test of Figure 2), and "
                    "the others lose nothing.")
    b2_i = " With the query row source where malloc puts it, all {p8_i11_thr_n} Intel lab threads lose under the copy with ordinary stores ({p8_i11_thr_rng})."
    b2 = (b2_ex if FIT8["f2_b2_exact"] else b2_fb) + ("" if FIT8["f2_b2_no_intel"] else b2_i)
    b3_a = "The Intel effect depends on the place of a second array, the query row source (4 KiB, Figure 2)."
    b3_mid = (" With the source at {q_i_hi_span} the effect is {q_i_hi_us}. At {q_i_zero_span} it lies inside {q_i_zero_us} and changes its sign. The AMD delay is "
              "{q_a_scan_us} at all {q_places_n} places.")
    b3_z = " Two AMD starts at one place differ by up to {q_a_rep_max}, so an influence as small as the Intel one would not show."
    b4_a = "A prefetch request 8 rows ahead removes {q_i_pf_cut_lo} or more of the Intel effect (not tried "
    b4_b = "non-temporal stores) and {p9_a_cut_copy} of the AMD delay under the copy loads, as shares of the loss in time"
    b4_note = b4_a + "under the copy with " + b4_b + " ({ld_pf_cut} under reading threads, Figure 1)."
    b4 = b4_note if FIT8["f2_b4_note"] else b4_a + "with " + b4_b + "."
    # The words "not tried" are bound to the step lists: no Intel step with the request may have the copy code with non-temporal stores (stream mode cpnt).
    # The memcpy steps of the Intel machine ran rep movsb (instruction sample of the control runs).
    ipf9 = [s for k, v in (D.get("l3") or {}).items() if k.startswith("i") and isinstance(v, dict) for s in v.get("steps", []) if "prefetch" in s["label"]]
    if not ipf9 or any(s.get("mode") == "cpnt" for s in ipf9):
        G.warn("Finding 2, bullet 4 says that no Intel step ran the prefetch request under the copy with non-temporal stores. The step lists of the Intel runs "
               "do not show that (%d steps with the request)." % len(ipf9))
    b5_full = ("Not answered. (a) Whether the two are one effect. For it: the sign, the part of the visit that grows (prepare step and row loop), and the cut by the "
               "prefetch request. Against it: some places of the second array take the Intel effect away, and no place takes the AMD delay away. (b) What makes the AMD "
               "loss larger. Not tested: the memory read time under this load on andoria-07, and the hardware prefetchers. (c) Why the place of the second array matters "
               "on the Intel CPU.")
    b5 = ("For and against one effect, and what is not tested: [[P2:7|The place effect on the Intel CPU]]." if FIT8["f2_b5_pointer"] else
          b5_full + " Every point with its values: [[P2:7|The place effect on the Intel CPU]].")
    b6 = ("Limits. One machine of each CPU type. The pair W at 2,560 against 1,088 was chosen after the results: " + chosen + ", and it moves W to another memory page as "
          "well as to another offset. Under reading threads the Intel machine shows {p8_il_rng} (control {il_heavy_ctl}), but they slow its visit {p8_il_m1}, against "
          "{c_a11_read6_m1} on the AMD machine. The loads are not equal.")
    F["f2"] = [b1_cnt + b1_mid + b1_max, b2_ex + b2_i, b3_a + b3_mid + b3_z, b4_note, b5_full, b6]
    b = [b1, b2, b3_a + ("" if FIT8["f2_b3_short"] else b3_mid) + b3_z, b4, b5, b6]
    chart = chart_qsrc(G, D)
    take = ("Only the Intel curve crosses zero. At those places the AMD machine still loses {q_a_at_zero} while other cores copy with non-temporal stores, and "
            "{p8_q_a_cploop_zero} as a mean while they copy with ordinary stores (one of those places measured: {p8_q_a_cploop_zero_at}).")
    drawn = E.get("fig2_cploop_drawn")
    cap_a = "Figure 2. Mean of the lab threads" + ("" if FIT8["f2_cap_short"] else ", W at 2,560 against 1,088") + "."
    cap_b = (" Intel: {c_i10_lab} lab and {c_i10_str} copy threads. AMD: {c_a15_lab} lab and {c_a15_str} copy threads. Open circles: second starts. Squares: rep movsb. ")
    cap_c = (("" if FIT8["f2_cap_short"] else "Diamonds: the AMD mean under the copy with ordinary stores. ") if drawn else
             "Under the copy with ordinary stores the AMD mean is {p8_q_a_cploop_rng} at {p8_q_a_cploop_n} places (not drawn), and {p8_a16_carry} of the {p8_a16_lab} lab "
             "threads carry it. ")
    cap_d = ("Shaded: the Intel effect lies inside {q_i_zero_us} and changes its sign. The largest value of this scan is {p8_q_i_scan_max} ({p8_q_i_movsb_max} under rep "
             "movsb). Values: [[P2:7|Place of the query row source]]" + ref(13) + ".")
    cap_d1 = cap_d.replace(" The largest value of this scan is {p8_q_i_scan_max} ({p8_q_i_movsb_max} under rep movsb).", "") if FIT8.get("f2_cap_max") else cap_d
    assert not FIT8.get("f2_cap_max") or cap_d1 != cap_d
    F["cap2"] = ("Figure 2 of part 1. Mean of the lab threads, W at 2,560 against 1,088." + cap_b +
                 ("Diamonds: the AMD mean under the copy with ordinary stores. " if drawn else cap_c) + cap_d.split(" Values:")[0])
    fig = G.figure(chart, f1(take), f1(cap_a + cap_b + cap_c + cap_d1), inline=True)
    k2 = FIT8["f2_beside"]
    out.append('<section class="item%s">%s<h2>%s</h2><div class="split s2">%s%s</div>%s</section>' % (
        " pagebreak" if FIT8["break_before"] == "f2" else "", sub2, f1(h), fig, li(f1(x) for x in b[:k2]), li(f1(x) for x in b[k2:])))

    # ---- finding 3 -----------------------------------------------------------------------------------------------------
    quote4 = ask_cut("Item 4.", ["If not done yet, we need to run perf and target the code reading the K row.", "I lean to TLB miss is the primary culprit."])
    h = ("Finding 3. The AMD captures show K rows that arrive late from memory, and no extra TLB misses: in the " + ("long C program" if FIT8["long_c_h3"] else "C program") + " a K-row read waits {i6_wait_slow} at the slow "
         "place against {i6_wait_fast}, and {i6_tlb_n} of {i6_k_n} K-row samples missed the TLB" + G.load_text("part11").head3(D.get("p11") or {}))
    b1_a = "You expected a TLB miss. The captures show no extra TLB misses at the reads of the K rows. In tron "
    b1_z = ("{kc_a_slow_tlb} of the samples missed the first-level TLB at the slow offset ({p9_kc_slow_off}), against {kc_a_fast_tlb} at the fast offset ({p9_kc_fast_off})" +
            ref(12) + ". A small difference exists at the stores that fill the score array ({kc_a_t2} of their samples). Not measured: the instruction TLB.")
    b2 = ("More K-row reads miss the first-level cache at the slow place. tron: {p8_kc_slow1} against {p8_kc_fast1} of the sampled K-row reads. " +
          {"kvhello": "Long C program kvhello", "short": "Long C program"}.get(FIT8["long_c_b2"], "C program") + ": {i6_miss1_slow} "
          "against {i6_miss1_fast}, and no difference without the reading threads ({i6n_miss1_slow} against {i6n_miss1_fast}).")
    b3 = ("With the delay the hardware prefetcher sends fewer requests to memory: {p8_req_slow} for each 1,000 stores at the slow place against {p8_req_fast} at the fast "
          "place, under reading threads. This is an association, not a cause ([[P2:6|Four load states]]).")
    f3i = G.load_text("part11").finding3(D.get("p11") or {})
    b4_a = (f3i + " ") if f3i else ("Intel CPU: no capture yet. The counter access is closed on delphi-3b35 (first open point). " if not T["kci"] else
                                    "Intel CPU: the capture is done. ")
    b4_z = "Charts of the captures: [[P2:6]]."
    F["f3"] = [b1_a + b1_z, b2, b3, b4_a + b4_z]
    if FIT8["f3_lean"]:
        b1_l = ("TLB at the K-row reads: in tron {kc_a_slow_tlb} of the samples missed the first-level TLB at offset {p9_kc_slow_off} (slow), against {kc_a_fast_tlb} at "
                "{p9_kc_fast_off} (fast)" + ref(12) + ". At the stores that fill the score array: {kc_a_t2}. Not measured: the instruction TLB.")
        ch3 = b4_z.replace("Charts of the captures:", "Charts:")
        if f3i:      # the capture on the Intel CPU has its own bullet, so nothing of it is left out
            E["cut_words"]["f3_lean"] = ("finding 3: the first two sentences of bullet 1 (the heading says them), and shorter words in its other sentences "
                                         "(\"offset 512 (slow)\", and \"At the stores that fill the score array:\" in place of \"A small difference exists at the stores that fill the score "
                                         "array\", without the words \"of their samples\")")
        # with a bullet of the Intel capture, the pointer of the finding to part 2 ends that bullet (it is the last one)
        b = ([b1_l, b2, f3i + " " + G.load_text("part11").pointer3(D.get("p11") or {}), b3 if FIT8["f3_requests"] else None] if f3i else
             [b1_l, b2 + " " + ch3, f3i, b3 if FIT8["f3_requests"] else None])
    else:
        b = [b1_a + b1_z, b2, b3 if FIT8["f3_requests"] else None, b4_a + b4_z]
    out.append('<section class="item%s">%s<h2>%s</h2>%s</section>' % (" pagebreak" if FIT8["break_before"] == "f3" else "", quote4, f1(h), li(f1(x) for x in b if x)))

    # ---- finding 4 -----------------------------------------------------------------------------------------------------
    q1 = ask_cut("Item 1.", ["please measure this prefetch fix on Intel."], lead=True, tail=True)
    q3 = G.ask_html("Item 3.", T["items"]["item3"], [T["KEEP3"][0], T["KEEP3"][2]])
    q13 = q1.replace("</blockquote>", " ") + q3.replace('<blockquote class="ask">', "")
    lim = {"layer": "{t_layer}", "rate": "{t_rate}"}
    charts4 = "Charts of every comparison: [[P2:3]] and [[S:5]]."
    if st1 in ("noloss", "loss", "open") and st3 in ("same", "other"):
        h_fix = ("Finding 4. Intel CPU: the proposed prefetch fix changes the layer time by {p8_fq_layer_rng} and the decode rate by {p8_fq_rate_rng}, where a loss counts "
                 "from {t_layer} and from {t_rate}.")
        h = (h_fix + " With AMX on, the slow offset differs from the fast offset by {p8_fq2_T_layer_mean} and {p8_fq2_X_layer_mean} in the layer time "
             "(4 and 16 users), for the arrays that the test moved")
        b1_a = "Item 1: fix build against base build in {p9_fq_cases} cases, {fq_pairs} pairs of runs each" + ref(2) + "."
        b1_v = (" Layer time: {fq_T_on_layer_mean} and {fq_X_on_layer_mean} with AMX on (4 and 16 users), {fq_T_off_layer_mean} and {fq_X_off_layer_mean} with AMX off. "
                "Decode rate: {fq_T_on_rate_mean}, {fq_X_on_rate_mean}, {fq_T_off_rate_mean} and {fq_X_off_rate_mean}.")
        if st1 == "open":
            b1_w = " {fq_noloss_n} of the {fq_cmp_n} comparisons show no loss of the size that counts. " + " ".join(
                ("{fq_open_n} is undecided: " if (i == 0 and one) else "Undecided: ") + "the interval of the {fq_%s_%s_mean} (%s) reaches from {p8_fq_%s_%s_iv}, past %s." % (
                    k_, q_, cond[k_], k_, q_, lim[q_]) for i, (k_, q_) in enumerate(opens))
            b1_l = " " + " ".join("Undecided: the %s with %s ({fq_%s_%s_mean}). Its interval reaches from {p8_fq_%s_%s_iv}, past %s." % (
                qn[q_], cond[k_].replace(", ", " and "), k_, q_, k_, q_, lim[q_]) for k_, q_ in opens)
        elif st1 == "noloss":
            b1_w = b1_l = " All {fq_cmp_n} comparisons show no loss of the size that counts."
        else:
            b1_w = b1_l = " One comparison or more shows a loss by the rule ([[P2:3]])."
        con = T["con2"]
        rate_words = {(c, n): (v.get("rate") or {}).get("word") for c, n, v in con if n == "A0-B0"}
        und3 = all(w == "open" for w in rate_words.values()) and bool(rate_words)
        b3_a = "Item 3: AMX on, slow offset against fast offset, {fq_rounds} rounds, 4 and 16 users."
        b3_v = (" Layer time: no difference of the size that counts." if st3 == "same" else
                " Layer time: the two comparisons do not both show \"no difference of the size that counts\".")
        b3_l = " Layer time: {fq2_T_A0_B0_layer} with 4 users and {fq2_X_A0_B0_layer} with 16."
        b3_z = " Decode rate: {p8_fq2_T_rate_mean} and {p8_fq2_X_rate_mean}" + (", undecided (the intervals reach to {p8_fq2_T_rate_lo} and {p8_fq2_X_rate_lo})." if und3 else
                                                                               " (intervals {fq2_T_A0_B0_rate} and {fq2_X_A0_B0_rate}).")
        b2 = "Limits of item 1: the build holds the draft of the fix. Its corrected form is not built and not measured. tron's timers were on in every run."
        b4 = ("Limit of item 3: the test moved the arrays of the loop that handles about {amx_loop_share} of the key tokens with AMX on. It did not move the arrays of the AMX "
              "code path, so this result does not cover them. That run is not done ([[P2:11]]).")
        F["f4"] = [b1_a + b1_v + b1_w, b2, b3_a + b3_l + b3_z, b4 + " " + charts4]
        if FIT8["f4_lean"]:
            # one bullet for the limits of both items: the same sentences, one line less
            b = [b1_a + b1_l + " " + charts4, b3_a + b3_v + b3_z,
                 "Limits. Item 1: " + b2.split(": ", 1)[1] + " Item 3: " + b4.split(": ", 1)[1]]
        else:
            b = list(F["f4"])
        f4x = P10.finding4(E10)
        if f4x:
            # the second test of item 3 is complete: its heading sentence, its bullet and its limit take the place of the old limit of item 3
            h = h_fix + " " + f4x["head"]
            b3_1 = "Item 3, test 1: an array of the dot-product loop, slow offset against fast offset, {fq_rounds} rounds, 4 and 16 users."
            lim3 = "Limit of item 3: " + f4x["limit"]
            F["f4"] = [b1_a + b1_v + b1_w, b2, b3_1 + b3_l + b3_z, f4x["bullet"] + " " + lim3 + " " + charts4]
            if FIT8["f4_lean"]:
                # Test 1 moved an array of the code that handles about 3.7 % of the key tokens, so part 1 keeps its two words and part 2 its values.
                t1 = ("Item 3, test 1, an array of the dot-product loop: layer time no difference of the size that counts, decode rate undecided."
                      if FIT8.get("f4_test1_line") and st3 == "same" and und3 else b3_1 + b3_v + b3_z)
                if not (FIT8.get("f4_test2_lean") and f4x.get("lean")) and "f4_test2_lean" in E["cut2"]:
                    E["cut2"].remove("f4_test2_lean")      # the lean form is not in use: nothing of it is cut
                # the slow starts of test 2 have their own bullet (empty without a result of their count)
                b = [x for x in (b1_a + b1_l + " " + charts4, t1, (f4x.get("lean") if FIT8.get("f4_test2_lean") else None) or f4x[FIT8.get("f4_test2", "short")],
                                 f4x.get("slow"),
                                 "Limits. Item 1: " + b2.split(": ", 1)[1] + " Item 3: " + (lambda s: s[0].upper() + s[1:])(
                                     f4x["limit_lean"] if FIT8.get("f4_limit_lean") else f4x["limit"])) if x]
            else:
                b = list(F["f4"])
    else:
        h = "Finding 4. Intel CPU: the runs of the prefetch fix and of AMX on are not complete"
        b = ["The queue is not complete or gave no valid result ({fq_runs_done} of {fq_runs_total} runs). Its state: [[P2:3]]."]
        F["f4"] = list(b)
    out.append('<section class="item%s">%s<h2>%s</h2>%s</section>' % (" pagebreak" if FIT8["break_before"] == "f4" else "", q13, f1(h), li(f1(x) for x in b)))

    # ---- wrong predictions ---------------------------------------------------------------------------------------------
    nw = lambda n: WORD.get(n, str(n))
    wp = (nw(T["n_fail"]).capitalize() + " predictions of the last " + T.get("n_tests", "three") + " tests failed, and " + str(T["n_withdrawn"]) + " statements of earlier versions are withdrawn. "
          "[[P2C:9]] gives each with its reason.")
    F["wrong_line"] = wp
    if FIT8.get("wrong_short"):
        # the two counts carry their scope: the first covers the last tests only, the second is the count of one list of section 9
        wp = "Last {p9_tests} tests: {p9_fail} predictions failed. [[SC:9]] lists {p9_withdrawn} withdrawn statements."
    F["t9"] = {"n_listed": T.get("n_listed"), "not_failed": T.get("not_failed") or []}
    wp_ex = (" One example of each. Predicted: the Intel effect grows with one extra 4 KiB array. Measured: it vanished. Withdrawn: \"8 to 31 times smaller\", a prefetch "
             "request that \"removes it on both CPUs\", and \"the same kind of delay\".")
    F["wrong"] = wp_ex.strip()
    out.append('<section class="item runin"><h2>Wrong predictions and withdrawn statements</h2><p>%s</p></section>' % f1(wp + (wp_ex if FIT8["wrong_examples"] else "")))

    # ---- open points -----------------------------------------------------------------------------------------------------
    o1 = ("Run <code>{sysctl}</code> on delphi-3b35 for the capture on the Intel CPU, and set it back to {paranoid_after} after it. The setting holds for the whole machine, "
          "and another account uses the machine.")
    if P11.row4(E11):
        o1 = ("Close the CPU counters of delphi-3b35 for all accounts again (<code>kernel.perf_event_paranoid</code> = {paranoid_after}) when no more capture is "
              "wanted.")
        if (E11.get("limit") or {}).get("after"):
            o1 = "As root, when no more capture is wanted: set two kernel values of delphi-3b35 back (counter access, sample-rate limit)."
    o2_a = "Say whether the C program may run on a second AMD machine (andoria-11). It would show whether the size of the AMD loss belongs to andoria-07"
    o2_z = ", which reads {mb07_both} of memory for each socket where andoria-11 reads {mb11_both}."
    o3 = "Name a machine with root on an AMD CPU for the test of the hardware prefetchers, or say that this test is not wanted."
    o4_a = "Say whether a test may use all 72 cores of the Intel socket (another account uses cores of it). It concerns reading threads and threads that only write with ordinary stores"
    o4_z = (": there our 48 cores slow the Intel visit {p8_il_m1} and {c_i_fill_m1}, against {c_a11_read6_m1} and {c_a11_fill3_m1} in the AMD states. Under the copy loads "
            "the Intel visit slows {p8_m1_i_all} from our 48 cores, and the AMD visit {p8_m1_a_all}.")
    o5_items = ["the machine rule for andoria-07", "the run that moves the arrays of the AMX code path", "the build of the corrected fix", "the files left on the test machines",
                "the republishing of the old page"]
    if P10.verdicts(E10):
        o5_items.remove("the run that moves the arrays of the AMX code path")      # done: the second test of item 3
    o5 = "Decide ([[P2:11]]): " + ", ".join(o5_items) + "."
    o5_short = "Decide the %s points of [[P2:11]]." % WORD.get(len(o5_items), str(len(o5_items)))
    E["open4"] = o4_a + o4_z
    E["open6"] = ("Next tests that need no input (not started, [[P2:11]]): W at several places of the second array on the Intel CPU (est. {p8_next_min}), the memory "
                  "read time under the copy loads, and the cache group with the delay under the copy with ordinary stores (AMD).")
    F["open"] = [o1, o2_a + o2_z, o3, E["open4"], o5, E["open6"]]
    lean = FIT8["open_lean"]
    nums = lambda n_: [float(x) for x in re.findall(r"\d+\.\d+|\d+", str(N.get(n_) or ""))]
    less = (nums("p8_il_m1") and nums("c_a11_read6_m1") and nums("c_i_fill_m1") and nums("c_a11_fill3_m1") and
            max(nums("p8_il_m1")) < min(nums("c_a11_read6_m1")) and max(nums("c_i_fill_m1")) < min(nums("c_a11_fill3_m1")))
    if lean and not less:
        G.warn("Open point 4 says that reading threads and threads that only write slow the Intel visit less than the AMD visit. The stored values do not show it.")
    o5_p1 = o5_short if FIT8["open5_short"] else o5
    b = [o1, "Say whether the C program may run on a second AMD machine (andoria-11): does the size of the loss belong to andoria-07?" if lean else o2_a + o2_z, o3,
         ("Say whether a test may use all 72 cores of the Intel socket (another account uses cores of it)." if lean and FIT8.get("open4_line") else
          o4_a + (": on our 48 cores they slow the Intel visit less than they slow the AMD visit." if lean else o4_z)), o5_p1, E["open6"] if FIT8["next_tests"] else None]
    pts = [x for x in b if x]
    if pts.index(o5_p1) + 1 != n_old or pts.index(o1) + 1 != n_ctr:
        G.warn("Answer rows 2 and 4 name open points by their number. The list of the open points has another order.")
    head_o = "Open points and what waits for jhan" + (" (reasons and numbers of each point: [[P2:11]])" if lean else "")
    out.append('<section class="item waits"><h2>%s</h2><ol>%s</ol></section>' % (f1(head_o), "".join("<li>%s</li>" % f1(x) for x in pts)))
    return [nb(x) for x in out]


def nb(html):
    """Keeps a number and its unit on one line of part 1. The words do not change."""
    one = lambda seg: re.sub(r"([+\-\u2212]?\d[\d,.]*) (%|us\b|ns\b)", r'<span class="nb">\1 \2</span>', seg)
    parts = re.split(r"(<svg.*?</svg>|<[^>]+>)", html, flags=re.S)
    return "".join(p if p.startswith("<") else one(p) for p in parts)


# ---- the last pass over the page ------------------------------------------------------------------------------------------
def finish(parts, G):
    """Numbers and ids for the sections and subsections of part 2, the links of the pointers, and the figure numbers in
    page order. parts[0] is part 1, the other parts are part 2."""
    p1, p2 = parts[0], "\n".join(parts[1:])
    heads, state = [], {"sec": None, "k": 0}

    def head(m):
        tag, body = m.group(1), m.group(2)
        plain = re.sub(r"<[^>]+>", "", body)
        if tag == "h2":
            n = re.match(r"(\d+)\. ", plain)
            if not n:
                state["sec"] = None
                return m.group(0)
            state["sec"], state["k"] = int(n.group(1)), 0
            heads.append((state["sec"], 0, plain[n.end():]))
            return '<h2 id="s%d">%s</h2>' % (state["sec"], body)
        if state["sec"] is None:
            return m.group(0)
        state["k"] += 1
        heads.append((state["sec"], state["k"], plain))
        return '<h3 id="s%d-%d">%d.%d %s</h3>' % (state["sec"], state["k"], state["sec"], state["k"], body)

    p2 = re.sub(r"<(h2|h3)>(.*?)</\1>", head, p2, flags=re.S)

    def link(m):
        kind, sec, title = m.group(1), int(m.group(2)), m.group(3)
        if title:
            hit_ = next((h for h in heads if h[0] == sec and h[1] and h[2].startswith(title)), None)
            if not hit_:
                G.warn("A pointer names the subsection \"%s\" of section %d, and part 2 has no such heading." % (title, sec))
                return "part 2, section %d (%s)" % (sec, G.esc(title))
            if kind in ("SN", "SNC"):
                # a pointer inside part 2: the number of the subsection alone, with its title in the tip of the link
                return '<a href="#s%d-%d" title="%d.%d %s">%s %d.%d</a>' % (sec, hit_[1], sec, hit_[1], G.esc(html.unescape(hit_[2])),
                                                                          "Section" if kind == "SNC" else "section", sec, hit_[1])
            return '<a href="#s%d-%d">part 2, %d.%d %s</a>' % (sec, hit_[1], sec, hit_[1], G.esc(title))
        top = next((h for h in heads if h[0] == sec and h[1] == 0), None)
        if not top:
            G.warn("A pointer names section %d, and part 2 has no such heading." % sec)
        words = {"P2": "part 2, section %d", "P2C": "Part 2, section %d", "S": "section %d", "SC": "Section %d", "SN": "section %d", "SNC": "Section %d"}[kind]
        # the title of the section stands in the tip of the link: a visible title costs lines of part 1
        tip = ' title="%d. %s"' % (sec, G.esc(html.unescape(top[2]))) if top else ""
        return '<a href="#s%d"%s>%s</a>' % (sec, tip, words % sec)

    rx = r"\[\[(P2C|P2|SNC|SN|SC|S):(\d+)(?:\|([^\]]+))?\]\]"
    p1, p2 = re.sub(rx, link, p1), re.sub(rx, link, p2)

    # the figure numbers in page order
    both = p1 + "\n<!--part2-->\n" + p2
    order = [int(n) for n in re.findall(r"<figcaption>(?:<span class=\"take\">.*?</span> )?Figure (\d+)\.", both, re.S)]
    new = {old: i + 1 for i, old in enumerate(order)}
    if len(new) != len(order):
        G.warn("Two figures carry one number. The figure numbers were not put in page order.")
    elif any(a != b for a, b in new.items()):
        def renum(seg, quoted):
            def one(m):
                old = int(m.group(1))
                if old not in new:
                    return m.group(0)
                if quoted:
                    return m.group(0) if new[old] == old else "%s [now Figure %d]" % (m.group(0), new[old])
                return "Figure %d" % new[old]
            def two(m):
                a, b = int(m.group(1)), int(m.group(2))
                if a not in new or b not in new or (new[a] == a and new[b] == b):
                    return m.group(0)
                now = "Figures %d and %d" % (new[a], new[b])
                return "%s [now %s]" % (m.group(0), now) if quoted else now
            seg = re.sub(r"Figures (\d+) and (\d+)\b", two, seg)
            return re.sub(r"Figure (\d+)\b", one, seg)
        pieces = re.split(r"(<q>.*?</q>)", both, flags=re.S)
        both = "".join(renum(x, x.startswith("<q>")) for x in pieces)
    p1, p2 = both.split("\n<!--part2-->\n")
    return [p1, p2], heads, new


# ---- part 2 after the final check ------------------------------------------------------------------------------------
# A long record row is one paragraph. The page cuts it before the labels that the row itself has: numbered points,
# the names of the predictions, labels in capital letters, and a few labels with a colon. The words stay as they are.
LABEL_RX = re.compile(
    r"(?<=[.!?:;] )(?="
    r"\(\d+\) "
    r"|P[vwa] (?:\(|HOLDS|FAILS)"
    r"|X\d(?::| HOLDS| FAILS)"
    r"|Q\d (?:\(|held|failed|FAILED|HOLDS|FAILS)"
    r"|(?:[A-Z]{2,} )*[A-Z]{4,}\b(?![a-z_=])"
    r"|(?:Files|State|Runs|Scripts|Machine facts|Machine before|Start checks|Control of the method|Desk check|Checks at the desk|Reading rule|After the run|"
    r"Look before|Look after|Why|Meaning|Correct reading)\b[^.:]{0,24}: "
    r")")


def split_row(t):
    t = " ".join((t or "").split())
    out = []
    for p in LABEL_RX.split(t):
        p = p.strip()
        if not p:
            continue
        if out and len(out[-1]) < 40:
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def rowq(G, t):
    """A record text as a list of quotes, one for each labelled piece."""
    pieces = split_row(t)
    if " ".join(pieces) != " ".join((t or "").split()):
        G.warn("A record row lost words when it was cut at its labels.")
    return '<ul class="rowq">%s</ul>' % "".join("<li><q>%s</q></li>" % G.md_inline(p) for p in pieces)


def outcome(rows, G, title, rx_hold, rx_fail):
    t = G.row_part(rows, title, None, None) or ""
    if re.search(rx_fail, t):
        return "failed"
    if re.search(rx_hold, t):
        return "held"
    return "no outcome word found in the record"


T_WD, T_WA, T_WI = "Design: test of the cache-ways hypothesis", "Result of the cache-ways test on the AMD machine", "Result of the cache-ways test on the Intel machine"
T_CA, T_CI = "Result of the control of the copy load, AMD", "Result of the control of the copy load, Intel"
RX_PV = (r"validity rule holds", r"validity rule (?:fails|does not hold)")


def ways_outcomes(rows, G):
    return {"pv_a": outcome(rows, G, T_WA, *RX_PV), "pv_i": outcome(rows, G, T_WI, *RX_PV),
            "pw": outcome(rows, G, T_WI, r"\(Pw\) HOLDS", r"\(Pw\) FAILS"), "pa": outcome(rows, G, T_WA, r"Pa HOLDS", r"Pa FAILS")}


def copy_outcomes(rows, G):
    return {"x1": outcome(rows, G, T_CA, r"X1 HOLDS", r"X1 FAILS"), "x2": outcome(rows, G, T_CI, r"X2 HOLDS", r"X2 FAILS"),
            "x3": outcome(rows, G, T_CA, r"X3 HOLDS", r"X3 FAILS"), "x4": outcome(rows, G, T_CI, r"X4 HOLDS", r"X4 FAILS")}


def pred_ways(G, f2, rows):
    """The three predictions of the cache-ways test: plain words, measured values, outcome."""
    o = ways_outcomes(rows, G)
    pv = ("held on both machines" if o["pv_a"] == o["pv_i"] == "held" else "AMD machine: %s. Intel machine: %s" % (o["pv_a"], o["pv_i"]))
    body = [
        ["Pv, both machines: is the new lab copy a valid probe?",
         f2("The lab copy kvmini4.load4 with no extra array gives the pair value of the lab copy before it (kvmini4.load3) in the same block. Ranges written before "
            "the runs: {c_pv_rule_i} on the Intel machine and {c_pv_rule_a} on the AMD machine. The test is void when the new value is below half of the old one."),
         f2("Intel machine: {c_i9_p0_2} at the start and at the end, against {p8_i9_l3} of kvmini4.load3. AMD machine: {c_a14_p0_2}, against {p8_a14_l3}. The written "
            "ranges hold {p8_pv_in_i} Intel values and {p8_pv_in_a} AMD values."), pv + " (the rule of the half)"],
        ["Pw, Intel machine: the test of the hypothesis",
         f2("With 4 extra arrays the largest value of the scan over the offsets of W is at least {p8_pw_min}, and the value with W at 2,560 grows with 1, 2, 3 and 4 "
            "extra arrays. A largest value below {p8_pw_no} does not support the hypothesis."),
         f2("With one extra array the pair value with W at 2,560 is {c_i9_p1}. With 4 extra arrays the scan gives {p8_i9_scan4_rng} over {p8_i9_scan4_n} offsets."), o["pw"]],
        ["Pa, AMD machine",
         f2("With 2 extra arrays the visit with W at 1,088 is at least {p8_pa_min} the visit without extra arrays."),
         f2("{p8_a14_v2} with 2 extra arrays."), o["pa"]]]
    return G.table(["Prediction", "In plain words", "Measured", "Outcome"], body, num_from=99)


def pred_copy(G, f2, rows, E):
    """The five expectations of the control of the copy load: plain words, measured values, outcome."""
    o = copy_outcomes(rows, G)
    loop = ("The sampler read the {p8_ip_amd_thr} copy threads {p8_ip_amd_n} times, and all readings lie in one loop of the C library with non-temporal stores. "
            if E.get("ip_amd_ok") else "")
    body = [
        ["X1, AMD machine", "The mode copy (a call of memcpy) runs non-temporal stores on this machine. So memcpy and the copy with non-temporal stores give like "
                            "rates and pair values.",
         f2(loop + "Pair values: {c_a_copy_pct} under memcpy and {c_a_cpnt_pct} under the copy with non-temporal stores."), o["x1"]],
        ["X2, Intel machine", "The mode copy runs the instruction rep movsb on this machine. So memcpy and the copy with rep movsb agree.",
         f2("{c_ip_intel} readings of the copy threads lie at an instruction rep movsb of the C library. Pair values: {p8_i10_copy_pct} under memcpy and "
            "{p8_i10_movsb_pct} under rep movsb."), o["x2"]],
        ["X3, AMD machine", f2("The copy with ordinary stores gives the delay as well: above {p8_x3_min} with W at 2,560."),
         f2("{c_a_cploop_pct} as a mean of {c_a15_lab} lab threads. {c_a15_carry} of these threads carry the delay."), o["x3"] + (" for the mean" if o["x3"] == "failed" else "")],
        ["X4, Intel machine", f2("The place effect belongs to rep movsb: {p8_x4_rng} under rep movsb and memcpy, and less than {p8_x4_max} under the copy with ordinary "
                                 "stores and under the copy with non-temporal stores."),
         f2("{c_i10_pct_rng2} under all four copy codes, and {c_i10_two_codes} under the two copies named last."), o["x4"]],
        ["X5, AMD machine under rep movsb", "No expectation was written.",
         f2("{c_a_movsb_pct}. That is near the value under the copy with ordinary stores ({c_a_cploop_pct})."), "no expectation"]]
    return G.table(["Expectation", "In plain words", "Measured", "Outcome"], body, num_from=99)


def pred_qsrc(G, f2, rows):
    """The five expectations of the test of the query row source: plain words, measured values, outcome."""
    ti, ta = G.row_part(rows, "RESULT Intel run11", None, None) or "", G.row_part(rows, "RESULT AMD run16", None, None) or ""
    word = lambda t, n: ("held in part" if re.search(r"Q%d held in part" % n, t) else "held" if re.search(r"Q%d held" % n, t) else
                         "failed" if re.search(r"Q%d (?:failed|FAILED)" % n, t) else "no outcome word found in the record")
    q5 = "Intel machine: %s. AMD machine: %s." % (word(ti, 5), word(ta, 5))
    body = [
        ["Q1, Intel machine",
         f2("With the source of the query rows where malloc puts it, the loss of each of the 12 lab threads follows the place of its source: rank correlation above "
            "{p8_q1_min}."),
         f2("Rank correlation {q_i_rank} in the two starts."), word(ti, 1)],
        ["Q2, Intel machine",
         f2("With the place of the source set, the lab threads agree more closely: the largest thread value is at most {p8_q2_max} the smallest. And the mean moves "
            "with the place: about {p8_q2_exp64} with the source at 64 and about {p8_q2_exp1088} at 1,088."),
         f2("The mean moves: {q_i_at_64} with the source at 64 and {q_i_at_1088} at 1,088. The threads do not agree more closely: the largest thread value is "
            "{q_thr_x_1088} the smallest at 1,088, and {q_thr_x_64} at 64 (first start and repeat). The record row gives a slightly different last value (quoted "
            "below)."), word(ti, 2)],
        ["Q3, Intel machine",
         f2("No place of the source gives a difference above {p8_q3_max} for each visit."),
         f2("The largest mean is {p8_q_i_scan_max} in the scan and {p8_q_i_movsb_max} under the copy with rep movsb."), word(ti, 3)],
        ["Q4, AMD machine",
         f2("Under the copy with non-temporal stores the place of the source changes the mean delay by less than {p8_q4_limit} between the smallest and the largest "
            "of the {q_places_n} places."),
         f2("The first starts at the {q_places_n} places span {q_a_span_x} ({q_a_scan_us} with the repeats). Two starts at one place differ by up to {q_a_rep_x}. "
            "No place takes the delay away. A small influence of the place is not excluded (correction row of the record, quoted below)."),
         word(ta, 4) + (f2(": {q_a_span_x} is not less than the limit {p8_q4_limit}") if word(ta, 4) == "failed" else "")],
        ["Q5, both machines",
         f2("The lab copy kvmini4.load6 with the source where malloc puts it agrees with the lab copy before it (kvmini4.load5) within {p8_q5_se} standard errors of "
            "the pair value."),
         f2("Intel machine: {q_i_malloc_pct} against {q_i_load5_pct} ({p8_q5_i_se} standard errors apart). AMD machine: {q_a_malloc_pct} against {q_a_load5_pct} "
            "({p8_q5_a_se} standard errors apart). Two starts of kvmini4.load5 in run 15 gave {c_a_cpnt_pct}. So the failure on the AMD machine does not show a "
            "difference between the two lab copies."), q5]]
    return G.table(["Expectation", "In plain words", "Measured", "Outcome"], body, num_from=99)


# where part 2 prints each piece that left part 1
WHERE = {"next_tests": "section 11 (open point 6)", "f3_requests": "section 6, under its heading (bullet 3 of finding 3)", "wrong_examples": "section 9 (first point of the list)",
         "f1_b4_full": "section 7, under its heading (bullet 4 of finding 1)", "sub5_short": "section 7, under its heading", "sub2_short": "section 7, finding 2 in full",
         "row4_short": "section 6, under its heading", "row5_short": "section 7, under its heading", "f1_lean": "section 7, under its heading",
         "f2_b3_short": "section 7, finding 2 in full", "f2_b5_pointer": "section 7, finding 2 in full", "f2_cap_short": "section 7, finding 2 in full",
         "f3_lean": "section 6, under its heading", "f4_lean": "sections 3 and 5, under their headings", "open_lean": "section 11",
         "f1_b3_median": "section 7, under its heading (bullet 3 of finding 1), and the subsections on the long program kvhello",
         "f2_b1_max": "section 7, finding 2 in full (bullet 1)", "f2_b4_read": "section 7, finding 2 in full (bullet 4)",
         "f2_b2_intel": "section 7, finding 2 in full (bullet 2)", "open5_list": "section 11 (open point 5)", "wrong_short": "section 9 (its first paragraph and the titles of its two lists)"}


def thread_table(G, f2, E):
    """Part 2, section 7.2: the lab threads of the AMD machine under the two other copy codes, one value for each thread
    and step. The rows and the three classes of threads come from numbers()."""
    rows9, cls = E.get("oth_rows") or [], E.get("oth_cls") or {}
    if not rows9:
        return ""
    cpus = sorted({c for r in rows9 for c, _ in r["thr"]})
    groups = sorted({c // 8 for c in cpus})
    by = lambda g: [c for c in cpus if c // 8 == g]
    name = lambda v: " and ".join(v) if len(v) <= 2 else ", ".join(v[:-1]) + " and " + v[-1]
    head = ["Run", "Step (its label in the read-out)", "Mean of the lab threads, ns"] + ["CPUs %s, ns" % name([str(c) for c in by(g)]) for g in groups]
    body = []
    for r in rows9:
        d = dict(r["thr"])
        body.append([str(r["run"]), G.esc(r["label"]) + (" (sign turned)" if r["swapped"] else ""), "{:+,.1f}".format(r["mean"])] +
                    [" and ".join("{:+,.0f}".format(d[c]) for c in by(g) if c in d) for g in groups])
    cn = lambda k: name([str(c) for c in cls.get(k) or []])
    points = ["The table gives the difference of the visit in ns for the {p9_oth_n} steps of run 15 and run 16 under the copy with ordinary stores (stream mode cploop) or "
              "under rep movsb, with W at 2,560 and at 1,088. A swapped pair counts with its sign turned.",
              "The two lab threads of a column run in one cache group (the CPUs " + name(["%d to %d" % (8 * g, 8 * g + 7) for g in groups]) + ").",
              "Rule: a thread has the loss in a step when its difference is above {p9_thr_rule} of the visit with W at 1,088 of that step.",
              "The threads on the CPUs " + cn("always") + " have the loss in every step ({p9_thr_always_rng}). The threads on the CPUs " + cn("some") +
              " have it in {p9_thr_some_starts} steps ({p9_thr_some_rng}). The threads on the CPUs " + cn("never") + " have it in no step ({p9_thr_never_rng})."]
    return ("<p><b>The lab threads of the AMD machine under the two other copy codes, one value for each thread (bullet 2 above)</b></p>" +
            E["T"]["li"](f2(x) for x in points) + G.table(head, body, num_from=2))


def part2(I, N, D, G, f2, ref, rows):
    """The pieces of part 2 that update 8 adds. Returns {slot: HTML, or a list}."""
    E = D["p8"]
    F, T = E.get("full") or {}, E.get("T") or {}
    li, items = T["li"], T["items"]
    st1, st3, opens, cond, qn = T["st1"], T["st3"], T["opens"], T["cond"], T["qn"]
    esc = G.esc
    X = {}
    lead = lambda s: "<p><b>%s</b></p>" % s

    def ask(n):
        return G.ask_html("Item %d." % n, items["item%d" % n]).replace('class="ask"', 'class="ask p2ask"')

    def ans(n):
        t = (F.get("rows") or {}).get(n)
        return ("<p><b>The answer of part 1 for this item, in full.</b> %s</p>" % f2(t)) if t else ""

    f4 = F.get("f4") or []
    both4 = len(f4) == 4
    X["s3"] = ask(1) + ans(1) + lead("Finding 4 of part 1 in full: the bullets on item 1") + li(f2(x) for x in (f4[:2] if both4 else f4))
    X["s4"] = ask(2)
    con = ("Of the {fq2_n} comparisons in the table of the new runs, {p8_fq2_off_n} compare the slow offset with the fast offset (one with 4 users, one with 16). "
           "Part 1 gives these. The other {p8_fq2_req_n} compare runs with the prefetch request against runs without it at one offset. They are not offset tests.")
    X["s5"] = ask(3) + ans(3) + lead("Finding 4 of part 1 in full: the bullets on item 3") + li([f2(x) for x in (f4[2:] if both4 else [])] + [f2(con)])
    X["s6"] = ask(4) + ans(4) + lead("Finding 3 of part 1 in full") + li(f2(x) for x in F.get("f3") or [])
    X["s7"] = ask(5) + ans(5) + lead("Finding 1 of part 1 in full") + li(f2(x) for x in F.get("f1") or [])
    basis = ("The shares of the fourth bullet are shares of the loss in time: the difference of the visit in ns with the request, against the difference without it in "
             "the same run and under the same load. On this basis the request removes {p8_i_cut_rng1} on the Intel machine ({p8_i_cut_n} steps" +
             (", and a share above 100 % means that the difference changed its sign" if E.get("i_cut_over") else "") + ") and {p8_a_cut_rng1} on the AMD machine: "
             "{p9_a_cut_copy1} under the copy loads with W at 2,560, {p9_a_cut_w64} under memcpy with W at 64, and {p9_a_cut_read1} under reading threads with W at 64. On "
             "the basis of the pair value (percent of the visit) the request removes {p8_i_cut_pct_lo} or more on the Intel machine and {c_pf_cut_rng} on the AMD machine. "
             "With W at 0 under memcpy on the AMD machine the request removes {p8_a_cut_w0} of the loss in time. This value compares a step of run 13 with a scan "
             "step of run 12, so it is an estimate, and the range above does not hold it.")
    top9 = E.get("a_copy_max")
    largest = ("These are the largest means of all copy runs with W at 2,560 against 1,088 (no prefetch request, no extra arrays). Intel machine, runs 7 to 11: {q_i_max_us} under "
               "memcpy, which ran rep movsb there. AMD machine, runs 11 to 16: {p9_a_copy_max} under memcpy, which ran non-temporal stores there (run %d). These two values "
               "come from two copy codes and from two numbers of copy threads. They are not a comparison under one copy load." % top9[0]) if top9 and top9[2] == "copy" else None
    X["s72"] = (lead("Finding 2 of part 1 in full") + "<p>%s</p>" % esc("The question behind the items. " + (F.get("sub2") or "")) + li(f2(x) for x in F.get("f2") or []) +
                "<p>%s</p>" % f2(basis) + ("<p>%s</p>" % f2(largest) if largest else "") + thread_table(G, f2, E) +
                "<p>%s</p>" % f2("The caption of Figure 2 in full. " + (F.get("cap2") or "")) +
                lead("The eight points behind finding 2, with their values"))
    t9 = F.get("t9") or {}
    lead9 = ("Part 1 of this version gives two counts and no example. The first count ({p9_fail}) covers the last {p9_tests} tests only. " + (
        ("The list below has %d items for these tests: {p9_fail} failed%s. " % (
            t9["n_listed"], "".join(", and item %d %s" % (i, w) for i, w in t9.get("not_failed") or [])) if t9.get("n_listed") else "")) +
        "The count does not hold the failed predictions of the earlier tests. The table above and the paragraphs below name those. The second count "
        "({p9_withdrawn}) is the number of withdrawn statements in the list below.")
    ex9 = (" The examples that left part 1: " + F["wrong"]) if F.get("wrong") and "wrong_examples" in E.get("cut", []) else ""
    X["s9"] = [f2(lead9 + ex9)] if FIT8.get("wrong_short") else ([f2("Part 1 of this version gives two counts and no example." + ex9)] if ex9 else [])

    # ---- section 11: the open points of part 1 in full ---------------------------------------------------------------
    slow = ("The slow-down of the visit by each copy load (visit with W at 1,088 under the load, divided by the visit without stream threads). Intel machine, "
            "{c_i10_lab} lab threads and {c_i10_str} copy threads: {p8_m1_i_copy} times under memcpy, {p8_m1_i_cploop} under the copy with ordinary stores, "
            "{p8_m1_i_cpnt} under the copy with non-temporal stores, {p8_m1_i_movsb} under rep movsb (runs 8, 10 and 11). AMD machine, {c_a15_lab} lab threads and "
            "{c_a15_str} copy threads: {p8_m1_a_copy} times under memcpy, {p8_m1_a_cpnt} under the copy with non-temporal stores, {p8_m1_a_cploop} under the copy with "
            "ordinary stores, {p8_m1_a_movsb} under rep movsb (runs 15 and 16). The slow-down does not decide the delay on the AMD machine (reading threads on 4 cache "
            "groups: {p8_a11_read4_m1} and {p8_a11_read4_pct}), so an equal slow-down would not prove an equal state.")
    X["s11"] = (lead("The open points of part 1 in full") + "<ol>%s</ol>" % "".join("<li>%s</li>" % f2(x.replace("[[P2:11]]", "the list below")) for x in F.get("open") or []) +
                "<p>%s</p>" % f2("To point 4. " + slow) + lead("More on each point, and the other decisions"))

    # ---- section 12 ------------------------------------------------------------------------------------------------------
    cuts = [k for k in list(E.get("cut", [])) + list(E.get("cut2", [])) + list(E.get("cut9", []))]
    words = E.get("cut_words") or {}
    s12 = "<p>%s%s</p>" % (esc(E.get("s12_text") or "The text of the main session on the final check was not found."), ref(17))
    s12 += "<p>%s%s</p>" % (esc(E.get("s12_text9") or "The text of the main session on the third check was not found."), ref(17))
    s12 += "<!--later-checks-->"      # report_text.py puts the paragraph on the later checks here, behind the three checks that it names
    if cuts:
        s12 += ("<p>%s</p>%s" % (esc(
            "Part 1 of this version is shorter than the texts that the main session wrote for it. The texts did not fit two printed pages at a body type of 11.5 px. "
            "These pieces left part 1, and part 2 prints each of them:"), li(esc("%s: %s." % (words.get(k, k)[:1].upper() + words.get(k, k)[1:], WHERE.get(k, "part 2"))) for k in cuts)))
    X["s12"] = s12

    # ---- section 1: the checks since 05:11 UTC ---------------------------------------------------------------------------
    ow, oc = ways_outcomes(rows, G), copy_outcomes(rows, G)
    loop = ("Sampler: {p8_ip_amd_n} readings of the {p8_ip_amd_thr} copy threads in the mode copy, all in one loop of the C library with non-temporal stores. "
            if E.get("ip_amd_ok") else "")
    X["checks"] = [
        (T_WA, "5", "Cache-ways test on andoria-07 (run 14, lab copy kvmini4.load4): extra 4 KiB arrays in the first-level data cache of every lab thread, while "
                    "other cores copy with memcpy (non-temporal stores on this machine).",
         "Pair value with W at 2,560 against 1,088: {c_a14_p0} with no extra array, {c_a14_p1} with one, {c_a14_p2} with two, {c_a14_p4} with four. The visit at the "
         "fast place grows {c_a14_v1} with one extra array and {c_a14_v24} with two or four. Prediction Pa " + ow["pa"] + ". Load average before: {a14_load}."),
        (T_WI, "5", "Cache-ways test on delphi-3b35 (run 9): the same lab copy, while other cores copy with memcpy (rep movsb on this machine).",
         "Pair value: {c_i9_p0_2} with no extra array (two starts), {c_i9_p1} with one. The visit grows by {c_i9_v1} with one extra array and by {c_i9_v8} with "
         "eight. Prediction Pw " + ow["pw"] + ". Load average before: {i9_load}."),
        (T_CA, "5", "Control of the copy load on andoria-07 (run 15, lab copy kvmini4.load5): the copy instructions are set in the program, four copy codes, W at "
                    "2,560 against 1,088.",
         "Copy with non-temporal stores: {c_a_cpnt_pct}. Copy with ordinary stores: {c_a_cploop_pct} as a mean of {c_a15_lab} lab threads. The 2 threads of one "
         "cache group show {c_a15_g1}, the 2 of a second group {c_a15_g2}, and the other 4 {c_a15_rest}. rep movsb: {c_a_movsb_pct}. memcpy: {c_a_copy_pct}. " + loop +
         "Expectation X1 " + oc["x1"] + ", X3 " + oc["x3"] + ". Load average before: {a15_load}."),
        (T_CI, "5", "Control of the copy load on delphi-3b35 (run 10): the same lab copy and the same copy codes.",
         "{c_i10_pct_rng2} in {c_i10_n} starts, two for each copy code ({c_i10_us_rng} for each visit). Control: {c_i10_ctl}. Sampler: {c_ip_intel} readings of the "
         "copy threads in the mode copy lie at an instruction rep movsb of the C library. Expectation X2 " + oc["x2"] + ", X4 " + oc["x4"] + ". Load average before: "
         "{i10_load}."),
        ("CORRECTIONS of earlier rows after the check workflow", "4, 5", "The record corrected earlier rows after the check workflow and the control of the copy load.",
         "Section 9 gives the row word for word."),
        ("RESULT Intel run11", "5", "Place of the query row source on delphi-3b35 (run 11, lab copy kvmini4.load6): the source of the query rows set to {q_places_n} "
                                    "places of its 4 KiB page, while other cores copy with ordinary stores.",
         "With the source at {q_i_hi_span} the loss for each visit is {q_i_hi_us}. At {q_i_zero_span} it lies inside {q_i_zero_us} and changes its sign. Largest "
         "value of the scan: {p8_q_i_scan_max}. Load average before: {i11_load}."),
        ("RESULT AMD run16", "5", "Place of the query row source on andoria-07 (run 16): the same places while other cores copy with non-temporal stores, and "
                                  "{p8_q_a_cploop_n} places while they copy with ordinary stores.",
         "Copy with non-temporal stores: {q_a_scan_us} at all {q_places_n} places. Copy with ordinary stores: {p8_q_a_cploop_rng} as a mean, and {p8_a16_carry} of "
         "the {p8_a16_lab} lab threads carry it. Load average before: {a16_load}."),
        ("CORRECTION of the row 'RESULT AMD run16'", "5", "The record corrected point (3) of the row of run 16.",
         "Section 9 lists the row with its corrected sentence. Section 7 quotes the row in full (place of the query row source, under the table of the cache groups)."),
        ("CORRECTIONS of the two result rows of 06:13", "5", "The record corrected the two rows of run 11 and run 16.", "Section 9 gives the row word for word."),
        ("Final check of the page version of 06:59 UTC", "1 to 5", "A check workflow of the main session read the version of this page of 06:59 UTC.",
         "Section 12 gives the counts. Section 9 gives the corrections of this row word for word."),
    ]

    # ---- notes under two record quotes -------------------------------------------------------------------------------------
    X["note_0616"] = "<p>%s</p>" % f2(
        "A note of this page on point (2) of this row. This page computes {p8_ie_ns_rng} for the six starts (run 9 gave {p8_ie_r9} and run 10 {p8_ie_r10}). The "
        "largest value stays {q_i_max_us}.")
    X["note_run16"] = "<p>%s</p>" % f2(
        "A note of this page on the shares that the prefetch request removes in this row. They are shares of the loss in time (ns for each visit). On this basis this "
        "page computes {p8_a_cut_rng1} for the AMD machine over all its steps with the request, and {c_pf_cut_rng} on the basis of the pair value in percent.")

    # ---- section 9: the row of the final check, word for word -------------------------------------------------------------------
    tf = "Final check of the page version of 06:59 UTC"
    row = G.row_part(rows, tf, None, None)
    if row:
        when = G.row_time(rows, tf) or "time not found"
        X["s9_final"] = ("<h3>Corrections after the final check: the record row of %s UTC, word for word</h3><p>%s</p>%s<p>%s</p>" % (
            esc(when), "The row is one paragraph in the record" + ref(1) + ". This page breaks it at its own labels.", rowq(G, row), f2(
                "Notes of this page on this row. To point (2): on the time basis this page computes {p8_i_cut_rng1} for the Intel machine ({p8_i_cut_n} steps) and "
                "{p8_a_cut_rng1} for the AMD machine. On the pair-value basis it computes {p8_i_cut_pct_lo} or more for the Intel machine and {c_pf_cut_rng} for the AMD "
                "machine. To point (9): this page computes {p8_m1_i_all} for the Intel machine and {p8_m1_a_all} for the AMD machine over the four copy codes "
                "(section 11 gives each code).")))
    else:
        X["s9_final"] = ""

    # ---- Figure 4: the takeaway ------------------------------------------------------------------------------------------------
    if st1 == "open":
        X["fig4_take"] = "No comparison lies on the loss side. " + " ".join(
            "One %s comparison (%s) is undecided: its interval reaches past %s." % (qn[q_], cond[k_], "{t_layer}" if q_ == "layer" else "{t_rate}") for k_, q_ in opens)
    elif st1 == "noloss":
        X["fig4_take"] = "No comparison lies on the loss side, and no interval reaches past its yardstick."
    elif st1 == "loss":
        X["fig4_take"] = "One comparison or more lies on the loss side."
    else:
        X["fig4_take"] = None
    return X
