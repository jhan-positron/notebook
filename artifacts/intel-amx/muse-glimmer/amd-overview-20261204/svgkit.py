#!/usr/bin/env python3
"""amd-overview-20261204: small helpers that write inline SVG charts for the result page (build_page.py).

Every chart is plain SVG text. Colors come from CSS classes of the page, so the chart follows the page tokens.
A mark carries a <title> element: the browser shows it as a tooltip on hover.
"""
import html


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(v, digits=2):
    return ("%%.%df" % digits) % v


class Scale:
    """Linear map of a data range to a pixel range."""
    def __init__(self, d0, d1, p0, p1):
        self.d0, self.d1, self.p0, self.p1 = d0, d1, p0, p1

    def __call__(self, v):
        return self.p0 + (v - self.d0) * (self.p1 - self.p0) / (self.d1 - self.d0)


def nice_ticks(lo, hi, n=5):
    """Round tick values that cover lo to hi."""
    import math
    span = hi - lo
    raw = span / max(n, 1)
    mag = 10 ** math.floor(math.log10(raw))
    step = min((s for s in (1, 2, 2.5, 5, 10) if s * mag >= raw), default=10) * mag
    first = math.floor(lo / step) * step
    ticks = []
    v = first
    while v <= hi + step * 0.5001:
        if v >= lo - step * 0.5001:
            ticks.append(round(v, 10))
        v += step
    return ticks, step


def text(x, y, s, cls="t", anchor="start", extra=""):
    return '<text x="%.1f" y="%.1f" class="%s" text-anchor="%s"%s>%s</text>' % (x, y, cls, anchor, (" " + extra) if extra else "", esc(s))


def svg_open(w, h, label):
    return '<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (w, h, esc(label))


def dumbbell(rows, unit, digits, label, w=760, row_h=58, better="low", note=None, pad_left=190):
    """Rows of two dots on one shared axis. rows: list of dicts with name, sub, a (value, class, label), b (value, class,
    label), gap (text written between the dots), and optionally c (value, class, label): a third dot, drawn smaller,
    with its value under it. better: "low" or "high" (written under the axis)."""
    vals = [v for r in rows for v in (r["a"][0], r["b"][0])] + [r["c"][0] for r in rows if r.get("c")]
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    lo, hi = lo - span * 0.22, hi + span * 0.22
    ticks, step = nice_ticks(lo, hi, 5)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    three = any(r.get("c") for r in rows)
    # With a third dot the text of the gap stands in a column of its own at the right, so that no dot reaches it.
    top, bottom, right = 26, 44, (250 if three else 46)
    h = top + row_h * len(rows) + bottom
    x = Scale(lo, hi, pad_left, w - right)
    out = [svg_open(w, h, label)]
    y_axis = top + row_h * len(rows)
    for t in ticks:
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="grid"/>' % (x(t), top - 6, x(t), y_axis))
        out.append(text(x(t), y_axis + 16, fmt(t, 0 if step >= 1 else (1 if step >= 0.1 else 2)), "tick", "middle"))
    out.append(text(x(lo), y_axis + 34, "%s (%s is better)" % (unit, "lower" if better == "low" else "higher"), "axis", "start"))
    for i, r in enumerate(rows):
        y = top + row_h * i + row_h / 2
        out.append(text(8, y - 3, r["name"], "rowname"))
        if r.get("sub"):
            out.append(text(8, y + 13, r["sub"], "rowsub"))
        (va, ca, la), (vb, cb, lb) = r["a"], r["b"]
        xa, xb = x(va), x(vb)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="link"/>' % (xa, y, xb, y))
        left_is_a = xa <= xb
        for v, c, lab, px, is_left in ((va, ca, la, xa, left_is_a), (vb, cb, lb, xb, not left_is_a)):
            out.append('<circle cx="%.1f" cy="%.1f" r="7" class="dot %s"><title>%s: %s %s</title></circle>' % (px, y, c, esc(r["name"] + ", " + lab), fmt(v, digits), esc(unit)))
            # value label outside the pair: left dot to the left, right dot to the right
            if three and abs(xa - xb) < 74:
                # A third dot can lie beside the pair, so both labels stand above the dots and lean away from each other.
                out.append(text(px + (6 if is_left else -6), y - 13, fmt(v, digits), "val", "end" if is_left else "start"))
            elif abs(xa - xb) < 74:
                out.append(text(px + (-11 if is_left else 11), y + 4, fmt(v, digits), "val", "end" if is_left else "start"))
            else:
                out.append(text(px, y - 13, fmt(v, digits), "val", "middle"))
        if r.get("c"):
            vc, cc, lc = r["c"]
            out.append('<circle cx="%.1f" cy="%.1f" r="5" class="dot %s"><title>%s: %s %s</title></circle>' % (x(vc), y, cc, esc(r["name"] + ", " + lc), fmt(vc, digits), esc(unit)))
            out.append(text(x(vc), y + 19, fmt(vc, digits), "val", "middle"))
        if r.get("gap"):
            if three:
                out.append(text(w - right + 16, y + 4, r["gap"], "gap " + r.get("gapcls", ""), "start"))
            elif abs(xa - xb) < 74:
                gx = max(xa, xb) + 11 + 8 * len(fmt(max(va, vb), digits)) + 6
                if gx + 6.6 * len(r["gap"]) <= w - 4:
                    out.append(text(gx, y + 4, r["gap"], "gap " + r.get("gapcls", ""), "start"))
                else:
                    # No room at the right of the pair: the text stands under the pair and ends at the right edge.
                    out.append(text(w - 6, y + 22, r["gap"], "gap " + r.get("gapcls", ""), "end"))
            else:
                out.append(text((xa + xb) / 2, y + 19, r["gap"], "gap " + r.get("gapcls", ""), "middle"))
    if note:
        out.append(text(w - right, y_axis + 34, note, "axis", "end"))
    out.append("</svg>")
    return "\n".join(out)


def line_panels(panels, w=760, h=280, label=""):
    """One row of small line charts with a shared x axis of categories (dates).
    panels: list of dicts: title, x (list of labels), y (list of floats), split (index of the first point of the second
    era), unit, digits, notes (list of text lines)."""
    n = len(panels)
    gap = 34
    pw = (w - gap * (n - 1)) / n
    out = [svg_open(w, h, label)]
    for k, p in enumerate(panels):
        x0 = k * (pw + gap)
        left, right, top, bottom = 46, 22, 66, 34
        ys = p["y"]
        lo, hi = min(ys), max(ys)
        span = (hi - lo) or 1.0
        lo, hi = lo - span * 0.18, hi + span * 0.18
        ticks, step = nice_ticks(lo, hi, 4)
        lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
        X = Scale(0, len(ys) - 1, x0 + left, x0 + pw - right)
        Y = Scale(lo, hi, h - bottom, top)
        out.append(text(x0 + 2, 15, p["title"], "ptitle"))
        if p.get("subtitle"):
            out.append(text(x0 + 2, 31, p["subtitle"], "rowsub"))
        for t in ticks:
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="grid"/>' % (x0 + left, Y(t), x0 + pw - right, Y(t)))
            out.append(text(x0 + left - 6, Y(t) + 4, fmt(t, 0 if step >= 1 else (1 if step >= 0.1 else 2)), "tick", "end"))
        s = p["split"]
        xs = (X(s - 1) + X(s)) / 2
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="rule"/>' % (xs, top - 4, xs, h - bottom))
        for a, b, cls in ((0, s, "era1"), (s, len(ys), "era2")):
            pts = " ".join("%.1f,%.1f" % (X(i), Y(ys[i])) for i in range(a, b))
            out.append('<polyline points="%s" class="line %s"/>' % (pts, cls))
            mean = sum(ys[a:b]) / (b - a)
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="mean %s"/>' % (X(a) - 4, Y(mean), X(b - 1) + 4, Y(mean), cls))
            for i in range(a, b):
                out.append('<circle cx="%.1f" cy="%.1f" r="4" class="dot %s"><title>%s: %s %s</title></circle>' % (X(i), Y(ys[i]), cls, esc(p["x"][i]), fmt(ys[i], p["digits"]), esc(p["unit"])))
        for i in range(0, len(ys), 2):
            out.append(text(X(i), h - bottom + 15, p["x"][i][5:], "tick", "middle"))
        if p.get("note"):
            out.append(text(x0 + 2, 48, p["note"], "note"))
    out.append("</svg>")
    return "\n".join(out)


def dot_interval(rows, unit, digits, label, w=760, row_h=46, pad_left=250, zero_label=None):
    """Rows with one dot (a mean) and a whisker (lo to hi) on one shared axis that includes zero.
    rows: list of dicts with name, sub, value, lo, hi, cls (class of the dot), points (single values, drawn as small
    ticks), tag (text written right of the whisker), limit (optional: a dashed mark at this value, with its number).
    zero_label: text at the zero line."""
    vals = [v for r in rows for v in (r["lo"], r["hi"], r["value"])] + [0.0] + [r["limit"] for r in rows if r.get("limit") is not None]
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    lo, hi = lo - span * 0.06, hi + span * 0.30
    ticks, step = nice_ticks(lo, hi, 6)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    top, bottom, right = 30, 40, 20
    h = top + row_h * len(rows) + bottom
    x = Scale(lo, hi, pad_left, w - right)
    out = [svg_open(w, h, label)]
    y_axis = top + row_h * len(rows)
    for t in ticks:
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="grid"/>' % (x(t), top - 6, x(t), y_axis))
        out.append(text(x(t), y_axis + 16, ("%+." + ("0" if step >= 1 else "1") + "f") % t if t else "0", "tick", "middle"))
    out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="zero"/>' % (x(0), top - 12, x(0), y_axis))
    if zero_label:
        out.append(text(x(0) + 5, top - 14, zero_label, "axis", "start"))
    out.append(text(pad_left, y_axis + 33, unit, "axis", "start"))
    for i, r in enumerate(rows):
        y = top + row_h * i + row_h / 2
        out.append(text(8, y - 2, r["name"], "rowname"))
        if r.get("sub"):
            out.append(text(8, y + 13, r["sub"], "rowsub"))
        if r.get("limit") is not None:
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="rule"><title>%s: limit of the rule, %s %s</title></line>' % (
                x(r["limit"]), y - 12, x(r["limit"]), y + 12, esc(r["name"]), ("%+." + str(digits) + "f") % r["limit"], esc(unit)))
            out.append(text(x(r["limit"]) - 5, y + 4, "limit " + ("%+." + str(digits) + "f") % r["limit"], "tick", "end"))
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="whisker"/>' % (x(r["lo"]), y, x(r["hi"]), y))
        for v in r.get("points", []):
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="pt"><title>%s: one block pass, %s %s</title></line>' % (
                x(v), y - 6, x(v), y + 6, esc(r["name"]), ("%+." + str(digits) + "f") % v, esc(unit)))
        out.append('<circle cx="%.1f" cy="%.1f" r="7" class="dot %s"><title>%s: mean %s %s (spread %s to %s)</title></circle>' % (
            x(r["value"]), y, r.get("cls", "era1"), esc(r["name"]), ("%+." + str(digits) + "f") % r["value"], esc(unit),
            ("%+." + str(digits) + "f") % r["lo"], ("%+." + str(digits) + "f") % r["hi"]))
        out.append(text(x(r["hi"]) + 10, y + 4, r.get("tag", ("%+." + str(digits) + "f") % r["value"]), "val", "start"))
    out.append("</svg>")
    return "\n".join(out)
