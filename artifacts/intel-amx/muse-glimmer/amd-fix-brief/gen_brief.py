#!/usr/bin/env python3
"""Build amd-fix-brief.html: the two-page brief of the AMD decode slowdown fix.

Every number is copied from one of two sources:
  full record  intel-AMX/exec/results/amd-fix-20261128/report.html (built 2026-11-30 04:49 UTC)
  plan         intel-AMX/muse-glimmer/status/fix-amd-regression.md
To update the brief: edit the data blocks, then run  python3 gen_brief.py
The output is a page fragment for the Artifact tool (no <html> or <body> tag).
"""
import os
import re

M = "−"  # minus sign

# ----------------------------------------------------------------------------- data
STATE = "2026-11-30 04:49 UTC"

# Probe build, time of one CPU-attention layer (us) against the start of the arrays (bytes).
# Full record, section 5: Muse Glimmer, both work arrays at the same place.
SCAN_MG = [(0, 223.5), (128, 223.3), (256, 222.9), (384, 224.3), (512, 225.5), (640, 222.9),
           (768, 220.2), (1024, 220.8), (1280, 220.5), (1536, 221.3), (1792, 220.7),
           (2048, 220.9), (2304, 220.8), (2560, 221.2), (2816, 220.3), (3072, 220.4),
           (3328, 220.8), (3584, 220.7), (3840, 221.4)]
# Full record, section 5: llama-3.1-8b with 32 users, the score array alone moves.
SCAN_LLAMA = [(0, 982.2), (128, 984.2), (256, 964.2), (384, 976.0), (512, 947.0), (640, 949.0),
              (768, 945.3), (896, 950.3), (1024, 962.6), (1152, 968.5), (1280, 994.2),
              (1408, 987.3), (1536, 986.6), (1664, 964.4), (1792, 963.9), (1920, 949.7),
              (2048, 950.7), (2176, 957.4), (2304, 986.1), (2432, 986.5), (2560, 977.7),
              (2688, 951.3), (2816, 945.4), (2944, 944.0), (3072, 945.6), (3200, 942.2),
              (3328, 966.0), (3456, 948.9), (3584, 960.6), (3712, 963.2), (3840, 966.5),
              (3968, 945.1)]
# Level of the two nightly files in the same test queue (us): (Nov 25 file, Nov 26 file).
REF_MG = (220.6, 225.4)
REF_LLAMA = (942.7, 953.0)

FORM = {  # key: (name in a chart row, colour)
    "both": ("fix for both models", "var(--blue)"),
    "mg": ("fix for Muse Glimmer only", "var(--orange)"),
    "var": ("variant without aligned frame", "var(--aqua)"),
}

# A/B pairs: (model, form, mean %, low %, high %, limits %, pill class, pill text, passes)
FOREST = [
    {"scale": (-1.0, 4.5), "ticks": [(-1, f"{M}1 %"), (0, "0"), (1, "+1 %"), (2, "+2 %"), (3, "+3 %"), (4, "+4 %")],
     "groups": [
         {"head": "AMD test machine · gain of the fix: fix (B) against base build (A), both at a slow stack position",
          "rows": [
              ("Muse Glimmer", "both", 1.54, 1.19, 1.89, [], "ok", "pass", 8),
              ("Muse Glimmer", "mg", 1.27, 0.92, 1.63, [], "ok", "pass", 8),
              ("llama-3.1-8b", "both", 3.91, 3.60, 4.23, [], "ok", "pass", 4),
              ("llama-3.1-8b", "mg", -0.11, -0.33, 0.12, [-0.55], "idle", "no gain", 4),
          ]},
         {"head": "AMD test machine · loss that is left: fix (B) against Nov 25 nightly file (A)",
          "rows": [
              ("Muse Glimmer", "both", -0.04, -0.46, 0.39, [-0.85], "ok", "pass", 8),
              ("Muse Glimmer", "mg", 0.09, -0.25, 0.43, [-0.85], "ok", "pass", 8),
              ("llama-3.1-8b", "both", 0.12, -0.07, 0.31, [-0.55], "ok", "pass", 4),
              ("llama-3.1-8b control", "both", 0.13, -0.36, 0.62, [-0.55, 0.55], "und", "not decided", 8),
          ]},
     ]},
    {"scale": (-1.2, 0.8), "ticks": [(-1.0, f"{M}1.0 %"), (-0.5, f"{M}0.5 %"), (0, "0"), (0.5, "+0.5 %")],
     "groups": [
         {"head": "Intel machine, AMX on · cost of the fix: fix or variant (B) against base build (A). This panel has a wider scale.",
          "rows": [
              ("Muse Glimmer", "both", 0.05, -0.43, 0.54, [-0.85], "ok", "pass", 4),
              ("Muse Glimmer", "mg", -0.16, -0.54, 0.22, [-0.85], "ok", "pass", 4),
              ("Muse Glimmer", "var", -0.18, -0.53, 0.16, [-0.85], "idle", "lead", 4),
              ("llama-3.1-8b", "both", -0.59, -0.97, -0.21, [-0.55], "und", "not decided", 8),
              ("llama-3.1-8b", "mg", -0.11, -0.48, 0.27, [-0.55], "ok", "pass", 4),
              ("llama-3.1-8b", "var", -0.16, -0.42, 0.10, [-0.55], "idle", "lead", 4),
          ]},
     ]},
]

# The chase: (test and result, excluded by the test, possible cause that is left).
# Number pairs give Muse Glimmer first and llama-3.1-8b second.
CHASE = [
    (f"<b>Symptom.</b> AMD nightly test from Nov 26 on: Muse Glimmer {M}1.6 % to {M}1.9 %, "
     f"llama-3.1-8b {M}0.4 % to {M}1.2 %.",
     "",
     "Anything in the Nov 26 build, or the CI machine"),
    ("<b>1 · Run both nightly files by hand</b> on an AMD test machine. "
     f"The loss repeats: {M}1.88 % and {M}0.90 %.",
     "The CI machine",
     "The Nov 26 program file"),
    ("<b>2 · Measure each layer.</b> CPU-attention layer: 222.6 us → 230.1 us. "
     "FPGA-attention layer: 202.4 us → 202.5 us.",
     "The FPGA part of the model",
     "Its CPU attention code"),
    ("<b>3 · Shift the whole stack</b> of the Nov 26 file. The file is unchanged. "
     "Gain: 3.22 % and 0.73 %. Left: 0.29 % and 0.18 %.",
     "The executed code as the main cause",
     "The place of stack data inside a memory page"),
    ("<b>4 · Move one array at a time</b> (probe build). Score array to a slow place: +4.60 us per layer. "
     "Query-vector copies: +0.15 us.",
     "The query-vector copies",
     "The place of the score array"),
    ("<b>5 · Hold the arrays at one place, then shift the stack again.</b> "
     f"Nothing is left: +0.46 us and {M}0.21 us per layer.",
     "All other stack data",
     "<b>Cause:</b> start of the score array inside a memory page"),
]
FUNNEL_FILL = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#6aabf1", "#338ced", "#1757ac"]


# ----------------------------------------------------------------------------- helpers
def pct(v):
    """+1.54 or −0.59, with the real minus sign."""
    return ("+" if v >= 0 else M) + f"{abs(v):.2f}"


def thousands(n):
    return f"{n:,}"


# ----------------------------------------------------------------------------- figure 1
def chase_html():
    out = ['<div class="chase">',
           '<div class="ch-h">Test and result</div><div class="ch-h">Excluded by the test</div>'
           '<div class="ch-h fun"></div><div class="ch-h">Possible cause that is left</div>']
    n = len(CHASE)
    for i, (test, ruled, left) in enumerate(CHASE):
        a, b = i * 7, (i + 1) * 7
        last = i == n - 1
        out.append(f'<div class="test">{test}</div>')
        mark = '<span class="x">×</span>' + ruled if ruled else ""
        out.append(f'<div class="out">{mark}</div>')
        out.append(f'<div class="fun"><i style="--c:{FUNNEL_FILL[i]};--a:{a}%;--b:{b}%"></i></div>')
        out.append(f'<div class="left{" cause" if last else ""}"><span>{left}</span></div>')
    out.append('</div>')
    return "\n".join(out)


# ----------------------------------------------------------------------------- figure 2
def scan_panel(ox, title, pts, y0, y1, yticks, refs, fast, fix, xlabel, xmarks, note=None):
    L, T, PW, PH = 34, 20, 226, 80
    X = lambda b: ox + L + b / 4096 * PW
    Y = lambda v: T + (y1 - v) / (y1 - y0) * PH
    s = [f'<text class="pt" x="{ox}" y="11">{title}</text>']
    # longest fast range
    s.append(f'<rect x="{X(fast[0]):.1f}" y="{T}" width="{X(fast[1]) - X(fast[0]):.1f}" height="{PH}" fill="var(--fast)"/>')
    for t in yticks:
        s.append(f'<line class="grid" x1="{ox + L}" x2="{ox + L + PW}" y1="{Y(t):.1f}" y2="{Y(t):.1f}"/>')
        s.append(f'<text class="tk" x="{ox + L - 5}" y="{Y(t) + 3.5:.1f}" text-anchor="end">{thousands(t)}</text>')
    s.append(f'<line class="axis" x1="{ox + L}" x2="{ox + L + PW}" y1="{T + PH}" y2="{T + PH}"/>')
    for b in range(0, 4097, 1024):
        s.append(f'<line class="axis" x1="{X(b):.1f}" x2="{X(b):.1f}" y1="{T + PH}" y2="{T + PH + 3}"/>')
    for b, bold in xmarks:
        cls = "tkb" if bold else "tk"
        s.append(f'<text class="{cls}" x="{X(b):.1f}" y="{T + PH + 13}" text-anchor="middle">{thousands(b)}</text>')
    s.append(f'<text class="tk" x="{ox + L + PW / 2:.1f}" y="{T + PH + 25}" text-anchor="middle">{xlabel}</text>')
    # the two nightly files, each at its own place
    for v, name in zip(refs, ("Nov 25 file", "Nov 26 file")):
        s.append(f'<line class="ref" x1="{ox + L}" x2="{ox + L + PW}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>')
        s.append(f'<text class="rf" x="{ox + L + PW + 5}" y="{Y(v) + 3.5:.1f}">{name}: {v:.1f}</text>')
    # place used by the fix
    top = note["fix_top"] if note else T
    s.append(f'<line class="fix" x1="{X(fix):.1f}" x2="{X(fix):.1f}" y1="{top}" y2="{T + PH}"/>')
    s.append(f'<text class="an" x="{X(fix) + 4:.1f}" y="{top + 10:.1f}">fix: {thousands(fix)}</text>')
    if note:
        s.append(f'<text class="an" x="{note["x"]:.1f}" y="{note["y"]:.1f}">{note["text"]}</text>')
        s.append(f'<text class="an" x="{X(fast[0]) + 5:.1f}" y="{note["fast_y"]}">fast range</text>')
    line = " ".join(f"{X(b):.1f},{Y(v):.1f}" for b, v in pts)
    s.append(f'<polyline class="ser" points="{line}"/>')
    for b, v in pts:
        s.append(f'<circle class="dot" cx="{X(b):.1f}" cy="{Y(v):.1f}" r="2.7"><title>start at {thousands(b)} bytes: {v:.1f} us</title></circle>')
    return "\n".join(s)


def scan_svg():
    a = scan_panel(
        0, "Muse Glimmer, 8 users: one CPU-attention layer (us)", SCAN_MG, 219, 227, [220, 222, 224, 226],
        REF_MG, (768, 3840), 2304, "start of both work arrays inside a memory page (bytes)",
        [(0, False), (512, True), (2304, True), (4096, False)],
        note={"x": 34 + 512 / 4096 * 226 + 7, "y": 31, "text": "Nov 26 nightly file: arrays at 512",
              "fix_top": 43, "fast_y": 66})
    b = scan_panel(
        368, "llama-3.1-8b, 32 users: one CPU-attention layer (us)", SCAN_LLAMA, 935, 1000, [940, 960, 980, 1000],
        REF_LLAMA, (2816, 3200), 3008, "start of the score array inside a memory page (bytes)",
        [(0, False), (3008, True), (4096, False)])
    return ('<svg viewBox="0 0 720 128" role="img" aria-label="Time of one CPU-attention layer against the start of the '
            'score array inside a memory page, for Muse Glimmer and for llama-3.1-8b. Muse Glimmer is slow from 0 to 640 '
            'bytes. llama-3.1-8b has several slow ranges. The fix uses 2,304 and 3,008 bytes.">\n' + a + "\n" + b + "\n</svg>")


# ----------------------------------------------------------------------------- figure 3
def forest_svg():
    PX0, PX1, VX, RH, HH, AXH, GAP = 282, 498, 508, 14, 17, 19, 7
    s, y = [], 0
    for panel in FOREST:
        lo, hi = panel["scale"]
        X = lambda v, lo=lo, hi=hi: PX0 + (v - lo) / (hi - lo) * (PX1 - PX0)
        ph = sum(HH + RH * len(g["rows"]) for g in panel["groups"])
        for t, lab in panel["ticks"]:
            cls = "zero" if t == 0 else "grid"
            s.append(f'<line class="{cls}" x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{y + HH}" y2="{y + ph + 3}"/>')
            s.append(f'<text class="tk" x="{X(t):.1f}" y="{y + ph + 13}" text-anchor="middle">{lab}</text>')
        s.append(f'<text class="tk" x="17" y="{y + ph + 13}">decode rate of B against A (to the right: B is faster)</text>')
        for g in panel["groups"]:
            s.append(f'<rect class="band" x="0" y="{y}" width="720" height="{HH - 2}" rx="2"/>')
            s.append(f'<text class="hd" x="6" y="{y + 11}">{g["head"]}</text>')
            y += HH
            for model, form, mean, low, high, limits, pcls, ptxt, passes in g["rows"]:
                name, col = FORM[form]
                cy = y + RH / 2
                tip = (f"{model}, {name}: {pct(mean)} % (97.5 % interval {pct(low)} % to {pct(high)} %), {passes} passes")
                s.append(f'<g><title>{tip}</title>')
                s.append(f'<rect x="0" y="{y}" width="720" height="{RH}" fill="transparent"/>')
                s.append(f'<circle cx="8" cy="{cy}" r="3.2" fill="{col}"/>')
                s.append(f'<text class="rl" x="17" y="{cy + 3.6}">{model} · {name}</text>')
                for lim in limits:
                    s.append(f'<line class="lim" x1="{X(lim):.1f}" x2="{X(lim):.1f}" y1="{y + 1}" y2="{y + RH - 1}"/>')
                s.append(f'<line x1="{X(low):.1f}" x2="{X(high):.1f}" y1="{cy}" y2="{cy}" stroke="{col}" stroke-width="2.6" stroke-linecap="round"/>')
                s.append(f'<circle cx="{X(mean):.1f}" cy="{cy}" r="4" fill="{col}" stroke="#fff" stroke-width="1.4"/>')
                s.append(f'<text class="vm" x="{VX}" y="{cy + 3.6}">{pct(mean)} %</text>')
                s.append(f'<text class="vi" x="{VX + 47}" y="{cy + 3.6}">{pct(low)} to {pct(high)}</text>')
                w = len(ptxt) * 5.05 + 12
                s.append(f'<rect class="p-{pcls}" x="{720 - w:.1f}" y="{y + 1}" width="{w:.1f}" height="{RH - 2}" rx="6"/>')
                s.append(f'<text class="pl p-{pcls}-t" x="{720 - w / 2:.1f}" y="{cy + 3.3}" text-anchor="middle">{ptxt}</text>')
                s.append('</g>')
                y += RH
        y += AXH + GAP
    h = y - GAP
    return (f'<svg viewBox="0 0 720 {h}" role="img" aria-label="A/B pairs of the three forms of the fix. On the AMD test '
            'machine the fix for both models gains 1.54 % for Muse Glimmer and 3.91 % for llama-3.1-8b against the base '
            'build at a slow stack position, and no loss is left against the Nov 25 nightly file. The fix for Muse Glimmer only '
            'gains 1.27 % for Muse Glimmer and changes nothing for llama-3.1-8b. On the Intel machine with AMX on, the fix '
            'for both models costs llama-3.1-8b 0.59 %, and the fix for Muse Glimmer only shows no loss.">\n'
            + "\n".join(s) + "\n</svg>")


# ----------------------------------------------------------------------------- page
CSS = """
/* layout: one letter-size sheet (7.5 in of text width) on a cool grey ground; figures span the text width */
:root{--ground:#eef1f5;--surface:#ffffff;--ink:#17212b;--ink2:#4b5967;--ink3:#74818e;--rule:#d9e0e8;--grid:#e7ecf1;
--band:#f1f4f8;--blue:#257de0;--blue-d:#1757ac;--orange:#f47230;--aqua:#00b894;--tint:#f2f7fe;--tint-rule:#cfe0f6;
--good-bg:#e4f5e7;--good-ink:#075e14;--bad-ink:#8f1d1e;--note-bg:#fdf1d3;--note-ink:#6b4b00;--idle-bg:#e7ecf1;--idle-ink:#4b5967;
--fast:#e6f4e9;--link:#1757ac;
--body:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
--head:"Space Grotesk","Inter",system-ui,sans-serif;--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;color-scheme:light}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{background:var(--ground);color:var(--ink);font:12.4px/1.46 var(--body);margin:0;-webkit-text-size-adjust:100%}
.sheet{max-width:816px;margin:18px auto;background:var(--surface);border:1px solid var(--rule);border-radius:3px;
padding-block:34px 38px;padding-left:max(48px,env(safe-area-inset-left,0px));padding-right:max(48px,env(safe-area-inset-right,0px))}
h1{font:600 21px/1.2 var(--head);letter-spacing:-.01em;margin:0 0 2px;text-wrap:balance}
.meta{color:var(--ink2);font-size:11.2px;margin:0 0 9px}
h2{font:600 14.5px/1.25 var(--head);margin:11px 0 4px;padding-top:7px;border-top:1px solid var(--rule);text-wrap:balance}
p{margin:4px 0}ul{margin:4px 0;padding-left:16px}li{margin:1.5px 0}
code{font-family:var(--mono);font-size:.9em}
a{color:var(--link)}
.r{color:var(--ink3);font-size:.87em;white-space:nowrap}
.short{background:var(--tint);border:1px solid var(--tint-rule);border-radius:6px;padding:7px 13px 8px}
.short p{margin:0;font-size:13px;line-height:1.47}.short b{font-family:var(--head);font-weight:600}
.scroll{overflow-x:auto}
.scroll>svg,.scroll>.chase,.scroll>table{min-width:664px}
table{border-collapse:collapse;width:100%;font-size:11.5px;line-height:1.42}
th,td{text-align:left;padding:3.5px 12px 3.5px 0;border-bottom:1px solid var(--rule);vertical-align:top}
th:last-child,td:last-child{padding-right:0}
th{font-weight:600;color:var(--ink2);font-size:10.6px;padding-top:0}
td b{font-weight:600}
.pill{display:inline-block;border-radius:999px;padding:0 7px;font-size:10.2px;font-weight:600;line-height:1.5;white-space:nowrap;vertical-align:1px;margin-right:1px}
.ok{background:var(--good-bg);color:var(--good-ink)}.und{background:var(--note-bg);color:var(--note-ink)}.idle{background:var(--idle-bg);color:var(--idle-ink)}
.note{color:var(--ink2);font-size:11.5px;margin:4px 0 0}
details{border:1px solid var(--rule);border-radius:6px;padding:3px 12px;margin:8px 0 0;font-size:11.6px}
summary{cursor:pointer;font-weight:600}
details ul{margin:4px 0 6px}
figure{margin:6px 0 0}
figcaption{color:var(--ink2);font-size:11.1px;line-height:1.44;margin-top:4px}
figcaption b{color:var(--ink);font-weight:600}
.legend{display:flex;flex-wrap:wrap;gap:1px 14px;color:var(--ink2);font-size:10.6px;margin:0 0 3px}
.legend i{display:inline-block;margin-right:5px}
.k-dot{width:8px;height:8px;border-radius:50%;vertical-align:-1px}
.k-dash{width:16px;border-top:1.5px dashed var(--ink3);vertical-align:3px}
.k-lim{height:11px;border-left:1.5px dashed var(--bad-ink);vertical-align:-2px}
.k-fast{width:12px;height:10px;background:var(--fast);border:1px solid #cfe6d4;vertical-align:-1px}
.k-fix{height:11px;border-left:1.5px solid var(--ink);vertical-align:-2px}
/* figure 1 */
.chase{display:grid;grid-template-columns:minmax(0,1.95fr) minmax(0,.72fr) 38px minmax(0,.96fr);column-gap:12px;font-size:11.1px;line-height:1.4}
.chase>div{padding:3.5px 0;border-top:1px solid var(--grid)}
.chase>.ch-h{border-top:0;padding:0 0 3px;font-size:10.5px;font-weight:600;color:var(--ink2)}
.chase>.fun{padding:0;border-top:0;position:relative}
.fun i{position:absolute;inset:0;margin:0;background:var(--c);clip-path:polygon(var(--a) 0,calc(100% - var(--a)) 0,calc(100% - var(--b)) 100%,var(--b) 100%)}
.chase b{font-weight:600}
.out{color:var(--ink2)}
.x{color:var(--bad-ink);font-weight:600;margin-right:5px}
.left{font-weight:500}
.chase>.cause{border-top:0;padding:2px 0;display:flex;align-items:center}
.cause span{background:var(--blue-d);color:#fff;border-radius:5px;padding:3px 8px;font-weight:500}
/* charts */
svg{display:block;width:100%;height:auto;font-family:var(--body)}
.grid{stroke:var(--grid);stroke-width:1}.zero{stroke:var(--ink3);stroke-width:1}.axis{stroke:#b9c3cd;stroke-width:1}
.ref{stroke:var(--ink3);stroke-width:1.1;stroke-dasharray:4 3}
.fix{stroke:var(--ink);stroke-width:1.3}
.lim{stroke:var(--bad-ink);stroke-width:1.4;stroke-dasharray:2.5 2}
.ser{fill:none;stroke:var(--blue);stroke-width:1.6;stroke-linejoin:round}
.dot{fill:var(--blue);stroke:#fff;stroke-width:1.1}
.band{fill:var(--band)}
.pt{fill:var(--ink);font-size:10.8px;font-weight:600}
.tk{fill:var(--ink3);font-size:9.8px;font-variant-numeric:tabular-nums}
.tkb{fill:var(--ink);font-size:9.8px;font-weight:600;font-variant-numeric:tabular-nums}
.rf{fill:var(--ink2);font-size:9.8px;font-variant-numeric:tabular-nums}
.an{fill:var(--ink);font-size:10px;font-weight:500}
.hd{fill:var(--ink);font-size:10.3px;font-weight:600}
.rl{fill:var(--ink);font-size:10.5px}
.vm{fill:var(--ink);font-size:10.5px;font-weight:600;font-variant-numeric:tabular-nums}
.vi{fill:var(--ink2);font-size:9.8px;font-variant-numeric:tabular-nums}
.pl{font-size:9.5px;font-weight:600}
.p-ok{fill:var(--good-bg)}.p-ok-t{fill:var(--good-ink)}.p-und{fill:var(--note-bg)}.p-und-t{fill:var(--note-ink)}.p-idle{fill:var(--idle-bg)}.p-idle-t{fill:var(--idle-ink)}
.tight li{font-size:12px}
.refs{margin:4px 0 0;padding-left:0;list-style:none;color:var(--ink2);font-size:10.7px;line-height:1.44;overflow-wrap:anywhere}
.refs li{margin:1px 0}
@media (max-width:700px){.sheet{margin:0;border:0;border-radius:0;padding-block:20px 28px;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
@page{size:letter;margin:0.5in}
@media print{body{background:#fff}.sheet{margin:0;border:0;padding:0;max-width:none}
figure,table,.short,li,details{break-inside:avoid}h2{break-after:avoid}a{color:inherit;text-decoration:none}
.page2{break-before:page;border-top:0;padding-top:0;margin-top:0}}
"""

R = lambda *n: '<span class="r">' + " ".join(f"[Ref{i}]" for i in n) + "</span>"

PAGE = f"""<meta charset="utf-8">
<meta name="claude:viewport-fit-sides" content="cover">
<title>AMD Slowdown Brief</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>{CSS}</style>
<div class="sheet">
<h1>AMD decode slowdown: the cause, the fix, and what is open</h1>
<p class="meta">Brief of the full test record {R(1)}, state {STATE}. Percent values: change of the decode rate. Brackets: 97.5 % interval.</p>

<div class="short">
<p><b>Short version.</b> The AMD decode slowdown has a known cause: since the build of 2026-11-26, one work array of the CPU attention code starts at a slow place inside a memory page {R(4)}.
Draft PR 5666 holds that array at a fast place for Muse Glimmer: the Muse Glimmer loss on AMD is removed, and Intel shows no loss {R(8, 11)}.
llama-3.1-8b keeps its AMD loss, because the same fix costs it 0.2 % to 1.0 % on Intel with AMX on {R(7)}.</p></div>

<h2>Three forms of the fix: the state, and what jhan decides next</h2>
<div class="scroll"><table>
<tr><th style="width:20%">Form</th><th style="width:50%">Result</th><th>Decision or work that is left</th></tr>
<tr><td><b>Fix for Muse Glimmer only</b> <span class="pill ok">draft PR 5666</span></td>
<td><span class="pill ok">pass</span> AMD: Muse Glimmer loss removed, llama-3.1-8b unchanged. <span class="pill ok">pass</span> Intel: no loss {R(8)}.</td>
<td>jhan: approve the CI runs. One check is not decided (section 3).</td></tr>
<tr><td><b>Fix for both models</b></td>
<td><span class="pill ok">pass</span> AMD: loss removed in both models {R(6)}. <span class="pill und">not decided</span> Intel, AMX on: llama-3.1-8b {M}0.59 % ({M}0.97 to {M}0.21) {R(7)}.</td>
<td>Not in the PR. For llama-3.1-8b: accept the Intel loss, or run more passes.</td></tr>
<tr><td><b>Variant without a page-aligned stack frame</b></td>
<td><span class="pill idle">lead</span> AMD: llama-3.1-8b still follows the stack position, by 0.6 % {R(10)}. <span class="pill idle">lead</span> Intel, AMX on: llama-3.1-8b {M}0.16 % ({M}0.42 to +0.10) {R(7)}.</td>
<td>No full fix for llama-3.1-8b as it is. Needs a finished source.</td></tr>
</table></div>

<details><summary>Words used here</summary><ul>
<li><b>tron</b>: the inference program under test. <b>PR 5022</b>: the tron change (pull request) that first came with the build of Nov 26. It lets the AMX code serve Muse Glimmer. <b>Draft PR 5666</b>: the pull request of 2026-11-30 that holds the fix for Muse Glimmer only. A draft is not yet marked ready for review.</li>
<li><b>Muse Glimmer</b>, <b>llama-3.1-8b</b>: the two models under test. The tests: Muse Glimmer with 8 users and prompt 1024, llama-3.1-8b with 32 users and prompt 4096, and the <b>control</b>: llama-3.1-8b with 8 users and prompt 1024, which shows no loss in the nightly test.</li>
<li><b>Decode rate</b>: generated tokens per second per user. <b>Decode step</b>: one pass of the model in which every user gets one token.</li>
<li><b>Nightly test</b>: the system test that installs the newest tron package on a CI machine every night and measures decode rates. <b>Nov 25 nightly file</b>, <b>Nov 26 nightly file</b>: the server program of the package of Nov 25 (normal rates) and of Nov 26 (low rates).</li>
<li><b>AMD CI machine</b>: the machine of the nightly test (andoria-b1a3). CI means continuous integration, the automatic test runs. <b>AMD test machine</b>: andoria-11, with the same CPU model. <b>Second AMD machine</b>: andoria-07. <b>Intel machine</b>: delphi-3b35.</li>
<li><b>AMX</b>: the tile-matrix instructions of the Intel CPU. tron uses them for attention. The AMD CPU does not have them.</li>
<li><b>CPU-attention layer</b>: a model layer whose attention the CPU computes. <b>FPGA-attention layer</b>: a layer whose attention the accelerator cards (FPGA cards) compute. <b>CPU attention code</b>: the compiled tron function that computes attention on the CPU.</li>
<li><b>Score array</b>: the work array of that function that holds the scores of one block of 64 tokens (<code>s_pages</code> in the source). <b>Query-vector copies</b>: its second work array (<code>dot_q</code>). <b>Key token</b>: a token whose stored key the function reads.</li>
<li><b>Stack</b>: the memory area of a thread for the local data of its function calls. <b>Stack frame</b>: the part of the stack that one function call uses. <b>Memory page</b>: 4,096 bytes of memory. <b>Place</b> of an array: its start address inside a memory page, from 0 to 4,095 bytes. <b>Stack position</b>: where the stack data of the worker threads lies inside a memory page. <b>Page-aligned stack frame</b>: a stack frame that starts at a multiple of 4,096 bytes.</li>
<li><b>Shift the whole stack</b>: a setting of the C library (<code>GLIBC_TUNABLES=glibc.rtld.optional_static_tls</code>) moves the stack data of all threads by a chosen number of bytes. No file changes.</li>
<li><b>Thread-local storage block</b>: the per-thread variables at the top of every thread stack. Its size moves all stack data of the thread.</li>
<li><b>Base build</b>: our build of tron main without the change. <b>Probe build</b>: a test build that puts each work array at a place that is chosen at start. <b>Variant</b>: a test build that gives the arrays the places of the fix without a page-aligned stack frame. <b>Shape</b>: the number of query heads per key-value head of a model, which is 16 for Muse Glimmer and 4 for llama-3.1-8b. The attention code is compiled once per shape.</li>
<li><b>Pass</b>: every build runs a test once, with the read-out of the nightly test. <b>A/B pair</b>: two builds, A and B, that are compared over the same passes. <b>Acceptance test</b>: a check that the plan requires before the pull request. <b>Interval</b>: the 97.5 % interval of the paired differences. <b>Limit</b>: half of the nightly loss, which is 0.85 % for Muse Glimmer and 0.55 % for llama-3.1-8b. A check is <b>not decided</b> when its interval still contains the limit after 8 passes.</li>
<li><b>Lead</b>: an observation that fits a cause and does not show it. <b>Pilot run</b>: a run that reads the layer times from tron's own timers. Pilot runs give leads and decide no check. <b>CI</b> runs of a PR: the automatic build and test jobs. <b>us</b>: microsecond.</li>
</ul></details>

<h2>1. From the nightly loss to one array: five tests</h2>
<figure aria-label="Five tests, each of which excluded one group of possible causes, until the start of the score array inside a memory page was left as the cause."><div class="scroll">
{chase_html()}
</div><figcaption><b>Figure 1.</b> Number pairs: Muse Glimmer first, llama-3.1-8b second (tests 2 and 3: Muse Glimmer on the second AMD machine). PR 5022 moved the arrays: +2,048 bytes of thread-local storage, +4,416 bytes in the Muse Glimmer stack frame {R(2, 3, 4, 6)}.</figcaption></figure>

<figure><div class="legend"><span><i class="k-dot" style="background:var(--blue)"></i>probe build, one run per place</span><span><i class="k-dash"></i>the two nightly files, each at its own place</span><span><i class="k-fast"></i>longest fast range</span><span><i class="k-fix"></i>place that the fix uses</span></div>
<div class="scroll">
{scan_svg()}
</div><figcaption><b>Figure 2.</b> The layer time follows the place of the array. At 512 bytes, where the Nov 26 nightly file has its arrays, the probe build is as slow as that file. llama-3.1-8b varies by up to 52 us (5.5 %). The time axes do not start at 0 {R(4)}.</figcaption></figure>

<h2 class="page2">2. A/B tests of the fix</h2>
<p>The fix, a wrapper type in <code>self_attention.hpp</code>, gives a work array a fixed place: 2,304 bytes for Muse Glimmer, and 3,008 for llama-3.1-8b in the fix for both models. It adds no instruction to the attention code, and the tokens stay the same {R(5)}.</p>
<figure><div class="legend"><span><i class="k-dot" style="background:var(--blue)"></i>fix for both models</span><span><i class="k-dot" style="background:var(--orange)"></i>fix for Muse Glimmer only</span><span><i class="k-dot" style="background:var(--aqua)"></i>variant without a page-aligned stack frame</span><span><i class="k-lim"></i>limit of the test</span></div>
<div class="scroll">
{forest_svg()}
</div><figcaption><b>Figure 3.</b> One row is one A/B pair over the same passes. Dot: mean. Bar: 97.5 % interval. Control row: 8 users {R(6, 7, 8)}.</figcaption></figure>
<ul class="tight">
<li>A model with a fixed place no longer follows the stack position: 0.18 % at most between positions {R(6, 8)}.</li>
<li>The second AMD machine repeats the Muse Glimmer rows of the fix for both models: +2.49 % and {M}0.03 % {R(6)}.</li>
<li>Intel with AMX off: neither fix costs anything (+0.00 % to +0.07 %) {R(7, 8)}.</li>
<li>With the fix for Muse Glimmer only, llama-3.1-8b still follows the stack position on AMD (4.03 %) {R(8)}.</li>
<li>Variant, leads from pilot runs. AMD: Muse Glimmer no longer follows the stack position. llama-3.1-8b is 5.73 us per layer slower at its slow position (0.6 %, interval +1.74 to +9.72 us), although its score array keeps its place. Intel: the variant loses 0.16 % for llama-3.1-8b (0 inside its interval), and it adds 2 stack accesses per key token {R(7, 10)}.</li>
</ul>

<h2>3. Decisions for jhan, and what is not known</h2>
<ul class="tight">
<li><b>CI runs of draft PR 5666</b> wait for jhan's approval. Its build and test jobs run only with the label <code>Run CI</code>, and the CI run that builds the AMX code is started by hand {R(11)}.</li>
<li><b>llama-3.1-8b</b> needs its own change: accept the Intel loss of the fix for both models, or find another placement {R(9)}.</li>
<li><b>Not decided after 8 passes:</b> in the passes of the fix for Muse Glimmer only, the base build loses 1.19 % ({M}1.58 to {M}0.80) at its slow stack position, against a limit of 0.85 %. The passes of the fix for both models gave {M}1.51 % ({M}1.89 to {M}1.13). The control row of Figure 3 is not decided either: 3 of its 48 runs were slow, each in a different build. Choices: more passes on another day, or the nightly test as the check {R(8, 9)}.</li>
<li>The nightly package holds all models, so its stack positions differ from the test builds. The nightly test after the merge is the confirmation. Hypothesis: it keeps the llama-3.1-8b loss {R(6, 8)}.</li>
<li>Insufficient data: the processor mechanism behind the slow places, the fast places of other models, and the stack data that slow llama-3.1-8b in the variant. Measurements: a profile at a fast and at a slow place, and a scan per model {R(9)}.</li>
</ul>

<h2>References</h2>
<ul class="refs">
<li>[Ref1] Full record: page "AMD Slowdown Fix", <a href="https://claude.ai/artifact/G65ffGYWGcGDwV52vF6M5h">claude.ai/artifact/G65ffGYWGcGDwV52vF6M5h</a>, built {STATE}.</li>
<li>[Ref2] The plan: intel-AMX/muse-glimmer/status/fix-amd-regression.md, sections 1.1, 1.2, 2.2 and 2.6.</li>
<li>Sections of the full record: [Ref3] 3, nightly files. [Ref4] 5, probe build. [Ref5] 6, source change. [Ref6] 7, AMD passes. [Ref7] 8, Intel check. [Ref8] 9, fix for Muse Glimmer only. [Ref9] 12 and 13, missing data and open decisions. [Ref10] 10, pilot runs of the variant.</li>
<li>[Ref11] Draft PR 5666 of tron, opened 2026-11-30: <a href="https://github.com/positron-ai/tron/pull/5666">github.com/positron-ai/tron/pull/5666</a>.</li>
<li>Build names in the full record: base build = M, fix for both models = F, fix for Muse Glimmer only = S, variant = I, probe build = E.</li>
</ul>
</div>
"""

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amd-fix-brief.html")
    head, body = PAGE.split("</style>", 1)
    body = re.sub(r"(\d) (%|us\b|bytes\b|px\b)", "\\1\u00a0\\2", body)
    page = head + "</style>" + body
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(out, len(page.encode("utf-8")), "bytes")
