#!/usr/bin/env python3
"""Desk check of the part "trial" of kvmini4-3b35-cap.sh (record ../intel-capture.md, section 14), before the part
"all" starts. It reads the 12 trial runs and prints what the real runs depend on:
  1  the log lines of the trial
  2  the calibration run: fp512 per visit (fp512 = the work counter: retired 512-bit packed single-precision
     arithmetic instructions), loads and instructions per visit
  2b the time profile: the three base events per 100 ms and lab thread, from the moment the lab threads exist. It
     shows when the set-up of the lab threads ends, and gives the start delay of the perf windows (CAP_DELAY)
  3  the counter run: the form of the counter file, one line per lab thread, the share of the time counted, and
     the coverage (the share of the work of a whole run that the perf window holds)
  3b the counter runs of the groups g2 and g3, and the rate of every event: it gives the counts between two samples
     for the sample forms lb and lc (settings CAP_P_...)
  4  the two sample lists: lines understood, samples per lab thread, samples per class of the data address
  5  the four pair runs (both W places in one process, record section 14.7): the blocks found from the time list,
     and every event per W place
  6  the settings that the numbers above suggest for the part "all"
The last line is TRIAL-OK or TRIAL-PROBLEMS: n (with the problems above it).

Words: kvmini4.load6 = the small test program of this folder. Lab thread = a thread that repeats the visit of the
attention kernel of tron (the inference program under test). Visit = the work on one block of 64 K rows (1,024
K-row reads). K-row load = a load whose data address lies in the K half of the K and V area of a lab thread.

usage: kvmini4_cap_trial_check.py RESULTS-FOLDER [--desk]
  --desk  for desk tests with a stand-in perf: no 1 GiB pages and short lists are notes
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "icap"))
import kvmini4_cap_report as C  # noqa: E402
import kvmini4_pair as P  # noqa: E402
import icap_readout as R  # noqa: E402
import pebs_parse  # noqa: E402


def read_profile(path):
    """Lines of perf stat -I 100 -x, --per-thread: [(time stamp text, tid, event, count or None)] in file order."""
    rows = []
    try:
        lines = open(path, errors="replace").read().split("\n")
    except OSError:
        return rows
    for line in lines:
        f = line.strip().split(",")
        if len(f) < 5 or line.startswith("#"):
            continue
        j = next((i for i, x in enumerate(f[:3]) if re.match(r".*-(\d+)$", x) and not re.match(r"^[\d.]+$", x)), None)
        if j is None or j < 1:
            continue
        try:
            float(f[j - 1])
        except ValueError:
            continue
        try:
            v = float(f[j + 1])
        except ValueError:
            v = None
        rows.append((f[j - 1].strip(), int(re.match(r".*-(\d+)$", f[j]).group(1)), R.norm_event(f[j + 3]), v))
    return rows


TARGET = 2000.0   # samples per second and lab thread that a count between two samples should give (sections 3b, 6)
SETTING = collections.OrderedDict((("all_loads", ("CAP_P_ALL", 200003)), ("l1_miss", ("CAP_P_L1", 20011)), ("fb_hit", ("CAP_P_FB", 20011)),
                                   ("l2_miss", ("CAP_P_L2", 20011)), ("l3_miss", ("CAP_P_L3", 2003)), ("stlb_hit", ("CAP_P_STLB", 2003)),
                                   ("walk_done", ("CAP_P_WALK", 211)), ("addr_alias", ("CAP_P_ALIAS", 2003))))


def near_prime(x):
    """The first prime at or above x, and at least 101 (a prime count between two samples does not follow a loop)."""
    n = max(101, int(x)) | 1
    while any(n % q == 0 for q in range(3, int(n ** 0.5) + 1, 2)):
        n += 2
    return n


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    folder, desk = argv[0], "--desk" in argv
    problems, notes = [], []

    def soft(text):
        (notes if desk else problems).append(text)
    log = C.read_log(folder)
    names = ["trial-pair", "trial-cal", "trial-prof", "trial-g1", "trial-g2", "trial-g3", "trial-mem", "trial-ld",
             "trial-pmem", "trial-pld", "trial-plb", "trial-plc"]
    print("== 1. Log lines")
    for n in names:
        if n not in log:
            problems.append("%s: no log line" % n)
            continue
        e = log[n]
        print("%-10s qsrc %d W %d/%d tool %-8s program exit %s, perf exit %s, lab threads %d found after %.2f s, perf ended at %.2f s, program at %.2f s%s" % (
            n, e["q"], e["w1"], e["w2"], e["tool"], e["exit"], e["perf_exit"], e["lab"], e["t_found"], e["t_perf"], e["t_end"],
            "; PROBLEMS: " + " | ".join(e["problems"]) if e["problems"] else ""))
        if e["exit"] != "0":
            problems.append("%s: program exit %s" % (n, e["exit"]))
        for t in e["problems"]:
            (soft if "1 GiB" in t else problems.append)("%s: %s" % (n, t))
    prog = {n: C.read_program(os.path.join(folder, n + ".txt")) for n in names}
    for n in names:
        p = prog[n]
        if p["kind"] != "1 GiB pages":
            soft("%s: the K and V rows are on '%s', not on 1 GiB pages" % (n, p["kind"]))
    p = prog["trial-pair"]
    if p["diff_pct"] is not None:
        print("stock pair: W %d against %d: %+.1f ns = %+.2f %% (standard error %.2f %%); visit %.1f ns; stream %.2f GB/s per thread; lab threads %d" % (
            p["sides"][0]["w"], p["sides"][1]["w"], p["diff_ns"], p["diff_pct"], p["se_pct"], p.get("visit", float("nan")), p["stream"] or 0, p["threads"]))
    else:
        problems.append("trial-pair: no difference line in the program output")
    nlab = p["threads"]

    print()
    print("== 2. Calibration run (perf started the program without stream threads and counted all its threads)")
    st = C.read_stat(os.path.join(folder, "trial-cal.stat")).get(None, {})
    fpv = float("nan")
    th = prog["trial-cal"]["threads"]
    for ev, (v, pc) in st.items():
        per = v / (th * C.VISITS_RUN) if (v is not None and th) else float("nan")
        print("  %-14s count %-16s per visit %-12.4f counted %.1f %% of the time" % (ev, "%.0f" % v if v is not None else "not counted", per, pc))
        if v is None or pc < 99.9:
            problems.append("trial-cal: %s not counted all the time" % ev)
    if st.get("fp512", (None,))[0] and th:
        fpv = st["fp512"][0] / (th * C.VISITS_RUN)
        print("  fp512 per visit %.4f; 8 x value = %.3f (a whole number is expected); visit %.1f ns without stream threads" % (
            fpv, 8 * fpv, prog["trial-cal"].get("visit", float("nan"))))
        if abs(8 * fpv - round(8 * fpv)) > 0.02:
            notes.append("trial-cal: 8 x fp512 per visit is %.3f, not a whole number (the work counter also counts code outside the visits, or the visits per run differ from %d); "
                         "the read-out divides both W places by the same value, so the ratios slow/fast do not depend on it" % (8 * fpv, C.VISITS_RUN))
    else:
        problems.append("trial-cal: fp512 has no count; the read-out needs another work counter (instructions)")
    if "instructions" in st and st["instructions"][0] and th:
        print("  instructions per visit %.1f (the second work counter, if fp512 fails)" % (st["instructions"][0] / (th * C.VISITS_RUN)))

    print()
    print("== 2b. Time profile trial-prof (perf stat -I 100 --per-thread, started when all lab threads existed)")
    rows = read_profile(os.path.join(folder, "trial-prof.stat"))
    if not rows:
        problems.append("trial-prof: no line of the form 'time,name-tid,count,unit,event,...' in the counter file")
        try:
            for l in [l for l in open(os.path.join(folder, "trial-prof.stat"), errors="replace").read().split("\n") if l.strip()][:4]:
                print("   | %s" % l[:150])
        except OSError:
            pass
    else:
        stamps = []
        per = collections.defaultdict(lambda: collections.defaultdict(dict))   # stamp -> event -> tid -> count
        for t, tid, ev, v in rows:
            if t not in per:
                stamps.append(t)
            per[t][ev][tid] = v or 0.0
        tids_p = sorted({tid for _, tid, _, _ in rows})
        print("lab threads in the profile: %d; intervals: %d; events: %s" % (len(tids_p), len(stamps), ", ".join(sorted({ev for _, _, ev, _ in rows}))))
        his = sorted(max(per[t]["fp512"].values() or [0.0]) for t in stamps if max(per[t]["fp512"].values() or [0.0]) > 0)
        plateau = his[len(his) // 2] if his else 0.0
        print("%-9s %-8s %14s %12s %12s %14s %14s %12s %11s  %s" % ("end, s", "threads", "fp512, sum", "lowest", "highest", "cycles, sum", "instr., sum", "instr/fp512", "instr/cycle", "state"))
        full = []
        for t in stamps:
            fp = per[t]["fp512"]
            lo, hi = min(fp.values() or [0.0]), max(fp.values() or [0.0])
            cy, ins = sum(per[t]["cycles"].values()), sum(per[t]["instructions"].values())
            is_full = plateau > 0 and len(fp) == len(tids_p) and lo >= 0.95 * plateau
            if is_full:
                full.append(float(t))
            state = "all lab threads in visits" if is_full else ("no visits" if hi == 0 else "partly visits")
            print("%-9.2f %-8d %14.0f %12.0f %12.0f %14.0f %14.0f %12s %11s  %s" % (
                float(t), sum(1 for v in fp.values() if v > 0), sum(fp.values()), lo, hi, cy, ins, "%.2f" % (ins / sum(fp.values())) if sum(fp.values()) else "-",
                "%.3f" % (ins / cy) if cy else "-", state))
        if full:
            step = (float(stamps[-1]) - float(stamps[0])) / max(1, len(stamps) - 1)
            a, b = full[0], full[-1]
            holes = [t for t in stamps if a < float(t) < b and float(t) not in full]
            vis = sum(sum(per[t]["fp512"].values()) for t in stamps) / (fpv * len(tids_p) * C.VISITS_RUN) if fpv == fpv else float("nan")
            print("all lab threads ran visits in every interval from %.2f s to %.2f s (interval length %.2f s); intervals inside that are not full: %d" % (a - step, b, step, len(holes)))
            print("the profile holds %.1f %% of the work of a whole run" % (100 * vis))
            print("=> a window that starts %.2f s after the lab threads exist holds visits alone. With CAP_DELAY=%.2f and a window of %s s" % (a, a, "3"))
            print("   the window holds about %.0f %% of the work of a whole run (est. from this profile)." % (
                100 * sum(sum(per[t]["fp512"].values()) for t in stamps if float(t) > a + 1e-9) / (fpv * len(tids_p) * C.VISITS_RUN) if fpv == fpv else float("nan")))
            if holes:
                notes.append("trial-prof: %d intervals between the first and the last full interval are not full" % len(holes))
        else:
            problems.append("trial-prof: no interval in which all lab threads ran visits")

    print()
    print("== 3. Counter run trial-g1 (perf stat --per-thread on the lab threads)")
    path = os.path.join(folder, "trial-g1.stat")
    try:
        raw = [l for l in open(path, errors="replace").read().split("\n") if l.strip()]
    except OSError:
        raw = []
    print("first lines of the counter file as written by perf:")
    for l in raw[:4]:
        print("   | %s" % l[:150])
    stt = C.read_stat(path)
    plain = stt.pop(None, None)
    if plain:
        problems.append("trial-g1: %d events were read without a thread id; the form of the lines is not 'name-tid,count,unit,event,...'" % len(plain))
    cpu_of = {}
    try:
        for line in open(os.path.join(folder, "trial-g1.tids")):
            f = line.split()
            if len(f) == 2:
                cpu_of[int(f[0])] = int(f[1])
    except OSError:
        pass
    if len(stt) != nlab:
        problems.append("trial-g1: counter lines of %d threads, need %d" % (len(stt), nlab))
    evs_all = []
    for evs in stt.values():
        for ev in evs:
            if ev not in evs_all:
                evs_all.append(ev)
    print("events read: %s" % ", ".join(evs_all))
    need = ("cycles", "instructions", "fp512", "l1_hit", "l1_miss", "fb_hit", "l2_miss", "bound_on_loads")
    for ev in need:
        if ev not in evs_all:
            problems.append("trial-g1: the event %s is not in the counter file" % ev)
    print("%-9s %-4s %9s %14s %14s %12s %12s %12s %12s  %s" % ("tid", "CPU", "coverage", "cycles/1000K", "instr/1000K", "l1_hit", "l1_miss", "fb_hit", "l2_miss", "lowest share of the time counted"))
    covs = []
    for tid, evs in stt.items():
        fp = evs.get("fp512", (None, 0))[0]
        cov = fp / (fpv * C.VISITS_RUN) if (fp and fpv == fpv) else float("nan")
        covs.append(cov)
        kreads = fp / fpv * 1.024 if (fp and fpv == fpv) else float("nan")   # in thousands

        def per(ev):
            v = evs.get(ev, (None, 0))[0]
            return v / kreads if (v is not None and kreads == kreads and kreads) else float("nan")
        low = min([pc for (_, pc) in evs.values()] or [0.0])
        print("%-9d %-4s %8.1f%% %14.1f %14.1f %12.2f %12.3f %12.3f %12.4f  %.2f %%" % (
            tid, cpu_of.get(tid, "?"), 100 * cov, per("cycles"), per("instructions"), per("l1_hit"), per("l1_miss"), per("fb_hit"), per("l2_miss"), low))
        for ev, (v, pc) in evs.items():
            if v is None:
                problems.append("trial-g1 thread %d: %s was not counted" % (tid, ev))
            elif pc < 99.9:
                problems.append("trial-g1 thread %d: %s was counted %.1f %% of the time" % (tid, ev, pc))
        if not (0.5 <= cov <= 1.02):
            soft("trial-g1 thread %d: the window holds %.0f %% of the work of a run (need 50 to 102 %%)" % (tid, 100 * cov))
    if covs:
        print("coverage: %.1f to %.1f %% of the work of a whole run" % (100 * min(covs), 100 * max(covs)))
    pv = prog["trial-g1"]
    print("visit time under the counters: %.1f ns (stock pair without perf: %.1f ns)" % (pv.get("visit", float("nan")), p.get("visit", float("nan"))))

    print()
    print("== 3b. Event rates of the counter runs trial-g1, trial-g2, trial-g3 (all lab threads together)")
    print("per second and thread = events per visit x visits per second of a lab thread (from the visit time of the same run).")
    print("suggested count = the first prime that gives %d samples per second and thread or fewer (at least 101)." % TARGET)
    print("%-9s %-16s %16s %14s %16s %12s %12s %16s" % ("run", "event", "per 1,000 K reads", "per visit", "per s and thread", "count now", "samples/s", "suggested count"))
    rates = collections.OrderedDict()
    if st.get("all_loads", (None,))[0] and th:
        vis_cal = prog["trial-cal"].get("visit", float("nan"))
        rates["all_loads"] = (st["all_loads"][0] / (th * C.VISITS_RUN), "trial-cal")
    for n in ("trial-g1", "trial-g2", "trial-g3"):
        sg_ = C.read_stat(os.path.join(folder, n + ".stat"))
        sg_.pop(None, None)
        if len(sg_) != nlab:
            problems.append("%s: counter lines of %d threads, need %d" % (n, len(sg_), nlab))
        tot = collections.OrderedDict()
        for tid, evs in sg_.items():
            for ev, (v, pc) in evs.items():
                if v is None:
                    problems.append("%s thread %d: %s was not counted" % (n, tid, ev))
                    continue
                if pc < 99.9:
                    problems.append("%s thread %d: %s was counted %.1f %% of the time" % (n, tid, ev, pc))
                tot[ev] = tot.get(ev, 0.0) + v
        vis = tot.get("fp512", 0.0) / fpv if fpv == fpv and fpv else float("nan")
        for ev, v in tot.items():
            if ev in ("fp512",) or not vis or vis != vis:
                continue
            if ev not in rates:
                rates[ev] = (v / vis, n)
    vt = prog["trial-g1"].get("visit") or p.get("visit") or float("nan")
    suggest = collections.OrderedDict()
    for ev, (pervisit, n) in rates.items():
        per_s = pervisit * 1e9 / vt if vt == vt and vt else float("nan")
        cell_now = cell_rate = cell_sug = "-"
        if ev in SETTING and per_s == per_s:
            name_, now = SETTING[ev]
            sug = near_prime(per_s / TARGET)
            suggest[ev] = (name_, now, sug, per_s)
            cell_now, cell_rate, cell_sug = "%d" % now, "%.0f" % (per_s / now), "%d (%.0f/s)" % (sug, per_s / sug)
        print("%-9s %-16s %16.4f %14.4f %16.0f %12s %12s %16s" % (n, ev, pervisit / 1.024, pervisit, per_s, cell_now, cell_rate, cell_sug))

    print()
    print("== 4. Sample lists")
    for n in ("trial-mem", "trial-ld"):
        path = os.path.join(folder, n + ".txt.gz")
        if not os.path.exists(path):
            problems.append("%s: no sample list" % n)
            continue
        reg, starts = C.regions(prog[n])
        tids = {}
        try:
            for line in open(os.path.join(folder, n + ".tids")):
                f = line.split()
                if len(f) == 2:
                    tids[int(f[0])] = int(f[1])
        except OSError:
            pass
        stats = {}
        per_tid = collections.Counter()
        per_ev = collections.defaultdict(lambda: {"n": 0, "cls": collections.Counter(), "periods": collections.Counter(), "lat": 0.0, "ins": 0.0, "ins_n": 0, "lvl": collections.Counter()})
        other_tid = 0
        with pebs_parse.open_text(path) as fh:
            first = []
            for s in pebs_parse.samples(fh, stats):
                if len(first) < 2:
                    first.append(s)
                if tids and s["tid"] not in tids:
                    other_tid += 1
                    continue
                per_tid[s["tid"]] += 1
                e = per_ev[R.norm_event(s["event"])]
                e["n"] += 1
                e["periods"][s["period"]] += 1
                c = C.classify(reg, starts, s["addr"])[0] if s["addr"] else "no_address"
                e["cls"][c] += 1
                if c == "k":
                    e["lat"] += s.get("weight") or 0
                    if s.get("ins_lat") is not None:
                        e["ins"] += s["ins_lat"]
                        e["ins_n"] += 1
                    e["lvl"][s.get("lvl") or "?"] += 1
        bad_ex = stats.pop("bad_examples", None)
        print("%s: %s" % (n, ", ".join("%s %s" % (k, v) for k, v in stats.items())))
        print("   parse line of the run script: %s" % (open(os.path.join(folder, n + ".parse"), errors="replace").readline().strip()[:160] if os.path.exists(os.path.join(folder, n + ".parse")) else "none"))
        for s in first[:1]:
            print("   first sample as read: %s" % {k: (hex(v) if k in ("addr", "ip") and isinstance(v, int) else v) for k, v in s.items()})
        if bad_ex:
            print("   lines not understood, examples: %s" % [b[:120] for b in bad_ex[:2]])
        print("   samples of other threads: %d; samples per lab thread: %s" % (other_tid, " ".join("%d:%d" % (tids.get(t, -1), c) for t, c in sorted(per_tid.items(), key=lambda x: tids.get(x[0], -1)))))
        for ev, e in per_ev.items():
            per = list(e["periods"].most_common(3))
            print("   event %-15s samples %7d; counts between two samples (most frequent): %s" % (ev, e["n"], ", ".join("%s x %d" % (k, v) for k, v in per)))
            print("      per class: %s" % ", ".join("%s %d" % (c, k) for c, k in e["cls"].most_common()))
            if e["cls"].get("k"):
                print("      K-row loads: mean weight (cache latency) %.2f cycles%s; data source: %s" % (
                    e["lat"] / e["cls"]["k"], ", mean instruction latency %.2f cycles" % (e["ins"] / e["ins_n"]) if e["ins_n"] else ", no instruction latency",
                    ", ".join("%s %d" % (k, v) for k, v in e["lvl"].most_common(6))))
        if stats.get("samples", 0) < 1000 or stats.get("bad", 0) * 100 >= max(1, stats.get("lines", 0)):
            soft("%s: %d samples of %d lines, %d lines not understood (need 1,000 samples and less than 1 %% not understood)" % (
                n, stats.get("samples", 0), stats.get("lines", 0), stats.get("bad", 0)))
        if tids and len(per_tid) != len(tids):
            soft("%s: samples of %d lab threads, need %d" % (n, len(per_tid), len(tids)))
        if n == "trial-mem":
            nk = sum(e["cls"].get("k", 0) for e in per_ev.values())
            print("   K-row loads in the list: %d (the rule needs 10,000 per side over 2 runs, so 5,000 per run)" % nk)
            if nk < 5000:
                soft("trial-mem: %d K-row loads in one run (need 5,000 per run)" % nk)
        else:
            for ev in ("all_loads", "l1_miss", "stlb_hit_loads"):
                if ev not in per_ev:
                    notes.append("trial-ld: no sample of the event %s" % ev)
            for ev, e in per_ev.items():
                if len(e["periods"]) != 1:
                    problems.append("trial-ld: the event %s has %d different counts between two samples" % (ev, len(e["periods"])))
        pv = prog[n]
        print("   visit time under the sampling: %.1f ns" % pv.get("visit", float("nan")))
    print()
    print("== 5. Pair runs (both W places in one process; record section 14.7)")
    slow_w, fast_w = p["sides"][0]["w"] if p["sides"] else 2560, p["sides"][1]["w"] if len(p["sides"]) == 2 else 1088
    print("W places: slow %d, fast %d. Counted blocks = blocks of 2 batches (2 x 1,024 visits per lab thread)." % (slow_w, fast_w))
    print("3 errors = 3 counting errors of the difference slow - fast in percent of the fast value (est. from the sample numbers).")
    for n in ("trial-pmem", "trial-pld", "trial-plb", "trial-plc"):
        print()
        if n not in log:
            continue
        a = P.analyze(folder, n, slow_w, fast_w, log[n], desk)
        pp, f = a["prog"], a["facts"]
        print("%s: the program's own difference %s; visit %.1f ns; stream %s GB/s per thread" % (
            n, "%+.1f ns = %+.2f %% (standard error %.2f %%)" % (pp["diff_ns"], pp["diff_pct"], pp["se_pct"]) if pp["diff_pct"] is not None else "missing",
            pp.get("visit", float("nan")), pp["stream"]))
        if f.get("markers") is not None:
            nb = sum(a["place"][sg]["batches"] for sg in (1, -1)) if a["place"] else 0
            print("   samples %s (list: %s); of other threads %s; markers %d (%.1f per batch of all blocks); changes of the place %d; whole blocks %d: 2 batches %d, 1 batch %d, other length %d;" % (
                f.get("samples"), f.get("list_samples"), f.get("other_thread"), f["markers"],
                f["markers"] / max(1.0, f["double"] * 2.0 + f["single"] + f["other"]), f["changes"], f["blocks"], f["double"], f["single"], f["other"]))
            print("   markers that name the other place %d; batch length from the blocks %.3f ms (program: %.3f ms); counted batches slow %d, fast %d; samples in counted blocks %s" % (
                f["disagree"], f.get("batch_ms", float("nan")), pp.get("visit", float("nan")) * 1024 / 1e6, a["place"][1]["batches"] if a["place"] else 0,
                a["place"][-1]["batches"] if a["place"] else 0, f.get("samples_in_counted_blocks")))
        print("   stats line of perf: %s" % (", ".join("%s %d" % kv for kv in a["stats"].items()) if a.get("stats") else "none"))
        print("   counts between two samples (most frequent): %s" % "; ".join("%s: %s" % (ev, ", ".join("%s x %d" % kv for kv in d)) for ev, d in (a.get("periods") or {}).items()))
        if a["place"]:
            print("   %-15s %-6s %9s %9s %14s %14s %9s %9s" % ("event", "class", "smp slow", "smp fast", "slow /1000 K", "fast /1000 K", "diff %", "3 errors"))
            for ev in sorted(set(a["place"][1]["events"]) | set(a["place"][-1]["events"])):
                classes = [None] + ([c for c in ("k", "v", "q", "w", "qsrc", "s") if c in a["place"][1]["events"].get(ev, {}) or c in a["place"][-1]["events"].get(ev, {})])
                for c in classes:
                    vs_, es_, ns_ = P.rate(a["place"][1], ev, c)
                    vf_, ef_, nf_ = P.rate(a["place"][-1], ev, c)
                    if not (ns_ or nf_):
                        continue
                    print("   %-15s %-6s %9d %9d %14.4f %14.4f %9s %9s" % (
                        ev, c or "all", ns_, nf_, vs_, vf_, "%+.2f" % (100 * (vs_ / vf_ - 1)) if vf_ else "-",
                        "%.2f" % (300 * (es_ ** 2 + ef_ ** 2) ** 0.5 / vf_) if vf_ else "-"))
            if "mem" in a["place"][1]:
                for sg, word in ((1, "slow"), (-1, "fast")):
                    k = a["place"][sg]["mem"].get("k")
                    if k and k["w"]:
                        print("   K-row loads at the %s place: %d samples; not from L1 %.3f %%; from L2, L3 or memory %.3f %%; mean cache latency %.3f cycles%s" % (
                            word, k["n"], R.pct(k["w"] - k["L1"], k["w"]), R.pct(k["L2"] + k["L3"] + k["RAM"], k["w"]), R.per(k["lat"], k["w"]),
                            "; mean instruction latency %.3f cycles" % R.per(k["inslat"], k["lat_n"]) if k["lat_n"] else ""))
        for t in a["notes"]:
            notes.append("%s: %s" % (n, t))
        for t in a["problems"]:
            problems.append("%s: %s" % (n, t))

    print()
    print("== 6. Settings that the numbers above suggest for the part all")
    line = []
    if rows and full:
        line.append("CAP_DELAY=%.2f" % full[0])
    for ev, (name_, now, sug, per_s) in suggest.items():
        if ev == "all_loads":
            continue   # the count of the all-loads samples stays: it sets the number of markers of a pair run
        if not (0.5 * TARGET <= per_s / now <= 2.0 * TARGET):
            line.append("%s=%d" % (name_, sug))
    print("events whose count now gives fewer than %d or more than %d samples per second and thread get the suggested count:" % (0.5 * TARGET, 2 * TARGET))
    print("   %s" % (" ".join(line) if line else "(no change)"))
    print()
    for t in notes:
        print("NOTE: %s" % t)
    for t in problems:
        print("PROBLEM: %s" % t)
    print("TRIAL-OK" if not problems else "TRIAL-PROBLEMS: %d" % len(problems))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
