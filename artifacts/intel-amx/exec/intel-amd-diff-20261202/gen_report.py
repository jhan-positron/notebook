#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the result page of the plan muse-glimmer/status/PR5666-intel-amd-difference.md
(one HTML file with a light theme).

Words: tron = the inference program under test. Read-out = the output of one read-out script of this folder for one
test, stored as text and as JSON. Side A = the array offset that is slow on the AMD CPU, side B = the fast offset.
Interval = mean of the pair differences plus and minus factor times their standard deviation (the rule of each test).
Layer time = the time of one software-attention layer on the CPU.

Every number of the charts and tables is read from stored read-outs, not typed here. The file report-inputs.json in
the results folder names them: {"test2_intel": "<file>.json", "scan_intel": ..., "scan_amd": ..., "test1": ...,
"test1b": ..., "test3_intel": ..., "test2_amd": ..., "test7_amd": ...}. A test without an entry is shown as
"no read-out", and its chart rows are left out.
The prose of the page is in report_text.py of this folder (headline, word list, section texts of the record).
The layout is in report_investigation.py: part 1 (the answer with its findings, on two letter pages) and part 2
(the record of every check, built from the sections of report_text.py).

Series colors: slot 1 (blue) of the reference palette of the chart rules for the Intel CPU and slot 2 (orange) for
the AMD CPU. Every mark has a text label or a table row, so no value is shown by color alone.

Usage: gen_report.py [output file]
"""
import html
import importlib.util
import json
import os
import re
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(HERE, "..", "results", "intel-amd-diff-20261202"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RES, "intel-amd-difference-report.html")
BLUE, ORANGE, INK, MUTED, RULE, BAND = "#257de0", "#f47230", "#1b1f24", "#5b6570", "#dfe4ea", "#eef2f6"
COLOR = {"intel": BLUE, "amd": ORANGE}
NAME = {"intel": "Intel CPU", "amd": "AMD CPU"}
W = 880
L2DIR = {"intel": os.path.join(RES, "delphi-3b35", "l2"),
         "amd": os.path.normpath(os.path.join(RES, "..", "amd-mech-20261130", "andoria-b1a3", "l2"))}


def load_range(machine, runs):
    """CPU use that the run scripts sampled directly before the given runs (the line "load:" of each run record).
    Returns ({name: (lowest, highest) in percent}, number of run records read)."""
    vals, n = {}, 0
    for run in runs:
        f = os.path.join(L2DIR[machine], run + ".txt")
        m = re.search(r"^load: (.*)$", open(f).read(), re.M) if os.path.exists(f) else None
        if not m:
            continue
        n += 1
        for k, v in re.findall(r"(busy_\w+|foreign_max)=([0-9.]+)%", m.group(1)):
            vals.setdefault(k, []).append(float(v))
    return {k: (min(v), max(v)) for k, v in vals.items()}, n


def esc(t):
    return html.escape(str(t), quote=True)


def text(x, y, s, size=11, anchor="start", fill=INK, weight=400):
    return '<text x="%.1f" y="%.1f" font-size="%d" text-anchor="%s" fill="%s" font-weight="%d">%s</text>' % (
        x, y, size, anchor, fill, weight, esc(s))


def hit(x, y, w, h, tip):
    return '<rect class="hit" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffffff" fill-opacity="0" data-tip="%s"/>' % (
        x, y, w, h, esc(tip))


def svg(h, body, aria):
    return '<div class="scroll"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg></div>' % (W, h, esc(aria), "".join(body))


def inputs():
    # REPORT_INPUTS names another inputs file. It is for layout trials with stand-in data, never for the page itself.
    p = os.environ.get("REPORT_INPUTS") or os.path.join(RES, "report-inputs.json")
    names = json.load(open(p)) if os.path.exists(p) else {}
    out = {}
    for key, name in names.items():
        f = os.path.join(RES, name)
        if os.path.exists(f):
            out[key] = json.load(open(f))
            out[key]["_file"] = name
    return out


def chart_intervals(groups, unit, limit, lo, hi, step, aria, fmt="%+.2f", band_text=None, short="%", tick_fmt="%+.1f", verdict_dx=78):
    """Interval chart. groups = [(title, [row])], row = dict(label, machine, mean, lo, hi, verdict, tip).
    One axis in `unit`. The band from -limit to +limit is the range in which the rule says "same".
    verdict_dx = the distance of the verdict word from the right end of the axis (wider for a long value text)."""
    x0, x1, row_h, top = 330.0, 640.0, 26, 46
    X = lambda v: x0 + (x1 - x0) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    n = sum(len(rows) + 1 for _, rows in groups)
    h = top + n * row_h + 34
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W, h)]
    if limit:
        b.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"/>' % (X(-limit), top - 8, X(limit) - X(-limit), n * row_h + 8, BAND))
        b.append(text((X(-limit) + X(limit)) / 2, top - 14, band_text or ("inside %s %s: the rule says \"same\"" % (("±" + (fmt % limit).lstrip("+")), unit)), 10, "middle", MUTED))
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>' % (X(v), top - (8 if limit else 0), X(v), top + n * row_h, RULE if abs(v) > 1e-9 else MUTED))
        b.append(text(X(v), top + n * row_h + 14, (tick_fmt % v) if abs(v) > 1e-9 else "0", 10, "middle", MUTED))
        v += step
    b.append(text((x0 + x1) / 2, top + n * row_h + 29, "slow offset minus fast offset, %s" % unit, 10, "middle", MUTED))
    y = top
    for title, rows in groups:
        # A white strip behind the group title: the band and the grid lines do not run through the title.
        b.append('<rect x="0" y="%d" width="%d" height="%d" fill="#ffffff"/>' % (y, W, row_h))
        b.append(text(8, y + 16, title, 11, "start", INK, 600))
        y += row_h
        for r in rows:
            c, cy = COLOR[r["machine"]], y + row_h / 2
            b.append(text(20, cy + 4, r["label"], 11))
            if r.get("mean") is None:
                b.append(text(x0 + 4, cy + 4, r.get("verdict", "no read-out"), 11, "start", MUTED))
            else:
                b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(r["lo"]), cy, X(r["hi"]), cy, c))
                for e in (r["lo"], r["hi"]):
                    if lo <= e <= hi:
                        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(e), cy - 5, X(e), cy + 5, c))
                # The limit of this row, when it differs from the limit of the band (rows with a limit in us).
                lp = r.get("limit_pct")
                if lp and limit and abs(lp - limit) > 0.004:
                    b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5"/>' % (X(lp), cy - 8, X(lp), cy + 8, INK))
                b.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (X(r["mean"]), cy, c))
                b.append(text(x1 + 12, cy + 4, (fmt % r["mean"]) + " " + short, 11, "start", INK, 600))
                b.append(text(x1 + verdict_dx, cy + 4, r["verdict"], 11, "start", INK))
                b.append(hit(0, y, W, row_h, r["tip"]))
            y += row_h
    return svg(h, b, aria)


def chart_scan(series, limit, lo, hi, aria, ranges=()):
    """Offset scan. series = [(machine, label, {offset: (percent against the median, layer us)}, dashed)]. One y
    axis: layer time in percent against the median of each scan. ranges = [(first offset, last offset, text)]: ranges
    of offsets that get a gray band with a text label above the plot. dashed (optional, default False) draws the
    series with a dashed line and open markers: it marks a stored scan beside a new scan of the same machine."""
    x0, x1, y0, y1 = 64.0, 700.0, 250.0, 34.0
    X = lambda off: x0 + (x1 - x0) * off / 3968.0
    Y = lambda v: y0 + (y1 - y0) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    h = 300
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W, h)]
    for o1, o2, label in ranges:
        b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (X(o1) - 8, y1, X(o2) - X(o1) + 16, y0 - y1, BAND))
        b.append(text((X(o1) + X(o2)) / 2, y1 - 8, label, 10, "middle", MUTED))
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, Y(v), x1, Y(v), MUTED if abs(v) < 1e-9 else RULE))
        b.append(text(x0 - 8, Y(v) + 4, ("%+.0f %%" % v) if abs(v) > 1e-9 else "median", 10, "end", MUTED))
        v += 1.0
    b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1" stroke-dasharray="5 4"/>' % (x0, Y(limit), x1, Y(limit), INK))
    b.append(text(x1 + 8, Y(limit) + 4, "candidate limit +%.2f %%" % limit, 10, "start", INK))
    for off in range(0, 4096, 512):
        b.append(text(X(off), y0 + 16, "%d" % off, 10, "middle", MUTED))
    b.append(text((x0 + x1) / 2, y0 + 34, "offset of the array that the softmax step writes, bytes after a page boundary", 10, "middle", MUTED))
    ends = []
    for item in series:
        machine, label, pts = item[:3]
        dashed = len(item) > 3 and item[3]
        c = COLOR[machine]
        offs = sorted(pts)
        b.append('<polyline fill="none" stroke="%s" stroke-width="%s"%s points="%s"/>' % (
            c, "1.5" if dashed else "2", ' stroke-dasharray="4 3"' if dashed else "", " ".join("%.1f,%.1f" % (X(o), Y(pts[o][0])) for o in offs)))
        for o in offs:
            if dashed:
                b.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="#ffffff" stroke="%s" stroke-width="1.5"/>' % (X(o), Y(pts[o][0]), c))
            else:
                b.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (X(o), Y(pts[o][0]), c))
        ends.append([Y(pts[offs[-1]][0]), label])
    # Direct labels at the right end of each line, kept 14 px apart.
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 14)
    for yy, label in ends:
        b.append(text(x1 + 8, yy + 4, label, 11, "start", INK, 600))
    offs = sorted(set().union(*[set(item[2]) for item in series])) if series else []
    for o in offs:
        tip = "offset %d: " % o + ", ".join("%s %+.2f %% (%.2f us)" % (item[1], item[2][o][0], item[2][o][1]) for item in series if o in item[2])
        b.append(hit(X(o) - 10, y1, 20, y0 - y1, tip))
    return svg(h, b, aria)


def chart_dumbbell(rows, unit, lo, hi, step, aria, fmt="%.1f", tick_fmt="%.0f"):
    """Dumbbell chart. rows = [dict(label, machine, b, a, note, tip)]: b = side B (fast offset, ring), a = side A
    (slow offset, filled dot). One axis in `unit`."""
    x0, x1, row_h, top = 300.0, 700.0, 34, 30
    X = lambda v: x0 + (x1 - x0) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    h = top + len(rows) * row_h + 36
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W, h)]
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>' % (X(v), top - 6, X(v), top + len(rows) * row_h, RULE))
        b.append(text(X(v), top + len(rows) * row_h + 14, tick_fmt % v, 10, "middle", MUTED))
        v += step
    b.append(text((x0 + x1) / 2, top + len(rows) * row_h + 30, unit, 10, "middle", MUTED))
    for i, r in enumerate(rows):
        c, cy = COLOR[r["machine"]], top + i * row_h + row_h / 2
        b.append(text(8, cy + 4, r["label"], 11))
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (X(r["b"]), cy, X(r["a"]), cy, c))
        b.append('<circle cx="%.1f" cy="%.1f" r="5" fill="#ffffff" stroke="%s" stroke-width="2"/>' % (X(r["b"]), cy, c))
        b.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (X(r["a"]), cy, c))
        left, right = min(r["a"], r["b"]), max(r["a"], r["b"])
        if X(right) - X(left) > 60:
            b.append(text(X(left) - 9, cy + 4, fmt % left, 10, "end", INK))
            b.append(text(X(right) + 9, cy + 4, fmt % right, 10, "start", INK))
        else:
            b.append(text(X(right) + 9, cy + 4, "%s and %s" % (fmt % r["b"], fmt % r["a"]), 10, "start", INK))
        b.append(text(x1 + 46, cy + 4, r["note"], 11, "start", INK, 600))
        b.append(hit(0, top + i * row_h, W, row_h, r["tip"]))
    return svg(h, b, aria)


def chart_parts(groups, unit, lo, hi, step, aria, fmt="%+.2f"):
    """Bars from zero, in groups. groups = [(title, machine, [dict(label, value, note, tip)])]. One axis in `unit`.
    Each bar is one part of a difference, so the bars of a group add up to the total that the group title names."""
    x0, x1, row_h, top = 330.0, 640.0, 22, 30
    X = lambda v: x0 + (x1 - x0) * (max(lo, min(hi, v)) - lo) / (hi - lo)
    n = sum(len(rows) + 1 for _, _, rows in groups)
    h = top + n * row_h + 34
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W, h)]
    v = lo
    while v <= hi + 1e-9:
        b.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>' % (X(v), top - 6, X(v), top + n * row_h, RULE if abs(v) > 1e-9 else MUTED))
        b.append(text(X(v), top + n * row_h + 14, ("%+.0f" % v) if abs(v) > 1e-9 else "0", 10, "middle", MUTED))
        v += step
    b.append(text((x0 + x1) / 2, top + n * row_h + 29, "slow offset minus fast offset, %s" % unit, 10, "middle", MUTED))
    y = top
    for title, machine, rows in groups:
        b.append('<rect x="0" y="%d" width="%d" height="%d" fill="#ffffff"/>' % (y, W, row_h))
        b.append(text(8, y + 15, title, 11, "start", INK, 600))
        y += row_h
        for r in rows:
            c, cy = COLOR[machine], y + row_h / 2
            b.append(text(20, cy + 4, r["label"], 11))
            xa, xb = sorted((X(0.0), X(r["value"])))
            b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="10" rx="2" fill="%s"/>' % (xa, cy - 5, max(xb - xa, 1.5), c))
            b.append(text(x1 + 12, cy + 4, (fmt % r["value"]) + " " + unit, 11, "start", INK, 600))
            b.append(text(x1 + 82, cy + 4, r.get("note", ""), 11, "start", INK))
            b.append(hit(0, y, W, row_h, r["tip"]))
            y += row_h
    return svg(h, b, aria)


def chart_hist(panels, x_hi, x_step, aria, y_hi=None):
    """Histograms, one panel under the other, with one shared x axis (ns for one block of 16 key tokens) and one
    shared y axis (percent of the blocks of the panel). panels = [dict(title, machine, bars=[(x0 ns, x1 ns, percent)],
    limit=ns or None (the limit of a slow block, drawn as a dashed line), marks=[(x0 ns, x1 ns, text)] (a bracket with
    a text over a group of bars), last_open=bool (the last bar holds every longer block))]."""
    x0, x1, ph, gap, top = 64.0, 820.0, 110, 44, 14
    X = lambda v: x0 + (x1 - x0) * min(v, x_hi) / x_hi
    if y_hi is None:
        y_hi = 10.0 * int(max(p for pn in panels for _, _, p in pn["bars"]) / 10.0 + 1)
    h = top + len(panels) * (ph + gap) + 26
    b = ['<rect x="0" y="0" width="%d" height="%d" fill="#ffffff"/>' % (W, h)]
    for i, pn in enumerate(panels):
        y_top = top + i * (ph + gap) + 26
        y_base = y_top + ph
        Y = lambda p: y_base - ph * min(p, y_hi) / y_hi
        c = COLOR[pn["machine"]]
        b.append(text(8, y_top - 14, pn["title"], 11, "start", INK, 600))
        for p in (0.0, y_hi / 2.0, y_hi):
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (x0, Y(p), x1, Y(p), MUTED if p == 0 else RULE))
            b.append(text(x0 - 8, Y(p) + 4, "%.0f %%" % p, 10, "end", MUTED))
        for xa, xb, p in pn["bars"]:
            if p <= 0:
                continue
            w = max(X(xb) - X(xa) - 2.0, 1.0)
            b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="1.5" fill="%s"/>' % (X(xa) + 1.0, Y(p), w, max(y_base - Y(p), 0.8), c))
            span = "%.0f ns or more" % xa if pn.get("last_open") and xb >= pn["bars"][-1][1] else "%.0f to %.0f ns" % (xa, xb)
            b.append(hit(X(xa), y_top, X(xb) - X(xa), ph, "%s: %.2f %% of the blocks take %s" % (pn["title"], p, span)))
        if pn.get("limit"):
            b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1" stroke-dasharray="4 3"/>' % (X(pn["limit"]), y_top, X(pn["limit"]), y_base, INK))
            b.append(text(X(pn["limit"]) + 5, y_top + 9, "slow from here", 10, "start", MUTED))
        for ma, mb, label in pn.get("marks", ()):
            ym = y_base - 26
            b.append('<path d="M%.1f %.1f V%.1f H%.1f V%.1f" fill="none" stroke="%s" stroke-width="1.2"/>' % (X(ma), ym + 5, ym, X(mb), ym + 5, INK))
            b.append(text((X(ma) + X(mb)) / 2, ym - 5, label, 11, "middle", INK, 600))
    y_axis = top + len(panels) * (ph + gap) - gap + 26
    v = 0.0
    while v <= x_hi + 1e-9:
        b.append(text(X(v), y_axis + 14, "{:,.0f}".format(v), 10, "middle", MUTED))
        v += x_step
    b.append(text((x0 + x1) / 2, y_axis + 30, "time of one block of 16 key tokens, ns", 10, "middle", MUTED))
    return svg(h, b, aria)


def table(head, rows, num_from=1):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i >= num_from else "", esc(c)) for i, c in enumerate(head))
    tr = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i >= num_from else "", c) for i, c in enumerate(r)) for r in rows)
    return '<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, tr)


def figure(chart, take, caption, legend=True):
    lg = ('<div class="legend"><span style="--c:%s">Intel CPU (delphi-3b35)</span><span style="--c:%s">AMD CPU (andoria-b1a3)</span></div>' % (BLUE, ORANGE)) if legend else ""
    return '<figure>%s%s<p class="take">%s</p><figcaption>%s</figcaption></figure>' % (lg, chart, take, caption)


CSS = """
/* Layout: one reading column of 900 px, charts at full column width. One light theme (the rule of this project). */
:root { --bg: #fbfcfd; --ink: #1b1f24; --muted: #5b6570; --rule: #dfe4ea; --panel: #ffffff; --note: #f3f6f9;
  --intel: #257de0; --amd: #f47230;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif; --display: "Space Grotesk", "Inter", system-ui, sans-serif; }
body { background: var(--bg); color: var(--ink); font-family: var(--body); font-size: 15px; line-height: 1.55; }
.wrap { max-width: 900px; margin: 0 auto; padding-block: 28px 56px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: flex; flex-direction: column; gap: 26px; }
header { display: flex; flex-direction: column; gap: 8px; }
h1 { font-family: var(--display); font-size: 28px; line-height: 1.2; margin: 0; text-wrap: balance; }
h2 { font-family: var(--display); font-size: 19px; margin: 0 0 8px; text-wrap: balance; }
section { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
p { margin: 0; max-width: 72ch; } ul, ol { margin: 0; padding-left: 20px; max-width: 72ch; } li { margin: 3px 0; }
.meta { color: var(--muted); font-size: 13px; }
.short { background: var(--note); border-left: 4px solid var(--intel); padding: 12px 16px; border-radius: 4px; gap: 4px; }
figure { margin: 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
figure svg { width: 100%; height: auto; display: block; font-family: var(--body); font-variant-numeric: tabular-nums; min-width: 640px; }
figcaption { color: var(--muted); font-size: 13px; }
.take { font-weight: 600; }
.legend { display: flex; gap: 18px; flex-wrap: wrap; font-size: 13px; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; background: var(--c); }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%; }
th, td { text-align: left; padding: 5px 10px 5px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-weight: 600; }
td.num, th.num { text-align: right; }
td.num { white-space: nowrap; }
td .sub { display: block; color: var(--muted); font-size: 12px; }
th:first-child, td:first-child { min-width: 200px; }
details { border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; background: var(--panel); }
details > ul, details > div { margin-top: 10px; }
summary { cursor: pointer; font-weight: 600; }
pre { margin: 0; font-size: 12.5px; line-height: 1.4; background: var(--note); padding: 10px 12px; border-radius: 4px; overflow-x: auto; }
#tip { position: fixed; pointer-events: none; background: var(--ink); color: #ffffff; font-size: 12px; padding: 6px 9px; border-radius: 4px; max-width: 320px; z-index: 5; }
.hit:hover { fill-opacity: 0.06; fill: #1b1f24; }
code { font-size: 12.5px; background: var(--note); padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
"""

SCRIPT = """
(function () {
  var tip = document.getElementById('tip');
  function show(e) { var t = e.target.getAttribute && e.target.getAttribute('data-tip'); if (!t) { tip.hidden = true; return; }
    tip.textContent = t; tip.hidden = false;
    var x = Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8), y = e.clientY + 16;
    if (y + tip.offsetHeight > window.innerHeight - 8) { y = e.clientY - tip.offsetHeight - 10; }
    tip.style.left = Math.max(8, x) + 'px'; tip.style.top = Math.max(8, y) + 'px'; }
  document.addEventListener('mousemove', show);
  document.addEventListener('click', show);
  document.addEventListener('mouseleave', function () { tip.hidden = true; });
})();
"""


def load_text(name="report_text"):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    data = inputs()
    T = load_text()
    made = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    R = load_text("report_investigation")
    parts = R.build(data, T, sys.modules[__name__], made)   # part 1 with the page header, then part 2 (the record)
    page = ['<title>%s</title>' % esc(T.TITLE), '<meta name="claude:viewport-fit-sides" content="cover">',
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">',
            "<style>%s</style>" % (CSS + R.CSS), '<div class="wrap">']
    page += parts
    page += ["</div>", '<div id="tip" hidden></div>', "<script>%s</script>" % SCRIPT]
    open(OUT, "w").write("\n".join(page) + "\n")
    print("wrote %s (%d bytes), read-outs used: %s" % (OUT, os.path.getsize(OUT), ", ".join(sorted(data)) or "none"))


if __name__ == "__main__":
    main()
