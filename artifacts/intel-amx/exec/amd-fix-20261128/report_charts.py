#!/usr/bin/env python3
"""amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28; curves() and intervals() are added at the
end): the charts of the result page (used by gen_report.py).

Words: paired difference = the rate of the second arm minus the rate of the first arm inside one pass, in percent
of the first arm. Interval = the 97.5 % confidence interval of the mean paired difference. Limit = the value that
the decision rule of the plan tests against (minus half of the nightly loss, and plus half for the control cell).

forest(): one row per comparison. A dot is the paired difference of one pass, the dark bar is the interval of the
mean, the dark tick is the mean. The dashed line is the limit of the verdict, the solid line is 0.
ratedots(): one row per arm. A dot is the rate of one pass, the dark tick is the mean of the arm.
bars(): horizontal bars for a few magnitudes on one axis that starts at 0.
lanes(): wall-clock lanes. One lane per actor (a thread group or the cards), the time axis to scale. A solid block is
work, a dashed outline is waiting, a red block is the slice of the critical path that differs between the panels.
All return an SVG string that takes its colors from the CSS classes of the page.
"""
from html import escape as e

BLUE = "#257de0"


def forest(rows, xmin, xmax, step, name, width=940, left=318, right=236):
    """rows: dicts with label, sub, diffs, mean, lo, hi, limits (list of percent values), verdict, good (True, False
    or None), passes. A row with "head" is a group title."""
    top, rh, hh = 34, 46, 30
    pw = width - left - right
    height = top + sum(hh if "head" in r else rh for r in rows) + 44
    X = lambda v: left + (min(max(v, xmin), xmax) - xmin) / (xmax - xmin) * pw  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    y1 = height - 44
    nticks = int(round((xmax - xmin) / step)) + 1
    every = 1
    while nticks / every * 40 > pw:      # thin the labels until they fit; the grid lines stay
        every *= 2
    for k in range(nticks):
        t = xmin + k * step
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="%s"/>' % (X(t), X(t), top - 6, y1, "zero" if abs(t) < 1e-9 else "grid"))
        if int(round(t / step)) % every == 0:   # counted from 0, so 0 always has its label
            label = ("%+g" % round(t, 6)).replace("-", "−") if abs(t) > 1e-9 else "0"
            o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (X(t), y1 + 16, label))
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">paired difference of the decode rate, in percent of the first arm</text>' % (left + pw / 2, y1 + 36))
    y = top
    for r in rows:
        if "head" in r:
            o.append('<text x="12" y="%.1f" class="gh">%s</text>' % (y + 20, e(r["head"])))
            y += hh
            continue
        cy = y + rh / 2
        o.append('<text x="12" y="%.1f" class="rl">%s</text>' % (cy - 3, e(r["label"])))
        o.append('<text x="12" y="%.1f" class="rs">%s</text>' % (cy + 13, e(r.get("sub", ""))))
        for lim in r.get("limits", []):
            if xmin <= lim <= xmax:
                o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="lim"><title>limit of the verdict: %+.2f %%</title></line>' % (X(lim), X(lim), y + 3, y + rh - 3, lim))
        if r.get("mean") is not None:
            o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="ci"><title>97.5 %% interval of the mean: %+.2f %% to %+.2f %%</title></line>' % (X(r["lo"]), X(r["hi"]), cy, cy, r["lo"], r["hi"]))
            for k, d in enumerate(r["diffs"]):
                o.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#fff" stroke-width="2"><title>pass %s: %+.2f %%</title></circle>' % (
                    X(d), cy + (k - (len(r["diffs"]) - 1) / 2) * dot_step(len(r["diffs"])), BLUE, r["passes"][k], d))
            o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="mean"><title>mean: %+.2f %%</title></line>' % (X(r["mean"]), X(r["mean"]), cy - 13, cy + 13, r["mean"]))
            txt = ("%+.2f %% (%+.2f to %+.2f)" % (r["mean"], r["lo"], r["hi"])).replace("-", "−")
            o.append('<text x="%d" y="%.1f" class="mv" text-anchor="end">%s</text>' % (width - 8, cy - 3, txt))
        cls = "vt" if r.get("good") is None else ("vg" if r["good"] else "vb")
        o.append('<text x="%d" y="%.1f" class="%s" text-anchor="end">%s</text>' % (width - 8, cy + 13, cls, e(r.get("verdict", ""))))
        y += rh
    o.append("</svg>")
    return "\n".join(o)


def dot_step(count):
    """Vertical distance in px between the dots of one row: 4.5 px for up to 6 dots, and less for more dots, so
    that a row of 8 dots stays inside its own band."""
    return 4.5 if count <= 6 else 26.0 / (count - 1)


def ratedots(rows, xmin, xmax, step, unit, name, width=900, left=318, right=150, fmt="%.2f"):
    """rows: dicts with label, sub, values (one per pass), passes. A row with "head" is a group title.
    One dot per pass, a dark tick at the mean, the mean as text at the right. The axis does not start at 0: the
    chart shows positions on a scale, not lengths."""
    top, rh, hh = 14, 40, 30
    pw = width - left - right
    height = top + sum(hh if "head" in r else rh for r in rows) + 44
    X = lambda v: left + (min(max(v, xmin), xmax) - xmin) / (xmax - xmin) * pw  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    y1 = height - 44
    n = int(round((xmax - xmin) / step))
    for k in range(n + 1):
        t = xmin + k * step
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="grid"/>' % (X(t), X(t), top - 4, y1))
        o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%g</text>' % (X(t), y1 + 16, round(t, 6)))
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (left + pw / 2, y1 + 36, e(unit)))
    y = top
    for r in rows:
        if "head" in r:
            o.append('<text x="12" y="%.1f" class="gh">%s</text>' % (y + 20, e(r["head"])))
            y += hh
            continue
        cy = y + rh / 2
        o.append('<text x="12" y="%.1f" class="rl">%s</text>' % (cy - 2, e(r["label"])))
        o.append('<text x="12" y="%.1f" class="rs">%s</text>' % (cy + 13, e(r.get("sub", ""))))
        vals = r["values"]
        mean = sum(vals) / len(vals)
        for k, v in enumerate(vals):
            o.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#fff" stroke-width="2"><title>%s, pass %s: %s %s</title></circle>' % (
                X(v), cy + (k - (len(vals) - 1) / 2) * dot_step(len(vals)), BLUE, e(r["label"]), r["passes"][k], fmt % v, e(unit)))
        o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="mean"><title>mean: %s</title></line>' % (X(mean), X(mean), cy - 13, cy + 13, fmt % mean))
        o.append('<text x="%d" y="%.1f" class="mv" text-anchor="end">%s</text>' % (width - 8, cy + 4, e((fmt % mean) + " " + r.get("unit", "TPS"))))
        y += rh
    o.append("</svg>")
    return "\n".join(o)


def bars(rows, xmax, step, unit, name, width=900, left=318, right=120):
    """rows: dicts with label, sub, value, note. One color, the axis starts at 0."""
    top, rh = 14, 40
    pw = width - left - right
    height = top + rh * len(rows) + 44
    X = lambda v: left + v / xmax * pw  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    y1 = top + rh * len(rows)
    t = 0
    while t <= xmax + 1e-9:
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="%s"/>' % (X(t), X(t), top - 4, y1, "zero" if t == 0 else "grid"))
        o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%g</text>' % (X(t), y1 + 16, t))
        t += step
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (left + pw / 2, y1 + 36, e(unit)))
    for i, r in enumerate(rows):
        cy = top + rh * i + rh / 2
        o.append('<text x="12" y="%.1f" class="rl">%s</text>' % (cy - 2, e(r["label"])))
        o.append('<text x="12" y="%.1f" class="rs">%s</text>' % (cy + 13, e(r.get("sub", ""))))
        w = max(X(r["value"]) - X(0), 1)
        o.append('<path d="M%.1f %.1f h%.1f a4 4 0 0 1 4 4 v8 a4 4 0 0 1 -4 4 h%.1f z" fill="%s"><title>%s: %s</title></path>' % (
            X(0), cy - 8, w - 4, -(w - 4), BLUE, e(r["label"]), e(r["note"])))
        o.append('<text x="%.1f" y="%.1f" class="mv">%s</text>' % (X(r["value"]) + 8, cy + 4, e(r["note"])))
    o.append("</svg>")
    return "\n".join(o)


RED = "#c93a3a"


def lanes(panels, xmin, xmax, step, unit, name, width=940, left=290, right=28):
    """panels: dicts with title and lanes. A lane has label, sub and bars. A bar has t0, t1, kind ("work", "wait" or
    "crit"), tip (hover text) and optionally text (a short label drawn right of the bar, in ink).
    Durations are to scale on one time axis for all panels."""
    top, rh, th, gap = 10, 34, 30, 14
    pw = width - left - right
    height = top + sum(th + rh * len(p["lanes"]) + gap for p in panels) + 40
    X = lambda v: left + (min(max(v, xmin), xmax) - xmin) / (xmax - xmin) * pw  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    y1 = height - 40
    n = int(round((xmax - xmin) / step))
    for k in range(n + 1):
        t = xmin + k * step
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="%s"/>' % (X(t), X(t), top, y1, "zero" if k == 0 else "grid"))
        o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%g</text>' % (X(t), y1 + 16, round(t, 6)))
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (left + pw / 2, y1 + 34, e(unit)))
    y = top
    for p in panels:
        o.append('<text x="12" y="%.1f" class="gh">%s</text>' % (y + 20, e(p["title"])))
        y += th
        for ln in p["lanes"]:
            cy = y + rh / 2
            o.append('<text x="12" y="%.1f" class="rl">%s</text>' % (cy - 2, e(ln["label"])))
            o.append('<text x="12" y="%.1f" class="rs">%s</text>' % (cy + 12, e(ln.get("sub", ""))))
            for b in ln["bars"]:
                x0, x1 = X(b["t0"]), X(b["t1"])
                w = max(x1 - x0, 1.5)
                tip = e(b.get("tip", ""))
                if b["kind"] == "wait":
                    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="14" rx="3" class="lwait"><title>%s</title></rect>' % (x0, cy - 7, w, tip))
                else:
                    o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="14" rx="3" fill="%s"><title>%s</title></rect>' % (
                        x0, cy - 7, w, RED if b["kind"] == "crit" else BLUE, tip))
                if b.get("text"):
                    o.append('<text x="%.1f" y="%.1f" class="%s">%s</text>' % (x1 + 6, cy + 4, "lcrit" if b["kind"] == "crit" else "ltext", e(b["text"])))
            y += rh
        y += gap
    o.append("</svg>")
    return "\n".join(o)


ORANGE = "#c2570c"


def pairdots(rows, xmin, xmax, step, unit, name, width=940, left=330, right=40):
    """Dumbbell rows: every row has one or two points (value, series 0 or 1, text). Series 0 is blue, series 1 is
    orange; a thin line joins the points of a row. The value label stands above the dot, in ink."""
    top, rh = 22, 52
    pw = width - left - right
    height = top + rh * len(rows) + 44
    X = lambda v: left + (min(max(v, xmin), xmax) - xmin) / (xmax - xmin) * pw  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    y1 = top + rh * len(rows)
    n = int(round((xmax - xmin) / step))
    for k in range(n + 1):
        t = xmin + k * step
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="grid"/>' % (X(t), X(t), top - 6, y1))
        o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%g</text>' % (X(t), y1 + 16, round(t, 6)))
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (left + pw / 2, y1 + 36, e(unit)))
    for i, r in enumerate(rows):
        cy = top + rh * i + rh / 2 + 6
        o.append('<text x="12" y="%.1f" class="rl">%s</text>' % (cy - 2, e(r["label"])))
        o.append('<text x="12" y="%.1f" class="rs">%s</text>' % (cy + 13, e(r.get("sub", ""))))
        pts = r["points"]
        if len(pts) > 1:
            xs = [X(q["value"]) for q in pts]
            o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="join"/>' % (min(xs), max(xs), cy, cy))
        for q in pts:
            o.append('<circle cx="%.1f" cy="%.1f" r="6.5" fill="%s" stroke="#fff" stroke-width="2"><title>%s: %s</title></circle>' % (
                X(q["value"]), cy, ORANGE if q["series"] else BLUE, e(r["label"]), e(q.get("tip", q["text"]))))
            o.append('<text x="%.1f" y="%.1f" class="mv" text-anchor="middle">%s</text>' % (X(q["value"]), cy - 13, e(q["text"])))
    o.append("</svg>")
    return "\n".join(o)


def curve(points, marks, xmin, xmax, xstep, ymin, ymax, ystep, xunit, yunit, name, width=940, height=360, left=64, right=28):
    """One series of (x, y) points as dots, joined in the order of x by a thin line. marks: labelled positions on the
    x axis (x, text, series), drawn as a short vertical line from the top with the text beside it.
    The y axis does not start at 0: the chart shows the shape over x, and the unit text says so."""
    top, bottom = 44, 54
    pw, ph = width - left - right, height - top - bottom
    X = lambda v: left + (v - xmin) / (xmax - xmin) * pw  # noqa: E731
    Y = lambda v: top + ph - (min(max(v, ymin), ymax) - ymin) / (ymax - ymin) * ph  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    k = 0
    while ymin + k * ystep <= ymax + 1e-9:
        v = ymin + k * ystep
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="grid"/>' % (left, width - right, Y(v), Y(v)))
        o.append('<text x="%d" y="%.1f" class="tick" text-anchor="end">%g</text>' % (left - 8, Y(v) + 4, round(v, 6)))
        k += 1
    k = 0
    while xmin + k * xstep <= xmax + 1e-9:
        v = xmin + k * xstep
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="grid"/>' % (X(v), X(v), top, top + ph))
        o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%g</text>' % (X(v), top + ph + 16, v))
        k += 1
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (left + pw / 2, height - 12, e(xunit)))
    o.append('<text x="12" y="16" class="tick">%s</text>' % e(yunit))
    pts = sorted(points, key=lambda q: q["x"])
    o.append('<polyline fill="none" class="cline" points="%s"/>' % " ".join("%.1f,%.1f" % (X(q["x"]), Y(q["y"])) for q in pts))
    for mk in marks:
        col = ORANGE if mk.get("series") else BLUE
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="2"/>' % (X(mk["x"]), X(mk["x"]), top - 14, top + ph, col))
        anchor = "end" if mk.get("side") == "left" else "start"
        dx = -6 if anchor == "end" else 6
        o.append('<text x="%.1f" y="%d" class="ltext" text-anchor="%s">%s</text>' % (X(mk["x"]) + dx, top - 6 + 14 * mk.get("row", 0), anchor, e(mk["text"])))
    for q in pts:
        o.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#fff" stroke-width="2"><title>%s</title></circle>' % (X(q["x"]), Y(q["y"]), BLUE, e(q["tip"])))
    o.append("</svg>")
    return "\n".join(o)


CSS = """
svg{display:block;max-width:none;font-family:var(--body)}
svg:focus-visible{outline:2px solid var(--link);outline-offset:2px}
.grid{stroke:var(--grid);stroke-width:1}.zero{stroke:var(--ink3);stroke-width:1}
.tick{fill:var(--ink3);font-size:11.5px;font-variant-numeric:tabular-nums}
.gh{fill:var(--ink);font-size:13.5px;font-weight:600}
.rl{fill:var(--ink);font-size:13px;font-weight:500}.rs{fill:var(--ink3);font-size:11.5px}
.mv{fill:var(--ink);font-size:12.5px;font-weight:600;font-variant-numeric:tabular-nums}
.vt{fill:var(--ink2);font-size:11.5px}.vg{fill:var(--goodink);font-size:11.5px;font-weight:600}.vb{fill:var(--badink);font-size:11.5px;font-weight:600}
.ci{stroke:var(--ink);stroke-width:3;stroke-linecap:round}.mean{stroke:var(--ink);stroke-width:2}
.lim{stroke:var(--badink);stroke-width:1.5;stroke-dasharray:5 4}
.join{stroke:var(--ink3);stroke-width:2}.cline{stroke:var(--ink3);stroke-width:1.5}
.lwait{fill:none;stroke:var(--ink3);stroke-width:1.5;stroke-dasharray:4 3}
.level{stroke:var(--ink3);stroke-width:1.5;stroke-dasharray:2 4}
.ltext{fill:var(--ink2);font-size:11.5px;font-variant-numeric:tabular-nums}
.lcrit{fill:var(--badink);font-size:11.5px;font-weight:600;font-variant-numeric:tabular-nums}
"""


# ---- added for amd-fix-20261128 ----
AQUA = "#00b894"
SERIES = (BLUE, ORANGE, AQUA, "#4b5967")   # the three hues are validated together on a white surface
# (scripts/validate_palette.py of the dataviz skill). No fourth hue passes that check against all three, so index 3
# is a neutral grey. It is for an entity that is the only series of its chart (build M in the scans of step S5).


def curves(series, marks, xmin, xmax, xstep, ymin, ymax, ystep, xunit, yunit, name, scale=None, width=940, height=380, left=64, right=176, levels=()):
    """Up to three series of (x, y) points: dots, joined in the order of x by a thin line of the series color.
    series: dicts with name, points (dicts with x, y, tip). marks: labelled positions on the x axis (x, text, series
    index, row), drawn as a short vertical line from the top. scale: (value, text) draws a bracket of that height at
    the right edge, so the reader can judge a difference. Every series has its name at its last point, in ink.
    A series may carry "color": its index in SERIES, so that one entity keeps one color on every chart of the page.
    levels: dicts with y, text (short) and tip, drawn as a dotted grey horizontal line with its text in the column of
    the series names (the level of a reference arm).
    The y axis does not start at 0: the chart shows the shape over x, and the unit text says so."""
    # the labels of the marks stand in rows above the plot; every row beyond the second adds 14 px
    extra = 14 * max(0, max([mk.get("row", 0) for mk in marks] + [0]) - 1)
    top, bottom = 58 + extra, 54
    height += extra
    pw, ph = width - left - right, height - top - bottom
    X = lambda v: left + (v - xmin) / (xmax - xmin) * pw  # noqa: E731
    Y = lambda v: top + ph - (min(max(v, ymin), ymax) - ymin) / (ymax - ymin) * ph  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    k = 0
    while ymin + k * ystep <= ymax + 1e-9:
        v = ymin + k * ystep
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="grid"/>' % (left, left + pw, Y(v), Y(v)))
        o.append('<text x="%d" y="%.1f" class="tick" text-anchor="end">%g</text>' % (left - 8, Y(v) + 4, round(v, 6)))
        k += 1
    k = 0
    while xmin + k * xstep <= xmax + 1e-9:
        v = xmin + k * xstep
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="grid"/>' % (X(v), X(v), top, top + ph))
        o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%g</text>' % (X(v), top + ph + 16, v))
        k += 1
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (left + pw / 2, height - 12, e(xunit)))
    o.append('<text x="12" y="16" class="tick">%s</text>' % e(yunit))
    for lv in levels:
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="level"><title>%s</title></line>' % (left, left + pw, Y(lv["y"]), Y(lv["y"]), e(lv["tip"])))
    for mk in marks:
        col = SERIES[mk.get("series", 0)]
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="%s" stroke-width="1.5" stroke-dasharray="%s"/>' % (
            X(mk["x"]), X(mk["x"]), top - 10 - 14 * mk.get("row", 0), top + ph, col, mk.get("dash", "5 4")))
        anchor = "end" if mk.get("side") == "left" else "start"
        o.append('<text x="%.1f" y="%d" class="ltext" text-anchor="%s">%s</text>' % (
            X(mk["x"]) + (-6 if anchor == "end" else 6), top - 4 - 14 * mk.get("row", 0), anchor, e(mk["text"])))
    ends = []
    for i, s in enumerate(series):
        pts = sorted(s["points"], key=lambda q: q["x"])
        if not pts:
            continue
        col = SERIES[s.get("color", i)]
        o.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" points="%s"/>' % (
            col, " ".join("%.1f,%.1f" % (X(q["x"]), Y(q["y"])) for q in pts)))
        for q in pts:
            o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#fff" stroke-width="2"><title>%s</title></circle>' % (
                X(q["x"]), Y(q["y"]), 6.5 if q.get("big") else 4.5, col, e(q["tip"])))
        ends.append([Y(pts[-1]["y"]), col, s["name"]])
    ends += [[Y(lv["y"]), "", lv["text"]] for lv in levels]   # a level has its short text in the same column, without a dot
    ends.sort()
    for j in range(1, len(ends)):          # keep the end labels 15 px apart
        if ends[j][0] - ends[j - 1][0] < 15:
            ends[j][0] = ends[j - 1][0] + 15
    for y, col, text in ends:
        if col:
            o.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s"/>' % (left + pw + 14, y, col))
            o.append('<text x="%.1f" y="%.1f" class="rl">%s</text>' % (left + pw + 24, y + 4, e(text)))
        else:
            o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="level"/>' % (left + pw + 6, left + pw + 20, y, y))
            o.append('<text x="%.1f" y="%.1f" class="ltext">%s</text>' % (left + pw + 24, y + 4, e(text)))
    if scale:
        v, text = scale
        # at the far right edge, beyond the names of the series; the text runs upward beside the bracket
        y0 = top + ph
        y1 = y0 - v / (ymax - ymin) * ph
        x = width - 30
        o.append('<path d="M%.1f %.1f h6 M%.1f %.1f v%.1f M%.1f %.1f h6" class="join" fill="none"/>' % (x - 3, y0, x, y0, y1 - y0, x - 3, y1))
        o.append('<text class="ltext" text-anchor="start" transform="translate(%.1f %.1f) rotate(-90)">%s</text>' % (x + 16, y0, e(text)))
    o.append("</svg>")
    return "\n".join(o)


def intervals(rows, xmin, xmax, step, axis, unit, name, digits=2, width=940, left=330, right=236):
    """One row per comparison of any unit. A dot is the difference of one pair or pass, the dark bar is the 97.5 %
    interval of the mean, the dark tick is the mean. The dashed lines are the limits of the verdict, the solid line
    is 0. rows: dicts with label, sub, diffs, tips, mean, lo, hi, limits, verdict, good. A row with "head" is a
    group title."""
    top, rh, hh = 34, 46, 30
    # The verdict text is right-aligned at the edge. The longest one must end before the plot (about 6.6 px per letter).
    right = max(right, int(max((len(r.get("verdict", "")) for r in rows if "head" not in r), default=0) * 6.6) + 24)
    pw = width - left - right
    height = top + sum(hh if "head" in r else rh for r in rows) + 44
    X = lambda v: left + (min(max(v, xmin), xmax) - xmin) / (xmax - xmin) * pw  # noqa: E731
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (width, height, width, e(name))]
    y1 = height - 44
    nticks = int(round((xmax - xmin) / step)) + 1
    every = 1
    while nticks / every * 40 > pw:
        every *= 2
    for k in range(nticks):
        t = xmin + k * step
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="%s"/>' % (X(t), X(t), top - 6, y1, "zero" if abs(t) < 1e-9 else "grid"))
        if int(round(t / step)) % every == 0:
            label = ("%+g" % round(t, 6)).replace("-", "−") if abs(t) > 1e-9 else "0"
            o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (X(t), y1 + 16, label))
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (left + pw / 2, y1 + 36, e(axis)))
    y = top
    f = "%+." + str(digits) + "f"
    for r in rows:
        if "head" in r:
            o.append('<text x="12" y="%.1f" class="gh">%s</text>' % (y + 20, e(r["head"])))
            y += hh
            continue
        cy = y + rh / 2
        o.append('<text x="12" y="%.1f" class="rl">%s</text>' % (cy - 3, e(r["label"])))
        o.append('<text x="12" y="%.1f" class="rs">%s</text>' % (cy + 13, e(r.get("sub", ""))))
        for lim in r.get("limits", []):
            if xmin <= lim <= xmax:
                o.append(('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="lim"><title>limit of the verdict: ' + f + ' %s</title></line>') % (
                    X(lim), X(lim), y + 3, y + rh - 3, lim, e(unit)))
        if r.get("mean") is not None:
            o.append(('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="ci"><title>97.5 %% interval of the mean: ' + f + ' to ' + f + ' %s</title></line>') % (
                X(r["lo"]), X(r["hi"]), cy, cy, r["lo"], r["hi"], e(unit)))
            for k, d in enumerate(r["diffs"]):
                tip = r["tips"][k] if r.get("tips") else (f % d) + " " + unit
                o.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#fff" stroke-width="2"><title>%s</title></circle>' % (
                    X(d), cy + (k - (len(r["diffs"]) - 1) / 2) * dot_step(len(r["diffs"])), BLUE, e(tip)))
            o.append(('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="mean"><title>mean: ' + f + ' %s</title></line>') % (
                X(r["mean"]), X(r["mean"]), cy - 13, cy + 13, r["mean"], e(unit)))
            txt = ((f + " %s (" + f + " to " + f + ")") % (r["mean"], unit, r["lo"], r["hi"])).replace("-", "−")
            o.append('<text x="%d" y="%.1f" class="mv" text-anchor="end">%s</text>' % (width - 8, cy - 3, e(txt)))
        cls = "vt" if r.get("good") is None else ("vg" if r["good"] else "vb")
        o.append('<text x="%d" y="%.1f" class="%s" text-anchor="end">%s</text>' % (width - 8, cy + 13, cls, e(r.get("verdict", ""))))
        y += rh
    o.append("</svg>")
    return "\n".join(o)
