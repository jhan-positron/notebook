#!/usr/bin/env python3
"""amd-mech-20261130: write the result page of run window 1 on andoria-b1a3, second version (one HTML file).

Words: tron = the inference program under test. Pilot comparison = side A against side B by the time of one
attention layer, 4 or 8 pairs of runs, with the rule of the fix work (pilot-compare.py). Probe build = a test build
of tron, never merged. Stage = a part of one attention job of one worker. Completing worker = the worker whose
section is the last one of a KV head in an attention job. Tick = one tick of the CPU time stamp counter (2.4 GHz).

The first version (gen_window1_report.py) was written before tron's own timers were read by stage. This version
puts the timer results first. It takes the helpers, the forest plot and the sections on the scans, the stored
samples, the counters and the test program from the first version, and it reads every number from result files:
  andoria-b1a3/l2/logs/<name>.json          one pilot comparison (pilot-compare.py)
  andoria-b1a3/l2/logs/<run>.*.attnstats    tron's attention statistics of a run (stage-table.py, probe-table.py,
                                            class-table.py and block-table.py read the same files)
A part of the page whose files do not exist is left out. The prose is in window1_report_text2.py.

Usage: gen_window1_report2.py [output file]
"""
import importlib.util
import json
import os
import statistics
import sys
import time

E = "/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130"
R = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130"
B1 = R + "/andoria-b1a3"
L2 = B1 + "/l2"
OUT = sys.argv[1] if len(sys.argv) > 1 else R + "/window1-report.html"
TICKS_PER_US = 2400.0


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(E, file))
    mod = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(mod)
    sys.argv = argv
    return mod


old = load("gen1", "gen_window1_report.py")
st = load("stage_table", "stage-table.py")
pt = load("probe_table", "probe-table.py")
ct = load("class_table", "class-table.py")
bt = load("block_table", "block-table.py")
esc, text, hit = old.esc, old.text, old.hit
BLUE, ORANGE, GRAY, INK, MUTED, RULE = old.BLUE, old.ORANGE, old.GRAY, old.INK, old.MUTED, old.RULE
RED = "#d03b3b"

# The comparisons of the forest plot. Side A is offset 512, side B is 2,304.
old.ROWS = [
    ("One array has both roles: the loop writes it, the softmax step uses it", [
        ("build E (the first probe build)", ["v1-G-8pairs-c"]),
        ("build P, prefetch request off", ["p1-G-9301"]),
        ("build T, switch \"one array\"", ["ta-G-13101"]),
        ("build V", ["va-G-17101-8pairs", "va-G-17101"]),
        ("build Z (stage timers)", ["za-G-20101"]),
        ("build H (timers inside the kernel)", ["ha-G-21101"]),
        ("build J (record of the last worker)", ["ja-G-22101"]),
        ("build K (score array in another memory page)", ["ka-G-23101"]),
        ("build N (block timers in the loop)", ["na-G-26301"]),
        ("build D", ["da-G-27301"]),
    ]),
    ("One array, with a prefetch request 8 tokens ahead", [
        ("request for K rows and the first V data (build P)", ["p1-G-9401"]),
        ("request for K rows only (build V)", ["va-G-17201-8pairs", "va-G-17201"]),
        ("request for K rows only (build Z)", ["za-G-20301"]),
        ("request for the first V data only (build V)", ["va-G-17301-8pairs", "va-G-17301"]),
    ]),
    ("One array, one detail changed", [
        ("the 16 passes of the loop rotated by 8 (build T)", ["ta-G-13401-8pairs", "ta-G-13401"]),
        ("the softmax step rotated by 8 (build V)", ["va-G-17401-8pairs", "va-G-17401"]),
        ("the fill before the loop from the last head down (build N)", ["na-G-26201"]),
        ("request for the score lines, 4 tokens ahead (build N)", ["na-G-26101"]),
        ("memory fence at every key token (build D)", ["da-G-27201"]),
        ("fence lfence at every key token (build D)", ["db-G-27401"]),
    ]),
    ("The softmax step writes an array of its own (builds D and C)", [
        ("that array at 1,280, score array at 512 against 2,304", ["da-G-27101"]),
        ("score array at 512, that array at 512 against 1,280", ["db-G-27501"]),
        ("score array at 2,304, that array at 512 against 1,280", ["db-G-27601"]),
        ("the same in build C", ["cb-G-31101"]),
        ("the same, 16 lines read after the array on both sides", ["cb-G-31201"]),
        ("extra reads alone: they end 8 lines after a page start, or 8 before", ["cb-G-31301"]),
    ]),
    ("Two arrays: the loop writes one, the softmax step uses the other", [
        ("only the array of the loop at 512 (build Q)", ["qa-G-10101-8pairs", "qa-G-10101"]),
        ("only the array of the softmax step at 512 (build Q)", ["qa-G-10201-8pairs", "qa-G-10201"]),
        ("the same, with the fill before the loop on it (build T)", ["ta-G-13201-8pairs", "ta-G-13201"]),
        ("both arrays at 512 (build Q)", ["qd-G-10301-8pairs", "qd-G-10301"]),
    ]),
    ("What the request costs at the fast place (both sides at 2,304)", [
        ("request on against request off (build P)", ["p1-G-9501-8pairs", "p1-G-9501"]),
    ]),
]


def runs(cell, arm, first, n=4):
    a = ["%s__%s__p%d" % (cell, arm, first + 2 * i) for i in range(n)]
    b = ["%s__%s__p%d" % (cell, arm, first + 2 * i + 1) for i in range(n)]
    return a, b


def have(run):
    return any(f.startswith(run + ".") and f.endswith(".attnstats") for f in LOGS)


LOGS = set(os.listdir(L2 + "/logs"))


def stage_pairs(cell, arm, first, n=4):
    """Per pair: the stage values of side A and side B (stage-table.py), per job where it is a sum of the workers."""
    a, b = runs(cell, arm, first, n)
    out = []
    for ra, rb in zip(a, b):
        if not (have(ra) and have(rb)):
            continue
        va, vb = st.run_values(L2, ra, "decode_like"), st.run_values(L2, rb, "decode_like")
        if va and vb:
            out.append((va, vb))
    return out


def mean_sd(pairs, fn):
    a = [fn(p[0]) for p in pairs]
    b = [fn(p[1]) for p in pairs]
    d = [x - y for x, y in zip(a, b)]
    return statistics.fmean(a), statistics.fmean(b), statistics.fmean(d), (statistics.stdev(d) if len(d) > 1 else 0.0), len(d)


def per_job(key):
    return lambda v: v[key] / v["jobs (one per worker and minibatch)"]


STAGES = [("stage entry, sum of the workers", "wait for the query vectors"),
          ("stage ready, sum of the workers", "ready pass (own work)"),
          ("stage upstream, sum of the workers", "wait for the new K/V rows"),
          ("stage pending, sum of the workers", "pending pass (own work)"),
          ("stage join, sum of the workers", "join: wait for the last worker, then merge")]


def probe_pairs(cell, arm, first, leaf, n=4):
    a, b = runs(cell, arm, first, n)
    out = []
    for ra, rb in zip(a, b):
        da, db = pt.read(L2, ra, "decode_like", leaf=leaf), pt.read(L2, rb, "decode_like", leaf=leaf)
        if da and db:
            out.append((da, db))
    return out


def chart_lanes(sp, crit):
    """Wall-clock lanes of one layer period, to scale. sp = stage pairs of one build, crit = probe2 pairs."""
    f = lambda key: mean_sd(sp, per_job(key))
    t4 = mean_sd(sp, lambda v: v["T4 layer period"])
    t3 = mean_sd(sp, lambda v: v["T3 wall of the job on worker 0"])
    entry, ready, up, pend, join = [f(k) for k, _ in STAGES]
    t5 = mean_sd(sp, lambda v: v["T5 join wait, sum of the workers"] / v["jobs (one per worker and minibatch)"])
    cr = lambda i: mean_sd(crit, lambda d: d["crit_ready"][i] / max(d["crit_ready"][0], 1))
    c_end, c_entry, c_ready = cr(1), cr(2), cr(3)
    W, left, right, top, lane, gap = 860, 172, 20, 46, 30, 34
    total = t4[0] * 1.02
    x = lambda v: left + (W - left - right) * v / total
    H = top + 3 * (lane + gap) + 56
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="One layer period of Muse Glimmer on worker 0, on a typical worker and on the worker that finishes last, to scale">' % (W, H)]
    for us_tick in range(0, int(total / TICKS_PER_US) + 1, 50):
        v = us_tick * TICKS_PER_US
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s"/>' % (x(v), top - 8, x(v), H - 40, RULE))
        s.append(text(x(v), H - 24, "%d us" % us_tick, 11, "middle", MUTED))
    s.append(text((left + W - right) / 2, H - 8, "time since the entry of the attention job, fast offset; red = what the slow offset adds", 11, "middle", MUTED))

    def block(y, a, b, kind, label, tip):
        w = max(x(b) - x(a), 0.8)
        if kind == "work":
            s.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"/>' % (x(a), y, w, lane, BLUE))
        elif kind == "red":
            s.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"/>' % (x(a), y - 3, max(w, 2.0), lane + 6, RED))
        else:
            s.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#ffffff" stroke="%s" stroke-dasharray="4 3"/>' % (x(a), y, w, lane, GRAY))
        if label and w > 60:
            s.append(text(x(a) + w / 2, y + lane / 2 + 4, label, 11, "middle", "#ffffff" if kind == "work" else MUTED))
        s.append(hit(x(a), y, max(w, 6), lane, tip))

    us = lambda v: "%.1f us" % (v / TICKS_PER_US)
    # lane 1: the layer period as worker 0 sees it
    y = top
    s.append(text(left - 10, y + 13, "Worker 0", 12, "end", INK, 600))
    s.append(text(left - 10, y + 27, "one layer period", 10, "end", MUTED))
    block(y, 0, t3[1], "wait", "attention job (%s)" % us(t3[1]), "The attention job as worker 0 sees it (T3): %s ticks at the fast offset, %+.0f ticks at the slow offset" % ("{:,.0f}".format(t3[1]), t3[2]))
    block(y, t3[1], t4[1], "wait", "rest of the layer: cards and other host work (%s)" % us(t4[1] - t3[1]), "From the end of the job to the entry of the next one: %s ticks at the fast offset, %+.0f ticks at the slow offset" % ("{:,.0f}".format(t4[1] - t3[1]), (t4[2] - t3[2])))
    # lane 2: a typical worker
    y += lane + gap
    s.append(text(left - 10, y + 13, "A typical worker", 12, "end", INK, 600))
    s.append(text(left - 10, y + 27, "mean of all workers", 10, "end", MUTED))
    t = 0.0
    block(y, t, t + entry[1], "wait", "waits for the query vectors (%s)" % us(entry[1]), "Stage entry: %s ticks, slow minus fast %+.0f" % ("{:,.0f}".format(entry[1]), entry[2]))
    t += entry[1]
    block(y, t, t + ready[1], "work", "ready pass", "Ready pass: %s ticks, slow minus fast %+.0f" % ("{:,.0f}".format(ready[1]), ready[2]))
    t += ready[1]
    block(y, t, t + up[1] + pend[1], "work", "", "Wait for the new K/V rows and pending pass: %s ticks, slow minus fast %+.0f" % ("{:,.0f}".format(up[1] + pend[1]), up[2] + pend[2]))
    t += up[1] + pend[1]
    block(y, t, t + t5[1], "wait", "", "Join wait for the last worker: %s ticks at the fast offset" % "{:,.0f}".format(t5[1]))
    block(y, t + t5[1], t + t5[1] + t5[2], "red", "", "The slow offset adds %s ticks of waiting" % "{:,.0f}".format(t5[2]))
    block(y, t + t5[1] + t5[2], t + join[1] + t5[2], "work", "", "Merge of the results after the wait: %s ticks" % "{:,.0f}".format(join[1] - t5[1]))
    s.append(text(x(t + join[1]) + 14, y + 13, "waits %s for the last worker," % us(t5[1]), 11, "start", MUTED))
    s.append(text(x(t + join[1]) + 14, y + 27, "%+.1f us at the slow offset" % (t5[2] / TICKS_PER_US), 11, "start", RED, 600))
    # lane 3: the worker that finishes last
    y += lane + gap
    s.append(text(left - 10, y + 13, "The last worker", 12, "end", INK, 600))
    s.append(text(left - 10, y + 27, "of a KV head", 10, "end", MUTED))
    block(y, 0, c_entry[1], "wait", "waits for the query vectors", "Stage entry of the worker that completes a KV head: %s ticks" % "{:,.0f}".format(c_entry[1]))
    block(y, c_entry[1], c_entry[1] + c_ready[1], "work", "ready pass (%s)" % us(c_ready[1]), "Its ready pass: %s ticks at the fast offset" % "{:,.0f}".format(c_ready[1]))
    block(y, c_entry[1] + c_ready[1], c_entry[1] + c_ready[1] + c_ready[2], "red", "", "At the slow offset its ready pass is %s ticks longer" % "{:,.0f}".format(c_ready[2]))
    s.append(text(x(c_end[1]) + 14, y + 13, "its ready pass is %+.1f us longer" % (c_ready[2] / TICKS_PER_US), 11, "start", RED, 600))
    s.append(text(x(c_end[1]) + 14, y + 27, "at the slow offset (%+.1f %%)" % (100.0 * c_ready[2] / c_ready[1]), 11, "start", RED, 600))
    s.append("</svg>")
    facts = {"t4": t4, "t3": t3, "entry": entry, "ready": ready, "up": up, "pend": pend, "join": join, "t5": t5, "c_end": c_end, "c_ready": c_ready, "c_entry": c_entry}
    return "".join(s), facts


def chart_delta(rows, unit, lo, hi, step, aria, fmt="%+.0f", short="ticks", axis=None):
    """Horizontal dots with a line of one standard error to each side. rows: (group or None, label, mean, sd, n, tip)."""
    W, left, right, top = 860, 372, 160, 34
    H = top + 26 * len(rows) + 22 * sum(1 for r in rows if r[0]) + 34
    x = lambda v: left + (W - left - right) * (min(max(v, lo), hi) - lo) / float(hi - lo)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, esc(aria))]
    v = lo
    while v <= hi + 1e-9:
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="%s"/>' % (x(v), top - 8, x(v), H - 30, "#aab3bd" if abs(v) < 1e-9 else RULE, "1.2" if abs(v) < 1e-9 else "1"))
        s.append(text(x(v), H - 14, "{:+,.0f}".format(v) if abs(v) > 1e-9 else "0", 11, "middle", MUTED))
        v += step
    s.append(text(x(0), top - 16, axis or ("slow offset minus fast offset, %s" % unit), 11, "middle", MUTED))
    y = top
    for group, label, m, sd, n, tip in rows:
        if group:
            y += 22
            s.append(text(10, y - 6, group, 12, "start", INK, 600))
        y += 26
        se = sd / max(n, 1) ** 0.5
        color = ORANGE if abs(m) > 2 * se and abs(m) > 0 else BLUE
        s.append(text(left - 12, y - 4, label, 11, "end"))
        s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (x(m - se), y - 8, x(m + se), y - 8, color))
        s.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(m), y - 8, color))
        s.append(text(W - right + 12, y - 4, "{:+,.0f} {}".format(m, short), 11, "start", INK, 600 if color == ORANGE else 400))
        s.append(hit(0, y - 21, W, 26, tip))
    s.append("</svg>")
    return "".join(s)


PLACES = ["first visit of a call", "second visit", "third visit", "every later visit"]


def chart_runs(groups, lo, hi, step, unit, aria, ref_band=None):
    """Horizontal dot plot of single runs. groups: (group label, [(setting label, [value of each run], tip)]).
    One small dot per run, a tick at the mean of the runs, the mean as a number at the right."""
    W, left, right, top = 860, 372, 110, 34
    n_rows = sum(len(g[1]) for g in groups)
    H = top + 26 * n_rows + 22 * len(groups) + 40
    x = lambda v: left + (W - left - right) * (min(max(v, lo), hi) - lo) / float(hi - lo)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s">' % (W, H, esc(aria))]
    if ref_band:
        s.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#eef2f6"/>' % (x(ref_band[0]), top - 8, x(ref_band[1]) - x(ref_band[0]), H - 30 - top + 8))
    v = lo
    while v <= hi + 1e-9:
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s"/>' % (x(v), top - 8, x(v), H - 30, RULE))
        s.append(text(x(v), H - 14, "%g" % v, 11, "middle", MUTED))
        v += step
    s.append(text((left + W - right) / 2.0, top - 16, unit, 11, "middle", MUTED))
    y = top
    for group, rows in groups:
        y += 22
        s.append(text(10, y - 6, group, 12, "start", INK, 600))
        for label, vals, tip in rows:
            y += 26
            m = statistics.fmean(vals)
            color = ORANGE if ref_band and m > ref_band[1] else BLUE
            s.append(text(left - 12, y - 4, label, 11, "end"))
            s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.5"/>' % (x(m), y - 15, x(m), y - 1, color))
            for val in vals:
                s.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (x(val), y - 8, color))
            s.append(text(W - right + 12, y - 4, "%.1f %%" % m, 11, "start", INK, 600 if color == ORANGE else 400))
            s.append(hit(0, y - 21, W, 26, tip))
    s.append("</svg>")
    return "".join(s)


def chart_place(rows):
    """Strip plot: one row per place of a visit in its call, one dot per comparison.
    rows: (label, is_control, [difference of the visit time for the four places])."""
    W, left, right, top, rowh = 860, 170, 150, 44, 62
    H = top + rowh * 4 + 56
    lo, hi = -1000.0, 1000.0
    x = lambda v: left + (W - left - right) * (min(max(v, lo), hi) - lo) / (hi - lo)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Change of the time of a ready page visit between side A and side B, by the place of the visit in its call">' % (W, H)]
    v = lo
    while v <= hi + 1e-9:
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="%s"/>' % (x(v), top - 6, x(v), H - 50, "#aab3bd" if abs(v) < 1e-9 else RULE, "1.2" if abs(v) < 1e-9 else "1"))
        s.append(text(x(v), H - 34, "{:+,.0f}".format(v) if abs(v) > 1e-9 else "0", 11, "middle", MUTED))
        v += 250
    s.append(text(x(-500), top - 18, "faster on side A", 11, "middle", MUTED))
    s.append(text(x(500), top - 18, "slower on side A", 11, "middle", MUTED))
    s.append(text(x(0), H - 2, "side A minus side B, ticks per page visit", 11, "middle", MUTED))
    eff = [r for r in rows if not r[1]]
    for q in range(4):
        yc = top + rowh * q + rowh / 2.0
        s.append(text(left - 12, yc + 4, PLACES[q], 12, "end", INK, 600))
        if q:
            s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s"/>' % (10, top + rowh * q, W - 10, top + rowh * q, RULE))
        for i, (label, control, d) in enumerate(rows):
            yy = yc + (i - (len(rows) - 1) / 2.0) * (rowh - 22) / max(len(rows) - 1, 1)
            s.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (x(d[q]), yy, GRAY if control else ORANGE))
            s.append(hit(x(d[q]) - 7, yy - 5, 14, 10, "%s, %s: %+.0f ticks per visit" % (label, PLACES[q], d[q])))
        m = statistics.fmean(r[2][q] for r in eff)
        s.append(text(W - right + 12, yc + 4, "mean {:+,.0f} ticks".format(m), 11, "start", INK, 600))
    s.append("</svg>")
    return "".join(s)


def place_rows(items):
    """items: (label, arm, first pass, is_control). The visit time by place: mean over the pairs of side A minus side B."""
    out, tab = [], []
    for label, arm, first, control in items:
        pp = probe_pairs("G", arm, first, "_probe")
        if len(pp) < 2:
            continue
        d, a_, b_ = [], [], []
        for q in range(4):
            fn = lambda x, q=q: x["seq_cycles_ready"][q] / max(x["seq_visits_ready"][q], 1)
            va, vb, vd, vsd, n = mean_sd(pp, fn)
            d.append(vd); a_.append(va); b_.append(vb)
        out.append((label, control, d))
        tab.append([esc(label)] + ["%s | %s" % (num(b_[q]), sgn(d[q])) for q in range(4)] + ["%d" % len(pp)])
    return out, tab


def escan_points(first=30000, count=32, step=128, arm="D"):
    """The scan ES: one run per offset of e_pages. Per offset: layer time, join wait per job, share of long blocks
    (3,072 ticks and more) among all blocks of 16 key tokens, loop ticks per ready visit."""
    ss = load("scan_summary", "b1a3/scan-summary.py")
    out = []
    for k in range(count):
        run = "G__%s__p%d" % (arm, first + k)
        rec = ss.run_record(L2, "G", arm, first + k)
        d = bt.read(L2, run, "decode_like", "_probe5")
        c = ct.read(L2, run, "decode_like")
        q = pt.read(L2, run, "decode_like")
        if not rec or not rec.get("layer_us") or not d or not c:
            continue
        tot = [sum(d["blk_hist_%d" % b][i] for b in range(4)) for i in range(32)]
        share = 100.0 * sum(tot[12:]) / max(sum(tot), 1)
        loop = q["phase_cycles_ready"][1] / max(sum(q["fill_visits_ready"]), 1) if q else float("nan")
        out.append((k * step, rec["layer_us"], c["T5 per job"], share, loop))
    return out


def chart_escan(pts):
    W, H, left, right, top, bottom = 860, 330, 56, 24, 40, 46
    lo, hi = 7.0, 14.5
    x = lambda o: left + (W - left - right) * o / 4096.0
    y = lambda v: top + (H - top - bottom) * (hi - v) / (hi - lo)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Share of slow blocks of the loop over the offset of the array that the softmax step writes">' % (W, H)]
    s.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#fbeee0"/>' % (x(-48), top, x(688) - x(-48), H - top - bottom))
    s.append(text(x(-40), top - 8, "slow range of tron as it is: 0 to 640", 11, "start", INK, 600))
    v = 7
    while v <= 14:
        s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s"/>' % (left, y(v), W - right, y(v), RULE))
        s.append(text(left - 6, y(v) + 4, "%d %%" % v, 11, "end", MUTED))
        v += 1
    for o in range(0, 4097, 512):
        s.append(text(x(o), H - bottom + 16, "{:,}".format(o), 11, "middle", MUTED))
    s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-dasharray="4 4"/>' % (x(2304), top, x(2304), H - bottom, GRAY))
    s.append(text(x(2304) + 6, top + 12, "the score array and the query copies lie at 2,304", 11, "start", MUTED))
    s.append(text((left + W - right) / 2, H - 8, "offset of the array that the softmax step writes, in bytes after a memory page boundary", 11, "middle", MUTED))
    s.append(text(12, 14, "share of the blocks of 16 key tokens that take 3,072 ticks and more (one run per point)", 11, "start", MUTED))
    s.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (BLUE, " ".join("%.1f,%.1f" % (x(p[0]), y(p[3])) for p in pts)))
    for o, us, t5, share, loop in pts:
        s.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(o), y(share), BLUE))
        s.append(hit(x(o) - 9, top, 18, H - top - bottom, "offset %s: %.2f %% slow blocks, layer time %.2f us, loop %s ticks per visit" % ("{:,}".format(o), share, us, "{:,.0f}".format(loop))))
    top3 = max(pts, key=lambda p: p[3])
    low3 = min(pts, key=lambda p: p[3])
    s.append(text(x(top3[0]) + 10, y(top3[3]) - 6, "%.1f %% at %s" % (top3[3], "{:,}".format(top3[0])), 11, "start", INK, 600))
    s.append(text(x(low3[0]), y(low3[3]) + 18, "%.1f %% at %s" % (low3[3], "{:,}".format(low3[0])), 11, "middle", INK, 600))
    s.append("</svg>")
    return "".join(s)


def table(head, rows):
    h = "".join("<th%s>%s</th>" % (" class=num" if i else "", esc(c)) for i, c in enumerate(head))
    b = "".join("<tr>%s</tr>" % "".join("<td%s>%s</td>" % (" class=num" if i else "", c) for i, c in enumerate(r)) for r in rows)
    return '<div class="scroll"><table><tr>%s</tr>%s</table></div>' % (h, b)


def num(v, digits=0):
    return "{:,.{d}f}".format(v, d=digits)


def sgn(v, digits=0):
    return "{:+,.{d}f}".format(v, d=digits)


def main():
    P = {}
    exec(open(os.path.join(E, "window1_report_text2.py")).read(), P)
    forest, ftable = old.chart_forest()
    ctab = "".join("<tr><td>%s</td><td>%s</td><td class=num>%.2f</td><td class=num>%.2f</td><td class=num>%+.2f</td><td class=num>%+.2f to %+.2f</td><td class=num>%d</td><td>%s</td><td class=num>%.1f | %.1f</td></tr>" % (
        esc(g.split(":")[0]), esc(label), statistics.fmean(r["layer_us"] for r in d["a"]), statistics.fmean(r["layer_us"] for r in d["b"]), d["mean_us"],
        d["interval_us"][0], d["interval_us"][1], d["pairs"], esc(d["verdict"]), d["refs"]["x"]["span_us"], d["refs"]["y"]["span_us"]) for g, label, d in ftable)
    busy = max(r.get("busy_before") or 0 for _, _, d in ftable for r in d["a"] + d["b"])

    # llama-3.1-8b: the comparisons by the rule, as a table
    lrows = []
    for label, files in (("build P, one array, no request: 1,280 against 3,072", ["p1-L-9601"]),
                         ("build P, one array, request 8 tokens ahead: 1,280 against 3,072", ["p1-L-9701"]),
                         ("build P, at 3,072: request on against request off", ["p1-L-9801"]),
                         ("build X, one array, no request: 1,280 against 3,072", ["dl-L-28201"]),
                         ("build X, softmax array at 1,280 against 3,072, score array at 3,072", ["dl-L-28301"])):
        d = old.comparison(files)
        if d:
            lrows.append([esc(label), "%.2f" % statistics.fmean(r["layer_us"] for r in d["a"]), "%.2f" % statistics.fmean(r["layer_us"] for r in d["b"]),
                          "%+.2f" % d["mean_us"], "%+.2f to %+.2f" % tuple(d["interval_us"]), "%d" % d["pairs"], esc(d["verdict"])])
    llama = table(["Setting", "Side A, us", "Side B, us", "A - B, us", "97.5 % interval, us", "Pairs", "Verdict"], lrows) if lrows else ""

    # stage timers, build by build
    builds = [("Z", 20101, "build Z"), ("H", 21101, "build H"), ("J", 22101, "build J"), ("K", 23101, "build K"), ("N", 26301, "build N")]
    sp = {arm: stage_pairs("G", arm, first) for arm, first, _ in builds}
    sp = {k: v for k, v in sp.items() if len(v) >= 2}
    crit = {arm: probe_pairs("G", arm, first, "_probe2") for arm, first, _ in builds}
    crit = {k: v for k, v in crit.items() if len(v) >= 2}
    lanes, facts = chart_lanes(sp["J"], crit["J"]) if "J" in sp and "J" in crit else ("", None)

    srows, stab = [], []
    for arm, first, name in builds:
        if arm not in sp:
            continue
        for i, (key, label) in enumerate(STAGES):
            a, b, d, sd, n = mean_sd(sp[arm], per_job(key))
            srows.append((name + ", per worker and layer" if i == 0 else None, label, d, sd, n,
                          "%s, %s: %s ticks at the slow offset, %s at the fast offset, difference %+.0f (standard deviation of the %d pair differences %.0f)" % (name, label, num(a), num(b), d, n, sd)))
            stab.append([esc(name), esc(label), num(a), num(b), sgn(d), num(sd), "%d" % n])
    stage_chart = chart_delta(srows, "ticks per worker", -1000, 6000, 1000, "Change of each stage of an attention job between the slow and the fast offset, per worker") if srows else ""

    # the completing worker (ready pass completions)
    crows, ctab2 = [], []
    names = {1: "the KV head is complete, after the entry of the job", 3: "ready pass of the last worker", 10: "its time inside the kernel", 12: "its last page visit", 13: "its decrement of the section counter"}
    for arm, first, name in builds:
        if arm not in crit:
            continue
        for j, i in enumerate((1, 3, 10, 12, 13)):
            a, b, d, sd, n = mean_sd(crit[arm], lambda x, i=i: x["crit_ready"][i] / max(x["crit_ready"][0], 1))
            crows.append((name if j == 0 else None, names[i], d, sd, n, "%s, %s: %s ticks at the slow offset, %s at the fast offset, difference %+.0f (sd of the pairs %.0f)" % (name, names[i], num(a), num(b), d, sd)))
            ctab2.append([esc(name), esc(names[i]), num(a), num(b), sgn(d), num(sd), "%d" % n])
        va, vb, vd, vsd, n = mean_sd(crit[arm], lambda x: x["crit_ready"][6] / max(x["crit_ready"][0], 1))
        ctab2.append([esc(name), "page visits of the last worker in its ready pass", num(va, 2), num(vb, 2), sgn(vd, 2), num(vsd, 2), "%d" % n])
    crit_chart = chart_delta(crows, "ticks", -2000, 10000, 2000, "The worker that completes a KV head last: slow offset against fast offset") if crows else ""

    # phases of a ready visit (builds with timers inside the kernel)
    prow, ptab = [], []
    phase_names = ["fill and query copies", "dot-product loop", "softmax step and V sum"]
    for arm, first, name in builds:
        pp = probe_pairs("G", arm, first, "_probe")
        if len(pp) < 2:
            continue
        vis = lambda d: sum(d["fill_visits_ready"])
        for j in range(3):
            a, b, d, sd, n = mean_sd(pp, lambda x, j=j: x["phase_cycles_ready"][j] / vis(x))
            prow.append((name + ", ready pass, per page visit" if j == 0 else None, phase_names[j], d, sd, n, "%s, %s: %s against %s ticks per visit, difference %+.1f (sd of the pairs %.1f)" % (name, phase_names[j], num(a, 1), num(b, 1), d, sd)))
            ptab.append([esc(name), esc(phase_names[j]), num(a, 1), num(b, 1), sgn(d, 1), num(sd, 1), "%d" % n])
        a, b, d, sd, n = mean_sd(pp, lambda x: sum(x["phase_cycles_ready"]) / vis(x))
        prow.append((None, "the whole visit", d, sd, n, "%s, whole ready visit: %s against %s ticks, difference %+.1f (sd of the pairs %.1f)" % (name, num(a, 1), num(b, 1), d, sd)))
        ptab.append([esc(name), "the whole visit", num(a, 1), num(b, 1), sgn(d, 1), num(sd, 1), "%d" % n])
    phase_chart = chart_delta(prow, "ticks per visit", -300, 500, 100, "Phases of a ready page visit: slow offset against fast offset") if prow else ""

    # visit classes of build K
    class_chart, class_tab = "", ""
    a, b = runs("G", "K", 23101)
    cp = [(ct.read(L2, x, "decode_like"), ct.read(L2, y, "decode_like")) for x, y in zip(a, b)]
    cp = [(x, y) for x, y in cp if x and y and x["ready"] and y["ready"]]
    if len(cp) >= 2:
        rows, trows = [], []
        for c, cname in enumerate(ct.CLASSES):
            if statistics.fmean(p[0]["ready"]["cls_visits"][c] for p in cp) < 1000:
                continue
            fn = lambda d, c=c: d["ready"]["cls_loop_cycles"][c] / max(d["ready"]["cls_visits"][c], 1)
            va, vb, vd, vsd, n = mean_sd(cp, fn)
            group = {0: "by the address class of the K rows (bits 15 and 16)", 4: "by user", 12: "by the age of the page"}.get(c)
            rows.append((group, cname.replace("quarter", "class").replace("pages", "pages back"), vd, vsd, n, "%s: loop %s against %s ticks per visit, difference %+.0f (sd of the pairs %.0f)" % (cname, num(va), num(vb), vd, vsd)))
            trows.append([esc(cname), num(va), num(vb), sgn(vd), num(vsd)])
        class_chart = chart_delta(rows, "ticks of the loop per visit", -100, 700, 100, "Slowdown of the dot-product loop by class of page visit, build K")
        class_tab = table(["Class of visit", "Loop at 512, ticks", "Loop at 2,304, ticks", "Difference", "sd of the pairs"], trows)

    # scan of the page shift (build K)
    shift_html = ""
    ss = load("scan_summary", "b1a3/scan-summary.py")
    pts = []
    for k in (0, 1, 2, 3, 4, 6, 8, 12, 16, 24, 31):
        ra, rb = ss.run_record(L2, "G", "K", 24000 + 2 * k), ss.run_record(L2, "G", "K", 24001 + 2 * k)
        ca, cb = ct.read(L2, "G__K__p%d" % (24000 + 2 * k), "decode_like"), ct.read(L2, "G__K__p%d" % (24001 + 2 * k), "decode_like")
        if ra and rb and ra.get("layer_us") and rb.get("layer_us") and ca and cb and ca["ready"] and cb["ready"]:
            loop = lambda d: sum(d["ready"]["cls_loop_cycles"][:4]) / max(sum(d["ready"]["cls_visits"][:4]), 1)
            pts.append((k, ra["layer_us"], rb["layer_us"], loop(ca), loop(cb)))
    if len(pts) >= 6:
        W, H, left, right, top, bottom = 860, 300, 56, 24, 22, 46
        hi = max(p[1] - p[2] for p in pts) + 1.0
        lo = min(min(p[1] - p[2] for p in pts) - 1.0, -1.0)
        x = lambda k: left + (W - left - right) * k / 31.0
        y = lambda v: top + (H - top - bottom) * (hi - v) / (hi - lo)
        s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Difference of the layer time between the two offsets over the page shift of the score array">' % (W, H)]
        s.append('<rect x="%d" y="%.1f" width="%d" height="%.1f" fill="#eef2f6"/>' % (left, y(2.6), W - left - right, y(-2.6) - y(2.6) if lo <= -2.6 else y(lo) - y(2.6)))
        v = int(lo)
        while v <= hi:
            s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s"/>' % (left, y(v), W - right, y(v), "#aab3bd" if v == 0 else RULE))
            s.append(text(left - 6, y(v) + 4, "%+d" % v if v else "0", 11, "end", MUTED))
            v += 1
        for k, la, lb, _, _ in pts:
            s.append(text(x(k), H - bottom + 16, "%d" % k, 11, "middle", MUTED))
        s.append(text((left + W - right) / 2, H - 8, "score array moved by this many whole memory pages", 11, "middle", MUTED))
        s.append(text(12, top - 8, "layer time at offset 512 minus layer time at 2,304, in us (one run each)", 11, "start", MUTED))
        s.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (ORANGE, " ".join("%.1f,%.1f" % (x(p[0]), y(p[1] - p[2])) for p in pts)))
        for k, la, lb, qa, qb in pts:
            s.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(k), y(la - lb), ORANGE))
            s.append(hit(x(k) - 10, y(la - lb) - 10, 20, 20, "page shift %d: %.2f us at offset 512, %.2f us at 2,304, difference %+.2f us; loop %+.0f ticks per visit" % (k, la, lb, la - lb, qa - qb)))
        s.append(text(x(pts[-1][0]) - 8, y(pts[-1][1] - pts[-1][2]) - 10, "%+.1f us" % (pts[-1][1] - pts[-1][2]), 11, "end", INK, 600))
        s.append(text(x(pts[0][0]) + 8, y(pts[0][1] - pts[0][2]) - 10, "%+.1f us" % (pts[0][1] - pts[0][2]), 11, "start", INK, 600))
        s.append("</svg>")
        d = [p[1] - p[2] for p in pts]
        shift_html = P["SHIFT"].replace("[[chart]]", "".join(s)).replace("[[min]]", "%+.2f" % min(d)).replace("[[max]]", "%+.2f" % max(d)).replace("[[n]]", "%d" % len(pts)).replace(
            "[[table]]", table(["Page shift", "Layer time at 512, us", "Layer time at 2,304, us", "Difference, us", "Loop per visit at 512, ticks", "At 2,304", "Difference"],
                               [["%d" % k, "%.2f" % la, "%.2f" % lb, "%+.2f" % (la - lb), num(qa), num(qb), sgn(qa - qb)] for k, la, lb, qa, qb in pts]))

    # block times of build L
    block_html = ""
    def block_pairs(first):
        a, b = runs("G", "N", first)
        got = [(bt.read(L2, x, "decode_like", "_probe5"), bt.read(L2, y, "decode_like", "_probe5")) for x, y in zip(a, b)]
        return [(x, y) for x, y in got if x and y]
    bp = block_pairs(26301)
    bp_req = block_pairs(26101)
    if len(bp) >= 2:
        ha = [[sum(p[0]["blk_hist_%d" % k][i] for p in bp) for i in range(32)] for k in range(4)]
        hb = [[sum(p[1]["blk_hist_%d" % k][i] for p in bp) for i in range(32)] for k in range(4)]
        ta, tb = [sum(h[i] for h in ha) for i in range(32)], [sum(h[i] for h in hb) for i in range(32)]
        na, nb = float(sum(ta)), float(sum(tb))
        W, H, left, right, top, bottom = 860, 300, 56, 24, 22, 46
        last = max(i for i in range(32) if ta[i] + tb[i] > 0.0005 * (na + nb))
        hi = max(max(ta) / na, max(tb) / nb) * 100.0 * 1.1
        x = lambda i: left + (W - left - right) * i / float(last + 1)
        y = lambda v: top + (H - top - bottom) * (hi - v) / hi
        bw = (W - left - right) / float(last + 1) / 2.0 - 1.5
        s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Histogram of the duration of one block of 16 key tokens of the loop, slow offset and fast offset">' % (W, H)]
        for v in range(0, int(hi) + 1, 5):
            s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s"/>' % (left, y(v), W - right, y(v), RULE))
            s.append(text(left - 6, y(v) + 4, "%d %%" % v, 11, "end", MUTED))
        for i in range(last + 1):
            pa, pb = 100.0 * ta[i] / na, 100.0 * tb[i] / nb
            s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x(i) + 1, y(pa), bw, y(0) - y(pa), ORANGE))
            s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x(i) + bw + 3, y(pb), bw, y(0) - y(pb), BLUE))
            s.append(hit(x(i), top, x(1) - x(0), H - top - bottom, "blocks of %s to %s ticks: %.2f %% of the blocks at offset 512, %.2f %% at 2,304" % (num(256 * i), num(256 * i + 255), pa, pb)))
            if i % 2 == 0:
                s.append(text(x(i) + bw + 1, H - bottom + 16, num(256 * i), 10, "middle", MUTED))
        s.append(text((left + W - right) / 2, H - 8, "duration of one block of 16 key tokens (one memory page of K rows), in ticks", 11, "middle", MUTED))
        s.append(text(12, top - 8, "share of the blocks", 11, "start", MUTED))
        s.append("</svg>")
        rows = []
        for k in range(4):
            fa = lambda d, k=k: d["blk_cycles"][k] / max(d["blk_count"][k], 1)
            va, vb, vd, vsd, n = mean_sd(bp, fa)
            med = bt.median_class(hb[k])
            lim = min((3 * (med + 1) + 1) // 2, 31)
            sh = lambda d, k=k, lim=lim: 100.0 * sum(d["blk_hist_%d" % k][lim:]) / max(sum(d["blk_hist_%d" % k]), 1)
            sa, sb2, sd2, ssd, _ = mean_sd(bp, sh)
            rows.append(["tokens %d to %d" % (16 * k, 16 * k + 15), num(va, 1), num(vb, 1), sgn(vd, 1), num(vsd, 1), "%s ticks" % num(256 * lim), "%.2f" % sa, "%.2f" % sb2, "%+.2f" % sd2])
        # second chart: the difference of the two shares per duration class, in points
        dv = [100.0 * ta[i] / na - 100.0 * tb[i] / nb for i in range(last + 1)]
        dmax = max(abs(v) for v in dv) * 1.15
        H2 = 240
        y2 = lambda v: top + (H2 - top - bottom) * (dmax - v) / (2 * dmax)
        s2 = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Share of the blocks at offset 512 minus the share at 2,304, by duration of the block">' % (W, H2)]
        for v in (-1.0, -0.5, 0.0, 0.5, 1.0):
            if abs(v) <= dmax:
                s2.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s"/>' % (left, y2(v), W - right, y2(v), "#aab3bd" if v == 0 else RULE))
                s2.append(text(left - 6, y2(v) + 4, "%+.1f" % v if v else "0", 11, "end", MUTED))
        for i in range(last + 1):
            v = dv[i]
            s2.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x(i) + 2, min(y2(v), y2(0)), 2 * bw, abs(y2(v) - y2(0)), ORANGE if v > 0 else BLUE))
            s2.append(hit(x(i), top, x(1) - x(0), H2 - top - bottom, "blocks of %s to %s ticks: %+.2f points (share at offset 512 minus share at 2,304)" % (num(256 * i), num(256 * i + 255), v)))
            if i % 2 == 0:
                s2.append(text(x(i) + bw + 1, H2 - bottom + 16, num(256 * i), 10, "middle", MUTED))
        s2.append(text((left + W - right) / 2, H2 - 8, "duration of one block of 16 key tokens, in ticks", 11, "middle", MUTED))
        s2.append(text(12, top - 8, "share at offset 512 minus share at 2,304, in points", 11, "start", MUTED))
        usual = sum(dv[i] for i in range(min(12, last + 1)))
        longer = sum(dv[i] for i in range(14, min(20, last + 1)))
        s2.append(text(x(7), y2(dv[6]) + (16 if dv[6] < 0 else -6), "usual blocks: %+.1f points" % usual, 11, "start", INK, 600))
        s2.append(text(x(15), y2(max(dv[14:20])) - 8, "blocks of about twice the duration: %+.1f points" % longer, 11, "start", INK, 600))
        s2.append("</svg>")
        head = ["Block", "Mean at 512, ticks", "Mean at 2,304", "Difference", "sd of the pairs", "A long block has at least", "Long blocks at 512, %", "At 2,304, %", "Difference, points"]
        req_tab = ""
        if len(bp_req) >= 2:
            rows2 = []
            for k in range(4):
                fa = lambda d, k=k: d["blk_cycles"][k] / max(d["blk_count"][k], 1)
                va, vb, vd, vsd, n = mean_sd(bp_req, fa)
                med = bt.median_class(hb[k])
                lim = min((3 * (med + 1) + 1) // 2, 31)
                sh = lambda d, k=k, lim=lim: 100.0 * sum(d["blk_hist_%d" % k][lim:]) / max(sum(d["blk_hist_%d" % k]), 1)
                sa, sb2, sd2, ssd, _ = mean_sd(bp_req, sh)
                rows2.append(["tokens %d to %d" % (16 * k, 16 * k + 15), num(va, 1), num(vb, 1), sgn(vd, 1), num(vsd, 1), "%s ticks" % num(256 * lim), "%.2f" % sa, "%.2f" % sb2, "%+.2f" % sd2])
            req_tab = "<p>The same blocks with the request for the score lines 4 tokens ahead:</p>" + table(head, rows2)
        block_html = P["BLOCKS"].replace("[[chart]]", "".join(s)).replace("[[chart2]]", "".join(s2)).replace("[[table]]", table(head, rows) + req_tab)

    # the block time difference by setting (builds N and D)
    setting_chart, setting_tab = "", ""
    settings = [("build N", "N", 26301, "no switch (the base)"), (None, "N", 26101, "request for the score lines, 4 tokens ahead"),
                (None, "N", 26201, "fill before the loop from the last head down"),
                ("build D", "D", 27301, "no switch (the base)"), (None, "D", 27101, "the softmax step writes an array of its own"),
                (None, "D", 27201, "memory fence at every key token"), (None, "D", 27401, "fence lfence at every key token")]
    srows2, stab2 = [], []
    for group, arm, first, label in settings:
        a, b = runs("G", arm, first)
        pp = [(bt.read(L2, x, "decode_like", "_probe5"), bt.read(L2, y, "decode_like", "_probe5")) for x, y in zip(a, b)]
        pp = [(x, y) for x, y in pp if x and y]
        if len(pp) < 2:
            continue
        mean = lambda d: sum(d["blk_cycles"]) / max(sum(d["blk_count"]), 1)
        va, vb, vd, vsd, n = mean_sd(pp, mean)
        srows2.append((group or (("build " + arm) if not srows2 or stab2[-1][0] != "build " + arm else None), label, vd, vsd, n,
                       "build %s, %s: one block of 16 key tokens takes %s ticks at offset 512 and %s at 2,304, difference %+.1f (sd of the %d pairs %.1f)" % (arm, label, num(va, 1), num(vb, 1), vd, n, vsd)))
        stab2.append(["build " + arm, esc(label), num(va, 1), num(vb, 1), sgn(vd, 1), num(vsd, 1), "%d" % n])
    if srows2:
        setting_chart = chart_delta(srows2, "ticks per block of 16 key tokens", -20, 180, 20, "Difference of the block time between the two offsets, by setting of the builds N and D")
        setting_tab = table(["Build", "Setting", "Block at 512, ticks", "Block at 2,304, ticks", "Difference", "sd of the pairs", "Pairs"], stab2)

    # the softmax array: block time difference of every comparison in which the softmax step writes an array of its own
    soft_chart, soft_tab = "", ""
    soft = [("build D", "D", 27101, "softmax array 1,280 on both sides, score array 512 | 2,304"),
            (None, "D", 27501, "softmax array 512 | 1,280, score array at 512"),
            (None, "D", 27601, "softmax array 512 | 1,280, score array at 2,304"),
            ("build C, score array at 2,304", "C", 31101, "softmax array 512 | 1,280"),
            (None, "C", 31201, "the same, 16 lines read after the array"),
            (None, "C", 31301, "array at 2,304, reads end 8 lines after | before a boundary"),
            (None, "C", 31401, "12 lines read before the array, array 1,280 | 2,304")]
    rows_s, tab_s = [], []
    for group, arm, first, label in soft:
        a, b = runs("G", arm, first)
        pp = [(bt.read(L2, x, "decode_like", "_probe5"), bt.read(L2, y, "decode_like", "_probe5")) for x, y in zip(a, b)]
        pp = [(x, y) for x, y in pp if x and y]
        if len(pp) < 2:
            continue
        mean = lambda d: sum(d["blk_cycles"]) / max(sum(d["blk_count"]), 1)
        slow = lambda d: 100.0 * sum(sum(d["blk_hist_%d" % k][12:]) for k in range(4)) / max(sum(sum(d["blk_hist_%d" % k]) for k in range(4)), 1)
        va, vb, vd, vsd, n = mean_sd(pp, mean)
        sa, sb, sdd, ssd, _ = mean_sd(pp, slow)
        rows_s.append((group, label, vd, vsd, n, "build %s, %s: one block takes %s ticks on side A and %s on side B, difference %+.1f (sd of the %d pairs %.1f); slow blocks %.2f %% against %.2f %%" % (
            arm, label, num(va, 1), num(vb, 1), vd, n, vsd, sa, sb)))
        tab_s.append(["build " + arm, esc(label), num(va, 1), num(vb, 1), sgn(vd, 1), num(vsd, 1), "%.2f" % sa, "%.2f" % sb, "%+.2f" % sdd, "%.2f" % ssd, "%d" % n])
    if rows_s:
        soft_chart = chart_delta(rows_s, "ticks per block", -80, 200, 40, "Difference of the block time between side A and side B when the softmax step writes an array of its own",
                                 axis="side A minus side B, ticks per block of 16 key tokens")
        soft_tab = table(["Build", "Setting", "Block on side A, ticks", "Side B", "A - B", "sd of the pairs", "Slow blocks on side A, %", "Side B, %", "A - B, points", "sd", "Pairs"], tab_s)

    # the row halves of build O (block OB): 3 single runs per setting, difference to the reference setting R
    half_chart, half_tab = "", ""
    stt = load("settings_table", "settings-table.py")
    mods = (bt, ct, pt, load("scan_summary", "b1a3/scan-summary.py"))
    osets = [("R", "reference: both halves at 1,280", (33001, 33002, 33003)), ("S", "both halves at 512", (33011, 33012, 33013)),
             ("F", "rows 0 to 7 at 512, rows 8 to 15 at 1,280", (33021, 33022, 33023)), ("H", "rows 0 to 7 at 1,280, rows 8 to 15 at 512", (33031, 33032, 33033))]
    ovals = {name: [v for v in (stt.one_run(mods, L2, "G", "O", p_, "decode_like") for p_ in passes) if v] for name, _, passes in osets}
    if all(len(v) >= 2 for v in ovals.values()):
        ref = ovals["R"]
        rows_o, tab_o = [], []
        for name, label, _ in osets:
            vs = ovals[name]
            mb, ms = statistics.fmean(v["block"] for v in vs), statistics.fmean(v["slow"] for v in vs)
            # sd of the difference of two means of n single runs: chart_delta divides it by the root of n
            sdb = (statistics.stdev(v["block"] for v in vs) ** 2 + statistics.stdev(v["block"] for v in ref) ** 2) ** 0.5
            d = mb - statistics.fmean(v["block"] for v in ref)
            if name != "R":
                rows_o.append(("build O, softmax rows in two arrays" if not rows_o else None, label, d, sdb, len(vs),
                               "%s: one block takes %s ticks, %+.1f against the reference; slow blocks %.2f %%" % (label, num(mb, 1), d, ms)))
            tab_o.append([esc(label), "%d" % len(vs), num(mb, 1), sgn(d, 1) if name != "R" else "", "%.2f" % ms,
                          "%+.2f" % (ms - statistics.fmean(v["slow"] for v in ref)) if name != "R" else "",
                          " ".join("%.2f" % v["layer_us"] for v in vs), num(statistics.fmean(v["loop"] for v in vs), 1), num(statistics.fmean(v["softmax"] for v in vs), 1)])
        half_chart = chart_delta(rows_o, "ticks per block", -40, 200, 40, "Block time of three placements of the two halves of the softmax rows, against the reference placement",
                                 axis="setting minus reference, ticks per block of 16 key tokens")
        half_tab = table(["Setting", "Runs", "Block, ticks", "Minus reference", "Slow blocks, %", "Minus reference, points", "Layer time of each run, us", "Loop per visit, ticks", "Softmax step, ticks"], tab_o)

    # block XG (build Y): the share of slow blocks of every setting, one dot per run
    xg_chart, xg_tab, xg = "", "", {}
    XG_ARM = "Y"
    xg_sets = [
        ("The rows of the softmax array in two pieces", [
            ("R", "both pieces at 1,280 (the reference)", (34001, 34002, 34003)), ("S", "both pieces at 512", (34011, 34012)),
            ("F1", "row 0 alone at 512", (34041, 34042)), ("L1", "row 15 alone at 512", (34031, 34032)), ("L4", "rows 12 to 15 at 512", (34021, 34022))]),
        ("One piece", [("U1280", "at 1,280", (34051, 34052)), ("U512", "at 512", (34061, 34062)), ("U2560", "at 2,560", (34081, 34082))]),
        ("One piece, order of the query heads rotated by 8", [
            ("R512", "at 512", (34071, 34072)),
            ("R2560", "at 2,560", (34091, 34092))]),
        ("One piece, its lines fetched before the softmax step", [("T1280", "at 1,280", (34121, 34122)), ("T512", "at 512", (34131, 34132))]),
        ("One piece, score array and query copies moved to 3,072", [("M1280", "at 1,280", (35011, 35012)), ("M512", "at 512", (35001, 35002))]),
        ("One piece, score array at 3,072, query copies at 2,304", [("N1280", "at 1,280", (35031, 35032)), ("N512", "at 512", (35021, 35022))]),
        ("tron as it is: one array for the loop and the softmax step", [("A2304", "score array at 2,304", (34111, 34112)), ("A512", "score array at 512", (34101, 34102))]),
    ]
    groups_x, tab_x = [], []
    for gname, rows_ in xg_sets:
        grows = []
        for key, label, passes in rows_:
            vs = [v for v in (stt.one_run(mods, L2, "G", XG_ARM, p_, "decode_like") for p_ in passes) if v]
            if not vs:
                continue
            xg[key] = vs
            grows.append((label, [v["slow"] for v in vs], "%s, %s: %s %% slow blocks in the %d runs; layer time %s us" % (
                gname, label, ", ".join("%.2f" % v["slow"] for v in vs), len(vs), ", ".join("%.2f" % v["layer_us"] for v in vs))))
            tab_x.append([esc(gname), esc(label), "%d" % len(vs), "%.2f" % statistics.fmean(v["slow"] for v in vs), num(statistics.fmean(v["block"] for v in vs), 1),
                          " ".join("%.2f" % v["layer_us"] for v in vs), num(statistics.fmean(v["loop"] for v in vs), 1), num(statistics.fmean(v["softmax"] for v in vs), 1)])
        if grows:
            groups_x.append((gname, grows))
    if "R" in xg and len(xg) >= 6:
        rv = [v["slow"] for v in xg["R"]]
        allv = [v["slow"] for vs in xg.values() for v in vs]
        xg_chart = chart_runs(groups_x, int(min(allv)) - 1, int(max(allv)) + 2, 1, "share of the blocks of 16 key tokens that take 3,072 ticks and more, in % (one dot per run, bar: mean)",
                              "Share of slow blocks of the loop for every setting of the last block of runs", ref_band=(min(rv) - 0.15, max(rv) + 0.15))
        xg_tab = table(["Group", "Setting", "Runs", "Slow blocks, %", "Block, ticks", "Layer time of each run, us", "Loop per visit, ticks", "Softmax step, ticks"], tab_x)

    # build Y: the phases of a ready visit by its place in the call, for two pairs of settings
    xp_chart, xp_tab = "", ""
    plt = load("place_table", "place-table.py")
    def place_diff(arm, pa, pb):
        ra = [r for r in (plt.one_run(pt, L2, "G", arm, q_, "decode_like") for q_ in pa) if r]
        rb = [r for r in (plt.one_run(pt, L2, "G", arm, q_, "decode_like") for q_ in pb) if r]
        if len(ra) < 2 or len(rb) < 2:
            return None
        out = []
        for q in range(4):
            row = []
            for k in (3, 4, 1):  # loop, softmax step, whole visit
                a_ = [r[q][k] for r in ra]; b_ = [r[q][k] for r in rb]
                row.append((statistics.fmean(a_), statistics.fmean(b_), statistics.fmean(a_) - statistics.fmean(b_),
                            (statistics.stdev(a_) ** 2 + statistics.stdev(b_) ** 2) ** 0.5, min(len(a_), len(b_))))
            out.append(row)
        return out
    xp_rows, xp_tabrows = [], []
    for title, pa, pb in (("softmax rows in two pieces: both at 512 minus both at 1,280", (34011, 34012), (34001, 34002, 34003)),
                          ("tron as it is: score array at 512 minus 2,304", (34101, 34102), (34111, 34112))):
        d = place_diff(XG_ARM, pa, pb)
        if not d:
            continue
        for q in range(4):
            for k, pname in enumerate(("loop", "softmax step with the V sum", "whole visit")):
                a_, b_, dd, sd_, n_ = d[q][k]
                xp_rows.append(((title if q == 0 and k == 0 else None), "%s: %s" % (PLACES[q].replace(" of a call", ""), pname), dd, sd_, n_,
                                "%s, %s, %s: %s against %s ticks per visit, difference %+.0f" % (title, PLACES[q], pname, num(a_), num(b_), dd)))
                xp_tabrows.append([esc(title), esc(PLACES[q]), esc(pname), num(a_), num(b_), sgn(dd)])
    if xp_rows:
        xp_chart = chart_delta(xp_rows, "ticks per visit", -1200, 1200, 400, "Change of the phases of a ready page visit by the place of the visit in its call",
                               axis="slow setting minus fast setting, ticks per page visit")
        xp_tab = table(["Pair of settings", "Place", "Phase", "Slow setting, ticks", "Fast setting, ticks", "Difference"], xp_tabrows)

    # llama-3.1-8b: timers of the two comparisons of build X
    ltab = ""
    lrows2 = []
    for label, first in (("one array, 1,280 against 3,072", 28201), ("softmax array at 1,280 against 3,072, score array at 3,072", 28301)):
        spl = stage_pairs("L", "X", first)
        ppl = probe_pairs("L", "X", first, "_probe")
        if len(spl) < 2 or len(ppl) < 2:
            continue
        vis = lambda d: sum(d["fill_visits_ready"])
        for name, fn, src in (("layer period", lambda v: v["T4 layer period"], spl),
                              ("join wait, sum of the workers", lambda v: v["T5 join wait, sum of the workers"], spl),
                              ("ready pass, sum of the workers", lambda v: v["stage ready, sum of the workers"], spl),
                              ("one ready page visit", lambda d: sum(d["phase_cycles_ready"]) / vis(d), ppl),
                              ("its loop", lambda d: d["phase_cycles_ready"][1] / vis(d), ppl),
                              ("its softmax step with the V sum", lambda d: d["phase_cycles_ready"][2] / vis(d), ppl)):
            a_, b_, d_, sd_, n_ = mean_sd(src, fn)
            lrows2.append([esc(label), esc(name), num(a_), num(b_), sgn(d_), "%+.2f" % (100.0 * d_ / b_), num(sd_), "%d" % n_])
    if lrows2:
        ltab = table(["Comparison", "Read-out, ticks", "Side A", "Side B", "A - B", "A - B, %", "sd of the pairs", "Pairs"], lrows2)

    # the visit time by the place of the visit in its call (stored timers of the builds H to C)
    place_chart, place_tab = "", ""
    prow, ptab_ = place_rows([
        ("build H, one array, 512 against 2,304", "H", 21101, False), ("build J, one array", "J", 22101, False), ("build K, one array", "K", 23101, False),
        ("build N, one array", "N", 26301, False), ("build D, one array", "D", 27301, False),
        ("build D, softmax array at 512 against 1,280 (score array at 512)", "D", 27501, False),
        ("build D, softmax array at 512 against 1,280 (score array at 2,304)", "D", 27601, False),
        ("build C, softmax array at 512 against 1,280", "C", 31101, False), ("build C, the same with 16 lines read after the array", "C", 31201, False),
        ("control: softmax array at 1,280 on both sides (build D)", "D", 27101, True),
        ("control: softmax array at 2,304 on both sides (build C)", "C", 31301, True)])
    if len(prow) >= 4:
        place_chart = chart_place(prow)
        place_tab = table(["Comparison (side B value | A - B, ticks per visit)", "First visit", "Second", "Third", "Every later one", "Pairs"], ptab_)
    pm = [statistics.fmean(r[2][q] for r in prow if not r[1]) for q in range(4)] if prow else [0, 0, 0, 0]

    # durations of the ready visits (build J)
    dur_tab = ""
    if "J" in crit:
        rows = []
        for i in range(16):
            sh = lambda d, i=i: 100.0 * d["dur_visits_ready"][i] / max(sum(d["dur_visits_ready"]), 1)
            va, vb, vd, vsd, n = mean_sd(crit["J"], sh)
            if va + vb < 0.2:
                continue
            rows.append(["%s to %s" % (num(2048 * i), num(2048 * i + 2047)) if i < 15 else "%s and more" % num(2048 * i), "%.1f" % va, "%.1f" % vb, "%+.1f" % vd, "%.1f" % vsd])
        dur_tab = table(["Duration of a ready page visit, ticks", "Share at 512, %", "Share at 2,304, %", "Difference, points", "sd of the pairs"], rows)

    # the scan of the offset of the softmax array (scan ES)
    escan_chart, escan_tab, es = "", "", escan_points()
    if len(es) >= 16:
        escan_chart = chart_escan(es)
        escan_tab = table(["Offset of the softmax array", "Slow blocks, %", "Layer time, us", "Join wait per job, ticks", "Loop per ready visit, ticks"],
                          [["{:,}".format(o), "%.2f" % share, "%.2f" % us, num(t5), num(loop)] for o, us, t5, share, loop in es])
    in_range = [p[3] for p in es if p[0] <= 640]
    low = sorted(p[3] for p in es)[:8]

    scans, refs = old.scan_points()
    groups = old.token_groups()
    kl = old.kloop_rows()
    scan_html = ""
    if scans:
        stt = "".join("<tr><td class=num>%s</td>%s</tr>" % ("{:,}".format(o), "".join("<td class=num>%s</td>" % ("%.2f" % sc[o] if o in sc else "") for _, sc, _ in scans))
                      for o in sorted(set(k for _, sc, _ in scans for k in sc)))
        scan_html = old.SCANS % {"chart": old.chart_scans(scans), "rows": stt, "refs": ", and ".join("file %s %s us" % (a, ", ".join("%.1f" % v for v in vals)) for a, vals in refs.items()),
                                 "BLUE": BLUE, "ORANGE": ORANGE, "GRAY": GRAY}
    tok_html = old.TOKENS % {"chart": old.chart_tokens(groups), "BLUE": BLUE, "ORANGE": ORANGE} if groups else ""
    kl_html = old.KLOOP % {"rows": "".join("<tr><td>%s</td><td class=num>%s</td><td class=num>%+.2f to %+.2f</td><td class=num>%+.2f to %+.2f</td><td class=num>%.2f</td></tr>" % (
        esc(l), "{:,.0f}".format(ref), a, b, c, d, spr) for l, ref, a, b, c, d, spr in kl)} if kl else ""
    renum = lambda h, n, title: h.replace(h[h.index("<h2>"):h.index("</h2>") + 5], "<h2>%s</h2>" % title) if h else ""
    earlier = renum(scan_html, 0, "Earlier evidence 1. Three scans: which array has to lie where") + renum(tok_html, 0, "Earlier evidence 2. Stored samples: the K rows miss the cache in the middle of each memory page") + \
        renum(old.counters_html(), 0, "Earlier evidence 3. Counters of the CPU at the two offsets") + renum(kl_html, 0, "Earlier evidence 4. The stand-alone test program does not show the slow range")

    fill = {
        "generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "forest": forest, "ctab": ctab, "n_cmp": "%d" % len(ftable), "busy": "%.2f" % busy,
        "llama": llama, "lanes": lanes, "stage_chart": stage_chart,
        "stage_tab": table(["Build", "Stage", "Slow offset, ticks per worker", "Fast offset", "Difference", "sd of the pairs", "Pairs"], stab) if stab else "",
        "crit_chart": crit_chart, "crit_tab": table(["Build", "Read-out", "Slow offset", "Fast offset", "Difference", "sd of the pairs", "Pairs"], ctab2) if ctab2 else "",
        "phase_chart": phase_chart, "phase_tab": table(["Build", "Phase of a ready page visit", "Slow offset, ticks", "Fast offset", "Difference", "sd of the pairs", "Pairs"], ptab) if ptab else "",
        "class_chart": class_chart, "class_tab": class_tab, "shift": shift_html, "blocks": block_html, "dur_tab": dur_tab, "earlier": earlier,
        "setting_chart": setting_chart, "setting_tab": setting_tab, "escan_chart": escan_chart, "escan_tab": escan_tab,
        "soft_chart": soft_chart, "soft_tab": soft_tab, "half_chart": half_chart, "half_tab": half_tab,
        "xg_chart": xg_chart, "xg_tab": xg_tab, "xp_chart": xp_chart, "xp_tab": xp_tab, "llama_timers": ltab,
        "xs_result": ("Holds: the array at 512 is slow and at 1,280 fast for all three placements (%+.1f, %+.1f and %+.1f points of slow blocks)." % (
            statistics.fmean(v["slow"] for v in xg["U512"]) - statistics.fmean(v["slow"] for v in xg["U1280"]),
            statistics.fmean(v["slow"] for v in xg["M512"]) - statistics.fmean(v["slow"] for v in xg["M1280"]),
            statistics.fmean(v["slow"] for v in xg["N512"]) - statistics.fmean(v["slow"] for v in xg["N1280"]))) if all(k in xg for k in ("U512", "U1280", "M512", "M1280", "N512", "N1280")) else "No complete data.",
        "state_after": "andoria-b1a3-state-20261202-0147.txt",
        "place_chart": place_chart, "place_tab": place_tab, "pm_first": sgn(pm[0]), "pm_second": sgn(pm[1]), "pm_third": sgn(pm[2]), "pm_later": sgn(pm[3]),
        "n_place": "%d" % sum(1 for r in prow if not r[1]),
        "es_hi_min": "%.1f" % min(in_range) if in_range else "?", "es_hi_max": "%.1f" % max(in_range) if in_range else "?",
        "es_low_min": "%.1f" % min(low) if low else "?", "es_low_max": "%.1f" % max(low) if low else "?", "es_n": "%d" % len(es),
        "BLUE": BLUE, "ORANGE": ORANGE, "GRAY": GRAY, "RED": RED,
    }
    # numbers of the Short version: the range of the one-array comparisons of cell G with the verdict "differs", and
    # the llama-3.1-8b comparison without a request
    diffs = [d["mean_us"] for g, label, d in ftable if g.startswith("One array has both roles") and d["verdict"].startswith("differs")]
    ld = old.comparison(["p1-L-9601"])
    fill.update({"g_min": "%.1f" % min(diffs), "g_max": "%.1f" % max(diffs),
                 "l_d": "%.1f" % ld["mean_us"] if ld else "?",
                 "l_pct": "%.1f" % (100.0 * ld["mean_us"] / statistics.fmean(r["layer_us"] for r in ld["b"])) if ld else "?"})
    one = [d for g, label, d in ftable if g.startswith("One array has both roles")]
    n_diff = sum(1 for d in one if d["verdict"].startswith("differs"))
    rest_above = all(d["interval_us"][0] > 0 for d in one if not d["verdict"].startswith("differs"))
    fill.update({"n_one": "%d" % len(one), "n_one_differs": "%d" % n_diff,
                 "one_rest": ("the other %d are \"open\" with the whole interval above zero" % (len(one) - n_diff)) if rest_above else ("the other %d are \"open\"" % (len(one) - n_diff))})
    loops = []
    for arm, first, name in builds:
        pp = probe_pairs("G", arm, first, "_probe")
        if len(pp) >= 2:
            a, b, d, sd, n = mean_sd(pp, lambda x: x["phase_cycles_ready"][1] / sum(x["fill_visits_ready"]))
            loops.append(100.0 * d / b)
    fill.update({"loop_min": "%.1f" % min(loops) if loops else "?", "loop_max": "%.1f" % max(loops) if loops else "?"})
    rd = [mean_sd(sp[arm], per_job(STAGES[1][0]))[2] for arm, first, name in builds if arm in sp]
    jn = [mean_sd(sp[arm], per_job(STAGES[4][0]))[2] for arm, first, name in builds if arm in sp]
    fill.update({"ready_lo": sgn(min(rd)), "ready_hi": sgn(max(rd)), "join_lo": sgn(min(jn)), "join_hi": sgn(max(jn)), "n_stage_builds": "%d" % len(rd)})
    l1, l2_ = old.comparison(["dl-L-28201"]), old.comparison(["dl-L-28301"])
    spl = stage_pairs("L", "X", 28201)
    ppl = probe_pairs("L", "X", 28201, "_probe")
    if l1 and l2_ and len(spl) >= 2 and len(ppl) >= 2:
        wa, wb, wd, _, _ = mean_sd(spl, lambda v: v["T5 join wait, sum of the workers"])
        ka, kb, kd, _, _ = mean_sd(ppl, lambda d: sum(d["phase_cycles_ready"]) / sum(d["fill_visits_ready"]))
        fill.update({"ll_one": "%.1f" % l1["mean_us"], "ll_soft": "%.1f" % l2_["mean_us"], "ll_share": "%.0f" % (100.0 * l2_["mean_us"] / l1["mean_us"]),
                     "ll_kernel_pct": "%.1f" % abs(100.0 * kd / kb), "ll_wait_x": "%.1f" % (wa / wb)})
    if facts:
        f = facts
        fill.update({
            "f_t4": num(f["t4"][1]), "f_t4_us": "%.0f" % (f["t4"][1] / TICKS_PER_US), "f_t4_d": sgn(f["t4"][2]), "f_t4_d_us": "%.1f" % (f["t4"][2] / TICKS_PER_US),
            "f_t3_d": sgn(f["t3"][2]), "f_entry": num(f["entry"][1]), "f_entry_us": "%.0f" % (f["entry"][1] / TICKS_PER_US), "f_ready": num(f["ready"][1]),
            "f_ready_us": "%.0f" % (f["ready"][1] / TICKS_PER_US), "f_t5": num(f["t5"][1]), "f_t5_d": sgn(f["t5"][2]), "f_t5_d_us": "%.1f" % (f["t5"][2] / TICKS_PER_US),
            "f_c_ready": num(f["c_ready"][1]), "f_c_ready_d": sgn(f["c_ready"][2]), "f_c_ready_pct": "%.1f" % (100.0 * f["c_ready"][2] / f["c_ready"][1]),
            "f_c_end_d": sgn(f["c_end"][2]), "f_c_end_d_us": "%.1f" % (f["c_end"][2] / TICKS_PER_US),
        })
    page = P["TEMPLATE"]
    for key in ("SHORT", "WORDS", "READING", "TIME", "LAST", "INSIDE", "SOFT", "HALVES", "XGROWS", "PLACE", "XPLACE", "LLAMA", "HYPOTHESES", "TAIL"):
        page = page.replace("[[%s]]" % key, P.get(key, ""))
    for k, v in fill.items():
        page = page.replace("[[%s]]" % k, v)
    left = sorted(set(part.split("]]")[0] for part in page.split("[[")[1:] if "]]" in part[:40]))
    open(OUT, "w").write(page)
    print("written", OUT, len(page), "bytes;", len(ftable), "comparisons; builds with stage timers:", sorted(sp), "; class chart", bool(class_chart),
          "; page shift points", len(pts), "; block pairs", len(bp), "; unfilled marks:", left)


if __name__ == "__main__":
    main()
