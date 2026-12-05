#!/usr/bin/env python3
"""amd-mech-20261130: write the result page of step 1 and of the first runs of the test program (one HTML file).

Words: tron = the inference program under test. K row = the stored key vector of one token. Slow place, fast place =
both work arrays of the attention kernel at offset 512, and at 3,968, inside a memory page. Test program = attn-kloop,
the stand-alone copy of the dot-product loop.

Every number of the charts is read from the result files, not typed here:
  d1-<host>-G__M__p6900.json / p6901.json    K-row reads by the place of the K row inside its memory page
  step1-ip-hist-<host>.json                  samples per instruction of the kernel
  andoria-b1a3/kloop/x0e-perfstat-scan.json  counter scan of the test program over 32 offsets
The page has one light theme (the rule of this project for HTML pages). The two series colors are the first two
slots of the reference palette of the chart rules (blue and orange), and every point that matters has a label or a
table row, because the orange has low contrast on white.

Usage: gen_step1_report.py [output file]
"""
import html
import json
import statistics
import sys
import time

R = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130"
OUT = sys.argv[1] if len(sys.argv) > 1 else R + "/step1-report.html"
HOSTS = ("andoria-11", "andoria-07")
FAST, SLOW, INK, MUTED, RULE, LINK = "#257de0", "#f47230", "#1b1f24", "#5b6570", "#dfe4ea", "#c5ccd4"


def esc(t):
    return html.escape(str(t), quote=True)


def text(x, y, s, size=11, anchor="start", fill=INK, weight=400):
    return '<text x="%.1f" y="%.1f" font-size="%d" text-anchor="%s" fill="%s" font-weight="%d">%s</text>' % (x, y, size, anchor, fill, weight, esc(s))


def dot(x, y, color, r=4.5):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#ffffff" stroke-width="2"/>' % (x, y, r, color)


def hit(x, y, w, h, tip):
    return '<rect class="hit" x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#ffffff" fill-opacity="0" data-tip="%s"/>' % (x, y, w, h, esc(tip))


# ---------------------------------------------------------------- chart 1: misses by the place of the K row
def chart_rows(host):
    d = {side: json.load(open("%s/d1-%s-G__M__p%s.json" % (R, host, run))) for side, run in (("slow", "6900"), ("fast", "6901"))}
    w, h, left, top, row_h = 400, 432, 52, 44, 23
    xmax = 20.0
    sx = lambda v: left + (w - left - 44) * v / xmax
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="K-row reads that miss the first-level cache on %s, by the place of the K row inside its memory page">' % (w, h, host)]
    out.append(text(left, 16, host, 13, weight=600))
    for v in (0, 5, 10, 15, 20):
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>' % (sx(v), top - 8, sx(v), top + 16 * row_h - 6, RULE))
        out.append(text(sx(v), h - 8, "%d %%" % v, 10, "middle", MUTED))
    rows = []
    for r in range(16):
        y = top + r * row_h + 4
        s, f = d["slow"]["k_by_slot"][str(r)], d["fast"]["k_by_slot"][str(r)]
        ps, pf = 100.0 * s["miss"] / s["n"], 100.0 * f["miss"] / f["n"]
        rows.append((r, ps, pf, s, f))
        out.append(text(left - 8, y + 4, "row %d" % r, 10, "end", MUTED))
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (sx(pf), y, sx(ps), y, LINK))
        out.append(dot(sx(pf), y, FAST))
        out.append(dot(sx(ps), y, SLOW))
        if r in (0, 1, 8, 15):
            out.append(text(sx(pf) - 8, y + 4, "%.1f" % pf, 10, "end"))
            out.append(text(sx(ps) + 8, y + 4, "%.1f" % ps, 10, "start"))
        out.append(hit(0, y - row_h / 2, w, row_h, "%s, row %d of a page: slow place %.1f %% (%d of %d sampled reads), fast place %.1f %% (%d of %d), difference %+.1f points" % (
            host, r, ps, s["miss"], s["n"], pf, f["miss"], f["n"], ps - pf)))
    out.append("</svg>")
    return "".join(out), rows


# ---------------------------------------------------------------- chart 2: kernel time by part
def kernel_parts(host):
    d = json.load(open("%s/step1-ip-hist-%s.json" % (R, host)))
    res = {}
    for side in ("slow", "fast"):
        c = {int(k, 16): v for k, v in d[side]["count"].items()}
        tot = d[side]["in_kernel"]
        res[side] = {
            "dot": 100.0 * sum(v for k, v in c.items() if 0x19d0 <= k <= 0x1a62) / tot,
            "book": 100.0 * sum(v for k, v in c.items() if 0x165d <= k < 0x19d0 or 0x1a62 < k <= 0x1a68) / tot,
            "v": 100.0 * sum(v for k, v in c.items() if 0x24c0 <= k <= 0x254d or 0x208b <= k <= 0x20fd) / tot,
            "kernel": tot}
    return res


def chart_parts(parts):
    labels = (("dot", "Dot-product block"), ("v", "Loops that add the V rows"), ("book", "Bookkeeping per key token"))
    w, left, top, row_h = 760, 250, 30, 30
    h = top + 6 * row_h + 34
    sx = lambda v: left + (w - left - 70) * v / 50.0
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Share of the kernel time by part of the kernel, slow place against fast place">' % (w, h)]
    for v in (0, 10, 20, 30, 40, 50):
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1"/>' % (sx(v), top - 10, sx(v), top + 6 * row_h - 8, RULE))
        out.append(text(sx(v), h - 8, "%d %%" % v, 10, "middle", MUTED))
    i = 0
    for key, label in labels:
        for host in HOSTS:
            y = top + i * row_h + 4
            ps, pf = parts[host]["slow"][key], parts[host]["fast"][key]
            out.append(text(left - 10, y + 4, "%s, %s" % (label, host), 11, "end"))
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (sx(pf), y, sx(ps), y, LINK))
            out.append(dot(sx(pf), y, FAST))
            out.append(dot(sx(ps), y, SLOW))
            lo, hi = sorted(((pf, "fast"), (ps, "slow")))
            if hi[0] - lo[0] < 0.3:
                out.append(text(sx(hi[0]) + 9, y + 4, "slow %.2f, fast %.2f" % (ps, pf), 10))
            else:
                out.append(text(sx(lo[0]) - 9, y + 4, "%s %.1f" % (lo[1], lo[0]), 10, "end"))
                out.append(text(sx(hi[0]) + 9, y + 4, "%s %.1f" % (hi[1], hi[0]), 10))
            out.append(hit(0, y - row_h / 2, w, row_h, "%s on %s: %.2f %% of the kernel samples at the slow place, %.2f %% at the fast place" % (label, host, ps, pf)))
            i += 1
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- chart 3: the test program over the offsets
def chart_scan():
    d = json.load(open(R + "/andoria-b1a3/kloop/x0e-perfstat-scan.json"))
    fills = {int(o): v for o, v in d["events"]["dmnd_fill_l2"].items()}
    ns = {int(o): v for o, v in d["ns_per_visit"].items()}
    offs = sorted(fills)
    w, left, right = 760, 52, 20
    sx = lambda o: left + (w - left - right) * o / 4096.0
    # panel A: demand fills from L2 per visit, axis 0 to 80; a value above the axis is drawn as an arrow at the top
    top_a, h_a, ymax = 28, 190, 80.0
    sy = lambda v: top_a + h_a - h_a * v / ymax
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Test program: demand fills from the second-level cache per visit, and run time per visit, over the offset of the score array">' % (w, 420)]
    out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" fill-opacity="0.10"/>' % (sx(0), top_a, sx(640) - sx(0), h_a, SLOW))
    # The label of the band sits below the data: every count lies above 40.
    out.append(text(sx(0) + 4, top_a + h_a - 34, "slow range of the", 10, fill=INK))
    out.append(text(sx(0) + 4, top_a + h_a - 22, "kernel in tron", 10, fill=INK))
    out.append(text(sx(0) + 4, top_a + h_a - 10, "(0 to 640)", 10, fill=INK))
    for v in (0, 20, 40, 60, 80):
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (left, sy(v), w - right, sy(v), RULE))
        out.append(text(left - 6, sy(v) + 4, "%d" % v, 10, "end", MUTED))
    out.append(text(left, 14, "Demand fills of the first-level cache from L2, per visit of 256 key lines", 12, weight=600))
    line, outliers = [], []
    for o in offs:
        inside = [v for v in fills[o] if v <= ymax]
        for v in fills[o]:
            if v > ymax:
                outliers.append((o, v))
                out.append('<path d="M %.1f %.1f l -4 8 l 8 0 z" fill="%s"/>' % (sx(o), top_a + 1, MUTED))
            else:
                out.append('<circle cx="%.1f" cy="%.1f" r="2" fill="%s" fill-opacity="0.45"/>' % (sx(o), sy(v), FAST))
        line.append((o, statistics.mean(inside)))
    out.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" points="%s"/>' % (FAST, " ".join("%.1f,%.1f" % (sx(o), sy(v)) for o, v in line)))
    lab = dict(line)
    for o, dx, dy, anchor in ((0, 6, 16, "start"), (640, 0, -9, "middle"), (1664, 0, -9, "middle"), (2304, 0, -9, "middle"), (3840, 0, -9, "middle")):
        out.append(dot(sx(o), sy(lab[o]), FAST, 4))
        out.append(text(sx(o) + dx, sy(lab[o]) + dy, "%.0f" % lab[o], 10, anchor))
    # panel B: run time per visit, axis from 0
    top_b, h_b, tmax = 268, 100, 4000.0
    ty = lambda v: top_b + h_b - h_b * v / tmax
    out.append(text(left, top_b - 12, "Run time per visit, ns", 12, weight=600))
    for v in (0, 2000, 4000):
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="1"/>' % (left, ty(v), w - right, ty(v), RULE))
        out.append(text(left - 6, ty(v) + 4, "{:,}".format(v), 10, "end", MUTED))
    tline = [(o, statistics.mean(ns[o]) if isinstance(ns[o], list) else ns[o]) for o in offs]
    out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s" fill-opacity="0.10"/>' % (sx(0), top_b, sx(640) - sx(0), h_b, SLOW))
    out.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round" points="%s"/>' % (FAST, " ".join("%.1f,%.1f" % (sx(o), ty(v)) for o, v in tline)))
    tv = [v for _, v in tline]
    out.append(text(w - right, ty(max(tv)) - 8, "{:,.0f} to {:,.0f} ns at every offset".format(min(tv), max(tv)), 10, "end"))
    for o in (0, 512, 1024, 1536, 2048, 2560, 3072, 3584, 4096):
        out.append(text(sx(o), 398, "{:,}".format(o), 10, "middle", MUTED))
    out.append(text((left + w - right) / 2, 415, "offset of the score array inside a memory page, bytes", 10, "middle", MUTED))
    for o in offs:
        out.append(hit(sx(o) - 9, top_a, 18, top_b + h_b - top_a, "offset %d: %s demand fills from L2 per visit (2 processes), %.0f ns per visit" % (
            o, " and ".join("%.1f" % v for v in fills[o]), dict(tline)[o])))
    out.append("</svg>")
    return "".join(out), line, outliers, (min(tv), max(tv))


def main():
    parts = {h: kernel_parts(h) for h in HOSTS}
    c1 = {h: chart_rows(h) for h in HOSTS}
    scan_svg, line, outliers, trange = chart_scan()
    lab = dict(line)
    mid = {h: ([p for r, p, _, _, _ in c1[h][1] if 2 <= r <= 14], [f for r, _, f, _, _ in c1[h][1] if 2 <= r <= 14]) for h in HOSTS}
    gains = {h: [ps - pf for r, ps, pf, _, _ in c1[h][1] if 2 <= r <= 14] for h in HOSTS}
    ratio = {h: (parts[h]["slow"]["dot"] / (100 - parts[h]["slow"]["dot"])) / (parts[h]["fast"]["dot"] / (100 - parts[h]["fast"]["dot"])) for h in HOSTS}
    table_rows = "".join(
        "<tr><td>row %d</td>%s</tr>" % (r, "".join("<td>%.1f</td><td>%.1f</td>" % (c1[h][1][r][1], c1[h][1][r][2]) for h in HOSTS)) for r in range(16))
    page = TEMPLATE % {
        "generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
        "chart_rows_a": c1["andoria-11"][0], "chart_rows_b": c1["andoria-07"][0],
        "gain_lo": min(min(gains[h]) for h in HOSTS), "gain_hi": max(max(gains[h]) for h in HOSTS),
        "chart_parts": chart_parts(parts), "ratio_a": 100 * (ratio["andoria-11"] - 1), "ratio_b": 100 * (ratio["andoria-07"] - 1),
        "chart_scan": scan_svg, "fill_lo": min(lab.values()), "fill_hi": max(lab.values()), "t_lo": trange[0], "t_hi": trange[1],
        "outliers": " and ".join("%.0f at offset %s" % (v, "{:,}".format(o)) for o, v in outliers),
        "table_rows": table_rows, "FAST": FAST, "SLOW": SLOW,
    }
    open(OUT, "w").write(page)
    print("written", OUT, len(page), "bytes")


TEMPLATE = r"""<title>Attention Kernel Root Cause</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>
/* Layout: one reading column of 860 px, charts at full column width, two small charts side by side where they fit. */
:root { --bg: #fbfcfd; --ink: #1b1f24; --muted: #5b6570; --rule: #dfe4ea; --panel: #ffffff; --fast: %(FAST)s; --slow: %(SLOW)s; --note: #f3f6f9;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif; --display: "Space Grotesk", "Inter", system-ui, sans-serif; }
body { background: var(--bg); color: var(--ink); font-family: var(--body); font-size: 15px; line-height: 1.55; }
.wrap { max-width: 860px; margin: 0 auto; padding-block: 28px 56px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: flex; flex-direction: column; gap: 26px; }
h1 { font-family: var(--display); font-size: 28px; line-height: 1.2; margin: 0; text-wrap: balance; }
h2 { font-family: var(--display); font-size: 19px; margin: 0 0 8px; text-wrap: balance; }
p { margin: 0 0 8px; max-width: 70ch; } ul { margin: 0; padding-left: 20px; max-width: 70ch; } li { margin: 3px 0; }
.meta { color: var(--muted); font-size: 13px; }
.short { background: var(--note); border-left: 4px solid var(--fast); padding: 12px 16px; border-radius: 4px; }
.short p { margin: 0 0 4px; }
figure { margin: 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
figure svg { width: 100%%; height: auto; display: block; font-family: var(--body); font-variant-numeric: tabular-nums; }
figcaption { color: var(--muted); font-size: 13px; }
.take { font-weight: 600; }
.pair { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 8px; }
.legend { display: flex; gap: 18px; flex-wrap: wrap; font-size: 13px; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%%; margin-right: 6px; background: var(--c); }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%%; }
th, td { text-align: left; padding: 5px 10px 5px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-weight: 600; }
td.num, th.num { text-align: right; }
details { border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; background: var(--panel); }
summary { cursor: pointer; font-weight: 600; }
.flow { display: flex; flex-wrap: wrap; gap: 6px; align-items: stretch; font-size: 13px; }
.flow div { border: 1px solid var(--rule); background: var(--panel); border-radius: 6px; padding: 8px 10px; flex: 1 1 130px; min-width: 0; }
.flow div b { display: block; font-family: var(--display); }
.flow .gate { border-color: var(--slow); }
.flow i { align-self: center; font-style: normal; color: var(--muted); }
#tip { position: fixed; pointer-events: none; background: var(--ink); color: #ffffff; font-size: 12px; padding: 6px 9px; border-radius: 4px; max-width: 280px; z-index: 5; }
.hit:hover { fill-opacity: 0.06; fill: #1b1f24; }
code { font-size: 12.5px; background: var(--note); padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
</style>
<div class="wrap">
<header>
  <h1>Why the place of one array changes the speed: state after step 1</h1>
  <p class="meta">Root-cause work for tron PR 5666, plan <code>muse-glimmer/status/PR5666-root-cause.md</code>. Page made %(generated)s from the result files. All results on this page are exploring: they order the next steps and name no cause.</p>
</header>

<section class="short">
  <h2>Short version</h2>
  <p>At the slow place the key rows reach the first-level cache late at every position, and the lost time lies in the dot products that wait for them.</p>
  <p>A false match between score writes and key-row reads cannot produce this, so the search narrows to the hardware prefetchers.</p>
  <p>The stand-alone test program does not show the slow range with one thread. Runs with FPGA cards start when the nightly test of 2026-12-01 ends.</p>
</section>

<details>
  <summary>Words used here</summary>
  <ul>
    <li><b>tron</b>: the inference program under test. <b>Kernel</b>: its compiled attention function for one model shape (Muse Glimmer 30B here).</li>
    <li><b>K row</b>: the stored key vector of one token, 256 bytes, 4 cache lines. <b>V row</b>: its value vector.</li>
    <li><b>Score array</b> (<code>s_pages</code>): 16 rows of 64 scores on the stack, 4,096 bytes. <b>Offset</b>: its start address modulo 4,096 (one memory page).</li>
    <li><b>Slow place, fast place</b>: both work arrays at offset 512, and at offset 3,968, in the stored sample runs of 2026-11-28.</li>
    <li><b>L1, L2</b>: the first and second data cache of a CPU core. <b>Miss</b>: a read that does not find its line in L1. <b>Demand fill</b>: a line that is loaded because a read or write waits for it.</li>
    <li><b>Prefetcher</b>: a part of the CPU that loads lines into a cache before the program reads them.</li>
    <li><b>Sample</b>: one record of the AMD sampling unit (instruction, data address, cache level). The share of samples of an instruction follows the time the CPU spent before it.</li>
    <li><b>Test program</b>: <code>attn-kloop</code>, a stand-alone copy of the dot-product loop. <b>Visit</b>: its work on one block of 64 K rows.</li>
    <li><b>andoria-11, andoria-07</b>: the AMD test machines of the stored runs. <b>andoria-b1a3</b>: the AMD machine of the nightly tests, used since 2026-12-01.</li>
    <li><b>H1a, H1b, H1c, H2</b>: hypotheses of the plan, listed in the table below.</li>
  </ul>
</details>

<section>
  <h2>1. The late K rows are spread over every place of a memory page</h2>
  <p>Share of the sampled K-row reads that miss L1, by the place of the K row inside its memory page of 16 rows. Same binary at both places.</p>
  <figure>
    <div class="legend"><span style="--c: var(--fast)">fast place (offset 3,968)</span><span style="--c: var(--slow)">slow place (offset 512)</span></div>
    <div class="pair">%(chart_rows_a)s%(chart_rows_b)s</div>
    <figcaption><span class="take">Every orange dot lies right of its blue dot.</span> In the rows 2 to 14 the share rises by %(gain_lo).1f to %(gain_hi).1f points. The first two rows of a page miss often at both places and do not rise more. Hypothesis H1b said that the extra misses follow the first rows of a page. Values in percent. Hover a row for the counts.</figcaption>
  </figure>
  <details><summary>Table of the 16 places (percent of the sampled reads that miss L1)</summary>
    <div class="scroll"><table><tr><th>Place</th><th class="num">andoria-11 slow</th><th class="num">andoria-11 fast</th><th class="num">andoria-07 slow</th><th class="num">andoria-07 fast</th></tr>%(table_rows)s</table></div>
  </details>
</section>

<section>
  <h2>2. The lost time lies in the dot-product block</h2>
  <p>Share of the kernel samples by part of the kernel.</p>
  <figure>
    <div class="legend"><span style="--c: var(--fast)">fast place</span><span style="--c: var(--slow)">slow place</span></div>
    <div class="scroll">%(chart_parts)s</div>
    <figcaption><span class="take">Only the dot-product block grows at the slow place.</span> Against the rest of the kernel it takes %(ratio_a).1f %% more time on andoria-11 and %(ratio_b).1f %% more on andoria-07. The bookkeeping per key token keeps its share, so a delay of its loads is not the mechanism. The loops that add the V rows take about 40 %% of the kernel time. Values in percent of the kernel samples.</figcaption>
  </figure>
</section>

<section>
  <h2>3. The test program: its cache fills follow the offset, its run time does not</h2>
  <p>One thread on a free core of andoria-b1a3, 512 MiB of key data, 600,000 visits per process, one process per offset under <code>perf stat</code>, two processes per offset. The nightly engines were up and idle (load average 157 from their spinning threads).</p>
  <figure>
    <div class="scroll">%(chart_scan)s</div>
    <figcaption><span class="take">The count has another shape than the slow range of tron, and the time is flat.</span> The fills from L2 lie between %(fill_lo).0f and %(fill_hi).0f per visit: lowest near offset 0 and 3,840, highest from 640 to 1,664. The run time stays between %(t_lo).0f and %(t_hi).0f ns per visit. Small dots are single processes. Two processes counted about twice as much as their repeat (%(outliers)s per visit): they are drawn as triangles at the top edge and left out of the line.</figcaption>
  </figure>
  <ul>
    <li>With one thread almost every key line arrives by prefetch: about 4 of 256 lines per visit come by a demand fill from memory.</li>
    <li>Hypothesis: the effect in tron needs memory under load. One thread reads 5 GB/s of key data. 71 worker threads of one engine would ask for about 380 GB/s, and one CPU socket of this machine type delivered 364 GB/s in an earlier memory test on andoria-11. The runs K1 below test this.</li>
  </ul>
</section>

<section>
  <h2>The hypotheses after step 1</h2>
  <div class="scroll"><table>
    <tr><th>Hypothesis</th><th>State</th><th>Why</th><th>What decides</th></tr>
    <tr><td>H1: the K rows arrive late at the slow place</td><td>Lead, stronger</td><td>Charts 1 and 2.</td><td>P1: probe build with a prefetch request (controlled).</td></tr>
    <tr><td>H1a: requests caused by the score writes take the place of K-row requests</td><td>Open, first in line</td><td>It fits an even loss over all K rows. Prefetch requests and misses in flight share 24 entries (vendor text).</td><td>C1: prefetches by prefetcher, entries taken by prefetches.</td></tr>
    <tr><td>H1c: the prefetcher follows too few streams</td><td>Open</td><td>As H1a. The vendor texts give no stream count.</td><td>C1, and row counts of 4, 8 and 16.</td></tr>
    <tr><td>H1b: a false match delays the first reads of a K row</td><td>Not supported</td><td>Chart 1. In a model of the loop the matching pairs number 64, 256 and 1,024 per visit at every offset.</td><td>A shift of the key data would test it directly. It moved to the end of the list.</td></tr>
    <tr><td>H2: a false match alone, without a cache miss</td><td>Not supported</td><td>The same model, and it never explained the misses.</td><td>C1: store-to-load conflicts.</td></tr>
  </table></div>
</section>

<section>
  <h2>What runs in the first window on andoria-b1a3</h2>
  <p>The window opens when the nightly test releases the machine (about 11:45 UTC) and ends at 02:10 UTC for our processes. The nightly engines are stopped first, by the standing yes of 2026-12-01.</p>
  <div class="flow">
    <div><b>V0</b>Smoke runs: one timer run, one counter run. Est. 5 minutes.</div><i>&rarr;</i>
    <div class="gate"><b>V1 (gate)</b>Offset 512 against 2,304, 4 pairs of runs. Must say "differs". Est. 16 minutes.</div><i>&rarr;</i>
    <div><b>K1</b>Test program with 71 threads and 1 GiB pages. Est. 10 minutes.</div><i>&rarr;</i>
    <div><b>C1</b>Step 2: 48 counter runs, 12 event groups. Est. 85 minutes.</div><i>&rarr;</i>
    <div><b>P1</b>Probe build with a prefetch request for K rows, 3 comparisons. Est. 35 minutes.</div>
  </div>
  <p class="meta">Each block is a queue under the rules of the machine: lease read before every run, refusal while a nightly engine is up, a watchdog that ends everything at the stop time. 81 dry tests of these scripts pass.</p>
</section>

<section>
  <h2>Limits</h2>
  <ul>
    <li>Charts 1 and 2 come from 4 stored runs of the base build on two machines. They are leads.</li>
    <li>Sample counts follow time before dispatch, not executed operations. The slow runs hold 4.3 %% and 7.6 %% fewer kernel samples in the same sampling time. This page compares shares inside the kernel and does not explain that difference.</li>
    <li>Chart 3 is one thread, with the nightly engines spinning on other cores. In about 1 of 10 timed points one repeat was 15 %% to 19 %% slower.</li>
    <li>Sampling with data addresses is not possible for our account on andoria-b1a3 (kernel 5.15), so charts 1 and 2 cannot be measured again there.</li>
  </ul>
</section>

<section>
  <h2>References</h2>
  <ul class="meta">
    <li>Step 1 result: <code>intel-AMX/exec/results/amd-mech-20261130/step1-desk-model.md</code></li>
    <li>Chart 1: <code>d1-andoria-11-G__M__p6900.json</code>, <code>...p6901.json</code> and the same for andoria-07, key <code>k_by_slot</code> (tool <code>mem-leads.py</code>)</li>
    <li>Chart 2: <code>step1-ip-hist-andoria-11.json</code>, <code>step1-ip-hist-andoria-07.json</code> (tool <code>ip-hist.py</code>)</li>
    <li>Chart 3: <code>andoria-b1a3/kloop/x0e-perfstat-scan.txt</code> and <code>.json</code> (tools <code>attn-kloop</code>, <code>perfscan-summary.py</code>)</li>
    <li>Vendor texts: <code>vendor-texts.md</code> (AMD publications 57647 revision 1.00 and 55901 revision 0.53)</li>
    <li>Record of every step: <code>intel-AMX/exec/amd-mech-20261130/README.md</code>, table "State"</li>
  </ul>
</section>
</div>
<div id="tip" hidden></div>
<script>
(function () {
  var tip = document.getElementById("tip");
  document.querySelectorAll(".hit").forEach(function (el) {
    el.addEventListener("mousemove", function (ev) {
      tip.textContent = el.getAttribute("data-tip");
      tip.hidden = false;
      var x = Math.min(ev.clientX + 14, window.innerWidth - 300);
      tip.style.left = Math.max(8, x) + "px";
      tip.style.top = (ev.clientY + 16) + "px";
    });
    el.addEventListener("mouseleave", function () { tip.hidden = true; });
  });
})();
</script>
"""

if __name__ == "__main__":
    main()
