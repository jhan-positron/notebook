#!/usr/bin/env python3
"""amd-regress-20261127: the charts of the result page (used by gen_report.py).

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
                    X(d), cy + (k - (len(r["diffs"]) - 1) / 2) * 4.5, BLUE, r["passes"][k], d))
            o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="mean"><title>mean: %+.2f %%</title></line>' % (X(r["mean"]), X(r["mean"]), cy - 13, cy + 13, r["mean"]))
            txt = ("%+.2f %% (%+.2f to %+.2f)" % (r["mean"], r["lo"], r["hi"])).replace("-", "−")
            o.append('<text x="%d" y="%.1f" class="mv" text-anchor="end">%s</text>' % (width - 8, cy - 3, txt))
        cls = "vt" if r.get("good") is None else ("vg" if r["good"] else "vb")
        o.append('<text x="%d" y="%.1f" class="%s" text-anchor="end">%s</text>' % (width - 8, cy + 13, cls, e(r.get("verdict", ""))))
        y += rh
    o.append("</svg>")
    return "\n".join(o)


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
                X(v), cy + (k - (len(vals) - 1) / 2) * 4.5, BLUE, e(r["label"]), r["passes"][k], fmt % v, e(unit)))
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
.ltext{fill:var(--ink2);font-size:11.5px;font-variant-numeric:tabular-nums}
.lcrit{fill:var(--badink);font-size:11.5px;font-weight:600;font-variant-numeric:tabular-nums}
"""
