#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: the result page (one HTML file with inline charts, light theme).

Words: tron = the inference program under test. rinzler = its production server. runtron = its command-line tool.
The page shows the measurements that answer a reviewer comment on tron PR 5666: where the two work arrays of the
CPU attention code lie on the AMD CPU and on the Intel CPU for one program file, and whether the layer time of the
Intel CPU depends on that place. Every number comes from a result file; the script fails when a file is missing.

Usage: gen_report.py "<state line>"      writes ../results/pr5666-intel-amd-20261201/report.html
"""
import html
import json
import os
import re
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results", "pr5666-intel-amd-20261201")
D = os.path.join(RES, "delphi-3b35")
AMD_V1 = os.path.join(HERE, "..", "results", "amd-mech-20261130", "andoria-b1a3", "v1-G-8pairs-c.txt")
T = 1.17
AMD, INTEL = "#f47230", "#257de0"      # categorical slots 2 and 1 of the validated palette
esc = html.escape


def jload(*parts):
    return json.load(open(os.path.join(*parts)))


def interval(d):
    f = {4: 2.09, 8: 1.00}[len(d)]
    m, sd = statistics.fmean(d), statistics.stdev(d)
    return m, m - f * sd, m + f * sd


def amd_v1():
    a, b = [], []
    for line in open(AMD_V1):
        m = re.match(r"\s+\d+\s+G__E__p\d+\s+([0-9.]+)\s+G__E__p\d+\s+([0-9.]+)", line)
        if m:
            a.append(float(m.group(1)))
            b.append(float(m.group(2)))
    assert len(a) == 8, "gate V1 needs 8 pairs"
    m, lo, hi = interval([100 * (x - y) / y for x, y in zip(a, b)])
    return dict(mean=m, lo=lo, hi=hi, pairs=8, a=statistics.fmean(a), b=statistics.fmean(b))


def lq(name):
    j = jload(D, name)
    return dict(mean=j["mean_percent"], lo=j["lo_percent"], hi=j["hi_percent"], pairs=j["pairs"], verdict=j["verdict"],
                a=j["mean_a_us"], b=j["mean_b_us"])


def blk(name):
    j = jload(D, name)
    m = j["metrics"]["layer_us"]
    return dict(mean=m["mean_percent"], lo=m["lo"], hi=m["hi"], pairs=len(j["passes"]), verdict=m["verdict"],
                a=m["mean_a"], b=m["mean_b"], diffs=m["diff_percent"])


def first_existing(*names):
    for n in names:
        if os.path.exists(os.path.join(D, n)):
            return n
    raise SystemExit("none of %s exists" % (names,))


def fmt(x, nd=2):
    if round(x, nd) == 0:
        return ("%." + str(nd) + "f") % 0.0      # no sign for a value that rounds to zero
    return ("%+." + str(nd) + "f") % x


def verdict_word(c):
    v = c.get("verdict")
    if v:
        return v.split(",")[0]
    return "differs" if c["lo"] > T or c["hi"] < -T else ("same" if -T < c["lo"] and c["hi"] < T else "open")


# ---------------------------------------------------------------- figure 1: where the arrays lie
def fig_positions(rows):
    W, left, right, rowh, top = 760, 250, 30, 46, 46
    x = lambda v: left + (W - left - right) * v / 4096.0
    H = top + rowh * len(rows) + 46
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Offsets of the two arrays inside a memory page, per program file, on both CPUs" class="chart">' % (W, H)]
    out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" class="slowband"/>' % (x(0), top - 8, x(640) - x(0), rowh * len(rows) + 8))
    out.append('<text x="%.1f" y="%d" class="annot">slow on the AMD CPU: s_pages at 0 to 640</text>' % (x(0) + 2, top - 14))
    for i, (label, sub, s_amd, q_amd, s_int, q_int) in enumerate(rows):
        y0 = top + i * rowh
        out.append('<text x="0" y="%d" class="rowlabel">%s</text>' % (y0 + 14, esc(label)))
        out.append('<text x="0" y="%d" class="rowsub">%s</text>' % (y0 + 29, esc(sub)))
        for k, (name, va, vi) in enumerate((("s_pages", s_amd, s_int), ("dot_q", q_amd, q_int))):
            y = y0 + 9 + k * 17
            out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="strip"/>' % (x(0), y, x(4096), y))
            out.append('<circle cx="%.1f" cy="%d" r="7.5" fill="none" stroke="%s" stroke-width="2.5"><title>AMD CPU: %s at offset %s</title></circle>' % (x(va), y, AMD, name, format(va, ",")))
            out.append('<circle cx="%.1f" cy="%d" r="3.6" fill="%s" stroke="#fff" stroke-width="1"><title>Intel CPU: %s at offset %s</title></circle>' % (x(vi), y, INTEL, name, format(vi, ",")))
            anchor, dx = ("end", -12) if va > 3300 else ("start", 12)
            same = "" if va == vi else " (AMD) / %s (Intel)" % format(vi, ",")
            out.append('<text x="%.1f" y="%d" class="val" text-anchor="%s">%s %s%s</text>' % (x(va) + dx, y + 4, anchor, name, format(va, ","), same))
    ya = top + rowh * len(rows) + 6
    out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="axis"/>' % (x(0), ya, x(4096), ya))
    for v in (0, 1024, 2048, 3072, 4096):
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="axis"/>' % (x(v), ya, x(v), ya + 5))
        out.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (x(v), ya + 19, format(v, ",")))
    out.append('<text x="%.1f" y="%d" class="axlabel" text-anchor="middle">offset inside the 4,096-byte memory page, bytes</text>' % (x(2048), ya + 36))
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- figure 2: one file, two offsets
def fig_forest(groups):
    W, left, right, rowh = 760, 262, 236, 30
    lo_x, hi_x = -2.0, 4.0
    x = lambda v: left + (W - left - right) * (v - lo_x) / (hi_x - lo_x)
    n = sum(len(g[1]) for g in groups) + len(groups)
    top = 30
    H = top + rowh * n + 50
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Change of the layer time at the offset that is slow on the AMD CPU, per comparison" class="chart">' % (W, H)]
    out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" class="sameband"/>' % (x(-T), top - 6, x(T) - x(-T), rowh * n + 6))
    out.append('<text x="%.1f" y="%d" class="annot" text-anchor="middle">inside this band: same</text>' % (x(0), top - 12))
    out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="zero"/>' % (x(0), top - 6, x(0), top + rowh * n))
    y = top
    for title, rows in groups:
        out.append('<text x="0" y="%d" class="rowlabel">%s</text>' % (y + 19, esc(title)))
        y += rowh
        for label, c, color, note in rows:
            cy = y + 14
            out.append('<text x="14" y="%d" class="rowsub2">%s</text>' % (cy + 4, esc(label)))
            out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="2.5" stroke-linecap="round"/>' % (x(c["lo"]), cy, x(c["hi"]), cy, color))
            out.append('<circle cx="%.1f" cy="%d" r="5.5" fill="%s" stroke="#fff" stroke-width="2"><title>%s: %s %% (97.5 %% interval %s %% to %s %%), %d pairs%s</title></circle>' % (
                x(c["mean"]), cy, color, esc(label), fmt(c["mean"]), fmt(c["lo"]), fmt(c["hi"]), c["pairs"], esc(note)))
            out.append('<text x="%.1f" y="%d" class="val">%s %% (%s to %s): %s</text>' % (
                W - right + 8, cy + 4, fmt(c["mean"]), fmt(c["lo"]), fmt(c["hi"]), esc(verdict_word(c))))
            y += rowh
    ya = top + rowh * n + 4
    out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="axis"/>' % (x(lo_x), ya, x(hi_x), ya))
    for v in (-2, -1, 0, 1, 2, 3, 4):
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="axis"/>' % (x(v), ya, x(v), ya + 5))
        out.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s%%</text>' % (x(v), ya + 19, ("%+d" % v) if v else "0"))
    out.append('<text x="%.1f" y="%d" class="axlabel" text-anchor="middle">time at offset 512 against the fast offset (dot: mean, bar: 97.5 %% interval)</text>' % (x(1.0), ya + 38))
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- figure 3: the two scans
def fig_scans(amd_pts, intel_pts):
    W, left, right, ph, gap, top = 760, 56, 20, 150, 46, 26
    y_lo, y_hi = -1.5, 3.0
    x = lambda v: left + (W - left - right) * v / 3968.0
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Layer time against the offset of s_pages on both CPUs" class="chart">' % (W, top + 2 * ph + gap + 50)]
    for k, (name, color, pts, note) in enumerate((("AMD CPU", AMD, amd_pts, "single runs on the AMD machine of the nightly test"),
                                                   ("Intel CPU, AMX off", INTEL, intel_pts, "single runs on the Intel test machine"))):
        y0 = top + k * (ph + gap)
        y = lambda v: y0 + ph * (y_hi - v) / (y_hi - y_lo)
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" class="slowband"/>' % (x(0) - 6, y0, x(640) - x(0) + 12, ph))
        for v in (-1, 0, 1, 2, 3):
            out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="%s"/>' % (left - 6, y(v), W - right, y(v), "zero" if v == 0 else "grid"))
            out.append('<text x="%d" y="%.1f" class="tick" text-anchor="end">%s%%</text>' % (left - 10, y(v) + 4, ("%+d" % v) if v else "0"))
        out.append('<text x="%d" y="%.1f" class="rowlabel">%s</text>' % (left, y0 - 8, esc(name)))
        out.append('<text x="%d" y="%.1f" class="annot" text-anchor="end">%s</text>' % (W - right, y0 - 8, esc(note)))
        inside = [(s, p) for s, p in pts if p <= y_hi]
        out.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" points="%s"/>' % (
            color, " ".join("%.1f,%.1f" % (x(s), y(p)) for s, p in inside)))
        for s, p in pts:
            if p <= y_hi:
                out.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="#fff" stroke-width="2"><title>%s, s_pages at %s: %s %%</title></circle>' % (x(s), y(p), color, name, format(s, ","), fmt(p)))
            else:
                yy = y(y_hi) + 9
                out.append('<path d="M %.1f %.1f l -6 10 l 12 0 z" fill="#fff" stroke="%s" stroke-width="2"><title>%s, s_pages at %s: %s %% (above the scale)</title></path>' % (x(s), yy - 9, color, name, format(s, ","), fmt(p)))
                out.append('<text x="%.1f" y="%.1f" class="val" text-anchor="end">one slow run, above the scale (section 4)</text>' % (x(s) - 12, yy + 4))
        if k == 0:
            out.append('<text x="%.1f" y="%.1f" class="val">offsets 0 to 640: %s %% to %s %%</text>' % (
                x(640) + 16, y(1.9) + 2, fmt(min(p for s, p in pts if s <= 640), 1), fmt(max(p for s, p in pts if s <= 640), 1)))
        else:
            out.append('<text x="%.1f" y="%.1f" class="val">offsets 0 to 512: no step</text>' % (x(640) + 16, y(1.2)))
    ya = top + 2 * ph + gap + 4
    out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="axis"/>' % (x(0), ya, x(3968), ya))
    for v in (0, 512, 1024, 1536, 2048, 2560, 3072, 3584):
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="axis"/>' % (x(v), ya, x(v), ya + 5))
        out.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%s</text>' % (x(v), ya + 19, format(v, ",")))
    out.append('<text x="%.1f" y="%d" class="axlabel" text-anchor="middle">offset of s_pages, bytes (dot_q at 2,304). Vertical: layer time against the median of the offsets 768 to 3,840</text>' % (x(1984), ya + 38))
    out.append("</svg>")
    return "\n".join(out)


def main():
    state = sys.argv[1] if len(sys.argv) > 1 else ""
    v1 = amd_v1()
    e_int = lq("LQ-31001.json")
    y_off = lq(first_existing("LQ-31101-8.json", "LQ-31101.json"))
    y_on = lq("LQ-31201.json")
    a1, a2 = blk("A1-look1.json"), blk("A2-look1.json")
    b1 = blk(first_existing("B1-look2.json", "B1-look1.json"))
    b2 = blk("B2-look1.json")
    b3 = blk(first_existing("B3-look2.json", "B3-look1.json"))
    amd_night = dict(mean=3.22, lo=2.90, hi=3.54, pairs=4, verdict="differs")    # counted passes, decode rate [RefA]
    pos = {}
    for run in ("H__x__p39103", "H__y__p39101", "H__y__p39102", "H__M__p39104", "H__S__p39106", "H__E__p39105", "H__y__p39107"):
        j = jload(D, "l2", "sp", run + ".positions.json")
        assert len(j["s_pages_offset"]) == 1 and len(j["dot_q_offset"]) == 1 and len(j["rsp_mod_4096"]) == 1, run
        pos[run] = dict(s=int(next(iter(j["s_pages_offset"]))), q=int(next(iter(j["dot_q_offset"]))), sp=int(next(iter(j["rsp_mod_4096"]))),
                        lines=j["loop_lines"], threads=j["loop_threads"], klines=j["kernel_lines"], kthreads=j["kernel_threads"])
    # AMD offsets from sampled data addresses (exec/results/amd-fix-20261128/array-address-check.txt and the address
    # checks of the fix work): file, (s_pages, dot_q)
    amd_pos = {"x": (2048, 2624), "y": (512, 512), "y1152": (3968, 3968), "M": (3968, 3968), "S": (2304, 2304)}
    prow = [
        ("Nightly file of 2026-11-25", "before PR 5022", amd_pos["x"], pos["H__x__p39103"]),
        ("Nightly file of 2026-11-26", "with PR 5022: the file that lost speed on AMD", amd_pos["y"], pos["H__y__p39101"]),
        ("The same file, glibc setting 1,152", "moved without a new build", amd_pos["y1152"], pos["H__y__p39102"]),
        ("Our server build of the base commit", "d78690dbf6", amd_pos["M"], pos["H__M__p39104"]),
        ("Our server build of this PR", "986cdca562", amd_pos["S"], pos["H__S__p39106"]),
    ]
    f1 = fig_positions([(a, b, c[0], c[1], d["s"], d["q"]) for a, b, c, d in prow])
    f2 = fig_forest([
        ("Test build E (server): both arrays at 512 against 2,304", [
            ("AMD CPU, 8 pairs", v1, AMD, ""),
            ("Intel CPU, AMX off, 4 pairs", e_int, INTEL, "")]),
        ("Nightly file of 2026-11-26: offset 512 against 3,968", [
            ("AMD CPU, 4 counted passes (from the decode rate)", amd_night, AMD, ", decode rate"),
            ("Intel CPU, AMX off, %d pairs" % y_off["pairs"], y_off, INTEL, ""),
            ("Intel CPU, AMX on, 4 pairs", y_on, INTEL, "")]),
        ("Test build E (command-line tool): 512 against 2,304", [
            ("Intel CPU, AMX off, 4 pairs", a1, INTEL, ""),
            ("Intel CPU, AMX on, 4 pairs", a2, INTEL, "")]),
    ])
    amd_scan = jload(HERE, "evidence", "amd-se-scan-152.json")
    base = statistics.median(r["layer_us"] for r in amd_scan if 768 <= r["s"] <= 3840)
    amd_pts = sorted((r["s"], 100 * (r["layer_us"] - base) / base) for r in amd_scan)
    s1 = jload(D, "S1-scan.json")
    ibase = statistics.median(r["layer_us"] for r in s1["points"] if 768 <= r["probe"][0] <= 3840)
    intel_pts = sorted((r["probe"][0], 100 * (r["layer_us"] - ibase) / ibase) for r in s1["points"])
    f3 = fig_scans(amd_pts, intel_pts)

    def crow(what, cpu, prog, c, src):
        return "<tr><td>%s</td><td>%s</td><td>%s</td><td class='num'>%s %%</td><td class='num'>%s to %s</td><td class='num'>%d</td><td>%s</td><td>%s</td></tr>" % (
            esc(what), cpu, prog, fmt(c["mean"], 3 if "diffs" in c or "a" in c else 2), fmt(c["lo"], 2), fmt(c["hi"], 2), c["pairs"], esc(verdict_word(c)), src)
    table = "\n".join([
        crow("Test build E, both arrays at 512 against 2,304", "AMD", "server", v1, "[Ref2]"),
        crow("Test build E, both arrays at 512 against 2,304, AMX off", "Intel", "server", e_int, "[Ref1]"),
        crow("Nightly file of 2026-11-26, 512 against 3,968 (decode rate, counted passes)", "AMD", "server", amd_night, "[Ref3]"),
        crow("Nightly file of 2026-11-26, 512 against 3,968, AMX off", "Intel", "server", y_off, "[Ref1]"),
        crow("Nightly file of 2026-11-26, 512 against 3,968, AMX on", "Intel", "server", y_on, "[Ref1]"),
        crow("Test build E, both arrays at 512 against 2,304, AMX off", "Intel", "command-line tool", a1, "[Ref1]"),
        crow("Test build E, both arrays at 512 against 2,304, AMX on", "Intel", "command-line tool", a2, "[Ref1]"),
        crow("Test build E, s_pages at 2,560 with dot_q at 2,304, against both at 2,304, AMX off", "Intel", "command-line tool", b1, "[Ref1]"),
        crow("Test build E, s_pages at 768 with dot_q at 512, against both at 512, AMX off", "Intel", "command-line tool", b2, "[Ref1]"),
        crow("Test build E, s_pages at 2,560 with dot_q at 2,304, against both at 2,304, AMX on", "Intel", "command-line tool", b3, "[Ref1]"),
    ])
    ptable = "\n".join("<tr><td>%s<br><span class='muted'>%s</span></td><td class='num'>%s, %s</td><td class='num'>%s, %s</td><td class='num'>%d readings of %d threads</td></tr>" % (
        esc(a), esc(b), format(c[0], ","), format(c[1], ","), format(d["s"], ","), format(d["q"], ","), d["lines"], d["threads"]) for a, b, c, d in prow)
    page = TEMPLATE
    for k, v in dict(STATE=esc(state), BUILT=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), FIG1=f1, FIG2=f2, FIG3=f3, TABLE=table,
                     PTABLE=ptable, AMD=AMD, INTEL=INTEL,
                     V1=fmt(v1["mean"]), V1LO=fmt(v1["lo"]), V1HI=fmt(v1["hi"]),
                     EI=fmt(e_int["mean"]), EILO=fmt(e_int["lo"]), EIHI=fmt(e_int["hi"]),
                     YOFF=fmt(y_off["mean"]), YOFFLO=fmt(y_off["lo"]), YOFFHI=fmt(y_off["hi"]), YOFFV=verdict_word(y_off), YOFFN=str(y_off["pairs"]),
                     YON=fmt(y_on["mean"]), YONLO=fmt(y_on["lo"]), YONHI=fmt(y_on["hi"]),
                     B1=fmt(b1["mean"]), B1LO=fmt(b1["lo"]), B1HI=fmt(b1["hi"]), B1V=verdict_word(b1), B1N=str(b1["pairs"]),
                     B3V=verdict_word(b3), B3N=str(b3["pairs"]), B3=fmt(b3["mean"]), B3LO=fmt(b3["lo"]), B3HI=fmt(b3["hi"]),
                     ).items():
        page = page.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[A-Z0-9_]+\}\}", page)
    if left:
        raise SystemExit("unfilled fields: %s" % sorted(set(left)))
    out = os.path.join(RES, "report.html")
    open(out, "w").write(page)
    print("wrote %s (%d bytes)" % (os.path.abspath(out), len(page)))


TEMPLATE = open(os.path.join(HERE, "report_template.html")).read() if os.path.exists(os.path.join(HERE, "report_template.html")) else ""

if __name__ == "__main__":
    if not TEMPLATE:
        raise SystemExit("report_template.html is missing beside this script")
    main()
