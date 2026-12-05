#!/usr/bin/env python3
"""amd-mech-20261130: write the result page of run window 1 on andoria-b1a3 (one HTML file).

Words: tron = the inference program under test. Pilot comparison = side A against side B by the time of one attention
layer on the CPU, 4 or 8 pairs of runs, with the rule of the fix work (pilot-compare.py). Probe build = a test build of
tron, never merged. Scan = one run per offset of an array. K row = the stored key vector of one token.

Every number of the charts and tables is read from result files, not typed here:
  andoria-b1a3/l2/logs/<name>.json           one pilot comparison (written by pilot-compare.py)
  andoria-b1a3/l2/<run>.txt and logs/*.attnstats   the runs of the scans (read with b1a3/scan-summary.py)
  k-token-table-andoria-11.json              stored samples of step 1 by key token
  andoria-b1a3/kloop/k1*.json                the runs of the stand-alone test program
  andoria-b1a3/c1-summary.json               the counter runs of step 2 (when they exist)
A part of the page whose files do not exist yet is left out, and the page says so.
The page has one light theme (the rule of this project for HTML pages). Series colors: the first two slots of the
reference palette of the chart rules (blue and orange) and one gray. Every point has a label or a table row.

Usage: gen_window1_report.py [output file]
"""
import html
import importlib.util
import json
import os
import statistics
import sys
import time

E = "/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130"
R = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130"
B1 = R + "/andoria-b1a3"
OUT = sys.argv[1] if len(sys.argv) > 1 else R + "/window1-report.html"
BLUE, ORANGE, GRAY, INK, MUTED, RULE = "#257de0", "#f47230", "#8a94a0", "#1b1f24", "#5b6570", "#dfe4ea"
T_US = 2.6


def esc(t):
    return html.escape(str(t), quote=True)


def text(x, y, s, size=11, anchor="start", fill=INK, weight=400):
    return '<text x="%.1f" y="%.1f" font-size="%d" text-anchor="%s" fill="%s" font-weight="%d">%s</text>' % (x, y, size, anchor, fill, weight, esc(s))


def hit(x, y, w, h, tip):
    return '<rect class="hit" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffffff" fill-opacity="0" data-tip="%s"/>' % (x, y, w, h, esc(tip))


def comparison(name):
    """One pilot comparison, or None. The newest file wins: 8 pairs before 4 pairs."""
    for f in name if isinstance(name, (list, tuple)) else [name]:
        p = os.path.join(B1, "l2", "logs", f + ".json")
        if os.path.exists(p):
            d = json.load(open(p))
            d["file"] = f
            return d
    return None


# The comparisons of the page: (group, label, files in the order of preference). Side A is offset 512, side B is 2,304,
# unless the label says otherwise.
ROWS = [
    ("One array has both roles: the loop writes it, the softmax step uses it", [
        ("build E (the first probe build)", ["v1-G-8pairs-c"]),
        ("build P, prefetch request off", ["p1-G-9301"]),
        ("build T, switch \"one array\"", ["ta-G-13101"]),
        ("build V, switch \"one array\"", ["va-G-17101-8pairs", "va-G-17101"]),
    ]),
    ("One array, with a prefetch request 8 tokens ahead", [
        ("request for K rows and the first V data (build P)", ["p1-G-9401"]),
        ("request for K rows only (build V)", ["va-G-17201-8pairs", "va-G-17201"]),
        ("request for the first V data only (build V)", ["va-G-17301-8pairs", "va-G-17301"]),
    ]),
    ("One array, order in time changed", [
        ("the 16 passes of the loop rotated by 8 (build T)", ["ta-G-13401-8pairs", "ta-G-13401"]),
        ("the softmax step rotated by 8 (build V)", ["va-G-17401-8pairs", "va-G-17401"]),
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


def chart_forest():
    """A forest plot: one row per comparison, the mean difference A - B with its 97.5 % interval."""
    W, left, right, top = 860, 372, 150, 46
    lo, hi = -5.0, 9.0
    rows = []
    for group, items in ROWS:
        got = [(label, comparison(files)) for label, files in items]
        got = [(label, d) for label, d in got if d]
        if got:
            rows.append((group, got))
    n = sum(len(g) for _, g in rows)
    H = top + 26 * n + 30 * len(rows) + 34
    x = lambda v: left + (W - left - right) * (min(max(v, lo), hi) - lo) / (hi - lo)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Difference of the layer time between the two offsets, for every controlled comparison">' % (W, H)]
    y0, y1 = top - 8, H - 30
    s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#eef2f6"/>' % (x(-T_US), y0, x(T_US) - x(-T_US), y1 - y0))
    for v in range(-4, 9, 2):
        s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s"/>' % (x(v), y0, x(v), y1, "#aab3bd" if v == 0 else RULE, "1.2" if v == 0 else "1"))
        s.append(text(x(v), H - 14, ("%+d" % v) if v else "0", 11, "middle", MUTED))
    s.append(text(x(0), top - 26, "side A minus side B, in us per layer", 11, "middle", MUTED))
    s.append(text(x(0), top - 13, "gray band: within the limit of 2.6 us", 10, "middle", MUTED))
    s.append(text(W - right + 12, top - 13, "difference and verdict", 10, "start", MUTED))
    y = top
    table = []
    for group, got in rows:
        y += 22
        s.append(text(10, y - 6, group, 12, "start", INK, 600))
        for label, d in got:
            y += 26
            m, (a, b), verdict, pairs = d["mean_us"], d["interval_us"], d["verdict"], d["pairs"]
            color = ORANGE if verdict.startswith("differs") else (BLUE if verdict == "same" else GRAY)
            s.append(text(left - 12, y - 4, label, 11, "end"))
            s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (x(a), y - 8, x(b), y - 8, color))
            s.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(m), y - 8, color))
            word = {"differs, side A is slower": "differs", "differs, side A is faster": "differs", "same": "same", "open": "open"}.get(verdict, verdict)
            s.append(text(W - right + 12, y - 4, "%+.2f us, %s (%d pairs)" % (m, word, pairs), 11, "start", INK, 600 if word != "open" else 400))
            s.append(hit(0, y - 21, W, 26, "%s: %+.2f us, 97.5 %% interval %+.2f to %+.2f us, %d pairs, verdict \"%s\". Side A %.2f us, side B %.2f us." % (
                label, m, a, b, pairs, verdict, statistics.fmean(r["layer_us"] for r in d["a"]), statistics.fmean(r["layer_us"] for r in d["b"]))))
            table.append((group, label, d))
        y += 8
    s.append("</svg>")
    return "".join(s), table


def busy_rows(table):
    """The second look: busy ticks of the workers per key token, for every comparison of the forest plot."""
    spec = importlib.util.spec_from_file_location("busy_per_token", os.path.join(E, "busy-per-token.py"))
    bpt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bpt)
    out = []
    for group, label, d in table:
        def side(rows):
            vals = []
            for r in rows:
                cell, arm, p = r["run"].split("__")
                t = bpt.totals(B1 + "/l2", cell, arm, int(p[1:]))
                if t is None:
                    return None
                vals.append(t)
            return vals
        a, b = side(d["a"]), side(d["b"])
        if not a or not b:
            continue
        ma = statistics.fmean(t["busy_per_k_token"] for t in a)
        mb = statistics.fmean(t["busy_per_k_token"] for t in b)
        diffs = [100.0 * (x["busy_per_k_token"] - y["busy_per_k_token"]) / mb for x, y in zip(a, b)]
        ja = statistics.fmean(t["join_wait_per_job"] for t in a)
        jb = statistics.fmean(t["join_wait_per_job"] for t in b)
        out.append((group, label, ma, mb, 100.0 * (ma - mb) / mb, statistics.stdev(diffs) if len(diffs) > 1 else 0.0, len(diffs), 100.0 * (ja - jb) / jb, d["verdict"]))
    return out


def chart_busy(rows):
    """One row per comparison: the difference of the busy ticks per key token in percent, with the single pairs."""
    W, left, right, top = 860, 372, 150, 40
    lo, hi = -4.0, 10.0
    groups = []
    for r in rows:
        if not groups or groups[-1][0] != r[0]:
            groups.append((r[0], []))
        groups[-1][1].append(r)
    H = top + 26 * len(rows) + 30 * len(groups) + 34
    x = lambda v: left + (W - left - right) * (min(max(v, lo), hi) - lo) / (hi - lo)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Difference of the busy time of the workers per key token between the two offsets, in percent, for every comparison">' % (W, H)]
    for v in range(-4, 11, 2):
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="%s"/>' % (x(v), top - 8, x(v), H - 30, "#aab3bd" if v == 0 else RULE, "1.2" if v == 0 else "1"))
        s.append(text(x(v), H - 14, ("%+d %%" % v) if v else "0", 11, "middle", MUTED))
    s.append(text(x(0), top - 16, "side A minus side B, in percent of side B", 11, "middle", MUTED))
    y = top
    for group, items in groups:
        y += 22
        s.append(text(10, y - 6, group, 12, "start", INK, 600))
        for _, label, ma, mb, pct, sd, n, jpct, verdict in items:
            y += 26
            # orange: side A is clearly slower (the mean lies more than two standard errors above zero). blue: not.
            color = ORANGE if pct - 2 * sd / max(n, 1) ** 0.5 > 0 else BLUE
            s.append(text(left - 12, y - 4, label, 11, "end"))
            s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (x(pct - sd), y - 8, x(pct + sd), y - 8, color))
            s.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(pct), y - 8, color))
            s.append(text(W - right + 12, y - 4, "%+.2f %% (%d pairs)" % (pct, n), 11, "start", INK))
            s.append(hit(0, y - 21, W, 26, "%s: side A %.1f ticks per key token, side B %.1f, difference %+.2f %% (standard deviation of the pairs %.2f points, %d pairs). Wait before a join: %+.1f %%. Verdict by the layer time: \"%s\"." % (label, ma, mb, pct, sd, n, jpct, verdict)))
        y += 8
    s.append("</svg>")
    return "".join(s)


def scan_points():
    """The three scans SE, or None when the runs are not there."""
    spec = importlib.util.spec_from_file_location("scan_summary", os.path.join(E, "b1a3", "scan-summary.py"))
    ss = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["scan_summary"]
    spec.loader.exec_module(ss)
    sys.argv = argv
    l2 = B1 + "/l2"

    def scan(first, extra):
        out = {}
        for o in range(0, 4096, 256):
            r = ss.run_record(l2, "G", "T", first + o // 256)
            if r and r["ok"]:
                out[o] = r["layer_us"]
        for o in ((128, 384, 640, 3968) if extra else ()):
            r = ss.run_record(l2, "G", "T", extra + o // 128)
            if r and r["ok"]:
                out[o] = r["layer_us"]
        return out
    scans = [("one array with both roles", scan(15200, 15250), ORANGE),
             ("two arrays: the array of the softmax step is moved", scan(15000, 15050), BLUE),
             ("two arrays: the array of the loop is moved", scan(15100, 0), GRAY)]
    refs = {}
    for arm in ("x", "y"):
        rows = [ss.run_record(l2, "G", arm, p) for p in (15931, 15932, 15933)]
        refs[arm] = [r["layer_us"] for r in rows if r and r["ok"]]
    return scans if all(len(s[1]) >= 12 for s in scans) else None, refs


def chart_scans(scans):
    W, H, left, right, top, bottom = 860, 330, 52, 24, 20, 44
    vals = [v for _, s, _ in scans for v in s.values()]
    lo, hi = min(vals) - 0.6, max(vals) + 0.6
    x = lambda o: left + (W - left - right) * o / 4096.0
    y = lambda v: top + (H - top - bottom) * (hi - v) / (hi - lo)
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Layer time over the offset of the moved array, three scans">' % (W, H)]
    s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#fdf1ea"/>' % (x(0), top, x(704) - x(0), H - top - bottom))
    s.append(text(x(8), top + 12, "slow range of the stored curve (0 to 640)", 10, "start", MUTED))
    step = 1 if hi - lo < 8 else 2
    v = int(lo) + 1
    while v < hi:
        s.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s"/>' % (left, y(v), W - right, y(v), RULE))
        s.append(text(left - 6, y(v) + 4, "%d" % v, 11, "end", MUTED))
        v += step
    for o in range(0, 4097, 512):
        s.append(text(x(o), H - bottom + 16, "{:,}".format(o), 11, "middle", MUTED))
    s.append(text((left + W - right) / 2, H - 8, "offset of the moved array inside its memory page, in bytes", 11, "middle", MUTED))
    s.append(text(12, top - 6, "us per layer", 11, "start", MUTED))
    for name, pts, color in scans:
        xs = sorted(pts)
        s.append('<polyline fill="none" stroke="%s" stroke-width="2" points="%s"/>' % (color, " ".join("%.1f,%.1f" % (x(o), y(pts[o])) for o in xs)))
        for o in xs:
            s.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(o), y(pts[o]), color))
            s.append(hit(x(o) - 9, y(pts[o]) - 9, 18, 18, "%s, offset %s: %.2f us per layer (one run)" % (name, "{:,}".format(o), pts[o])))
    s.append("</svg>")
    return "".join(s)


def token_groups():
    p = R + "/k-token-table-andoria-11.json"
    if not os.path.exists(p):
        return None
    d = json.load(open(p))

    def agg(side, toks):
        n = sum(d[side].get("%d,%d" % (t, j), [0, 0, 0])[0] for t in toks for j in range(4))
        m = sum(d[side].get("%d,%d" % (t, j), [0, 0, 0])[1] for t in toks for j in range(4))
        return n, 100.0 * m / n
    groups = [("token 0 (first row of the K data)", [0]), ("token 1", [1]), ("tokens 2 to 15", range(2, 16)),
              ("tokens 16 and 17 (start of the 2nd memory page)", [16, 17]), ("tokens 18 to 30", range(18, 31)),
              ("tokens 31 to 33 (start of the 3rd memory page)", [31, 32, 33]), ("tokens 34 to 47", range(34, 48)),
              ("tokens 48 and 49 (start of the 4th memory page)", [48, 49]), ("tokens 50 to 63", range(50, 64))]
    return [(name, agg("slow", toks), agg("fast", toks)) for name, toks in groups]


def chart_tokens(groups):
    W, left, right, top = 860, 330, 60, 30
    H = top + 26 * len(groups) + 34
    hi = 32.0
    x = lambda v: left + (W - left - right) * v / hi
    s = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Share of the K-row reads that miss the first-level cache, by key token, slow place and fast place">' % (W, H)]
    for v in range(0, 33, 8):
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s"/>' % (x(v), top - 6, x(v), H - 28, RULE))
        s.append(text(x(v), H - 12, "%d %%" % v, 11, "middle", MUTED))
    for i, (name, (ns, ms), (nf, mf)) in enumerate(groups):
        y = top + 26 * i + 12
        s.append(text(left - 12, y + 4, name, 11, "end"))
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#c5ccd4" stroke-width="2"/>' % (x(mf), y, x(ms), y))
        s.append('<circle cx="%.1f" cy="%d" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(mf), y, BLUE))
        s.append('<circle cx="%.1f" cy="%d" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x(ms), y, ORANGE))
        s.append(text(x(max(ms, mf)) + 10, y + 4, "%.1f %% against %.1f %%" % (ms, mf), 11))
        s.append(hit(0, y - 13, W, 26, "%s: %.1f %% of %s sampled reads miss at the slow place, %.1f %% of %s at the fast place" % (name, ms, "{:,}".format(ns), mf, "{:,}".format(nf))))
    s.append("</svg>")
    return "".join(s)


def kloop_rows():
    rows = []
    names = [("k1a-1thread-4k", "1 thread, 4 KiB pages"), ("k1g-1thread-1g", "1 thread, 1 GiB pages"), ("k1b-71threads-4k", "71 threads, 4 KiB pages"),
             ("k1c-71threads-1g", "71 threads, 1 GiB pages"), ("k1d-71threads-1g-epilogue", "the same with the softmax and V part"),
             ("k1e-71threads-1g-slots", "the same with the stack slots of the kernel"), ("k1f-71threads-1g-rows4", "4 rows (llama-3.1-8b shape), 71 threads")]
    for f, label in names:
        p = B1 + "/kloop/" + f + ".json"
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        o = {int(k): v for k, v in d["offsets"].items()}
        slow = [o[k]["vs_ref_percent"] for k in o if k <= 640]
        fast = [o[k]["vs_ref_percent"] for k in o if 768 <= k <= 3840]
        rows.append((label, d["reference_ns"], min(slow), max(slow), min(fast), max(fast), statistics.median(o[k]["repeat_spread_percent"] for k in o)))
    return rows


def counter_rows():
    p = B1 + "/c1-summary.json"
    if not os.path.exists(p):
        return None
    return json.load(open(p))


def main():
    forest, table = chart_forest()
    scans, refs = scan_points()
    groups = token_groups()
    kl = kloop_rows()
    ctab = "".join("<tr><td>%s</td><td>%s</td><td class=num>%.2f</td><td class=num>%.2f</td><td class=num>%+.2f</td><td class=num>%+.2f to %+.2f</td><td class=num>%d</td><td>%s</td><td class=num>%.1f | %.1f</td></tr>" % (
        esc(g.split(":")[0]), esc(label), statistics.fmean(r["layer_us"] for r in d["a"]), statistics.fmean(r["layer_us"] for r in d["b"]), d["mean_us"],
        d["interval_us"][0], d["interval_us"][1], d["pairs"], esc(d["verdict"]),
        d["refs"]["x"]["span_us"], d["refs"]["y"]["span_us"]) for g, label, d in table)
    busy = max(r.get("busy_before") or 0 for _, _, d in table for r in d["a"] + d["b"])
    brows = busy_rows(table)
    busy_html = BUSY % {"chart": chart_busy(brows), "BLUE": BLUE, "ORANGE": ORANGE, "GRAY": GRAY,
                        "rows": "".join("<tr><td>%s</td><td class=num>%.1f</td><td class=num>%.1f</td><td class=num>%+.2f</td><td class=num>%.2f</td><td class=num>%d</td><td class=num>%+.1f</td></tr>" % (
                            esc(label), ma, mb, pct, sd, n, jpct) for _, label, ma, mb, pct, sd, n, jpct, _ in brows)} if brows else ""
    scan_html = ""
    if scans:
        st = "".join("<tr><td class=num>%s</td>%s</tr>" % ("{:,}".format(o), "".join("<td class=num>%s</td>" % ("%.2f" % s[o] if o in s else "") for _, s, _ in scans))
                     for o in sorted(set(k for _, s, _ in scans for k in s)))
        scan_html = SCANS % {"chart": chart_scans(scans), "rows": st,
                             "refs": "; ".join("file %s %s us" % (a, ", ".join("%.1f" % v for v in vals)) for a, vals in refs.items()),
                             "BLUE": BLUE, "ORANGE": ORANGE, "GRAY": GRAY}
    tok_html = TOKENS % {"chart": chart_tokens(groups), "BLUE": BLUE, "ORANGE": ORANGE} if groups else ""
    kl_html = KLOOP % {"rows": "".join("<tr><td>%s</td><td class=num>%s</td><td class=num>%+.2f to %+.2f</td><td class=num>%+.2f to %+.2f</td><td class=num>%.2f</td></tr>" % (
        esc(l), "{:,.0f}".format(ref), a, b, c, d, sp) for l, ref, a, b, c, d, sp in kl)} if kl else ""
    page = TEMPLATE % {"generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "forest": forest, "ctab": ctab, "busy": busy, "n_cmp": len(table),
                       "scans": scan_html, "tokens": tok_html, "kloop": kl_html, "busy": busy, "busytime": busy_html, "counters": counters_html(),
                       "BLUE": BLUE, "ORANGE": ORANGE, "GRAY": GRAY}
    open(OUT, "w").write(page)
    print("written", OUT, len(page), "bytes;", len(table), "comparisons; scans", bool(scans), "; token table", bool(groups), "; test program rows", len(kl))


MEANING = {
    "ls_dmnd_fills_from_sys.local_ccx": "lines that a waiting read or write brings into the first-level cache from the third-level cache",
    "ls_dmnd_fills_from_sys.local_l2": "the same, from the second-level cache",
    "ls_dmnd_fills_from_sys.dram_io_near": "the same, from memory",
    "ls_hw_pf_dc_fills.local_l2": "lines that a hardware prefetcher brings into the first-level cache from the second-level cache",
    "ls_hw_pf_dc_fills.local_ccx": "the same, from the third-level cache",
    "l2_pf_hit_l2.l1_stream": "requests of the first-level stream prefetcher that find the line in the second-level cache",
    "l2_pf_hit_l2.l1_stride": "the same for the first-level stride prefetcher",
    "l2_pf_hit_l2.l1_region": "the same for the first-level region prefetcher",
    "l2_pf_hit_l2.l2_stream": "requests of the second-level stream prefetcher for a line that the second-level cache holds already",
    "l2_pf_hit_l2.l2_up_down": "the same for the second-level up/down prefetcher",
    "l2_pf_hit_l2.l2_next_line": "the same for the second-level next-line prefetcher",
    "l2_pf_miss_l2_l3.l1_stream": "requests of the first-level stream prefetcher that go to memory",
    "l2_pf_miss_l2_l3.l1_stride": "requests of the first-level stride prefetcher that go to memory",
    "l2_pf_miss_l2_l3.l2_stream": "requests of the second-level stream prefetcher that go to memory",
    "l2_pf_miss_l2_hit_l3.l1_stream": "requests of the first-level stream prefetcher that find the line in the third-level cache",
    "l2_pf_miss_l2_hit_l3.l1_region": "the same for the first-level region prefetcher",
    "ls_mab_alloc.load_store_allocations": "fill buffers taken by waiting reads and writes",
    "ls_mab_alloc.hardware_prefetcher_allocations": "fill buffers taken by the hardware prefetchers",
    "ls_bad_status2.stli_other": "reads that had to wait for an older write that could not hand over its data",
    "ls_stlf": "reads that took their data from an older write that had not reached the cache",
    "ls_dispatch.ld_dispatch": "reads sent to execution (all code of the worker threads, also their waiting loops)",
    "ls_dispatch.store_dispatch": "writes sent to execution (all code of the worker threads)",
    "ls_l1_d_tlb_miss.all": "misses of the first-level address translation table",
    "ls_misal_loads.ma4k": "reads that cross a memory page boundary",
    "l2_request_g1.rd_blk_x": "requests to the second-level cache for a line that a write needs",
    "l2_request_g1.rd_blk_l": "requests to the second-level cache for a line that a read needs",
    "l2_cache_req_stat.dc_hit_in_l2": "data requests that the second-level cache answers",
    "cycles": "CPU cycles in user mode",
    "instructions": "instructions in user mode (all code of the worker threads, also their waiting loops)",
    "ex_no_retire.load_not_complete": "cycles in which nothing finishes because the oldest read waits for its data",
    "de_dis_dispatch_token_stalls1.fp_sch_rsrc_stall": "stalls because the scheduler for floating-point operations is full",
    "de_dis_dispatch_token_stalls1.fp_reg_file_rsrc_stall": "stalls because no floating-point register is free",
    "de_dis_dispatch_token_stalls1.int_phy_reg_file_rsrc_stall": "stalls because no integer register is free",
    "de_dis_dispatch_token_stalls1.store_queue_rsrc_stall": "stalls because the queue of writes is full",
    "de_dis_dispatch_token_stalls1.load_queue_rsrc_stall": "stalls because the queue of reads is full",
    "de_dis_dispatch_token_stalls2.retire_token_stall": "stalls because the queue of unfinished instructions is full",
}


def counters_html():
    """The counter runs C1 as a table: the events with a clear difference, largest first."""
    d = counter_rows()
    if not d or not d.get("events"):
        return ""
    rows = [(ev, v) for ev, v in d["events"].items() if v.get("ratio")]
    rows.sort(key=lambda r: -abs(r[1]["ratio"] - 1))
    body = "".join("<tr><td><code>%s</code></td><td>%s</td><td class=num>%s</td><td class=num>%s</td><td class=num>%+.1f</td></tr>" % (
        esc(ev), esc(MEANING.get(ev, "")), " ".join("%.4g" % x for x in v["A"]), " ".join("%.4g" % x for x in v["B"]), 100.0 * (v["ratio"] - 1))
        for ev, v in rows if v["separated"])
    same = ", ".join("<code>%s</code> (%+.1f %%)" % (esc(ev), 100.0 * (v["ratio"] - 1)) for ev, v in rows if not v["separated"])
    return COUNTERS % {"rows": body, "same": same}


BUSY = r"""
<section>
  <h2>2. A second look at the same runs: the busy time of the workers</h2>
  <p>tron counts how long its attention workers are busy in the kernel. The work of a run is fixed by the load, so the busy time per key token compares the cost of the kernel itself. This number was not part of a rule fixed before the runs. It decides nothing, and it shows the contrasts more clearly than the layer time, which is a wall time with parts that do not change.</p>
  <figure>
    <div class="legend"><span style="--c: %(ORANGE)s">side A clearly slower (more than two standard errors)</span><span style="--c: %(BLUE)s">not slower</span></div>
    <div class="scroll">%(chart)s</div>
    <figcaption>The same comparisons as in section 1. Dot: mean difference of the busy ticks per key token, side A (offset 512) against side B (2,304). Line: one standard deviation of the pairs to each side.</figcaption>
  </figure>
  <p class="take">The requests for K rows alone bring the difference to zero. The requests for the first V data alone leave it as it is.</p>
  <details><summary>The numbers of the second look</summary><div class="scroll"><table>
    <tr><th>Setting</th><th class=num>Side A, ticks per key token</th><th class=num>Side B</th><th class=num>A - B, %%</th><th class=num>Standard deviation of the pairs, points</th><th class=num>Pairs</th><th class=num>Wait before a join, A - B, %%</th></tr>
    %(rows)s
  </table></div></details>
</section>
"""

COUNTERS = r"""
<section>
  <h2>6. Counters of the CPU at the two offsets</h2>
  <p>Build E, one array, offset 512 against 2,304. Each value is the count of an event per million bf16 multiply-add operations of the dot products, for one engine in one run. An event is listed when every value of one offset lies above every value of the other.</p>
  <div class="scroll"><table>
    <tr><th>Event</th><th>What it counts</th><th class=num>Offset 512</th><th class=num>Offset 2,304</th><th class=num>Difference, %%</th></tr>
    %(rows)s
  </table></div>
  <p class="meta">Events without a clear difference: %(same)s.</p>
</section>
"""

SCANS = r"""
<section>
  <h2>4. Three scans: which array has to lie where</h2>
  <p>One run per point, so these curves are exploring. Each point is the time of one attention layer with the moved array at that offset.</p>
  <figure>
    <div class="legend"><span style="--c: %(ORANGE)s">one array with both roles</span><span style="--c: %(BLUE)s">two arrays, the array of the softmax step is moved</span><span style="--c: %(GRAY)s">two arrays, the array of the loop is moved</span></div>
    %(chart)s
    <figcaption>Build T on andoria-b1a3, cell G. In the scans with two arrays the other array lies at offset 1,280. Reference runs of the nightly files at the start, in the middle and at the end: %(refs)s.</figcaption>
  </figure>
  <details><summary>The numbers of the three scans</summary><div class="scroll"><table>
    <tr><th class=num>Offset</th><th class=num>One array</th><th class=num>Softmax array moved</th><th class=num>Loop array moved</th></tr>
    %(rows)s
  </table></div></details>
</section>
"""

TOKENS = r"""
<section>
  <h2>5. Where the K rows are late: in the middle of each memory page of K data</h2>
  <p>Stored samples of the base build on andoria-11 (2026-11-29), read again by key token. A KV page has 64 key tokens, and their K rows fill 4 memory pages of 16 rows each.</p>
  <figure>
    <div class="legend"><span style="--c: %(ORANGE)s">slow place</span><span style="--c: %(BLUE)s">fast place</span></div>
    %(chart)s
    <figcaption>Share of the sampled K-row reads that miss the first-level cache. Labels: slow place against fast place.</figcaption>
  </figure>
  <p class="take">The first rows of a memory page miss often at both places. The slow place loses in the rows between them.</p>
  <p>So the prefetch of the K rows runs less far ahead during the whole page. It is not a late start at the first rows. This is a lead from one pair of runs.</p>
</section>
"""

KLOOP = r"""
<section>
  <h2>7. The stand-alone test program does not show the slow range</h2>
  <p>The test program repeats the dot-product loop of the kernel without the server. Seven runs with the nightly engines down, each over 32 offsets. "Reference" is the median of the offsets 768 to 3,840.</p>
  <div class="scroll"><table>
    <tr><th>Run</th><th class=num>Reference, ns per page</th><th class=num>Offsets 0 to 640 against it, %%</th><th class=num>Offsets 768 to 3,840, %%</th><th class=num>Median spread of the repeats, %%</th></tr>
    %(rows)s
  </table></div>
  <p>The check that the plan fixed (offsets 0 to 640 at least 1 %% slower, repeats within 0.3 %%) holds in no run. So the switches of step 4 ran as probe builds in the server.</p>
</section>
"""

TEMPLATE = r"""<title>Root Cause Run Window 1</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>
/* Layout: one reading column of 900 px, charts at full column width. */
:root { --bg: #fbfcfd; --ink: #1b1f24; --muted: #5b6570; --rule: #dfe4ea; --panel: #ffffff; --note: #f3f6f9;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif; --display: "Space Grotesk", "Inter", system-ui, sans-serif; }
body { background: var(--bg); color: var(--ink); font-family: var(--body); font-size: 15px; line-height: 1.55; }
.wrap { max-width: 900px; margin: 0 auto; padding-block: 28px 56px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: flex; flex-direction: column; gap: 26px; }
h1 { font-family: var(--display); font-size: 28px; line-height: 1.2; margin: 0; text-wrap: balance; }
h2 { font-family: var(--display); font-size: 19px; margin: 0 0 8px; text-wrap: balance; }
p { margin: 0 0 8px; max-width: 72ch; } ul { margin: 0; padding-left: 20px; max-width: 72ch; } li { margin: 3px 0; }
.meta { color: var(--muted); font-size: 13px; }
.short { background: var(--note); border-left: 4px solid %(BLUE)s; padding: 12px 16px; border-radius: 4px; }
.short p { margin: 0 0 4px; }
figure { margin: 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
figure svg { width: 100%%; height: auto; display: block; font-family: var(--body); font-variant-numeric: tabular-nums; min-width: 640px; }
figure .scroll { overflow-x: auto; }
figcaption { color: var(--muted); font-size: 13px; }
.take { font-weight: 600; }
.legend { display: flex; gap: 18px; flex-wrap: wrap; font-size: 13px; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%%; margin-right: 6px; background: var(--c); }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%%; }
th, td { text-align: left; padding: 5px 10px 5px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-weight: 600; }
td.num, th.num { text-align: right; }
details { border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; background: var(--panel); }
summary { cursor: pointer; font-weight: 600; }
.cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 10px; }
.card { border: 1px solid var(--rule); background: var(--panel); border-radius: 6px; padding: 10px 12px; font-size: 14px; }
.card b { display: block; font-family: var(--display); margin-bottom: 4px; }
#tip { position: fixed; pointer-events: none; background: var(--ink); color: #ffffff; font-size: 12px; padding: 6px 9px; border-radius: 4px; max-width: 300px; z-index: 5; }
.hit:hover { fill-opacity: 0.06; fill: #1b1f24; }
code { font-size: 12.5px; background: var(--note); padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
</style>
<div class="wrap">
<header>
  <h1>Why the place of one array changes the speed: the first day on the nightly machine</h1>
  <p class="meta">Root-cause work for tron PR 5666, plan <code>muse-glimmer/status/PR5666-root-cause.md</code>. Runs of 2026-12-01 on andoria-b1a3. Page made %(generated)s from the result files.</p>
</header>

<section class="short">
  <h2>Short version</h2>
  %(SHORT)s
</section>

<details>
  <summary>Words used here</summary>
  <ul>
    <li><b>tron</b>: the inference program under test. <b>rinzler</b>: its production server. <b>Kernel</b>: the compiled attention function of tron for one model shape (Muse Glimmer 30B here), which runs on the CPU.</li>
    <li><b>KV page</b>: 64 stored tokens. <b>K row</b>: the key vector of one stored token, 256 bytes, 4 cache lines. <b>V data</b>: the value vectors of the same tokens. In memory the V data of a KV page follows its K rows.</li>
    <li><b>The loop</b>: the dot-product loop of the kernel. For each key token it makes 16 passes, one per query head. A pass reads the K row and writes one score.</li>
    <li><b>The softmax step</b>: the part of the kernel after the loop. It reads the scores, and it sums the V data with them.</li>
    <li><b>Score array</b> (<code>s_pages</code>): 16 rows of 64 scores on the stack, 4,096 bytes. <b>Offset</b>: its start address modulo 4,096 (one memory page). <b>Slow offset</b>: 512. <b>Fast offset</b>: 2,304.</li>
    <li><b>Layer time</b>: the time of one attention layer on the CPU, from tron's own timers, in microseconds (us).</li>
    <li><b>Pilot comparison</b>: side A against side B by the layer time, with 4 pairs of runs. Rule, fixed before the runs: "differs" when the whole 97.5 %% interval of the difference lies outside 2.6 us, "same" when it lies inside, "open" otherwise. An open comparison gets 4 more pairs once.</li>
    <li><b>Probe build</b>: a test build of tron that is never merged. One binary reads its settings at start. <b>Build E</b>: the offsets of the arrays can be set. <b>Build P</b>: build E with an optional prefetch request. <b>Builds Q, R, T, U, V</b>: made on 2026-12-01, described in section 2.</li>
    <li><b>Prefetch request</b>: an instruction that asks the CPU to load a cache line before the program reads it. <b>Hardware prefetcher</b>: a part of the CPU that does this by itself.</li>
    <li><b>Controlled / exploring</b>: a controlled test has its rule fixed before it runs. An exploring run gives leads and decides nothing.</li>
    <li><b>andoria-b1a3</b>: the AMD machine of the nightly tests (2 x AMD EPYC 9654, 8 FPGA cards). <b>Nightly files x and y</b>: the rinzler files of the nightly packages of 2026-11-25 and 2026-11-26, used as reference runs in every queue.</li>
  </ul>
</details>

<section>
  <h2>1. Every controlled comparison of the day</h2>
  <p>Each row sets offset 512 (side A) against offset 2,304 (side B) in one setting of a probe build. The dot is the mean difference over the pairs, and the line is its 97.5 %% interval.</p>
  <figure>
    <div class="legend"><span style="--c: %(ORANGE)s">verdict "differs"</span><span style="--c: %(BLUE)s">verdict "same"</span><span style="--c: %(GRAY)s">verdict "open"</span></div>
    <div class="scroll">%(forest)s</div>
    <figcaption>andoria-b1a3, cell G (Muse Glimmer 30B on 4 cards per engine, 2 engines, 8 users, prompt length 1,024 tokens, 1,536 generated tokens). %(n_cmp)d comparisons. Machine load before the runs: all CPUs at most %(busy).2f %% busy, no account logged in.</figcaption>
  </figure>
  %(READING)s
  <details><summary>The numbers of every comparison</summary><div class="scroll"><table>
    <tr><th>Group</th><th>Setting</th><th class=num>Side A, us</th><th class=num>Side B, us</th><th class=num>A - B, us</th><th class=num>97.5 %% interval, us</th><th class=num>Pairs</th><th>Verdict</th><th class=num>Span of the reference runs x | y, us</th></tr>
    %(ctab)s
  </table></div></details>
</section>

%(busytime)s
%(SECTION2)s
%(scans)s
%(tokens)s
%(counters)s
%(kloop)s
%(TAIL)s
</div>
<div id="tip" hidden></div>
<script>
const tip = document.getElementById("tip");
document.querySelectorAll(".hit").forEach(function (el) {
  el.addEventListener("mousemove", function (ev) {
    tip.textContent = el.dataset.tip; tip.hidden = false;
    tip.style.left = Math.min(ev.clientX + 14, window.innerWidth - 310) + "px"; tip.style.top = (ev.clientY + 14) + "px";
  });
  el.addEventListener("mouseleave", function () { tip.hidden = true; });
});
</script>
"""

if __name__ == "__main__":
    # The prose blocks of the page live in a file of their own, so that the text can change without the charts.
    prose = {}
    exec(open(os.path.join(E, "window1_report_text.py")).read(), prose)
    TEMPLATE = TEMPLATE.replace("%(SHORT)s", prose["SHORT"]).replace("%(READING)s", prose["READING"]).replace("%(SECTION2)s", prose["SECTION2"]).replace("%(TAIL)s", prose["TAIL"])
    main()
