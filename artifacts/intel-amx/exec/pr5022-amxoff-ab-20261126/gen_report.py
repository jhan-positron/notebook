#!/usr/bin/env python3
"""pr5022-amxoff-ab-20261126: build report.html from summary.json (collect.py) and from the machine-state file of
the nightly watch (muse-glimmer/pr5022-nightly-watch/amd-check-20261126/machine-state.py).

Every number on the page comes from those two files, except the constants below (the normal values of the nightly
watch). The page has one light theme.

Usage: python3 gen_report.py     (writes exec/results/pr5022-amxoff-ab-20261126/report.html)
"""
import html
import json
import statistics
from pathlib import Path

ROOT = Path("/home/jhan/workspace/intel-AMX")
RES = ROOT / "exec/results/pr5022-amxoff-ab-20261126"
WATCH = ROOT / "muse-glimmer/pr5022-nightly-watch"
S = json.loads((RES / "summary.json").read_text())
STATE = json.loads((WATCH / "amd-check-20261126/machine-state-andoria-b1a3.json").read_text())
NIGHTS = json.loads((WATCH / "data/nights.json").read_text())
GLM_KEY = "ingested_meta_models__muse_glimmer_30b_tp4_tps @ 8"
L8B_KEY = "llama_3_1_8b_instruct_good_tp2_tps @ 32"
# Normal values of the nightly watch on andoria-b1a3 (median of the baseline nights, report of 2026-11-27).
AMD_NORMAL = {GLM_KEY: 79.75, L8B_KEY: 29.68}
ARMS = {"x": ("73ab1891", "nightly build of Nov 25", False), "a": ("1a7e0b63", "last commit before PR 5022", False),
        "b": ("67a380d9", "PR 5022 merged", True), "y": ("d78690db", "nightly build of Nov 26 and Nov 27", True)}
BLUE, ORANGE = "#257de0", "#f47230"
e = html.escape


def runs(cell, arm):
    return [r for _, r in sorted(S["cells"][cell]["runs"][arm].items()) if r["complete"]]


def tps(cell, arm):
    return [r["tps_user"] for r in runs(cell, arm)]


def cmp_(cell, key):
    return S["cells"][cell]["compare"][key]


def pct(x, digits=2):
    return ("%+." + str(digits) + "f %%") % x


def dotplot(rows, xmin, xmax, step, ref, band, drop_pct, name):
    """rows: (arm, chain note, runs). ref: mean of arm x. band: half width in TPS. drop_pct: nightly drop on AMD."""
    w, left, right, top, rh = 880, 262, 96, 58, 50
    pw = w - left - right
    h = top + rh * len(rows) + 46
    X = lambda v: left + (v - xmin) / (xmax - xmin) * pw
    o = ['<svg viewBox="0 0 %d %d" width="%d" role="img" aria-label="%s" tabindex="0">' % (w, h, w, e(name))]
    y0, y1 = top - 8, top + rh * len(rows)
    o.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" class="bandr"/>' % (X(ref - band), y0, X(ref + band) - X(ref - band), y1 - y0))
    t = xmin
    while t <= xmax + 1e-9:
        o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="grid"/>' % (X(t), X(t), y0, y1))
        o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">%.2f</text>' % (X(t), y1 + 16, t))
        t += step
    o.append('<text x="%.1f" y="%d" class="tick" text-anchor="middle">decode rate, tokens per second per user (the axis does not start at 0)</text>' % (left + pw / 2, y1 + 36))
    o.append('<text x="%.1f" y="%d" class="note" text-anchor="middle">band ±%.2f %% around build x</text>' % (X(ref), top - 16, 100 * band / ref))
    drop = ref * (1 + drop_pct / 100)
    o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" class="dropl"/>' % (X(drop), X(drop), y0, y1))
    o.append('<text x="%.1f" y="%d" class="dropt" text-anchor="end">%s from build x:</text>' % (X(drop) - 6, top - 34, e(pct(drop_pct, 1).replace("-", "−"))))
    o.append('<text x="%.1f" y="%d" class="dropt" text-anchor="end">the size of the drop on the AMD machine</text>' % (X(drop) - 6, top - 20))
    for i, (arm, note, rr) in enumerate(rows):
        sha, what, with_pr = ARMS[arm]
        cy = top + rh * i + rh / 2 - 4
        col = ORANGE if with_pr else BLUE
        o.append('<text x="12" y="%.1f" class="rl"><tspan class="arm">%s</tspan>  %s</text>' % (cy - 3, arm, e(what)))
        o.append('<text x="12" y="%.1f" class="rs">commit %s · %s</text>' % (cy + 13, sha, e(note)))
        vals = [r["tps_user"] for r in rr]
        m = statistics.fmean(vals)
        for j, r in enumerate(rr):
            o.append('<circle cx="%.1f" cy="%.1f" r="5.5" fill="%s" stroke="#fff" stroke-width="2"><title>build %s, run %d: %.3f tokens per second per user, started %s UTC</title></circle>'
                     % (X(r["tps_user"]), cy + (j - (len(rr) - 1) / 2) * 5, col, arm, j + 1, r["tps_user"], e(str(r.get("start", ""))[11:19])))
        o.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" class="mean"/>' % (X(m), X(m), cy - 17, cy + 17))
        o.append('<text x="%d" y="%.1f" class="mv" text-anchor="end">mean %.2f</text>' % (w - 8, cy + 4, m))
    o.append("</svg>")
    return "\n".join(o)


def arm_rows(cells):
    out = []
    for chain, cell, arms in cells:
        for arm in arms:
            rr = runs(cell, arm)
            v = [r["tps_user"] for r in rr]
            p = [r["prefill_s"] for r in rr]
            label = "c" if arm == "c" else arm
            what = "build b with AMX on (control)" if arm == "c" else "%s, %s" % (ARMS[arm][0], ARMS[arm][1])
            out.append("<tr><td>%s</td><td><b>%s</b> · %s</td><td class=n>%.2f</td><td class=n>%.2f to %.2f</td><td class=n>%s</td><td class=n>%.2f</td></tr>"
                       % (e(chain), label, e(what), statistics.fmean(v), min(v), max(v), ", ".join("%.3f" % x for x in v), statistics.fmean(p)))
    return "\n".join(out)


def cmp_rows(items):
    out = []
    for cell, key, text in items:
        m = cmp_(cell, key)
        inside = m["verdict"] == "within the band"
        if inside:
            verdict = '<span class="pill ok">inside the band</span>'
        else:
            verdict = '<span class="pill %s">outside the band: %s</span>' % ("ok" if m["delta"] > 0 else "bad", "faster" if m["delta"] > 0 else "slower")
        out.append("<tr><td>%s</td><td class=n>%+.3f TPS</td><td class=n>%s</td><td class=n>±%.3f TPS (±%.2f %%)</td><td>%s</td><td class=n>%s</td></tr>"
                   % (text, m["delta"], pct(m["delta_pct"]), m["band"], m["band_pct"], verdict, ", ".join("%+.3f" % d for d in m["deltas"])))
    return "\n".join(out)


def state_rows():
    out = []
    for r in STATE:
        if not ("2026-11-17" <= r["night"] or r["night"] in ("2026-10-23", "2026-10-24", "2026-10-26")):
            continue
        ser = NIGHTS[r["uuid"]]["series"]
        g, l = ser.get(GLM_KEY, {}).get("tps"), ser.get(L8B_KEY, {}).get("tps")
        low = g is not None and g < 78.6
        f = lambda v, fmt="%s": " and ".join(fmt % x for x in v) if v else "no sample yet"
        out.append('<tr%s><td>%s</td><td class=m>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td></tr>'
                   % (' class="low"' if low else "", r["night"][5:].replace("-", "/"), e((r["tron"] or "").split("-")[-1]), f(r["inlet_c"], "%.0f"), f(r["cpu_c"], "%.0f"),
                      f(r["cpu_w"], "%.0f"), f(r["fan_rpm"], "%.0f"), "%.2f" % g if g else "", "%.2f" % l if l else ""))
    return "\n".join(out)


gx, ga, gb, gy = (tps("glm-tp4-rng", a) for a in "xaby")
lx, ly = tps("l8b-tp4-cpu-hp64-rng", "x"), tps("l8b-tp4-cpu-hp64-rng", "y")
la, lb = tps("l8b-tp4-cpu-hp64", "a"), tps("l8b-tp4-cpu-hp64", "b")
g_yx, l_yx = cmp_("glm-tp4-rng", "y_x_tps_user"), cmp_("l8b-tp4-cpu-hp64-rng", "y_x_tps_user")
g_ba1, g_ba2 = cmp_("glm-tp4", "b_a_tps_user"), cmp_("glm-tp4-rng", "b_a_tps_user")
l_ba, g_cb = cmp_("l8b-tp4-cpu-hp64", "b_a_tps_user"), cmp_("glm-tp4", "c_b_tps_user")
amd = {}
for r in STATE:
    amd[r["night"]] = NIGHTS[r["uuid"]]["series"]
amd_g = [amd[d][GLM_KEY]["tps"] for d in ("2026-11-26", "2026-11-27")]
amd_l = [amd[d][L8B_KEY]["tps"] for d in ("2026-11-26", "2026-11-27")]
drop_g = 100 * (statistics.median(amd_g) / AMD_NORMAL[GLM_KEY] - 1)
drop_l = 100 * (statistics.median(amd_l) / AMD_NORMAL[L8B_KEY] - 1)
warm = [(r["night"], r["inlet_c"][0], amd[r["night"]][GLM_KEY]["tps"]) for r in STATE
        if "2026-11-05" <= r["night"] <= "2026-11-25" and r["inlet_c"] and r["inlet_c"][0] >= 25]
st26 = next(r for r in STATE if r["night"] == "2026-11-26")
st27 = next(r for r in STATE if r["night"] == "2026-11-27")
before = [r for r in STATE if "2026-11-20" <= r["night"] <= "2026-11-25"]
bw = [w for r in before for w in r["cpu_w"]]
mhz = sorted({x for r in STATE for x in r.get("cpu_mhz_min_max", [])})
loads = [r for c in S["cells"].values() for a in c["runs"].values() for r in a.values() if r["complete"]]
num = lambda s: float(str(s).rstrip("%"))
ours = [num(r["our_app_cores_busy"]) for r in loads]
s0 = [num(r["socket0_busy"]) for r in loads]

chart_g = dotplot([(a, "second chain", runs("glm-tp4-rng", a)) for a in "xaby"], 50.9, 52.1, 0.2,
                  statistics.fmean(gx), g_yx["band"], drop_g, "Muse Glimmer decode rate of four tron builds with AMX disabled")
chart_l = dotplot([("x", "second chain", runs("l8b-tp4-cpu-hp64-rng", "x")), ("a", "first chain", runs("l8b-tp4-cpu-hp64", "a")),
                   ("b", "first chain", runs("l8b-tp4-cpu-hp64", "b")), ("y", "second chain", runs("l8b-tp4-cpu-hp64-rng", "y"))],
                  13.35, 13.70, 0.05, statistics.fmean(lx), l_yx["band"], drop_l, "llama-3.1-8b decode rate of four tron builds with AMX disabled")

page = """<meta name="claude:viewport-fit-sides" content="cover">
<title>PR 5022 AMD Check</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>
:root{--bg:#f4f6f9;--surface:#ffffff;--ink:#17212b;--ink2:#4b5967;--ink3:#74818e;--rule:#d9e0e8;--grid:#e7ecf1;
--band:rgba(23,33,43,.075);--blue:#257de0;--orange:#f47230;--goodbg:#e4f5e7;--goodink:#075e14;--badbg:#fbe6e6;--badink:#8f1d1e;
--notebg:#fdf1d3;--noteink:#6b4b00;--link:#1757ac;
--body:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif;--head:"Space Grotesk","Inter",system-ui,sans-serif;
--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;color-scheme:light}
body{background:var(--bg);color:var(--ink);font:15px/1.55 var(--body);margin:0}
.wrap{max-width:980px;margin:0 auto;padding-block:28px 56px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font:600 27px/1.2 var(--head);margin:0 0 6px;letter-spacing:-.01em}
h2{font:600 19px/1.3 var(--head);margin:34px 0 10px}
h3{font:600 15px/1.3 var(--body);margin:20px 0 6px}
p{margin:8px 0}ul{margin:8px 0;padding-left:20px}li{margin:4px 0}
.sub{color:var(--ink2);margin:0 0 18px}
.short{background:var(--surface);border:1px solid var(--rule);border-left:4px solid var(--blue);border-radius:8px;padding:14px 18px}
.short h2{margin:0 0 6px;font-size:16px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:14px 16px;margin:12px 0;min-width:0}
.scroll{overflow-x:auto}
svg{display:block;max-width:none;font-family:var(--body)}
svg:focus-visible{outline:2px solid var(--link);outline-offset:2px}
.grid{stroke:var(--grid);stroke-width:1}.bandr{fill:var(--band)}
.tick{fill:var(--ink3);font-size:11.5px}.note{fill:var(--ink2);font-size:11.5px}
.rl{fill:var(--ink);font-size:13px;font-weight:500;white-space:pre}.arm{font-weight:600;font-family:var(--mono)}
.rs{fill:var(--ink3);font-size:11.5px}.mv{fill:var(--ink);font-size:12.5px;font-weight:600}
.mean{stroke:var(--ink);stroke-width:2}.dropl{stroke:var(--badink);stroke-width:1.5;stroke-dasharray:5 4}
.dropt{fill:var(--badink);font-size:11.5px;font-weight:500}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--ink2);font-size:13px;margin:2px 0 8px}
.sw{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.take{font-weight:500;margin:10px 0 2px}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
th{color:var(--ink2);font-weight:600;font-size:12.5px;white-space:nowrap}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}td.m{font-family:var(--mono);font-size:12.5px;white-space:nowrap}
tr.low td{background:var(--badbg)}
.pill{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;font-weight:500;white-space:nowrap}
.ok{background:var(--goodbg);color:var(--goodink)}.bad{background:var(--badbg);color:var(--badink)}
.hyp{background:var(--notebg);color:var(--noteink);border-radius:6px;padding:1px 7px;font-size:12.5px;font-weight:600}
details{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:10px 16px;margin:14px 0}
summary{cursor:pointer;font-weight:600}
code{font-family:var(--mono);font-size:.92em}
.refs li{color:var(--ink2);font-size:13.5px}
a{color:var(--link)}
</style>
<div class="wrap">
<h1>Does PR 5022 slow tron when AMX is not used?</h1>
<p class="sub">A/B test on delphi-3b35 (Intel test machine), 2026-11-27 05:47 to 08:03 UTC, and a read of the AMD machine's state per night.</p>

<div class="short"><h2>Short version</h2>
<p>The nightly test on the AMD machine got __DROPG__ slower for Muse Glimmer with the first tron build that holds PR 5022.
On an Intel test machine with AMX switched off, the build with the PR is not slower than the build without it, and the 6 commits between the two nightly builds together are not slower either (Muse Glimmer __GYX__, inside the band of ±__GYXB__ %; llama-3.1-8b __LYX__).
So the test does not reproduce the drop, and the cause on the AMD machine is still open.</p></div>

<details><summary>Words used here</summary><ul>
<li><b>tron</b>: the inference program under test. <b>runtron</b>: its command-line tool. <b>rinzler</b>: the production server, which the nightly test uses.</li>
<li><b>AMX</b>: Intel's tile-matrix instruction set. The AMD CPU does not have it. <b>AVX</b>: the older vector instruction set that both CPUs have.</li>
<li><b>AMX disabled</b>: the run sets <code>TRON_AMX_DISABLE=1</code>. Then tron's CPU check returns false, and tron takes the AVX path, as it does on the AMD machine.</li>
<li><b>PR 5022</b>: the change that lets the AMX attention code serve Muse Glimmer (16 query heads per KV head).</li>
<li><b>Decode rate</b>: generated tokens per second (TPS) for one user. <b>Prefill</b>: the time to read the prompt before the first generated token.</li>
<li><b>Build x, a, b, y</b>: four commits of tron main in time order. x is the nightly build of Nov 25. a is the last commit before PR 5022. b is the merge of PR 5022. y is the nightly build of Nov 26 and Nov 27.</li>
<li><b>Band</b>: twice the larger standard deviation of the two compared builds. A difference inside the band is not distinguishable from run-to-run variation.</li>
<li><b>Chain</b>: one script that runs builds and test runs one after the other. The first chain compared a with b. The second chain compared x, a, b and y.</li>
<li><b>delphi-3b35</b>: the Intel test machine. <b>andoria-b1a3</b>: the AMD CI machine. <b>delphi-3bda</b>: the Intel CI machine.</li>
<li><b>tp4, tp2</b>: one model engine on four or on two FPGA cards.</li>
</ul></details>

<h2>1. What the nightly test shows on the AMD machine</h2>
<div class="card scroll"><table>
<tr><th>Series on andoria-b1a3</th><th>Normal</th><th>Nov 25 (build x)</th><th>Nov 26 (build y)</th><th>Nov 27 (build y)</th><th>Median of the two nights with build y</th></tr>
<tr><td>Muse Glimmer, 8 users, decode</td><td class=n>__NG__ TPS</td><td class=n>__G25__ TPS</td><td class=n>__G26__ TPS</td><td class=n>__G27__ TPS</td><td class=n>__MG__ TPS (__SDROPG__)</td></tr>
<tr><td>llama-3.1-8b tp2, 32 users, decode</td><td class=n>__NL__ TPS</td><td class=n>__L25__ TPS</td><td class=n>__L26__ TPS</td><td class=n>__L27__ TPS</td><td class=n>__ML__ TPS (__SDROPL__)</td></tr>
</table></div>
<ul>
<li>Both series compute attention on the CPU, and on the AMD machine that code uses the AVX path. llama-3.1-8b does so in all layers. Muse Glimmer does so in its 39 sliding-window layers.</li>
<li>Correction of 2026-11-27: an earlier version of this page said that these are the only two series with attention on the CPU. That was wrong. llama-3.1-8b at 8 users, llama-3.2-3b, llama-3.3-70b and mixtral also compute attention on the CPU, and they stayed inside their bands.</li>
<li>No other series on the AMD machine left its band. Prefill of both series did not change [Ref1].</li>
<li>The nights of Nov 26 and Nov 27 used the same tron commit. The test project, the FPGA image and the platform service were the same from Nov 24 to Nov 27 [Ref2].</li>
</ul>

<h2>2. Result on the Intel test machine with AMX disabled</h2>
<h3>Muse Glimmer, 8 users, prompt 1024, 1536 generated tokens</h3>
<div class="card"><div class="legend"><span><span class="sw" style="background:var(--blue)"></span>build without PR 5022</span><span><span class="sw" style="background:var(--orange)"></span>build with PR 5022</span><span>one dot = one run · black line = mean of 4 runs</span></div>
<div class="scroll">__CHARTG__</div>
<p class="take">All four builds lie within __GSPREAD__ % of each other. A drop of the size seen on the AMD machine would be __GRATIO__ times larger.</p></div>
<ul>
<li>Build y against build x (all 6 commits): __GYX__, band ±__GYXB__ %. All 4 paired differences are negative (__GYXD__ TPS), so a small real loss of about 0.25 % is possible. The test cannot confirm it.</li>
<li>Build b against build a (PR 5022 alone): __GBA1__ in the first chain and __GBA2__ in the second chain. Both are inside their bands.</li>
</ul>

<h3>llama-3.1-8b, 32 users, prompt 4096, 1536 generated tokens, attention on the CPU</h3>
<div class="card"><div class="legend"><span><span class="sw" style="background:var(--blue)"></span>build without PR 5022</span><span><span class="sw" style="background:var(--orange)"></span>build with PR 5022</span><span>one dot = one run · black line = mean of 4 runs</span></div>
<div class="scroll">__CHARTL__</div>
<p class="take">Both builds with PR 5022 are faster here, by __LBA__ and __LYX__. On the AMD machine the same series got __DROPL__ slower.</p></div>
<ul>
<li>Builds a and b ran in the first chain, builds x and y in the second chain. Compare a with b, and x with y. A comparison across the chains is weaker evidence.</li>
<li>The gain appears between a and b, so it comes from PR 5022. The PR changed no source line of the AVX path. So the PR changes the compiled code of the function that holds both paths.</li>
<li>The direction of that effect on the AMD CPU is not known from this test.</li>
</ul>

<h2>3. Exact numbers</h2>
<h3>Decode rate per build (tokens per second per user)</h3>
<div class="card scroll"><table>
<tr><th>Model and chain</th><th>Build</th><th>Mean</th><th>Range</th><th>The 4 runs</th><th>Prefill, mean (s)</th></tr>
__ARMROWS__
</table></div>
<h3>Comparisons</h3>
<div class="card scroll"><table>
<tr><th>Comparison (decode rate)</th><th>Difference</th><th>In percent</th><th>Band</th><th>Verdict</th><th>Paired differences (TPS)</th></tr>
__CMPROWS__
</table></div>
<p>Prefill: every comparison with AMX disabled is inside its band (Muse Glimmer __GPF__, llama-3.1-8b __LPF__ for y against x).</p>

<h2>4. Checks that the test measured the AVX path</h2>
<ul>
<li>With <code>TRON_AMX_DISABLE=1</code> tron reported <code>amx_available: false</code> in both builds, and its counters showed 0 K tokens scored by AMX [Ref4].</li>
<li>With 1 user and temperature 0, builds a and b wrote identical output tokens for both models [Ref4].</li>
<li>Control: build b with AMX on gave Muse Glimmer __GCB__ against build b with AMX disabled. The test therefore resolves the change that PR 5022 is meant to make.</li>
<li>All 4 builds use one recipe and no source edit. The compiler options for the CPU come from tron's CMake files, not from the build preset, so they equal the options of the nightly package [Ref5].</li>
</ul>

<h2>5. State of the AMD machine per night</h2>
<p>The nightly long-run test writes the machine's power and temperatures to its log about 800 times per night. The table shows the median per night [Ref6]. Red rows are the nights with a low Muse Glimmer rate. The two right columns come from the performance test of the same night.</p>
<div class="card scroll"><table>
<tr><th>Night</th><th>tron commit</th><th>Inlet air (°C)</th><th>CPU 1 and 2 (°C)</th><th>CPU power (W)</th><th>Fan (RPM)</th><th>Glimmer decode (TPS)</th><th>llama, 32 users (TPS)</th></tr>
__STATEROWS__
</table></div>
<ul>
<li>CPU power was __W26__ W on Nov 26 and __W27__ W on Nov 27. On the 6 nights before it was __WB0__ W to __WB1__ W. No step is visible.</li>
<li>The inlet air was __I26__ °C on Nov 26 and __I27__ °C on Nov 27. __NWARM__ earlier nights between Nov 5 and Nov 25 had 25 °C to __WMAX__ °C and gave __WG0__ TPS to __WG1__ TPS for Muse Glimmer. So warm air alone does not explain __G26__ TPS and __G27__ TPS.</li>
<li>On Oct 24 the same two series were low for one night with an unchanged tron build. The inlet air was 20 °C that night, so that case was not caused by warm air either.</li>
<li>The log reports a CPU frequency of __MHZ__ MHz in every sample of every night, Nov 26 and Nov 27 included. So the log shows no frequency change. Whether this reading follows the real core speed was not checked.</li>
<li>Limit: the samples come from the long-run test, which starts after the performance test. The row of Nov 27 was added on 2026-11-27 at 12:20 UTC, after that night had ended.</li>
</ul>

<h2>6. What this test does not cover</h2>
<ul>
<li><b>The AMD CPU.</b> The test ran on an Intel CPU. The same machine code can run at a different speed on the AMD CPU, for example through a different position of a hot loop in memory.</li>
<li><b>The server.</b> The test used runtron. The nightly uses rinzler, and two of the 6 commits (PR 4466 and PR 5430) change the scheduler and the memory accounting. The Intel CI machine runs the same server code and shows no drop [Ref1].</li>
<li><b>The executor.</b> The llama test used tp4. The nightly series uses tp2.</li>
<li><b>The machine setup.</b> delphi-3b35 is not set up like the CI machines, and the runs wrote debug logs. The absolute rates are lower than in the nightly (51.9 TPS against 78 TPS to 80 TPS for Muse Glimmer).</li>
<li><b>Sample size.</b> Each build has 4 runs per model.</li>
</ul>

<h2>7. What stays open</h2>
<ul>
<li><span class="hyp">Hypothesis 1</span> The build changes the speed of the AVX path on the AMD CPU only. The llama result above shows that the PR can move the speed of the AVX path (+0.75 % on the Intel CPU). The measurement that decides it: builds a and b, and builds x and y, run with one recipe on an AMD CPU.</li>
<li><span class="hyp">Hypothesis 2</span> Something on andoria-b1a3 changed on Nov 26 that the log does not show (core speed, kernel, memory placement). The measurement that decides it: a state check on the machine, or a nightly rate that returns to normal without a tron change.</li>
<li><span class="hyp">Hypothesis 3</span> A server-only effect of PR 4466 or PR 5430 that appears on the AMD machine only. The measurement that decides it: the nightly benchmark through rinzler with builds x and y on one AMD machine.</li>
<li>Insufficient data to choose between them. The nightly watch reports for each later night whether the two series are still low [Ref1].</li>
</ul>

<h2>8. Load on delphi-3b35 during the test</h2>
<ul>
<li>The test used our half of the machine only: CPUs 96 to 143 and 4 FPGA cards (<code>SYSTEM_CONFIG="--instance 1,2"</code>).</li>
<li>Before each of the __NRUNS__ counted runs, our application cores were __O0__ % to __O1__ % busy.</li>
<li>Other users kept the other CPU socket __S0__ % to __S1__ % busy before every run. At the start of the test these were three server processes of other users. They did not use our cards.</li>
</ul>

<h2>References</h2>
<ol class="refs">
<li>[Ref1] Nightly watch page "PR 5022 Nightly Watch", section 2026-11-27, and <code>muse-glimmer/pr5022-nightly-watch/status.json</code>.</li>
<li>[Ref2] Talos session records of andoria-b1a3, fields <code>tron_version</code>, <code>test_project</code>, <code>bitfile</code>, <code>platformd</code>, in <code>muse-glimmer/pr5022-nightly-watch/data/nights.json</code>.</li>
<li>[Ref3] Test folder <code>exec/pr5022-amxoff-ab-20261126/</code> (scripts, README) and results <code>exec/results/pr5022-amxoff-ab-20261126/</code> (<code>summary.json</code>, <code>rt/</code>, <code>rt-results.txt</code>, <code>load/</code>).</li>
<li>[Ref4] <code>exec/results/pr5022-amxoff-ab-20261126/identity.txt</code> and the <code>id-*</code> logs under <code>rt/</code>.</li>
<li>[Ref5] <code>build-x.txt</code>, <code>build-a.txt</code>, <code>build-b.txt</code>, <code>build-y.txt</code> in the results folder; tron <code>src/tron/CMakeLists.txt</code> lines 274 to 275 and <code>CMakePresets.json</code> at commit d78690db.</li>
<li>[Ref6] <code>muse-glimmer/pr5022-nightly-watch/amd-check-20261126/machine-state.py</code> and <code>machine-state-andoria-b1a3.json</code>.</li>
</ol>
</div>
"""

n = lambda d, k: "%.2f" % amd[d][k]["tps"]
rep = {
    "__DROPG__": "%.1f %%" % abs(drop_g), "__DROPL__": "%.1f %%" % abs(drop_l),
    "__SDROPG__": pct(drop_g, 1), "__SDROPL__": pct(drop_l, 1),
    "__MG__": "%.2f" % statistics.median(amd_g), "__ML__": "%.2f" % statistics.median(amd_l),
    "__GYX__": pct(g_yx["delta_pct"]), "__GYXB__": "%.2f" % g_yx["band_pct"], "__LYX__": pct(l_yx["delta_pct"]),
    "__GYXD__": ", ".join("%+.3f" % d for d in g_yx["deltas"]),
    "__GBA1__": pct(g_ba1["delta_pct"]), "__GBA2__": pct(g_ba2["delta_pct"]), "__LBA__": pct(l_ba["delta_pct"]),
    "__GCB__": pct(g_cb["delta_pct"], 1),
    "__GSPREAD__": "%.2f" % (100 * (max(map(statistics.fmean, (gx, ga, gb, gy))) / min(map(statistics.fmean, (gx, ga, gb, gy))) - 1)),
    "__GRATIO__": "%.0f" % (abs(drop_g) / abs(g_yx["delta_pct"])),
    "__NG__": "%.2f" % AMD_NORMAL[GLM_KEY], "__NL__": "%.2f" % AMD_NORMAL[L8B_KEY],
    "__G25__": n("2026-11-25", GLM_KEY), "__G26__": n("2026-11-26", GLM_KEY), "__G27__": n("2026-11-27", GLM_KEY),
    "__L25__": n("2026-11-25", L8B_KEY), "__L26__": n("2026-11-26", L8B_KEY), "__L27__": n("2026-11-27", L8B_KEY),
    "__CHARTG__": chart_g, "__CHARTL__": chart_l,
    "__ARMROWS__": arm_rows((("Muse Glimmer, first chain", "glm-tp4", "abc"), ("Muse Glimmer, second chain", "glm-tp4-rng", "xaby"),
                             ("llama-3.1-8b, first chain", "l8b-tp4-cpu-hp64", "ab"), ("llama-3.1-8b, second chain", "l8b-tp4-cpu-hp64-rng", "xy"))),
    "__CMPROWS__": cmp_rows((
        ("glm-tp4-rng", "y_x_tps_user", "Muse Glimmer: y against x (all 6 commits)"),
        ("glm-tp4-rng", "a_x_tps_user", "Muse Glimmer: a against x (PR 4466, PR 5174, PR 5405)"),
        ("glm-tp4-rng", "b_a_tps_user", "Muse Glimmer: b against a (PR 5022), second chain"),
        ("glm-tp4", "b_a_tps_user", "Muse Glimmer: b against a (PR 5022), first chain"),
        ("glm-tp4-rng", "y_b_tps_user", "Muse Glimmer: y against b (PR 5430, PR 5651)"),
        ("glm-tp4", "c_b_tps_user", "Muse Glimmer: AMX on against AMX disabled, build b (control)"),
        ("l8b-tp4-cpu-hp64-rng", "y_x_tps_user", "llama-3.1-8b: y against x (all 6 commits)"),
        ("l8b-tp4-cpu-hp64", "b_a_tps_user", "llama-3.1-8b: b against a (PR 5022)"))),
    "__GPF__": "%s to %s" % (pct(min(m["delta_pct"] for k, m in S["cells"]["glm-tp4-rng"]["compare"].items() if k.endswith("prefill_s"))),
                             pct(max(m["delta_pct"] for k, m in S["cells"]["glm-tp4-rng"]["compare"].items() if k.endswith("prefill_s")))),
    "__LPF__": pct(cmp_("l8b-tp4-cpu-hp64-rng", "y_x_prefill_s")["delta_pct"]),
    "__STATEROWS__": state_rows(),
    "__W26__": " W and ".join("%.0f" % w for w in st26["cpu_w"]), "__WB0__": "%.0f" % min(bw), "__WB1__": "%.0f" % max(bw),
    "__W27__": " W and ".join("%.0f" % w for w in st27["cpu_w"]), "__I27__": "%.0f" % st27["inlet_c"][0],
    "__I26__": "%.0f" % st26["inlet_c"][0], "__NWARM__": str(len(warm)), "__WMAX__": "%.0f" % max(w[1] for w in warm),
    "__WG0__": "%.2f" % min(w[2] for w in warm), "__WG1__": "%.2f" % max(w[2] for w in warm),
    "__MHZ__": "%.0f MHz to %.0f" % (mhz[0], mhz[-1]) if mhz[0] != mhz[-1] else "%.0f" % mhz[0],
    "__NRUNS__": str(len(loads)), "__O0__": "%.1f" % min(ours), "__O1__": "%.1f" % max(ours),
    "__S0__": "%.1f" % min(s0), "__S1__": "%.1f" % max(s0),
}
for k, v in rep.items():
    page = page.replace(k, v)
left = sorted(set(__import__("re").findall(r"__[A-Z0-9]+__", page)))
assert not left, left
(RES / "report.html").write_text(page)
print("wrote", RES / "report.html", len(page), "bytes")
print("drop AMD: Glimmer %.2f %%, llama %.2f %%; warm nights %s" % (drop_g, drop_l, warm))
