"""Part 2 of updates 7c and 7d of the report page: the cache-ways test, the control of the copy load, the place of the
query row source, the hypotheses after these tests, the looks of the new runs and the check of this version.
Every number of a table or of a sentence is computed here from the read-outs of the runs (D["l3"]) or filled from the
list of bound numbers (f2). Texts of the record and of the notes of the main session are cut word for word."""
import collections
import re

T_WAYS = "Design: test of the cache-ways hypothesis"
T_WA = "Result of the cache-ways test on the AMD machine"
T_WI = "Result of the cache-ways test on the Intel machine"
T_CPY = "Design of the control of the copy load"
T_CA = "Result of the control of the copy load, AMD"
T_CI = "Result of the control of the copy load, Intel"
T_FIX = "CORRECTIONS of earlier rows after the check workflow"
T_Q = "Design: the place of the query row source"
T_QI = "RESULT Intel run11"
T_QA = "RESULT AMD run16"
T_QC1 = "CORRECTION of the row 'RESULT AMD run16'"
T_QC2 = "CORRECTIONS of the two result rows of 06:13"

MODES = (("cpnt", "copy with non-temporal stores (mode cpnt)"), ("cploop", "copy with ordinary stores (mode cploop)"),
         ("movsb", "copy with rep movsb (mode movsb)"), ("copy", "copy by the C library function memcpy (mode copy)"))

LOOKS_NEW = (("andoria-07", "before the cache-ways test (run 14)", "look_run14"), ("andoria-07", "after the cache-ways test (run 14)", "look_after_run14"),
             ("andoria-07", "before the control of the copy load (run 15)", "look_run15"), ("andoria-07", "after the control of the copy load (run 15)", "look_after_run15"),
             ("andoria-07", "before the test of the query row source (run 16)", "look_run16"), ("andoria-07", "after the test of the query row source (run 16)", "look_after_run16"),
             ("delphi-3b35", "before the cache-ways test (run 9), first check", "cpus_check_m9_no"), ("delphi-3b35", "before the cache-ways test (run 9), second check", "cpus_check_m9"),
             ("delphi-3b35", "after the cache-ways test (run 9)", "look_after_m9"), ("delphi-3b35", "before the control of the copy load (run 10), first check", "cpus_check_m10_no1"),
             ("delphi-3b35", "before the control of the copy load (run 10), second check", "cpus_check_m10_no2"),
             ("delphi-3b35", "before the control of the copy load (run 10), third check", "cpus_check_m10"), ("delphi-3b35", "after the control of the copy load (run 10)", "look_after_m10"),
             ("delphi-3b35", "after the test of the query row source (run 11)", "look_after_m11"))

KINDS = (("steps with the prefetch request in software", r"prefetch request"), ("pair swapped (W at 1,088 against 2,560)", r"pair swapped"),
         ("control: W at 1,088 on both sides", r"control W 1088 against 1088"), ("no stream threads, place of the source set", r"no stream threads, qsrc at"),
         ("reference steps: no stream threads, or one stream thread alone", r"lab threads, no stream threads|ONE stream thread"),
         ("link steps: the earlier build kvmini4.load5, and kvmini4.load6 with the source where malloc puts it", r"^Q: load5 |^Q: (cploop 72|cpnt 4 groups), qsrc where malloc"),
         ("scan of the places of the source, first starts and repeats", r"^Q: (cploop 72|cpnt 4 groups), qsrc at \d+, W 2560 against 1088(, repeat)?$"),
         ("second stream mode (copy with rep movsb on the Intel machine, copy with ordinary stores on the AMD machine)", r"^Q: (movsb 72|cploop 4 groups), qsrc"))


def rank_corr(a, b):
    """Spearman rank correlation (mean ranks for equal values), or None."""
    def ranks(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r, i = [0.0] * len(v), 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for q in range(i, j + 1):
                r[o[q]] = (i + j) / 2.0 + 1.0
            i = j + 1
        return r
    if len(a) < 3 or len(a) != len(b):
        return None
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    sa, sb = sum((x - ma) ** 2 for x in ra) ** 0.5, sum((y - mb) ** 2 for y in rb) ** 0.5
    return (sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (sa * sb)) if sa and sb else None


def build(I, N, D, G, f2, ref, rows, T):
    esc, code, table, f_int = G.esc, G.code, G.table, G.f_int
    cut, cutp, excerpt, bold, li = T["cut"], T["cutp"], T["excerpt"], T["bold"], T["li"]
    P7 = G.load_text("part7c")
    v1088, row1088, dns = P7.v1088, P7.row1088, P7.dns
    L3 = D.get("l3") or {}
    C7 = D.get("c7") or {}
    st = lambda k: (L3.get(k) or {}).get("steps") or []
    sel = lambda k, rx: [s for s in st(k) if re.search(rx, s["label"])]
    NO = "<p>%s</p>" % G.NO_READOUT
    para = lambda t: "<p>%s</p>" % t
    nm = lambda k: code(I.name(k))
    short = lambda label: re.sub(r"^\w: ", "", label)

    def ni(x):
        return f_int(int(round(x)))

    def sni(x):
        r = int(round(x))
        return ("-" if r < 0 else "+") + f_int(abs(r))

    def rng(v, one, unit=""):
        v = [x for x in v if x is not None]
        if not v:
            return "-"
        lo, hi = one(min(v)), one(max(v))
        return (lo if lo == hi else "%s to %s" % (lo, hi)) + unit

    p2 = lambda x: "%+.2f" % x
    r2 = lambda x: "%.2f" % x
    us2 = lambda x: "%+.2f" % (x / 1000.0)
    pre = lambda lines: '<pre class="code">%s</pre>' % "\n".join(esc(x) for x in lines)

    def note_q(key, rx):
        m = re.search(rx, I.text(key) or "", re.S)
        return ("<q>%s</q>" % G.md_inline(" ".join(m.group(1).split()))) if m else ""

    def dis(key, rx, before, after, lead, loop=False):
        """Lines of a stored disassembly around the first line that matches rx. loop = True: from that line to the jump
        that goes back to it."""
        t = I.text(key)
        if not t:
            return para(esc(lead) + ": " + G.NO_READOUT)
        lines = t.rstrip("\n").split("\n")
        i = next((n for n, l in enumerate(lines) if n and re.search(rx, l)), None)
        if i is None:
            G.warn("The stored disassembly %s has no line that matches %s." % (I.name(key), rx))
            return para(esc(lead) + ": the line was not found in the stored disassembly.")
        a, b = max(1, i - before), i + after
        if loop:
            m = re.match(r"\s*([0-9a-f]+):", lines[i])
            j = next((n for n in range(i, min(i + 14, len(lines))) if m and re.search(r"\bj\w+\s+%s\b" % m.group(1), lines[n])), None)
            a, b = i, (j if j is not None else i + 5)
        return para(esc(lead) + " (" + nm(key) + ")" + ref(13) + ":") + pre(lines[a:b + 1])

    def same_build(dkey, rkey, name):
        d = re.search(r"sha256 of the build (\w+)", I.text(dkey) or "")
        r = re.search(re.escape(name) + r" (\w{16})", I.text(rkey) or "")
        if not d or not r:
            return "The SHA-256 sum of the local build %s could not be compared with the head of the run file." % name
        return "The local build %s has the SHA-256 sum %s (first 16 digits). The head of the run file names %s." % (
            name, d.group(1), "the same value" if d.group(1) == r.group(1) else "another value: " + r.group(1))

    def steps_table(k):
        """Every step of one read-out. M1 = visit with W at 1,088 under the load divided by the visit without stream
        threads. M2 = rate of a stream thread divided by the rate of one stream thread alone in that mode."""
        ss = st(k)
        if not ss:
            return NO
        refs = (L3.get(k) or {}).get("reference_visit_ns") or {}
        out = []
        for s in ss:
            timed = s.get("d_pct") is not None and s.get("f_visit") is not None and s.get("s_off") is not None
            row = [esc(s["label"]) + ('<span class="sub">problem: %s</span>' % esc(str(s["problem"])) if s.get("problem") else ""), str(s.get("lab", "-")),
                   ("%s, %s" % (s["str"], s.get("mode"))) if s.get("str") else "none"]
            if not timed:
                out.append(row + ["not a timed step"] + ["-"] * 8)
                continue
            thr = [x[1] for x in s.get("thr") or [] if x[1] is not None]
            v10, r = v1088(s), refs.get(str(s.get("lab")))
            m1 = s.get("M1") or ((v10 / r) if v10 and r else None)
            out.append(row + ["%s against %s" % (f_int(s["s_off"]), f_int(s["f_off"])), ni(v10) if v10 else "-", "%+.2f %% (%.2f %%)" % (s["d_pct"], s["se"] or 0.0), sni(dns(s)),
                              ("%+.2f to %+.2f %%" % (min(thr), max(thr))) if thr else "-", ("%.2f" % m1) if m1 else "-", ("%.2f" % s["M2"]) if s.get("M2") else "-",
                              "%s and %s" % (ni(s["s_row"]), ni(s["f_row"])), "%s and %s" % (ni(s["s_soft"]), ni(s["f_soft"]))])
        return table(["Step (its label in the read-out)", "Lab threads", "Stream threads, mode", "Places of W: first side against second side",
                      "Visit of the side with W at 1,088, ns", "Pair value (standard error)", "Difference of the visit, ns", "Lowest and highest lab thread", "M1", "M2",
                      "First timer interval (prepare step and row loop), ns: first side and second side", "Softmax step with the V sums, ns: first side and second side"], out)

    def all_steps(k, name):
        return bold("Every step of %s" % name) + para(esc(G.l3_ref_note(D, k))) + steps_table(k)

    # ================================================================================================================
    # A. the cache-ways test
    # ================================================================================================================
    a = ["<h3>Cache-ways test (lab copy kvmini4.load4; Intel run 9, AMD run 14)</h3>"]
    a.append(para(esc(
        "The lab copy kvmini4.load4 is kvmini4.load3 with one change. The environment variable KV_EXTRA=n (0 to 8) gives each lab thread n extra thread-local "
        "arrays of 4,096 bytes. The thread loads one byte of every line of these arrays before every 16th K row of the row loop and at the start of each query row "
        "of the softmax step. So n extra arrays keep 64 times n more lines in use in the first-level data cache of the core. The test asks whether the Intel effect "
        "grows toward the AMD size when more lines compete for the ways of that cache.")))
    a.append(excerpt("kvmini4_load4_src", [
        (r"^static __thread char xpool", r"^\}$"), (r"^static __attribute__\(\(noinline\)\) void batch\(worker_t \*w, int w_off\)", r"const int extra = g_extra;"),
        (r"_mm512_store_si512\(Q \+ j, _mm512_load_si512\(w->qsrc \+ j\)\)", r"if \(g_prefetch\)"), (r"uint64_t t1 = __rdtsc\(\);", r"const float \*s = S \+ h \* TOK;"),
        (r"^static void \*worker\(void \*arg\)", r"memset\(xpool, 1, sizeof xpool\);"), (r'const char \*xs = getenv\("KV_EXTRA"\);', 3)],
        "The changed lines of kvmini4_load4.c with their surrounding code: the pool of the extra arrays and the function touch_extra(), the head of batch(), the row "
        "loop and the softmax loop around the two calls, the memset in worker(), and the lines of main() that read KV_EXTRA."))
    a.append(bold("The three predictions, written before the runs, and their outcomes") + T["P8"].pred_ways(G, f2, rows))
    a.append(T["cutb"]("The hypothesis, the lab copy with its desk checks, and the predictions Pv, Pw and Pa, written before the runs", T_WAYS))

    def ways_rows(k, mach):
        byn = {}
        for s in st(k):
            m = re.search(r"load4 extra (\d+), copy .*W 2560 against 1088(, repeat|, at the end)?$", s["label"])
            if m and "scan" not in s["label"] and "control" not in s["label"]:
                byn.setdefault(int(m.group(1)), []).append(s)
        return [[mach, str(n), str(len(ss)), rng([s["d_pct"] for s in ss], p2, " %"), rng([dns(s) for s in ss], us2, " us"), rng([v1088(s) for s in ss], ni, " ns"),
                 rng([row1088(s) for s in ss], ni, " ns")] for n, ss in sorted(byn.items())]

    wr = ways_rows("a14", "AMD machine (run 14)") + ways_rows("i9", "Intel machine (run 9)")
    a.append(bold("By the number of extra arrays: the memcpy copy on the other cores, W at 2,560 against 1,088") + (table(
        ["Machine", "Extra arrays for each lab thread", "Starts", "Pair value", "Loss for each visit", "Visit with W at 1,088",
         "First timer interval (prepare step and row loop) with W at 1,088"], wr) if wr else NO))

    get = lambda d, o: (d or {}).get(o, (d or {}).get(str(o)))

    def scan_of(k, rx):
        out = {}
        for s in st(k):
            m = re.search(rx, s["label"])
            if m:
                out[int(m.group(1))] = s
        return out

    def scan_line(mach, sc, base, n_extra, base_name):
        if not sc:
            return "%s: no read-out yet." % mach
        common = [o for o in sorted(sc) if get(base, o)]
        rc = rank_corr([sc[o]["d_pct"] for o in common], [get(base, o)["d_pct"] for o in common])
        return "%s, %d extra arrays: %d offsets of W, pair values %s. Rank correlation with %s over %d shared offsets: %s." % (
            mach, n_extra, len(sc), rng([s["d_pct"] for s in sc.values()], p2, " %"), base_name, len(common), ("%+.2f" % rc) if rc is not None else "not computed")

    SC = D.get("scan") or {}
    a.append(bold("The scans over the offsets of W with extra arrays") + li([
        esc(scan_line("AMD machine", scan_of("a14", r"scan load4 extra 2, copy .*W (\d+) against 1088$"), SC.get("amd_C"), 2, "the copy scan without extra arrays (run 12)")),
        esc(scan_line("Intel machine", scan_of("i9", r"scan load4 extra 4, copy .*W (\d+) against 1088$"), SC.get("intel_C"), 4, "the copy scan without extra arrays (run 7)")),
        "Every offset of the two scans is a row of the step tables below."]))

    def ctl_rows(k, mach):
        return [[mach, esc(short(s["label"])), "%+.2f %% (%.2f %%)" % (s["d_pct"], s["se"]), ni(v1088(s)) if v1088(s) else "-"]
                for s in st(k) if re.search(r"load4 extra \d+, .*(no stream threads, |prefetch request|control W)", s["label"])]

    cr = ctl_rows("a14", "AMD machine (run 14)") + ctl_rows("i9", "Intel machine (run 9)")
    a.append(bold("Controls of the cache-ways test: no stream threads, W at 1,088 on both sides, and the prefetch request in software") + (table(
        ["Machine", "Step", "Pair value (standard error)", "Visit with W at 1,088, ns"], cr) if cr else NO))
    a.append(bold("Outcomes by the predictions"))
    a.append(T["cutb"]("Result on the AMD machine, word for word", T_WA))
    a.append(T["cutb"]("Result on the Intel machine, word for word", T_WI))
    a.append(para(esc(
        "A limit of both rows, found after them: these runs used the memcpy copy. That is a copy with non-temporal stores on the AMD machine and the instruction "
        "rep movsb on the Intel machine (instruction samples of the next subsection). So a comparison of the two machines in these rows compares two different copy "
        "codes. The record corrects the rows in the state row of %s UTC (section 9).") % T["when"](T_FIX)))
    a.append(all_steps("i9", "run 9 on delphi-3b35 (cache-ways test)"))
    a.append(all_steps("a14", "run 14 on andoria-07 (cache-ways test)"))

    # ================================================================================================================
    # B. the control of the copy load
    # ================================================================================================================
    b = ["<h3>Control of the copy load (lab copy kvmini4.load5; Intel run 10, AMD run 15)</h3>"]
    b.append(para(esc(
        "Why this test was made. The check of the earlier version of this page found that the stream mode copy of kvmini4.load3 does not run the store loop of its "
        "source. The compiler replaced the loop by a call of the C library function memcpy, and the C library chooses the instructions of the copy on each machine. "
        "So the copy threads of the two machines could have run different instructions. The finding is quoted above, under the lab copy kvmini4.load3. The source "
        "loop is in the code excerpt there (the branch of the mode copy in stream_thread).")))
    b.append(dis("disasm_load3", r"call\s+\w+ <memcpy@plt>", 3, 0,
                 "The call in the compiled function stream_thread of kvmini4.load3: the length of 1 MiB in the register edx, then the call of memcpy"))
    b.append(para(esc(
        "The lab copy kvmini4.load5 is kvmini4.load4 with three more stream modes. Each sets the copy instructions in the program itself. cploop: load 64 bytes, then an "
        "ordinary store of 64 bytes. cpnt: load 64 bytes, then a non-temporal store of 64 bytes. movsb: one instruction rep movsb for each 1 MiB. The mode copy stays "
        "the call of memcpy.")))
    b.append(excerpt("kvmini4_load5_src", [(r"^static void \*stream_thread\(void \*arg\)", r"^\}$"), (r'const char \*smode = getenv\("KV_STREAM"\)', 5),
                                           (r"if \(sn\) \{ /\* rate per stream thread", r"stream rate per thread, GB/s")],
                     "The stream threads of kvmini4_load5.c: the function stream_thread() with all its modes, the lines of main() that read KV_STREAM, and the lines that "
                     "print the rate."))
    b.append(dis("disasm_load5", r"vmovdqa64 \(%r\w+\),%zmm\d+$", 0, 0, "The compiled loop of the mode cploop: a load of 64 bytes and an ordinary store of 64 bytes", True))
    b.append(dis("disasm_load5", r"vmovdqa64 -0x[0-9a-f]+\(%r\w+\),%zmm\d+$", 0, 0,
                 "The compiled loop of the mode cpnt: a load of 64 bytes and a non-temporal store (vmovntdq) of 64 bytes", True))
    b.append(dis("disasm_load5", r"rep movsb", 3, 0, "The mode movsb: the instruction rep movsb with the three instructions before it"))
    b.append(dis("disasm_load5", r"call\s+\w+ <memcpy@plt>", 2, 0, "The mode copy: the call of memcpy, as in kvmini4.load3"))
    b.append(para(esc(same_build("disasm_load5", "load5_run15_amd_txt", "kvmini4.load5") + " " + same_build("disasm_load3", "load5_run15_amd_txt", "kvmini4.load3"))))
    b.append(bold("The five expectations, written before the runs, and their outcomes") + T["P8"].pred_copy(G, f2, rows, D.get("p8") or {}))
    b.append(T["cutb"]("The lab copy, its desk checks, its local test and the expectations X1 to X5, written before the runs", T_CPY, r"New lab copy"))

    def facts(key):
        m = re.search(r"^#### part \w+: machine facts\n(.*?)(?=^#### part)", I.text(key) or "", re.S | re.M)
        if not m:
            return para("The machine facts were not found in the head of the run file.")
        return pre([re.sub(r"/home/[^ ,]*?/intel-amd-followup-20261203/", "", x) for x in m.group(1).rstrip("\n").split("\n")])

    b.append(bold("Machine facts, word for word from the head of the two run files" + ref(13)))
    b.append(para("andoria-07 (" + nm("load5_run15_amd_txt") + "):") + facts("load5_run15_amd_txt"))
    b.append(para("delphi-3b35 (" + nm("load5_run10_intel_txt") + "):") + facts("load5_run10_intel_txt"))

    def where(key, listing):
        t = I.text(key)
        if not t:
            return NO
        lines = t.rstrip("\n").split("\n")
        i = next((n for n, l in enumerate(lines) if l.startswith("C library code around the samples")), len(lines))
        return pre([l for l in lines[:i] if re.match(r"samples:|thread \d+:", l)] + (lines[i:] if listing else []))

    b.append(bold("Instruction samples: what the copy threads executed"))
    b.append(para(f2(
        "A sampler read the instruction pointer of every thread of a small run of the same builds on each machine (2 lab threads; the step tables below name the "
        "CPUs). " + ("Mode copy on the AMD machine: the sampler read the {p8_ip_amd_thr} copy threads {p8_ip_amd_n} times. All {p8_ip_amd_n} readings lie in one loop of "
                  "the C library that stores with the non-temporal instruction vmovntdq. The listing below shows that loop. " if (D.get("p8") or {}).get("ip_amd_ok") else
                  "Mode copy on the AMD machine: the readings of the copy threads do not all lie in one loop of the C library with a non-temporal store. The listing "
                  "below shows them. ") + "Mode copy on the Intel machine: {c_ip_intel} readings of the copy threads lie "
        "at an instruction rep movsb of the C library. Mode movsb: {c_ip_amd_movsb} readings of the stream threads on the AMD machine and {c_ip_intel_movsb} on the "
        "Intel machine lie at the instruction rep movsb of the program. The tool prints the name __nss_database_lookup for the samples in the C library. That is "
        "the nearest exported name of a stripped library. It is not the real name of the code.")))
    for key, lead, listing in (("ip_copy_amd", "Mode copy on andoria-07: readings for each thread and function, then the C library code around the samples", True),
                               ("ip_copy_intel", "Mode copy on delphi-3b35: readings for each thread and function, then the C library code around the samples", True),
                               ("ip_movsb_amd", "Mode movsb on andoria-07: readings for each thread and function", False),
                               ("ip_movsb_intel", "Mode movsb on delphi-3b35: readings for each thread and function", False)):
        b.append(para(esc(lead) + " (" + nm(key) + "):") + where(key, listing))

    def code_rows():
        out = []
        for mode, name in MODES:
            for k, mach, rx in (("a15", "AMD", r"^B: %s 4 groups, W 2560 against 1088(,? repeat)?$"), ("i10", "Intel", r"^N: %s 72,? W 2560 against 1088(,? repeat)?$")):
                ss = sel(k, rx % mode)
                allm = sel(k, r"^\w: %s (4 groups|72),? (control |pair swapped, )?W \d+ against \d+(,? repeat)?$" % mode)
                solo = ((L3.get(k) or {}).get("solo_rate_gbs") or {}).get(mode)
                if not ss:
                    out.append([esc(name), mach] + ["-"] * 7)
                    continue
                out.append([esc(name), mach, " and ".join(us2(dns(s)) for s in ss) + " us", " and ".join(p2(s["d_pct"]) for s in ss) + " %",
                            rng([v1088(s) for s in allm], ni, " ns"), rng([s.get("M1") for s in allm], r2), rng([s.get("M2") for s in allm], r2),
                            ("%.2f GB/s" % solo) if solo else "-", rng([row1088(s) for s in allm], ni, " ns")])
        return out

    b.append(bold("The two machines for each copy code, W at 2,560 against 1,088"))
    if D.get("f2_takeA") and D.get("f2_capA"):
        b.append(G.figure(P7.chart_codes(G, D), f2(D["f2_takeA"]), f2("Figure 20. " + D["f2_capA"]) + ref(13) + "."))
    b.append(table(["Copy code", "Machine", "Loss for each visit, two starts", "Pair value, two starts", "Visit with W at 1,088, all steps of the mode without the request",
                    "M1", "M2", "Rate of one stream thread alone", "First timer interval with W at 1,088"], code_rows(), num_from=2))
    b.append(para(esc(
        "M1 is the visit with W at 1,088 under the load, divided by the visit without stream threads. M2 is the rate of a stream thread under the load, divided by the "
        "rate of one stream thread alone in that mode. The rate of a stream thread under the load is M2 times the rate alone. The four right columns take every step "
        "of the mode without the prefetch request: both pairs, the control, the swapped pair and the repeat.")))

    def thr_table(k, rx):
        ss = [s for s in sel(k, rx) if s.get("thr")]
        if not ss:
            return NO
        cpus = [c for c, _ in ss[0]["thr"]]
        return table(["Step: pair value of each lab thread, % of its visit"] + ["CPU %s" % c for c in cpus],
                     [[esc(short(s["label"]))] + [("%+.1f" % dict((c, v) for c, v in s["thr"])[c]) if c in dict((c, v) for c, v in s["thr"]) else "-" for c in cpus] for s in ss])

    b.append(bold("Every lab thread of the AMD pair steps (two lab threads for each cache group: the columns stand in pairs)") +
             thr_table("a15", r"^B: (copy|cpnt|cploop|movsb) 4 groups, (pair swapped, )?W (2560|1088) against (1088|2560)(,? repeat|,? prefetch request 8 rows ahead)?$"))
    b.append(bold("Outcomes by the expectations X1 to X5"))
    b.append(T["cutb"]("Result on the AMD machine (run 15), word for word", T_CA))
    b.append(T["cutb"]("Result on the Intel machine (run 10), word for word", T_CI))
    b.append(para(f2(
        "Later rows changed one statement of these rows. The size comparison of the two machines now takes the place of the query row source into account: the AMD "
        "loss is {q_x_rng} the Intel loss where the Intel effect shows, and at some places of that array the Intel effect lies inside {q_i_zero_us} (next subsection). The record "
        "corrects the earlier rows in the state row of ") + T["when"](T_FIX) + " UTC (section 9, word for word)."))
    b.append(all_steps("i10", "run 10 on delphi-3b35 (control of the copy load)"))
    b.append(all_steps("a15", "run 15 on andoria-07 (control of the copy load)"))

    # ================================================================================================================
    # C. the place of the query row source
    # ================================================================================================================
    Q = C7.get("q") or {}
    qi, qir, qa, qar = Q.get("i") or {}, Q.get("ir") or {}, Q.get("a") or {}, Q.get("ar") or {}
    tmap = lambda s: {t["cpu"]: t["d_ns"] for t in (s or {}).get("thr_d") or [] if t.get("d_ns") is not None}
    amap = lambda s: {x["cpu"]: x.get("qsrc_in_page") for x in (s or {}).get("addr") or []}

    c = ["<h3>Place of the query row source (lab copy kvmini4.load6; Intel run 11, AMD run 16)</h3>"]
    c.append(cutp("Why the test was made, from the design row", T_Q, None, r"New lab copy hello/kvmini4_load6\.c"))
    c.append(para(esc(
        "The query row source (code name qsrc) is a heap array of 4 KiB for each lab thread. It holds the 16 query rows, and the prepare step of every visit copies "
        "it into the array Q. The lab copy kvmini4.load6 can set the place of this array inside its 4 KiB page for all lab threads (KV_QSRC), and it prints the "
        "addresses of every lab thread.")))
    c.append(excerpt("kvmini4_load6_src", [
        (r"^/\* Lab copy load6: a function of its own", r"^\}$"), (r'const char \*qs = getenv\("KV_QSRC"\);', 2),
        (r"memset\(g_w, 0, \(size_t\)n \* sizeof \*g_w\);", r"posix_memalign\(\(void \*\*\)&g_w\[i\]\.res, PAGE, 5 \* PAGE\)"),
        (r"/\* lab copy load6: where the arrays of each thread lie", r"g_w\[i\]\.a_frame & \(PAGE - 1\)\)\);")],
        "The program change in kvmini4_load6.c with its surrounding code: the function note_addresses() with the comment above it, the lines of main() that read "
        "KV_QSRC, the allocation loop of main() with the branch for a set place, and the lines that print one line A for each lab thread."))
    c.append(cutp("The lab copy and its desk checks against kvmini4.load5, from the design row", T_Q, r"New lab copy hello/kvmini4_load6\.c", r"Runs: hello/kvmini4-3b35-11\.sh"))
    c.append(cutp("The two runs, from the design row", T_Q, r"Runs: hello/kvmini4-3b35-11\.sh", r"EXPECTATIONS, fixed before the runs"))
    c.append(para(f2("Intel run 11: {i11_steps} steps, start at {i11_start}, load average {i11_load} before the run. AMD run 16: {a16_steps} steps, start at "
                     "{a16_start}, load average {a16_load} before the run.")))

    def kinds(k):
        cnt = collections.OrderedDict((n, 0) for n, _ in KINDS)
        cnt["other steps"] = 0
        for s in st(k):
            cnt[next((n for n, rx in KINDS if re.search(rx, s["label"])), "other steps")] += 1
        return cnt

    ki, ka = kinds("i11"), kinds("a16")
    c.append(bold("The steps of the two runs by their kind") + (table(
        ["Kind of step", "Intel run 11", "AMD run 16"], [[esc(n), str(ki[n]), str(ka[n])] for n in ki if ki[n] or ka[n]] + [["all steps", str(sum(ki.values())), str(sum(ka.values()))]])
        if st("i11") or st("a16") else NO))

    c.append(bold("The five expectations, written before the runs, and their outcomes") + T["P8"].pred_qsrc(G, f2, rows))
    c.append(T["cutb"]("The five expectations in the words of the design row", T_Q, r"EXPECTATIONS, fixed before the runs", None))

    def thr_ns(s):
        v = list(tmap(s).values())
        return ("%s to %s" % (sni(min(v)), sni(max(v)))) if v else "-"

    cellq = lambda s: [sni(dns(s)), "%+.2f %% (%.2f %%)" % (s["d_pct"], s["se"]), thr_ns(s)] if s else ["-", "-", "-"]
    srows = []
    for p in sorted(set(qi) | set(qa)):
        srows.append([f_int(p), "1st"] + cellq(qi.get(p)) + cellq(qa.get(p)))
        if qir.get(p) or qar.get(p):
            srows.append([f_int(p), "2nd"] + cellq(qir.get(p)) + cellq(qar.get(p)))
    c.append(bold("The scan: the values of Figure 2 (part 1), with standard errors and the range of the lab threads") + (table(
        ["Place of the query row source in its page, bytes", "Start", "Intel machine: difference of the visit, ns (W at 2,560 minus W at 1,088)", "Intel: pair value (standard error)",
         "Intel: lowest and highest lab thread, ns", "AMD machine: difference of the visit, ns", "AMD: pair value (standard error)", "AMD: lowest and highest lab thread, ns"],
        srows) if srows else NO))
    c.append(para(esc("Intel machine: 12 lab threads beside 72 threads that copy with ordinary stores (mode cploop). AMD machine: 8 lab threads beside 16 threads that "
                      "copy with non-temporal stores (mode cpnt). The modes differ between the machines in this scan (limits below).")))

    mal = sel("i11", r"^Q: cploop 72, qsrc where malloc puts it, W 2560 against 1088(, repeat)?$")
    cols = [("Source where malloc put it, first start", mal[0] if mal else None, True), ("Source where malloc put it, second start", mal[1] if len(mal) > 1 else None, True)]
    for p in (64, 1088, 2560):
        cols += [("Source at %s, first start" % f_int(p), qi.get(p), False), ("Source at %s, second start" % f_int(p), qir.get(p), False)]
    cols = [x for x in cols if x[1]]
    cpus = sorted({cpu for _, s, _ in cols for cpu in tmap(s)})
    if cols and cpus:
        head, trows = ["CPU of the lab thread"], []
        for name, s, with_place in cols:
            head += (["%s: place of the source, bytes" % name] if with_place else []) + ["%s: difference of the visit, ns" % name]
        for cpu in cpus:
            row = [str(cpu)]
            for name, s, with_place in cols:
                t, pl = tmap(s), amap(s)
                row += ([f_int(pl[cpu]) if pl.get(cpu) is not None else "-"] if with_place else []) + [sni(t[cpu]) if cpu in t else "-"]
            trows.append(row)
        c.append(bold("Values of each lab thread on the Intel machine (W at 2,560 minus W at 1,088)") + table(head, trows))
        scan_all = [s for d in (qi, qir) for s in d.values() if tmap(s)]
        if scan_all:
            hi = collections.Counter(max(tmap(s), key=tmap(s).get) for s in scan_all).most_common(1)[0]
            lo = collections.Counter(min(tmap(s), key=tmap(s).get) for s in scan_all).most_common(1)[0]
            c.append(para(esc(
                "Over the %d scan steps with the place set, the thread on CPU %s has the highest value in %d steps and the thread on CPU %s the lowest in %d steps. So "
                "the place of the query row source is not the only influence for each thread." % (len(scan_all), hi[0], hi[1], lo[0], lo[1]))))
    else:
        c.append(bold("Values of each lab thread on the Intel machine") + NO)

    ac = sel("a16", r"^Q: cploop 4 groups, qsrc (at \d+|where malloc puts it), W 2560 against 1088$")
    arows = []
    for s in ac:
        t = tmap(s)
        if len(t) < 3:
            continue
        top = sorted(sorted(t, key=t.get)[-2:])
        rest = [v for cpu, v in t.items() if cpu not in top]
        arows.append([esc(short(s["label"])), sni(dns(s)), "%+.2f %%" % s["d_pct"], "CPUs %s: %s" % (" and ".join(str(x) for x in top), " and ".join(sni(t[x]) for x in top)),
                      "%s to %s" % (sni(min(rest)), sni(max(rest)))])
    c.append(bold("AMD machine under the copy with ordinary stores (mode cploop): the mean hides two groups of lab threads") + (table(
        ["Step", "Mean difference of the visit, ns", "Pair value", "The two lab threads with the largest values, ns", "The other lab threads, lowest to highest, ns"], arows)
        if arows else NO))
    c.append(cutp("Visit time and copy rate of each cache group in these steps, from the correction row of the record", T_QC1))

    scan_i = [s for d in (qi, qir) for s in d.values()]
    vv = [v1088(s) for s in scan_i if v1088(s)]
    lim = [
        esc("%d of the %d places have one start." % (len([p for p in qi if p not in qir]), len(qi))) if qi else "",
        "Two places of W were run: 2,560 against 1,088. How the place of W and the place of the source act together is not known.",
        esc("One stream mode for the scan on each machine: the copy with ordinary stores on the Intel machine and the copy with non-temporal stores on the AMD machine. "
            "A second mode ran at %d places on the AMD machine (copy with ordinary stores) and at %d places on the Intel machine (copy with rep movsb)." % (
                len(Q.get("a_cploop") or {}), len(Q.get("i_movsb") or {}))),
        esc("The visit under the load moves by up to %.2f us between the Intel scan steps (side with W at 1,088: %s to %s ns). That is more than the effect. So only "
            "the two sides of one step are compared." % ((max(vv) - min(vv)) / 1000.0, ni(min(vv)), ni(max(vv)))) if vv else "",
        "Why the place of the query row source matters is not shown. The record" + ref(1) + ": " + cut(T_QI, r"NOT shown: why the place of qsrc matters"),
    ]
    c.append(bold("Limits of this test") + li(lim))
    cap_done = (D.get("p11") or {}).get("load_state") == "done"

    def sqw_reads():
        """One sentence on the sampled reads of the arrays Q, W and S in the capture under the copy load: the share from the first-level cache (Q, W) and
        from the second-level cache (S), as the range over the 4 sides (2 W places at each of the 2 places of the source). "" when a value is missing."""
        km = (((D.get("p11") or {}).get("load") or {}).get("mem")) or {}
        tot = collections.defaultdict(lambda: collections.defaultdict(float))
        for run, vv in km.items():
            m_ = re.match(r"s-q(\d+)-w(\d+)-mem-", run)
            if not m_:
                continue
            for arr in ("q", "w", "s"):
                c_ = (vv.get("cls") or {}).get(arr) or {}
                for key in ("w", "L1", "L2"):
                    tot[(m_.group(1), m_.group(2), arr)][key] += c_.get(key) or 0.0
        sides = sorted({(a, b) for a, b, _ in tot})
        if len(sides) != 4 or any(not tot[(a, b, arr)]["w"] for a, b in sides for arr in ("q", "w", "s")):
            G.warn("hypothesis paragraph of the query row source: the load samples of the arrays Q, W and S are not complete, so the page has no sentence on them")
            return ""
        l1 = [100.0 * tot[(a, b, arr)]["L1"] / tot[(a, b, arr)]["w"] for a, b in sides for arr in ("q", "w")]
        l2 = [100.0 * tot[(a, b, "s")]["L2"] / tot[(a, b, "s")]["w"] for a, b in sides]
        return (" In the load samples %.2f to %.2f %% of the reads of Q and of W came from the first-level cache, and %.1f to %.1f %% of the reads of S came "
                "from the second-level cache (range over the 4 sides: 2 W places at each of the 2 places of the source)." % (min(l1), max(l1), min(l2), max(l2)))
    c.append(para(f2(
        "Hypothesis" + (", tested on {ic_day} for the reads and not confirmed there, and not tested for the stores into the arrays S, Q and W" if cap_done else ", not tested") +
        " (from the note of the main session") + ref(17) + f2(
        "): at the slow pair of places one more array of 64 cache lines leaves the first-level data cache in each visit. 64 lines at est. 5 ns each (a hit in the "
        "second-level cache) would give the {q_i_at_1088} of the Intel machine. Against it: without the copy threads the pairs give {q_i_none}, and a "
        "first-level cache belongs to one core. The test: count the first-level cache misses for each visit on the Intel CPU with the query row source at 1,088 and "
        "at 2,816. " + (
            "The capture on the Intel CPU ran this test (section 6, The C program under the copy load). It counts reads that miss the cache. It does not count "
            "lines that leave the cache. If a read is the first access to each line, 64 more lines for each visit are about 62 more reads that do not find their "
            "line in the first-level cache for each 1,000 K rows read (one visit reads a K row 1,024 times: each of the 64 K rows once for each of the 16 query "
            "rows). Two counters count such reads. With the source at 1,088 these are their values for each 1,000 K rows read, slow W place against fast W place. "
            "Reads that found their line neither in the first-level cache nor in a fill buffer: {icl_l1m_1088_slow} against {icl_l1m_1088_fast} "
            "({icl_l1m_1088_diff}). Reads that found their line in a fill buffer: {icl_fb_1088_slow} against {icl_fb_1088_fast} ({icl_fb_1088_diff}). "
            "Both together: {icl_sum_1088_slow} against {icl_sum_1088_fast} ({icl_sum_1088_diff}). With the source at 2,816 both together are "
            "{icl_sum_2816_slow} against {icl_sum_2816_fast}. So the reads do not show 62 more. The program writes every line of the arrays S, Q and W before it reads it in each visit. A "
            "line of these arrays that left the cache comes back through its next access. When that access is a store, the capture does not show it: the capture "
            "has no counter for stores that miss. When that access is a read, the two counters above count it." + sqw_reads() +
            " So for these three arrays the hypothesis is tested for a line whose next access is a read, and it is not confirmed there. It is not tested for a line "
            "whose next access is a store. A test for that case needs new counter runs with the same settings. The stored runs did not count the lines that enter "
            "the first-level cache. The list of events that Intel publishes for this CPU model has the counter <code>L1D.REPLACEMENT</code> for that[[REF11]]. Its count also holds the lines of the K rows and "
            "the V rows: est. 500 for each 1,000 K rows read (512 lines for each visit). The capture rule gives a counted event a yardstick of 10 % of the fast "
            "value, here est. 50 or more. That is close to the predicted rise of 62. So the test needs its own yardstick, fixed before the runs. The runs need "
            "the open CPU counters of delphi-3b35 (section 11)." if cap_done else
            "The read-out of that capture is missing in this build."))))
    c.append(bold("The record rows of the two runs, word for word, with their corrections"))
    c.append(T["cutb"]("Result on the Intel machine (run 11)", T_QI))
    c.append(T["cutb"]("Result on the AMD machine (run 16)", T_QA) + T["p8"]["note_run16"])
    c.append(T["cutb"]("Corrections of both rows", T_QC2) + T["p8"]["note_0616"])
    c.append(all_steps("i11", "run 11 on delphi-3b35 (place of the query row source)"))
    c.append(all_steps("a16", "run 16 on andoria-07 (place of the query row source)"))

    # ================================================================================================================
    # the hypotheses of section 6
    # ================================================================================================================
    def lost(k):
        """{extra arrays: (lowest and highest first timer interval under the copy load, lowest and highest without
        stream threads)} for W at 1,088."""
        out = {}
        for n, ss in sorted(P7.extra_steps(st(k)).items()):
            base = [row1088(s) for s in st(k) if re.search(r"load4 extra %d, no stream threads" % n, s["label"]) and row1088(s)]
            load = [row1088(s) for s in ss if row1088(s)]
            if base and load:
                out[n] = (min(load), max(load), min(base), max(base))
        return out

    def h5(k, mach):
        d = lost(k)
        if not d:
            return "%s: no read-out yet." % mach
        return "%s: %s." % (mach, "; ".join("%s: est. %.0f to %.0f ns (%s to %s ns against %s)" % (
            "no extra array" if n == 0 else "%d extra arrays" % n, (lo - bhi) / 64.0, (hi - blo) / 64.0, ni(lo), ni(hi), rng([blo, bhi], ni, " ns")) for n, (lo, hi, blo, bhi) in d.items()))

    def slow0(k):
        d = lost(k).get(0)
        return ("%.2f to %.2f times" % (d[0] / d[3], d[1] / d[2])) if d else "no read-out yet"

    mh4 = re.search(r'New H4, from the dropped bullet: "(.*?)"', I.text("update7b_spec") or "", re.S)
    h6 = note_q("update7c_spec", r'New H6: "(.*?)"\s+Not tested')
    h7 = note_q("update7c_spec", r'New H7 \(from the check\): "(.*?)"\s+Not tested')
    hyp = [
        f2("H1. The delay goes with requests of the hardware prefetcher that are not issued at the slow place. It holds in the four measured load states of the AMD CPU "
           "(table near the top of this section). This is an association in four states. Why the requests are not issued is not known. Limit of the units: the "
           "counters of that table are counted for each 1,000 stores of the lab program, and the values for each visit are estimates ({c_s4_read_req_visit} and "
           "{c_s4_fill_req_visit} for the ratio of the requests, slow place against fast place). A prefetch request in software for the K rows removes most of the "
           "effect on both CPUs in the C program ({q_i_pf_cut_lo} or more on the Intel CPU, {c_pf_cut_rng} on the AMD CPU). This fits K rows that arrive late at "
           "the slow place on both CPUs. " + (
               "On the Intel CPU the capture of the C program under the copy load agrees with it, with the query row source at 1,088. There "
               "{icl_notl1_1088_slow} against {icl_notl1_1088_fast} of the sampled K-row reads did not come from the first-level cache. The mean cache latency "
               "of a sampled K-row read is {icl_lat_1088_slow} against {icl_lat_1088_fast} cycles. These are observations from 2 sample runs for each side, "
               "compared between processes (below, The capture on the Intel CPU). The prefetch requests of the Intel CPU were not counted."
               if (D.get("p11") or {}).get("load_state") == "done" else
               "The read-out of the capture on the Intel CPU is missing in this build.")),
        f2("H2. The size difference of the two CPUs comes from the first-level data cache. The AMD core has {geo_l1}, the Intel core {geo_l1_intel}. One way holds "
           "{geo_way} on both cores. Tested (run 9 on the Intel machine, run 14 on the AMD machine). The place effect fits lines that compete for the ways of the "
           "first-level data cache. The number of ways does not explain the size difference. The test: section 7, cache-ways test."),
        f2("H3. Both CPUs have one cause. Not decided. For it: the same program, the same sign, the loss in the first timer interval (the prepare step and the row "
           "loop) on both machines, no effect when the stream threads only write with non-temporal stores, and a prefetch request in software removes most of the "
           "effect on both. Against it: with the query row source at {q_i_zero_span} the Intel effect lies inside {q_i_zero_us}, and the AMD delay keeps its full size there ({q_a_at_zero}). "
           "And the Intel curve over {sc_intel_C_n} offsets of W is only partly the AMD curve (rank correlation {cor_amd_C_intel_C_rank}, measured under two different "
           "copy codes). Growth with the load is not in the list. It is measured on the Intel machine (12, 24, 36 and 72 copy threads give {i7_grow}) and on the AMD "
           "machine for reading threads only."),
        ("H4, word for word from the note of the main session" + ref(17) + ": <q>" + G.md_inline(" ".join(mh4.group(1).split())) + "</q> Not tested.") if mh4 else "",
        esc("H5 (new). A memory read under the load takes longer on andoria-07. Not tested. Derived from the runs 9 and 14, est.: the time lost for each K row under "
            "the memcpy copy = (first timer interval under the load minus the same interval without stream threads and with the same number of extra arrays, W at "
            "1,088) / 64 rows. " + h5("a14", "AMD machine") + " " + h5("i9", "Intel machine")),
        ("H6 (new), word for word from the note of the main session" + ref(17) + ": " + h6 + " Not tested. The times in the quote are times of the first timer "
         "interval. " + esc("This generator computes the first two ratios from the runs 14 and 9 with no extra array: %s on the AMD machine and %s on the Intel "
                            "machine." % (slow0("a14"), slow0("i9")))) if h6 else "",
        ("H7 (new, from the check), word for word from the note of the main session" + ref(17) + ": " + h7 + " Not tested under the copy load.") if h7 else "",
    ]

    # ================================================================================================================
    # small slots
    # ================================================================================================================
    q = note_q("update7c_spec", r'Add under it: "(The two\s+measures do not fix the size of the effect\..*?\+138 %\.)"')
    like_note = ("<p>A limit of the two load measures, from the note of the main session%s: %s The numbers in the quote are those of the main session. This generator "
                 "did not compute them again. The row of the copy by memcpy compares two different copy codes. This table stays as the record of the earlier "
                 "comparison.</p>" % (ref(17), q)) if q else ""

    def verdicts(keys):
        out = []
        for k in keys:
            m = re.search(r"verdict: ([A-Z ]+)", I.text(k) or "")
            out.append("%s (%s)" % (esc(m.group(1).strip()) if m else "no verdict in the file", nm(k)))
        return ", then ".join(out)

    looks = "<p>%s%s%s%s%s</p>" % (
        esc("The checks of our CPU set on delphi-3b35 before the cache-ways test, in the order of the files: "), verdicts(("cpus_check_m9_no", "cpus_check_m9")),
        esc(". Before the control of the copy load: "), verdicts(("cpus_check_m10_no1", "cpus_check_m10_no2", "cpus_check_m10")),
        f2(". Run 9 started at {i9_start} and run 10 at {i10_start}, each after the last check of its list. Run 11 started at {i11_start} with a load average of "
           "{i11_load}. On andoria-07 the load average before the runs 14, 15 and 16 was {a14_load}, {a15_load} and {a16_load}."))

    spec = I.text("update7d_spec") or ""
    words = lambda s: r"\s+".join(re.escape(w) for w in s.split())
    m = re.search(words("They reported") + r"\s+(\d+)\s+" + words("findings.") + r"\s+" + words("Four more agents then tried to refute each finding:") +
                  r"\s+(\d+)\s+" + words("were confirmed,") + r"\s+(\d+)\s+" + words("confirmed in part, none refuted"), spec)
    counts = ("They reported %s findings. Four more agents then tried to refute each finding: %s were confirmed, %s were confirmed in part, and none was refuted." % m.groups()) \
        if m else "The counts of the findings were not found in the note of the main session."
    checked = "<p>%s%s %s</p>" % (
        esc("Before this version a check workflow (a set of agents that the main session started) read the notes that this page is built from against the raw run "
            "files. Four independent checkers recomputed the numbers from the raw run files. Each had its own parser of the files and its own view: the numbers, the "
            "Intel effect, the AMD claims with the counter table, and wording with gaps. " + counts + " The confirmed findings are applied in this version"), ref(17) + ".",
        esc("The two largest findings were then measured directly. First: the copy threads of the two machines had run different instructions (section 7, control of "
            "the copy load). Second: the Intel effect of each thread followed the place of an array that no run had set (section 7, place of the query row source). "
            "The check ran on the notes before this version of the page was generated. The checkers did not read this version of the page."))

    timer_note = ("A note on the timers of the lab program kvmini4 and its lab copies. The first time stamp is read before the prepare step, and the second after the "
                  "row loop. So a time \"in the row loop\" of these programs, and the column \"row loop\" or \"first timer interval\" of their step tables, holds the "
                  "prepare step and the row loop. The record" + ref(1) + ": " + cut(T_QI, r"qsrc is read once in the prepare step", r"Only two places of W") +
                  " The three newest tests stand after the control runs: the cache-ways test, the control of the copy load, and the place of the query row source.")

    ref13 = (" The three newest tests: sources " + ", ".join(nm(k) for k in ("kvmini4_load4_src", "kvmini4_load5_src", "kvmini4_load6_src")) + ", read-outs " +
             ", ".join(nm(v) for _, v in P7.NEW) + " (the output text of each run lies beside its read-out), instruction samples " +
             ", ".join(nm(k) for k in ("ip_copy_amd", "ip_movsb_amd", "ip_copy_intel", "ip_movsb_intel")) + ", disassembly of two local builds " +
             nm("disasm_load3") + " and " + nm("disasm_load5") + " (written by report/disasm_readout.py).")

    return {"ways": "".join(a), "copy": "".join(b), "qsrc": "".join(c), "hyp": [x for x in hyp if x], "like_note": like_note, "looks": looks, "checked": checked,
            "timer_note": timer_note, "ref13": ref13, "T_FIX": T_FIX}
