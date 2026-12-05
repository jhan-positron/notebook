#!/usr/bin/env python3
"""capture_chart.py - the chart and the table of one side comparison of the Intel capture (record ../intel-capture.md).
Used by gen_capture_page.py. One row per measure: the mean of the slow side against the mean of the fast side.

Words: measure = one number per run that the rule of the record judges (events per 1,000 K-row reads, a share of the
K-row loads, a latency). Slow and fast side = the two array places (or array offsets) that a capture compares.
Yardstick = the smallest difference that the rule counts as a difference: the larger of a relative part of the fast
mean and a floor. Counting error = the statistical error of a measure that comes from samples (est., 1 standard
deviation).

The x position of a row is (slow mean - fast mean) / yardstick. So the band from -1 to +1 has the same meaning in
every row, and measures with different units share one axis. The label of a row gives the two means and the
difference in percent, so the reader does not need the axis for a number.

Colors: slot 1 (blue) of the reference palette of the chart rules for the slow side, a neutral gray for the fast
side (the reference of every row). The two sides also differ by shape (dot and long tick against short tick).
"""
import html
import math

BLUE, GRAY, INK, MUTED, RULE, BAND = "#257de0", "#8a929c", "#1b1f24", "#5b6570", "#dfe4ea", "#eef2f6"
W = 880


def esc(t):
    return html.escape(str(t), quote=True)


def text(x, y, s, size=11, anchor="start", fill=INK, weight=400):
    return '<text x="%.1f" y="%.1f" font-size="%.1f" text-anchor="%s" fill="%s" font-weight="%d">%s</text>' % (
        x, y, size, anchor, fill, weight, esc(s))


def hit(x, y, w, h, tip):
    return '<rect class="hit" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffffff" fill-opacity="0" data-tip="%s"/>' % (
        x, y, w, h, esc(tip))


def num(v, digits=4):
    """A value with a fixed number of significant digits, without exponent form for the usual sizes."""
    if v is None or v != v:
        return "-"
    if v == 0:
        return "0"
    a = abs(v)
    if a >= 100000:   # 4 significant digits, written out with separators
        step = 10 ** (int(math.floor(math.log10(a))) - 3)
        return "{:,.0f}".format(round(v / step) * step)
    if a < 0.0001:    # 3 significant digits, written out
        return "%.*f" % (2 - int(math.floor(math.log10(a))), v)
    if a >= 1000:
        return "{:,.0f}".format(v)
    if a >= 100:
        return "%.1f" % v
    if a >= 10:
        return "%.2f" % v
    if a >= 1:
        return "%.3f" % v
    return ("%%.%dg" % digits) % v


def pct_diff(m):
    """Difference of the slow mean from the fast mean in percent, as text; '-' when the fast mean is 0 or missing."""
    s, f = m.get("slow_mean"), m.get("fast_mean")
    if s is None or f is None or s != s or f != f or f == 0:
        return "-"
    return "%+.2f %%" % (100.0 * (s / f - 1.0))


def chart(rows, aria, clip=4.0, label_w=330, note_w=236):
    """rows = [(label, measure dict, is main measure)]. Returns the SVG text of the comparison chart."""
    top, row_h, bottom = 34, 31, 40
    h = top + row_h * len(rows) + bottom
    x0, x1 = label_w, W - note_w
    mid = (x0 + x1) / 2.0
    unit = (x1 - x0) / (2.0 * clip)

    def px(v):
        return mid + max(-clip, min(clip, v)) * unit
    b = []
    # the band of the yardstick, the zero line, the axis ticks
    b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (px(-1), top - 6, px(1) - px(-1), row_h * len(rows) + 8, BAND))
    for v in range(-int(clip), int(clip) + 1):
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (px(v), top - 6, px(v), top + row_h * len(rows) + 2, RULE if v else GRAY))
        b.append(text(px(v), h - 22, ("%+d" % v) if v else "0", 10.5, "middle", MUTED))
    b.append(text(mid, h - 7, "difference slow - fast, in yardsticks of the measure (band: smaller than one yardstick)", 10.5, "middle", MUTED))
    b.append(text(px(-1) + 3, top - 12, "below the yardstick", 10, "start", MUTED))
    b.append(text(x0 - 8, top - 12, "measure (bold: main measure)", 10, "end", MUTED))
    b.append(text(x1 + 10, top - 12, "difference: word of the rule", 10, "start", MUTED))
    for i, (label, m, main) in enumerate(rows):
        y = top + row_h * i + row_h / 2.0
        if i:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.6"/>' % (y - row_h / 2.0, W, y - row_h / 2.0, RULE))
        b.append(text(x0 - 8, y + 3.5, label, 11, "end", INK, 600 if main else 400))
        yard, fm, sm = m.get("yardstick"), m.get("fast_mean"), m.get("slow_mean")
        word = m.get("word", "")
        ok = yard is not None and yard == yard and yard > 0 and fm is not None and fm == fm and sm is not None and sm == sm
        more = ""
        tip = "%s. Slow side: mean %s (runs %s). Fast side: mean %s (runs %s). Yardstick %s. 3 counting errors %s. By the rule: %s." % (
            m.get("title", label), num(sm), ", ".join(num(v) for v in m.get("slow", [])), num(fm), ", ".join(num(v) for v in m.get("fast", [])),
            num(yard), num(3 * (m.get("error") or 0.0)) if (m.get("error") or 0.0) else "none (a counter)", word)
        if ok:
            for v in m.get("fast", []):
                if v is not None and v == v:
                    xx = px((v - fm) / yard)
                    b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (xx, y - 4, xx, y + 4, GRAY))
            for v in m.get("slow", []):
                if v is not None and v == v:
                    xx = px((v - fm) / yard)
                    b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (xx, y - 8, xx, y + 8, BLUE))
            d = (sm - fm) / yard
            err = 3.0 * (m.get("error") or 0.0) / yard
            if err > 0:
                b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.4"/>' % (px(d - err), y, px(d + err), y, INK))
            if abs(d) > clip:   # outside the axis: a triangle at the edge, the label carries the number
                xx, s = px(d), (1 if d > 0 else -1)
                b.append('<path d="M%.1f,%.1f l%.1f,-6 l0,12 z" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (xx + 2 * s, y, -9.0 * s, BLUE))
            else:
                b.append('<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (px(d), y, BLUE))
            note = "%s: %s" % (pct_diff(m), word)
            if abs(d) > clip:   # the second line carries the place beyond the axis
                more = " (%+.1f yardsticks)" % d
        else:
            note = word or "no value"
        b.append(text(x1 + 10, y - 1.0, note, 10.8, "start", INK, 600 if word.startswith("differs") else 400))
        b.append(text(x1 + 10, y + 11.0, "slow %s, fast %s%s" % (num(sm), num(fm), more), 9.6, "start", MUTED))
        b.append(hit(0, y - row_h / 2.0, W, row_h, tip))
    return '<div class="scroll"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg></div>' % (W, h, esc(aria), "".join(b))


LEGEND = ('<div class="legend2"><span><svg style="width:14px;height:14px" viewBox="0 0 14 14"><circle cx="7" cy="7" r="5" fill="%s"/></svg> mean of the slow side</span>'
          '<span><svg style="width:6px;height:16px" viewBox="0 0 6 16"><line x1="3" y1="0" x2="3" y2="16" stroke="%s" stroke-width="2"/></svg> one run of the slow side</span>'
          '<span><svg style="width:6px;height:16px" viewBox="0 0 6 16"><line x1="3" y1="4" x2="3" y2="12" stroke="%s" stroke-width="2"/></svg> one run of the fast side (the fast mean is the zero line)</span>'
          '<span><svg style="width:22px;height:14px" viewBox="0 0 22 14"><line x1="0" y1="7" x2="22" y2="7" stroke="%s" stroke-width="1.4"/></svg> 3 counting errors (est.)</span>'
          '<span><svg style="width:16px;height:14px" viewBox="0 0 16 14"><rect x="0" y="1" width="16" height="12" fill="%s"/></svg> smaller than the yardstick</span></div>') % (BLUE, BLUE, GRAY, INK, BAND)


def table(rows):
    """The exact numbers of the rows of a chart."""
    head = ("Measure", "Slow side: runs", "Fast side: runs", "Slow mean", "Fast mean", "Difference", "Yardstick", "3 counting errors (est.)", "By the rule")
    th = "".join('<th%s>%s</th>' % (' class="num"' if 1 <= i <= 7 else "", esc(c)) for i, c in enumerate(head))
    out = []
    for label, m, main in rows:
        err = m.get("error") or 0.0
        cells = ("<b>%s</b>" % esc(label) if main else esc(label), esc(" ".join(num(v) for v in m.get("slow", []))), esc(" ".join(num(v) for v in m.get("fast", []))),
                 esc(num(m.get("slow_mean"))), esc(num(m.get("fast_mean"))), esc(pct_diff(m)), esc(num(m.get("yardstick"))),
                 esc(num(3 * err)) if err else "none (a counter)", esc(m.get("word", "")))
        out.append("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if 1 <= i <= 7 else "", c) for i, c in enumerate(cells)))
    return '<div class="scroll"><table class="cmp"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, "".join(out))


def pair_chart(rows, aria, clip=9.0, label_w=330, note_w=250):
    """rows = [(label, measure dict of kvmini4_pair_report.py, is highlighted)]. One dot per pair run: the difference
    slow - fast of that run, in counting errors of the run. The band from -3 to +3 holds the differences that one run
    cannot tell from zero. A measure differs inside the process when both dots lie outside the band on one side."""
    top, row_h, bottom = 34, 31, 40
    h = top + row_h * len(rows) + bottom
    x0, x1 = label_w, W - note_w
    mid = (x0 + x1) / 2.0
    unit = (x1 - x0) / (2.0 * clip)

    def px(v):
        return mid + max(-clip, min(clip, v)) * unit
    b = []
    b.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (px(-3), top - 6, px(3) - px(-3), row_h * len(rows) + 8, BAND))
    for v in range(-int(clip), int(clip) + 1, 3):
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (px(v), top - 6, px(v), top + row_h * len(rows) + 2, RULE if v else GRAY))
        b.append(text(px(v), h - 22, ("%+d" % v) if v else "0", 10.5, "middle", MUTED))
    b.append(text(mid, h - 7, "difference slow - fast of one run, in counting errors of that run (band: fewer than 3)", 10.5, "middle", MUTED))
    b.append(text(px(-3) + 3, top - 12, "a run cannot show it", 10, "start", MUTED))
    b.append(text(x0 - 8, top - 12, "measure", 10, "end", MUTED))
    b.append(text(x1 + 10, top - 12, "difference of the means: word of the rule", 10, "start", MUTED))
    for i, (label, m, main) in enumerate(rows):
        y = top + row_h * i + row_h / 2.0
        if i:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.6"/>' % (y - row_h / 2.0, W, y - row_h / 2.0, RULE))
        b.append(text(x0 - 8, y + 3.5, label, 11, "end", INK, 600 if main else 400))
        word = m.get("word", "")
        zs = [d / e for d, e in zip(m.get("diff", []), m.get("err", [])) if e]
        sm, fm, vis = m.get("slow_mean"), m.get("fast_mean"), m.get("visible")
        tip = "%s. Slow place: %s (runs %s). Fast place: %s (runs %s). Difference per run: %s. 3 counting errors per run: %s. The two runs together could show %s. By the rule: %s." % (
            m.get("title", label), num(sm), ", ".join(num(v) for v in m.get("slow", [])), num(fm), ", ".join(num(v) for v in m.get("fast", [])),
            ", ".join("%+.4g" % v for v in m.get("diff", [])), ", ".join(num(3 * v) for v in m.get("err", [])), num(vis), word)
        for k, z in enumerate(zs):
            if abs(z) > clip:
                xx, sg = px(z), (1 if z > 0 else -1)
                b.append('<path d="M%.1f,%.1f l%.1f,-6 l0,12 z" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (xx + 2 * sg, y, -9.0 * sg, BLUE))
            else:
                b.append('<circle cx="%.1f" cy="%.1f" r="4.6" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (px(z), y, BLUE))
        note = "%s: %s" % (pct_diff(m), word.replace(" inside the process", "")) if zs else (word or "no value")
        b.append(text(x1 + 10, y - 1.0, note, 10.8, "start", INK, 600 if word.startswith("differs") else 400))
        sub = "slow %s, fast %s" % (num(sm), num(fm))
        if zs and not word.startswith("differs") and vis is not None and vis == vis and fm:
            sub += "; could show %.2g %%" % (100.0 * vis / abs(fm))
        b.append(text(x1 + 10, y + 11.0, sub, 9.6, "start", MUTED))
        b.append(hit(0, y - row_h / 2.0, W, row_h, tip))
    return '<div class="scroll"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg></div>' % (W, h, esc(aria), "".join(b))


PAIR_LEGEND = ('<div class="legend2"><span><svg style="width:14px;height:14px" viewBox="0 0 14 14"><circle cx="7" cy="7" r="5" fill="%s"/></svg> one pair run: '
               'difference slow - fast inside that process</span>'
               '<span><svg style="width:16px;height:14px" viewBox="0 0 16 14"><rect x="0" y="1" width="16" height="12" fill="%s"/></svg> fewer than 3 counting errors '
               '(est.)</span></div>') % (BLUE, BAND)


def pair_table(rows):
    """The exact numbers of the rows of a pair chart."""
    head = ("Measure", "Slow place: runs", "Fast place: runs", "Difference: runs", "3 counting errors: runs (est.)", "Difference of the means",
            "Smallest difference the runs could show", "By the rule")
    th = "".join('<th%s>%s</th>' % (' class="num"' if 1 <= i <= 6 else "", esc(c)) for i, c in enumerate(head))
    out = []
    for label, m, main in rows:
        vis, fm = m.get("visible"), m.get("fast_mean")
        cells = ("<b>%s</b>" % esc(label) if main else esc(label), esc(" ".join(num(v) for v in m.get("slow", []))), esc(" ".join(num(v) for v in m.get("fast", []))),
                 esc(" ".join("%+.4g" % v for v in m.get("diff", []))), esc(" ".join(num(3 * v) for v in m.get("err", []))), esc(pct_diff(m)),
                 esc("%s (%.2g %%)" % (num(vis), 100.0 * vis / abs(fm)) if (vis is not None and vis == vis and fm) else "-"), esc(m.get("word", "")))
        out.append("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if 1 <= i <= 6 else "", c) for i, c in enumerate(cells)))
    return '<div class="scroll"><table class="cmp"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, "".join(out))


def dumbbell(rows, aria, xmax, unit, axis_title, label_w=250, note_w=190, ticks=None, fmt="%.2f", top=30, row_h=46, bottom=40):
    """Paired comparison. rows = [(label, sub label, fast value, slow value, note, tip)]. One row per system: a gray dot
    for the fast array place, a blue dot for the slow one, a line between them, the value at every dot, and the note
    (the size of the gap) at the right. The x axis starts at 0."""
    h = top + row_h * len(rows) + bottom
    x0, x1 = label_w, W - note_w

    def px(v):
        return x0 + (x1 - x0) * max(0.0, min(xmax, v)) / xmax
    b = []
    ticks = ticks or [xmax * i / 4.0 for i in range(5)]
    for v in ticks:
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (px(v), top - 6, px(v), top + row_h * len(rows), RULE if v else GRAY))
        b.append(text(px(v), h - 22, ("%g" % v) + unit, 10.5, "middle", MUTED))
    b.append(text((x0 + x1) / 2.0, h - 7, axis_title, 10.5, "middle", MUTED))
    for i, (label, sub, vf, vs, note, tip) in enumerate(rows):
        y = top + row_h * i + row_h / 2.0
        if i:
            b.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="0.6"/>' % (y - row_h / 2.0, W, y - row_h / 2.0, RULE))
        b.append(text(x0 - 10, y - 1, label, 11.5, "end", INK, 600))
        b.append(text(x0 - 10, y + 12, sub, 9.8, "end", MUTED))
        b.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (px(vf), y, px(vs), y, INK))
        b.append('<circle cx="%.1f" cy="%.1f" r="6" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (px(vf), y, GRAY))
        b.append('<circle cx="%.1f" cy="%.1f" r="6" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (px(vs), y, BLUE))
        close = abs(px(vs) - px(vf)) < 46
        if close:   # the two dots lie together: one label above, one below
            if min(px(vs), px(vf)) < x0 + 56:   # at the left edge: the labels start right of the dots, clear of the row label
                xr = max(px(vs), px(vf)) + 11
                b.append(text(xr, y - 4, "slow " + (fmt % vs) + unit, 10.5, "start", INK, 600))
                b.append(text(xr, y + 10, "fast " + (fmt % vf) + unit, 10.5, "start", INK))
            else:
                b.append(text(px(vs), y - 11, "slow " + (fmt % vs) + unit, 10.5, "middle", INK, 600))
                b.append(text(px(vf), y + 19, "fast " + (fmt % vf) + unit, 10.5, "middle", INK))
        else:
            lo, hi = (vf, vs) if vf <= vs else (vs, vf)
            b.append(text(px(lo) - 10, y + 3.5, ("fast " if lo == vf else "slow ") + (fmt % lo) + unit, 10.5, "end", INK, 400 if lo == vf else 600))
            b.append(text(px(hi) + 10, y + 3.5, ("slow " if hi == vs else "fast ") + (fmt % hi) + unit, 10.5, "start", INK, 600 if hi == vs else 400))
        b.append(text(x1 + 12, y + 3.5, note, 11.5, "start", INK, 600))
        b.append(hit(0, y - row_h / 2.0, W, row_h, tip))
    return '<div class="scroll"><svg viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg></div>' % (W, h, esc(aria), "".join(b))


DUMB_LEGEND = ('<div class="legend2"><span><svg style="width:14px;height:14px" viewBox="0 0 14 14"><circle cx="7" cy="7" r="5" fill="%s"/></svg> slow array place</span>'
               '<span><svg style="width:14px;height:14px" viewBox="0 0 14 14"><circle cx="7" cy="7" r="5" fill="%s"/></svg> fast array place</span></div>') % (BLUE, GRAY)
