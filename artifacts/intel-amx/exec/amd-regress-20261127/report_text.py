#!/usr/bin/env python3
"""amd-regress-20261127: the text and the assembly of the result page (used by gen_report.py).

Every section is a function that returns HTML. A section that needs a result file returns an empty string when the
file does not exist yet, so the page can be built while tests still run. Numbers come from the result files.
"""
import json
import statistics

HEAD = """<meta name="claude:viewport-fit-sides" content="cover">
<title>AMD Slowdown Debug</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>
:root{--bg:#f4f6f9;--surface:#ffffff;--ink:#17212b;--ink2:#4b5967;--ink3:#74818e;--rule:#d9e0e8;--grid:#e7ecf1;
--blue:#257de0;--goodbg:#e4f5e7;--goodink:#075e14;--badbg:#fbe6e6;--badink:#8f1d1e;
--notebg:#fdf1d3;--noteink:#6b4b00;--link:#1757ac;
--body:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif;--head:"Space Grotesk","Inter",system-ui,sans-serif;
--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;color-scheme:light}
body{background:var(--bg);color:var(--ink);font:15px/1.55 var(--body);margin:0}
.wrap{max-width:980px;margin:0 auto;padding-block:28px 56px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font:600 27px/1.2 var(--head);margin:0 0 6px;letter-spacing:-.01em}
h2{font:600 19px/1.3 var(--head);margin:34px 0 10px}
h3{font:600 15px/1.3 var(--body);margin:20px 0 6px}
p{margin:8px 0}ul,ol{margin:8px 0;padding-left:20px}li{margin:4px 0}
.sub{color:var(--ink2);margin:0 0 18px}
.short{background:var(--surface);border:1px solid var(--rule);border-left:4px solid var(--blue);border-radius:8px;padding:14px 18px}
.short h2{margin:0 0 6px;font-size:16px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:14px 16px;margin:12px 0;min-width:0}
.scroll{overflow-x:auto}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--ink2);font-size:13px;margin:2px 0 8px}
.sw{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px;background:var(--blue)}
.swl{display:inline-block;width:18px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px;background:var(--ink)}
.swd{display:inline-block;width:18px;height:0;border-top:2px dashed var(--badink);margin-right:6px;vertical-align:3px}
.take{font-weight:500;margin:10px 0 2px}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
th{color:var(--ink2);font-weight:600;font-size:12.5px}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}td.m{font-family:var(--mono);font-size:12.5px;white-space:nowrap}
.pill{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;font-weight:500;white-space:nowrap}
.ok{background:var(--goodbg);color:var(--goodink)}.bad{background:var(--badbg);color:var(--badink)}.open{background:var(--notebg);color:var(--noteink)}
.hyp{background:var(--notebg);color:var(--noteink);border-radius:6px;padding:1px 7px;font-size:12.5px;font-weight:600}
details{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:10px 16px;margin:14px 0}
summary{cursor:pointer;font-weight:600}
code{font-family:var(--mono);font-size:.92em}
.refs li{color:var(--ink2);font-size:13.5px}
a{color:var(--link)}
.flow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0}
.step{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:12px 14px;min-width:0;position:relative}
.step .k{font:600 12px/1.2 var(--body);color:var(--ink3);text-transform:uppercase;letter-spacing:.04em}
.step .t{font-weight:600;margin:4px 0 6px}
.step .r{font-size:13.5px;color:var(--ink2)}
.step .v{margin-top:8px}
@media (max-width:760px){.flow{grid-template-columns:1fr}}
__CHARTCSS__
</style>
"""


def exists(D, *parts):
    return (D.RES.joinpath(*parts)).exists()


def load(D, *parts):
    return json.loads(D.RES.joinpath(*parts).read_text())


CELL_NAMES = {"G": "G: Muse Glimmer, 8 users", "L": "L: llama-3.1-8b, 32 users", "C": "C: llama-3.1-8b, 8 users (control)",
              "L2": "L2: llama-3.1-8b, 16 users on 2 engines", "G8": "G8: Muse Glimmer, 8 users on 1 engine",
              "L32": "L32: llama-3.1-8b, 32 users on 1 engine"}
L3_ARMS = {"x": "build x (commit 73ab1891)", "a": "build a (before PR 5022)", "b": "build b (PR 5022)",
           "y": "build y (commit d78690db)", "z": "copy of build x"}
L3_LABELS = {"x_z": "copy of build x against build x", "x_y": "build y against build x (all 6 commits)",
             "x_a": "build a against build x (PR 4466, PR 5174, PR 5405)", "a_b": "build b against build a (PR 5022)",
             "b_y": "build y against build b (PR 5430, PR 5651)"}
L3_SUBS = {"x_z": "same-build control", "x_y": "the comparison of test E1", "x_a": "", "a_b": "", "b_y": ""}
LEGEND = ('<div class="legend"><span><span class="sw"></span>one dot = the paired difference of one pass</span>'
          '<span><span class="swl"></span>dark bar = 97.5 % interval of the mean, tick = mean</span>'
          '<span><span class="swd"></span>dashed line = limit of the verdict (half of the nightly loss)</span></div>')


def l3_chart(C, D, a, host):
    rows = []
    for cell, head in (("G", "Cell G: Muse Glimmer, 2 engines of 4 cards, 4 users each, prompt 1024"),
                       ("L", "Cell L: llama-3.1-8b, 4 engines of 2 cards, 8 users each, prompt 4096"),
                       ("C", "Cell C (control): llama-3.1-8b, 4 engines of 2 cards, 2 users each, prompt 1024")):
        rows.append({"head": head})
        rows += D.forest_rows(a, cell, ["x_z", "x_y", "x_a", "a_b", "b_y"], L3_LABELS, L3_SUBS)
    return C.forest(rows, -1.5, 3.0, 0.5, "Paired differences of the decode rate between our own builds, runtron level, " + host)


def sec_l3(C, D, G, num):
    if not (exists(D, "andoria-11", "analysis-L3-look1.json") and exists(D, "andoria-07", "analysis-L3-look1.json")):
        return ""
    a11, a07 = load(D, "andoria-11", "analysis-L3-look1.json"), load(D, "andoria-07", "analysis-L3-look1.json")
    def p(a, cell, key):
        return a["cells"][cell]["pairs"][key]
    l11, l07 = D.loads("andoria-11", "L3"), D.loads("andoria-07", "L3")
    out = ['<h2>%d. Our own builds with runtron (level L3): build y is not slower than build x</h2>' % num]
    out.append("""<ul>
<li>Each machine ran 5 arms in 6 cells for 4 passes: 120 counted runs per machine. No run failed, and no run was refused for load.</li>
<li>The arms are our builds of the four commits x, a, b and y, and a second copy of build x as the same-build control.</li>
<li>Every run started fresh engines, proved the sha256 of its binary, and counted only when every user got all 1,536 tokens.</li>
</ul>""")
    out.append('<h3>andoria-11 (main machine)</h3><div class="card">%s<div class="scroll">%s</div>'
               '<p class="take">Build y against build x: Muse Glimmer %s, llama-3.1-8b with 32 users %s, control cell %s. '
               'The nightly test lost 1.7 %% and 1.1 %% in the first two.</p></div>' % (
                   LEGEND, l3_chart(C, D, a11, "andoria-11"), G.pct(p(a11, "G", "x_y")["mean"]), G.pct(p(a11, "L", "x_y")["mean"]),
                   G.pct(p(a11, "C", "x_y")["mean"])))
    out.append('<h3>andoria-07 (second machine)</h3><div class="card">%s<div class="scroll">%s</div>'
               '<p class="take">The second machine gives the same picture: Muse Glimmer %s, llama-3.1-8b with 32 users %s, control cell %s.</p></div>' % (
                   LEGEND, l3_chart(C, D, a07, "andoria-07"), G.pct(p(a07, "G", "x_y")["mean"]), G.pct(p(a07, "L", "x_y")["mean"]),
                   G.pct(p(a07, "C", "x_y")["mean"])))
    out.append("""<ul>
<li><b>Test E1 at level L3: not reproduced, on both machines.</b> Cells G and L have the verdict "no loss of the nightly size", and cell C is "stable" __REF_L3__.</li>
<li><b>With PR 5022 the heavy llama-3.1-8b cell is faster in our runtron builds.</b> Build b against build a gives __AB11__ on andoria-11 and __AB07__ on andoria-07. For Muse Glimmer the same step gives __ABG11__ and __ABG07__, far from the limit of &minus;0.85 %.</li>
<li><span class="hyp">Hypothesis</span> This gain is a stack position effect too, and not a gain of the code (section __CAUSESEC__). PR 5022 made the TLS block of runtron 2,048 bytes larger as well (8,384 to 10,432 bytes). By the rule of that section the llama-3.1-8b kernel has stack pointer 1472 in builds x and a, and 3456 in builds b and y. At 1472 the server build of commit d78690db is the slow one in this cell. The measurement that would confirm or reject it: the glibc setting with runtron, builds a and b at swapped positions.</li>
<li><b>The same-build control is not good in cell L.</b> The copy of build x is slower than build x by __Z11__ on andoria-11 (interval __Z11I__) and by __Z07__ on andoria-07 (interval __Z07I__). Both intervals exclude 0. The plan says that such a session does not count until the reason is found. Section __D2SEC__ gives the search for the reason.</li>
<li>The control difference is about a quarter of the distance between the result of cell L and its limit (+__LXY11__ % against &minus;0.55 %). So it cannot turn the verdict of test E1 around.</li>
<li>Load before the runs: all CPUs were __B11A__ % to __B11B__ % busy on andoria-11 and __B07A__ % to __B07B__ % busy on andoria-07. No other account was logged in. The largest process of another account used __F11__ % of one CPU on andoria-11 (<code>__F11N__</code>) and __F07__ % on andoria-07 (<code>__F07N__</code>).</li>
</ul>""")
    out.append('<details><summary>Exact numbers of level L3</summary><h3>andoria-11</h3><div class="scroll">%s</div><div class="scroll">%s</div>'
               '<h3>andoria-07</h3><div class="scroll">%s</div><div class="scroll">%s</div>'
               '<p>The cells L2, G8 and L32 are extra settings: one llama-3.1-8b engine per CPU socket, and the two settings of the Intel test.</p></details>' % (
                   G.pair_table(a11, ["G", "L", "C", "L2", "G8", "L32"], ["x_z", "x_y", "x_a", "a_b", "b_y"], CELL_NAMES),
                   G.rate_table(a11, ["G", "L", "C", "L2", "G8", "L32"], CELL_NAMES, L3_ARMS),
                   G.pair_table(a07, ["G", "L", "C", "L2", "G8", "L32"], ["x_z", "x_y", "x_a", "a_b", "b_y"], CELL_NAMES),
                   G.rate_table(a07, ["G", "L", "C", "L2", "G8", "L32"], CELL_NAMES, L3_ARMS)))
    s = "\n".join(out)
    rep = {"__AB11__": G.pct(p(a11, "L", "a_b")["mean"]), "__AB07__": G.pct(p(a07, "L", "a_b")["mean"]),
           "__ABG11__": G.pct(p(a11, "G", "a_b")["mean"]), "__ABG07__": G.pct(p(a07, "G", "a_b")["mean"]),
           "__Z11__": G.pct(-p(a11, "L", "x_z")["mean"]).replace("+", ""), "__Z07__": G.pct(-p(a07, "L", "x_z")["mean"]).replace("+", ""),
           "__Z11I__": G.interval(p(a11, "L", "x_z")), "__Z07I__": G.interval(p(a07, "L", "x_z")),
           "__LXY11__": "%.2f" % p(a11, "L", "x_y")["mean"],
           "__B11A__": "%.2f" % l11["busy_min"], "__B11B__": "%.2f" % l11["busy_max"],
           "__B07A__": "%.2f" % l07["busy_min"], "__B07B__": "%.2f" % l07["busy_max"],
           "__F11__": "%.1f" % l11["foreign_max"][0], "__F11N__": l11["foreign_max"][1].split("/")[0],
           "__F07__": "%.1f" % l07["foreign_max"][0], "__F07N__": l07["foreign_max"][1].split("/")[0]}
    for k, v in rep.items():
        s = s.replace(k, v)
    return s


def sec_d2(C, D, G, num, host="andoria-07"):
    """The page-cache test at the runtron level: does the memory state of the binary file explain the control difference?"""
    if not exists(D, host, "analysis-L3-d2.json"):
        return ""
    a = load(D, host, "analysis-L3-d2.json")
    b1 = load(D, host, "analysis-L3-look1.json")["cells"]["L"]["pairs"]["x_z"]
    c = a["cells"]["L"]
    labels = {"x_z": "copy against original, both files read into memory on socket 0", "f_g": "copy against original, both files read into memory on socket 1",
              "e_h": "copy against original, both files dropped from memory", "x_f": "original: read on socket 1 against read on socket 0",
              "x_e": "original: dropped from memory against read on socket 0"}
    subs = {"x_z": "the same-build control again", "f_g": "", "e_h": "", "x_f": "effect of the memory side of the file", "x_e": "effect of a cold file"}
    rows = [{"head": "Cell L: llama-3.1-8b, 4 engines of 2 cards, 8 users each, prompt 4096, runtron with our build x"}]
    rows += D.forest_rows(a, "L", ["x_z", "f_g", "e_h", "x_f", "x_e"], labels, subs, plain=("x_z", "f_g", "e_h", "x_f", "x_e"))
    chart = C.forest(rows, -2.0, 1.5, 0.5, "Paired differences of the page-cache test, runtron level, " + host, left=450, width=1040)
    p = c["pairs"]
    return """<h2>%d. The same-build control at the runtron level: the state of the file in memory is not the reason</h2>
<ul>
<li>At the runtron level the copy of build x was slower than build x in the heavy llama-3.1-8b cell: %s on this machine in the first block (interval %s).</li>
<li>The page-cache test looks for the reason in the kernel's memory copy of the binary file. Six arms ran for 4 passes: the original and the copy of build x, each in three states. The file was read into memory by a process on CPU socket 0, or on socket 1, or it was dropped from memory before the start.</li>
</ul>
<div class="card">%s<div class="scroll">%s</div>
<p class="take">No pair shows a difference: every interval contains 0. The difference of the first block did not repeat: here the copy is %s against the original (interval %s).</p></div>
<ul>
<li><b>The state of the file is not the reason.</b> Reading the file on the other socket gives %s, and a cold file gives %s. Both intervals contain 0.</li>
<li><b>The reason for the difference of the first block is not found.</b> Insufficient data. This test has a spread of %.2f %% (standard deviation of the control pair), against %.2f %% in the first block, so it cannot resolve a difference of 0.3 %%. The measurement that would resolve it: more passes of the two arms without the file steps.</li>
<li><b>The stack position cannot explain it.</b> Two copies of one file have the same thread-local storage size and the same stack frames.</li>
<li>The verdict of test E1 at this level does not depend on it: the control difference is about a quarter of the distance between the result and its limit __REF_D2__.</li>
</ul>
<details><summary>Exact numbers</summary><div class="scroll">%s</div><div class="scroll">%s</div></details>""" % (
        num, G.pct(b1["mean"]), G.interval(b1), LEGEND.replace('<span><span class="swd"></span>dashed line = limit of the verdict (half of the nightly loss)</span>', ""), chart,
        G.pct(p["x_z"]["mean"]), G.interval(p["x_z"]), G.pct(p["x_f"]["mean"]), G.pct(p["x_e"]["mean"]), p["x_z"]["sd"], b1["sd"],
        G.pair_table(a, ["L"], ["x_z", "f_g", "e_h", "x_f", "x_e", "z_g", "z_h"], {"L": "L at the runtron level"}),
        G.rate_table(a, ["L"], {"L": "L at the runtron level"}, {"x": "original, read on socket 0", "z": "copy, read on socket 0", "f": "original, read on socket 1",
                                                                  "g": "copy, read on socket 1", "e": "original, dropped from memory", "h": "copy, dropped from memory"}))


def profile_facts(D, host):
    import re
    f = sorted(D.RES.glob("profile-%s-*.txt" % host))[0]
    t = f.read_text()
    def g(pattern, default="not read"):
        m = re.search(pattern, t, re.M)
        return m.group(1).strip() if m else default
    return {"file": f.name, "cpu": g(r"^Model name: (.*)$"), "kernel": g(r"^kernel: (\S+)"), "microcode": g(r"^microcode: (\S+)"),
            "mem0": g(r"^node0 MemTotal: ([\d.]+) GiB"), "mem1": g(r"^node1 MemTotal: ([\d.]+) GiB"),
            "hp": g(r"HugePages_Total: (\d+)"), "platformd": g(r"^package platformd (\S+)"), "os": g(r"^os: (.*)$"),
            "numa_balancing": g(r"^sysctl kernel.numa_balancing: (\d)")}


def sec_machines(C, D, G, num):
    p11, p07 = profile_facts(D, "andoria-11"), profile_facts(D, "andoria-07")
    m11, m07 = D.membw("andoria-11"), D.membw("andoria-07")
    img11 = ", ".join(load(D, "andoria-11", "analysis-L3-look1.json")["cells"]["G"]["images"])
    img07 = ", ".join(load(D, "andoria-07", "analysis-L3-look1.json")["cells"]["G"]["images"])
    bars = C.bars([
        {"label": "andoria-11, socket 0", "sub": "main machine", "value": m11[0]["sum"], "note": "%.0f GB/s" % m11[0]["sum"]},
        {"label": "andoria-11, socket 1", "sub": "", "value": m11[1]["sum"], "note": "%.0f GB/s" % m11[1]["sum"]},
        {"label": "andoria-07, socket 0", "sub": "second machine, one bad memory module", "value": m07[0]["sum"], "note": "%.0f GB/s" % m07[0]["sum"]},
        {"label": "andoria-07, socket 1", "sub": "", "value": m07[1]["sum"], "note": "%.0f GB/s" % m07[1]["sum"]}],
        400, 100, "memory read throughput of one socket with all its cores reading, GB/s", "Memory read throughput per socket of the two test machines")
    s = """<h2>%d. The two test machines</h2>
<div class="card scroll"><table>
<tr><th>Item</th><th>andoria-11 (main machine)</th><th>andoria-07 (second machine)</th></tr>
<tr><td>CPU</td><td>2 &times; %s</td><td>2 &times; %s</td></tr>
<tr><td>Kernel, microcode</td><td class=m>%s, %s</td><td class=m>%s, %s</td></tr>
<tr><td>Memory per socket (NUMA node 0, node 1)</td><td class=n>%s GiB, %s GiB</td><td class=n>%s GiB, %s GiB</td></tr>
<tr><td>Huge pages of 1 GB</td><td class=n>%s</td><td class=n>%s</td></tr>
<tr><td>FPGA image of the 8 cards</td><td class=m>%s (the image of the nightly machine)</td><td class=m>%s (older)</td></tr>
<tr><td>Platform service package</td><td class=m>%s, no engine running</td><td class=m>%s, no engine running</td></tr>
<tr><td>Access of the account</td><td>user, no root: the cards open through the group <code>positron</code></td><td>the same</td></tr>
<tr><td>Memory read throughput per socket</td><td class=n>%.0f GB/s and %.0f GB/s</td><td class=n>%.0f GB/s and %.0f GB/s</td></tr>
</table></div>
<div class="card"><div class="scroll">%s</div>
<p class="take">andoria-07 moves about 40 %% less memory per socket than andoria-11. The heavy llama-3.1-8b cell needs est. 300 GB/s per socket, so it is starved on andoria-07.</p></div>
<ul>
<li>jhan named andoria-07 first and told me about its bad memory module. I measured the memory, found it weak on both sockets, and made andoria-11 the main machine.</li>
<li>andoria-07 still runs Muse Glimmer at the level of andoria-11, so it serves as the second machine for the Muse Glimmer cell.</li>
<li>Rule 1 of the plan holds everywhere on this page: only differences inside one machine are read.</li>
<li>The nightly machine andoria-b1a3 and the Intel CI machine delphi-3bda were not used.</li>
</ul>""" % (num, G.E(p11["cpu"]), G.E(p07["cpu"]), p11["kernel"], p11["microcode"], p07["kernel"], p07["microcode"],
            p11["mem0"], p11["mem1"], p07["mem0"], p07["mem1"], p11["hp"], p07["hp"], img11, img07, p11["platformd"], p07["platformd"],
            m11[0]["sum"], m11[1]["sum"], m07[0]["sum"], m07[1]["sum"], bars)
    return s


L2_ARMS = {"x": "nightly file of Nov 25 (commit 73ab1891)", "z": "second copy of the Nov 25 file",
           "y": "nightly file of Nov 26 (commit d78690db)", "u": "nightly file of Nov 27 (commit d78690db)",
           "v": "nightly file of Nov 28 (commit d78690db)", "X": "our build of commit 73ab1891 (x)",
           "A": "our build of commit 1a7e0b63 (a, before PR 5022)", "B": "our build of commit 67a380d9 (b, PR 5022)",
           "Y": "our build of commit d78690db (y)", "P": "our build of commit 1c70aca3 (x plus PR 4466)",
           "R": "our build of commit bda9fb8a (b plus PR 5430)"}
L2_SUB = {"x": "last night with normal rates", "z": "same-build control", "y": "first low night", "u": "second low night",
          "v": "third low night", "X": "same source as the Nov 25 file", "A": "", "B": "", "Y": "same source as the Nov 26 file",
          "P": "", "R": ""}
L2_LABELS = {"x_z": "copy of the Nov 25 file against the Nov 25 file", "x_y": "Nov 26 file against Nov 25 file",
             "y_u": "Nov 27 file against Nov 26 file", "u_v": "Nov 28 file against Nov 27 file",
             "x_u": "Nov 27 file against Nov 25 file", "x_v": "Nov 28 file against Nov 25 file",
             "X_Y": "our build y against our build x (all 6 commits)", "X_A": "our build a against our build x (PR 4466, PR 5174, PR 5405)",
             "A_B": "our build b against our build a (PR 5022)", "B_Y": "our build y against our build b (PR 5430, PR 5651)",
             "x_X": "our build x against the Nov 25 file (same commit)", "y_Y": "our build y against the Nov 26 file (same commit)"}
L2_SUBS = {"x_z": "same-build control", "x_y": "the nightly loss, with the nightly files", "y_u": "same commit, another build",
           "u_v": "same commit, another build", "x_u": "", "x_v": "", "X_Y": "the same step with our own builds",
           "X_A": "", "A_B": "", "B_Y": "", "x_X": "one source, two builds", "y_Y": "one source, two builds"}


def rate_rows(a, cell, arms):
    rows = []
    for arm in arms:
        r = a["cells"][cell]["rates"].get(arm)
        if r:
            ps = sorted(r, key=int)
            rows.append({"label": L2_ARMS[arm], "sub": L2_SUB[arm], "values": [r[p] for p in ps], "passes": ps})
    return rows


def axis(values, step):
    import math
    lo = math.floor(min(values) / step) * step
    hi = math.ceil(max(values) / step) * step
    return lo, hi


DOTLEGEND = ('<div class="legend"><span><span class="sw"></span>one dot = the rate of one pass</span>'
             '<span><span class="swl"></span>dark tick = mean of the arm</span></div>')


def sec_ea(C, D, G, num, name="analysis-L2-ea-look1.json", host="andoria-07"):
    """Nightly files against our own builds of the same commits (level L2, cell G)."""
    if not exists(D, host, name):
        return ""
    a = load(D, host, name)
    c = a["cells"]["G"]
    def p(key):
        return c["pairs"][key]
    arms = [k for k in "xzyXABY" if k in c["rates"]]
    allv = [v for k in arms for v in c["rates"][k].values()]
    lo, hi = axis(allv, 0.5)
    dots = C.ratedots([{"head": "Nightly files"}] + rate_rows(a, "G", [k for k in "xzy" if k in arms]) +
                      [{"head": "Our own builds of the same source"}] + rate_rows(a, "G", [k for k in "XABY" if k in arms]),
                      lo, hi, 0.5, "decode rate per user in the capture interval, tokens per second (the axis does not start at 0)",
                      "Decode rate of Muse Glimmer per binary on " + host)
    rows = [{"head": "Nightly files"}] + D.forest_rows(a, "G", ["x_z", "x_y"], L2_LABELS, L2_SUBS)
    rows += [{"head": "Our own builds"}] + D.forest_rows(a, "G", ["X_Y", "X_A", "A_B", "B_Y"], L2_LABELS, L2_SUBS)
    rows += [{"head": "One source, two builds"}] + D.forest_rows(a, "G", ["x_X", "y_Y"], L2_LABELS, L2_SUBS, plain=("x_X", "y_Y"))
    lo2 = min(-3.5, min(r["lo"] for r in rows if "lo" in r) - 0.3)
    hi2 = max(1.0, max(r["hi"] for r in rows if "hi" in r) + 0.3)
    import math
    forest = C.forest(rows, math.floor(lo2 * 2) / 2, math.ceil(hi2 * 2) / 2, 0.5, "Paired differences between nightly files and own builds, Muse Glimmer, " + host)
    ld = D.loads(host, "L2")
    s = """<h2>%d. The loss is in the nightly file of commit d78690db, not in our build of the same commit</h2>
<ul>
<li>This is the check of section 5.4, step 1 of the plan: the two nightly files and our own builds of the four commits run as arms in the same passes.</li>
<li>Machine %s, cell G (Muse Glimmer, 2 engines of 4 cards, 8 users in total, prompt 1024), 7 arms, __NP__ passes, 4 rounds per run. The rate is the read-out of the nightly test: generated tokens 896 to 1024 of every request.</li>
</ul>
<div class="card">%s<div class="scroll">%s</div>
<p class="take">Only the nightly file of Nov 26 is low: __YM__ TPS against __XM__ TPS for the nightly file of Nov 25. Our own build of the same commit gives __YYM__ TPS.</p></div>
<div class="card">%s<div class="scroll">%s</div>
<p class="take">Nightly files: __XY__ (interval __XYI__). Our own builds of the same two commits: __OXY__ (interval __OXYI__).</p></div>
<ul>
<li><b>The nightly loss is reproduced with the nightly files.</b> The Nov 26 file against the Nov 25 file gives __XY__, verdict "__XYV__". The nightly test on the CI machine lost 1.6 %% to 1.9 %% in this series.</li>
<li><b>Our own builds do not show it.</b> Our build of commit d78690db against our build of commit 73ab1891 gives __OXY__, verdict "__OXYV__".</li>
<li><b>One source, two builds, two rates.</b> Our build of commit d78690db is __YY__ faster than the nightly file of the same commit (interval __YYI__). For commit 73ab1891 the two builds differ by __XX__ (interval __XXI__).</li>
<li><b>No commit is named.</b> The steps between our builds are small: __OXA__ for the first three commits, __OAB__ for PR 5022 and __OBY__ for the last two. None has the verdict "loss".</li>
<li>Section __CAUSESEC__ gives the reason why one source has two rates.</li>
<li>Same-build control (two copies of the Nov 25 file): __XZ__, interval __XZI__, verdict "__XZV__".</li>
<li>Load before the runs of this machine at level L2: all CPUs __LB0__ %% to __LB1__ %% busy, no other account logged in, largest process of another account __LF__ %% of one CPU (<code>__LFN__</code>).</li>
</ul>
<details><summary>Exact numbers</summary><div class="scroll">%s</div><div class="scroll">%s</div></details>""" % (
        num, host, DOTLEGEND, dots, LEGEND, forest,
        G.pair_table(a, ["G"], ["x_z", "x_y", "X_Y", "X_A", "A_B", "B_Y", "x_X", "y_Y"], {"G": "G at level L2"}),
        G.rate_table(a, ["G"], {"G": "G at level L2"}, L2_ARMS))
    def mean(arm):
        v = list(c["rates"][arm].values())
        return "%.2f" % (sum(v) / len(v))
    rep = {"__NP__": str(len(p("x_y")["diffs"])), "__YM__": mean("y"), "__XM__": mean("x"), "__YYM__": mean("Y"),
           "__XY__": G.pct(p("x_y")["mean"]), "__XYI__": G.interval(p("x_y")), "__XYV__": p("x_y")["verdict"],
           "__OXY__": G.pct(p("X_Y")["mean"]), "__OXYI__": G.interval(p("X_Y")), "__OXYV__": p("X_Y")["verdict"],
           "__YY__": G.pct(p("y_Y")["mean"]).replace("+", ""), "__YYI__": G.interval(p("y_Y")),
           "__XX__": G.pct(p("x_X")["mean"]), "__XXI__": G.interval(p("x_X")),
           "__OXA__": G.pct(p("X_A")["mean"]), "__OAB__": G.pct(p("A_B")["mean"]), "__OBY__": G.pct(p("B_Y")["mean"]),
           "__XZ__": G.pct(p("x_z")["mean"]), "__XZI__": G.interval(p("x_z")), "__XZV__": p("x_z")["verdict"],
           "__LB0__": "%.2f" % ld["busy_min"], "__LB1__": "%.2f" % ld["busy_max"], "__LF__": "%.1f" % ld["foreign_max"][0],
           "__LFN__": ld["foreign_max"][1].split("/")[0]}
    for k, v in rep.items():
        s = s.replace(k, v)
    return s


def sec_l2(C, D, G, num, name="analysis-L2-look1.json", host="andoria-11"):
    """The nightly files of four nights on a test machine (level L2, cells G, L, C); from the second look on also
    our own builds of the two commits."""
    if not exists(D, host, name):
        return ""
    a = load(D, host, name)
    look2 = "look2" in name
    cells = [k for k in ("G", "L", "C") if k in a["cells"]]
    heads = {"G": "Cell G: Muse Glimmer, 2 engines of 4 cards, 8 users in total, prompt 1024",
             "L": "Cell L: llama-3.1-8b, 4 engines of 2 cards, 32 users in total, prompt 4096",
             "C": "Cell C (control): llama-3.1-8b, 4 engines of 2 cards, 8 users in total, prompt 1024"}
    def p(cell, key):
        return a["cells"][cell]["pairs"].get(key)
    own = bool(p(cells[0], "X_Y") and "lo" in p(cells[0], "X_Y"))
    npass = len(p(cells[0], "x_y")["diffs"])
    out = ["<h2>%d. The nightly files show the nightly loss on a test machine</h2>" % num]
    out.append("""<ul>
<li>Level L2: the <code>rinzler</code> file of each nightly package runs unpacked, started by hand as a user, with the load and the read-out of the nightly test.</li>
<li>Machine %s. Arms: the nightly files of Nov 25 (commit 73ab1891) and of Nov 26, Nov 27 and Nov 28 (three builds of commit d78690db), and a second copy of the Nov 25 file as the same-build control. 4 rounds per run (the nightly test has 10).</li>
<li>%s</li>
</ul>""" % (host, ("This is the second look of the decision rule: %d passes for the files of Nov 25 and Nov 26 and for the control. The files of Nov 27 and Nov 28 ran in passes 1 to 4. "
                    "Our own builds of the two commits ran as two more arms in passes 5 to 8." % npass) if look2 else "This is the first look of the decision rule: %d passes." % npass))
    for cell in cells:
        c = a["cells"][cell]
        arms = [k for k in "xzyuvXY" if k in c["rates"]]
        allv = [v for k in arms for v in c["rates"][k].values()]
        step = 0.5 if cell == "G" else (0.2 if cell == "L" else 0.5)
        lo, hi = axis(allv, step)
        rr = [{"head": heads[cell]}] + rate_rows(a, cell, [k for k in arms if k in "xzyuv"])
        if any(k in arms for k in "XY"):
            rr += [{"head": "Our own builds of the same two commits, " + ("cell %s" % cell)}] + rate_rows(a, cell, [k for k in arms if k in "XY"])
        dots = C.ratedots(rr, lo, hi, step, "decode rate per user in the capture interval, tokens per second (the axis does not start at 0)",
                          "Decode rate per file, %s, cell %s" % (host, cell))
        out.append('<div class="card">%s<div class="scroll">%s</div></div>' % (DOTLEGEND, dots))
    rows = []
    keys = ["x_z", "x_y", "x_u", "x_v", "y_u", "u_v"] + (["X_Y", "y_Y"] if own else [])
    for cell in cells:
        rows.append({"head": heads[cell]})
        rows += D.forest_rows(a, cell, keys, L2_LABELS, L2_SUBS, plain=("y_Y",))
    import math
    lo2 = math.floor((min(r["lo"] for r in rows if "lo" in r) - 0.3) * 2) / 2
    hi2 = math.ceil((max(r["hi"] for r in rows if "hi" in r) + 0.3) * 2) / 2
    out.append('<div class="card">%s<div class="scroll">%s</div></div>' % (
        LEGEND, C.forest(rows, min(lo2, -3.0), max(hi2, 1.0), 0.5, "Paired differences between the files, " + host)))
    bul = []
    if "G" in cells:
        bul.append("<li><b>Muse Glimmer.</b> The Nov 26 file against the Nov 25 file: %s (interval %s), verdict \"%s\". The files of Nov 27 and Nov 28 give %s and %s against the Nov 25 file.</li>" % (
            G.pct(p("G", "x_y")["mean"]), G.interval(p("G", "x_y")), p("G", "x_y")["verdict"], G.pct(p("G", "x_u")["mean"]), G.pct(p("G", "x_v")["mean"])))
    if "L" in cells:
        bul.append("<li><b>llama-3.1-8b, 32 users.</b> The Nov 26 file against the Nov 25 file: %s (interval %s), verdict \"%s\". Nov 27: %s. Nov 28: %s.</li>" % (
            G.pct(p("L", "x_y")["mean"]), G.interval(p("L", "x_y")), p("L", "x_y")["verdict"], G.pct(p("L", "x_u")["mean"]), G.pct(p("L", "x_v")["mean"])))
    if "C" in cells:
        note = ""
        if p("C", "x_y")["verdict"] == "open":
            low = []
            for arm in "xy":
                v = a["cells"]["C"]["rates"][arm]
                med = statistics.median(v.values())
                low += ["pass %s of the %s file (%.1f TPS against %.1f TPS)" % (k, "Nov 25" if arm == "x" else "Nov 26", x, med) for k, x in sorted(v.items(), key=lambda kv: int(kv[0])) if x < med * 0.995]
            note = " The cell is \"stable\" when the interval lies inside &plusmn;0.55 %, and this one ends just outside."
            if low:
                note += " Single low runs widen it: %s." % "; ".join(low)
        bul.append("<li><b>Control cell.</b> The Nov 26 file against the Nov 25 file: %s (interval %s), verdict \"%s\".%s</li>" % (
            G.pct(p("C", "x_y")["mean"]), G.interval(p("C", "x_y")), p("C", "x_y")["verdict"], note))
    if own:
        parts = ["%s %s (interval %s, \"%s\")" % ({"G": "Muse Glimmer", "L": "llama-3.1-8b with 32 users", "C": "control cell"}[k], G.pct(p(k, "X_Y")["mean"]),
                                                    G.interval(p(k, "X_Y")), p(k, "X_Y")["verdict"]) for k in cells if p(k, "X_Y") and "lo" in p(k, "X_Y")]
        bul.append("<li><b>Our own builds, commit d78690db against commit 73ab1891:</b> %s.</li>" % "; ".join(parts))
        if p("L", "X_Y") and p("L", "X_Y")["verdict"] == "loss":
            bul.append("<li><b>In the llama-3.1-8b cell our own build is the slow one.</b> This fits the cause in section __CAUSESEC__: the llama-3.1-8b kernel has another stack frame than the Muse Glimmer kernel, so its slow positions lie elsewhere, and there our build has the worse position.</li>")
    ctl = ["%s %s (interval %s)" % (k, G.pct(p(k, "x_z")["mean"]), G.interval(p(k, "x_z"))) for k in cells]
    bul.append("<li>Same-build control (two copies of the Nov 25 file): %s.</li>" % "; ".join(ctl))
    ld = D.loads(host, "L2")
    bul.append("<li>Load before the runs of this machine at level L2: all CPUs %.2f %% to %.2f %% busy, no other account logged in, largest process of another account %.1f %% of one CPU (<code>%s</code>).%s</li>" % (
        ld["busy_min"], ld["busy_max"], ld["foreign_max"][0], ld["foreign_max"][1].split("/")[0],
        " The chain refused %d starts while a process of another account was above the limit, and ran them later." % ld["refused"] if ld.get("refused") else ""))
    out.append("<ul>" + "".join(bul) + "</ul>")
    out.append('<details><summary>Exact numbers</summary><div class="scroll">%s</div><div class="scroll">%s</div></details>' % (
        G.pair_table(a, cells, keys + (["x_X"] if own else []), {"G": "G at level L2", "L": "L at level L2", "C": "C at level L2"}),
        G.rate_table(a, cells, {"G": "G at level L2", "L": "L at level L2", "C": "C at level L2"}, L2_ARMS)))
    return "\n".join(out)


WORDS = """<details><summary>Words used here</summary><ul>
<li><b>tron</b>: the inference program under test. <b>runtron</b>: its command-line tool. <b>rinzler</b>: its production server, which the nightly test uses.</li>
<li><b>Nightly test</b>: the performance test that runs every night on the CI machines. <b>Nightly machine</b>: andoria-b1a3, the AMD CI machine on which the test shows the slowdown. It was not used here.</li>
<li><b>Nightly package</b>: the tron package that the CI builds and installs every night. <b>Nightly file</b>: the <code>rinzler</code> executable inside one nightly package.</li>
<li><b>Commit x, commit y</b>: <code>73ab1891</code> is the commit of the last nightly package with normal rates (Nov 25). <code>d78690db</code> is the commit of the three later packages (Nov 26, Nov 27, Nov 28). Six pull requests (PR) lie between them.</li>
<li><b>Builds a and b</b>: the commit before PR 5022 and the merge of PR 5022. <b>PR 5022</b>: the change that lets the AMX attention code serve Muse Glimmer.</li>
<li><b>Our own builds</b>: builds of the same commits that I made on the Intel test machine delphi-3b35, with the compiler and options of the nightly build, but with only two models (Muse Glimmer and llama-3.1-8b). The nightly build holds all models.</li>
<li><b>AMX, AVX</b>: CPU instruction sets. The AMD CPU has no AMX, so tron takes the AVX path there.</li>
<li><b>Engine</b>: one server process with its own FPGA cards (FPGA = the accelerator card). <b>tp4, tp2</b>: one engine on four or on two cards.</li>
<li><b>TPS</b>: decode rate, generated tokens per second for one user. <b>TTFT</b>: time to the first token.</li>
<li><b>Level L3</b>: runtron with our own builds, as a user. <b>Level L2</b>: a <code>rinzler</code> file started by hand as a user, with the load and the read-out of the nightly test. <b>Level L1</b>: the package installed and started by the platform service, which needs root. Level L1 was not run.</li>
<li><b>Arm</b>: one binary under test. <b>Cell</b>: one model with one load setting. <b>Pass</b>: every cell runs once on every arm, with fresh engines for every run.</li>
<li><b>Paired difference</b>: the rate of the second arm minus the rate of the first arm inside one pass, in percent of the first arm.</li>
<li><b>Interval</b>: the 97.5 % confidence interval of the mean paired difference (Student's t). <b>sd</b>: standard deviation.</li>
<li><b>Verdicts of the plan</b>: "loss" means that the whole interval lies below half of the nightly loss (&minus;0.85 % for Muse Glimmer, &minus;0.55 % for llama-3.1-8b). "No loss of the nightly size" means that the whole interval lies above that limit. "Open" means that the interval contains the limit. The control cell is "stable" when its interval lies inside &plusmn;0.55 %.</li>
<li><b>Same-build control</b>: two copies of one file run as two arms. Their difference shows the precision of the method.</li>
<li><b>Page cache</b>: the kernel's memory copy of file content. <b>NUMA node</b>: the memory of one CPU socket.</li>
<li><b>Cache line</b>: 64 bytes of memory, the unit in which a CPU core reads and writes memory.</li>
<li><b>Pilot run</b>: a run with a measurement tool attached. The tool disturbs the engines, so such a run is not counted in a comparison of rates.</li>
<li><b>us, ms</b>: microsecond (one millionth of a second) and millisecond (one thousandth of a second).</li>
<li><b>Decode step</b>: one pass of the model through all its layers, in which every user of the engine gets one token.</li>
<li><b>Forward thread</b>: the thread of an engine that drives the decode step. <b>Pool worker</b>: one thread of the engine's worker pool, pinned to its own CPU. <b>Helper worker</b>: a pool worker that does small CPU steps between the matrix jobs.</li>
<li><b>Matrix job</b>: one matrix multiplication that the FPGA cards compute. <b>o_proj</b>: the matrix job that takes the attention output of a layer.</li>
<li><b>Q, K, V</b>: the query, key and value vectors of attention. A layer makes them with three matrix jobs. <b>RoPE</b>: a rotation of Q and K that encodes the position of the token.</li>
<li><b>KV head</b> (short: head): a group of 16 query heads that share one set of K and V vectors. Muse Glimmer has 2 KV heads.</li>
<li><b>Software attention</b>: the pool workers of the CPU compute the attention of a layer. <b>Attention on the cards</b>: the FPGA cards compute it. Muse Glimmer on four cards uses the cards for every fourth layer.</li>
<li><b>Ready section</b>: the attention work of one pool worker over stored pages of K and V. <b>Pending section</b>: the work over the page that holds the K and V of the current tokens. <b>Join</b>: the workers fold their partial results into the output of the layer. <b>Dot product</b>: one Q vector times one K vector, the unit of this work.</li>
<li><b>Attention kernel</b>: the function of tron that computes software attention for one page of K and V (<code>apply_page_range</code>).</li>
<li><b>Stack</b>: the memory in which a thread keeps the local variables of the functions that it runs. <b>Stack frame</b>: the part of the stack that one function call uses. <b>Stack pointer</b>: the processor register that holds the address of the current stack frame.</li>
<li><b>TLS</b> (thread-local storage): a block of per-thread variables of the program. <b>glibc</b>: the C library of Linux, which lays out the stack and the TLS block of every thread.</li>
<li><b>Memory page</b>: 4,096 bytes, the unit in which the processor maps memory. "Modulo 4096" means the position inside such a page.</li>
<li><b>First-level cache</b>: the smallest and fastest data cache of a CPU core. <b>Hardware prefetcher</b>: the part of the processor that loads data into the cache ahead of use.</li>
<li><b>perf</b>: the Linux profiler. <b>Trace capture</b>: tron's own recording of its events for 1.5 s. <b>Cache line</b> sampling: the profiler notes which memory lines several CPU cores read and write.</li>
</ul></details>"""


def sec_notrun(num):
    return """<h2>%d. Differences from the plan, and what was not run</h2>
<ul>
<li><b>Level L1 was not run.</b> It needs root on a test machine, and the account has none. Level L2 took its place. The plan lists level L2 as "not available until a trial shows both" conditions. The trial passed on delphi-3b35 first: the packaged server starts by hand as a user, and a small client sends the load of the nightly test (streamed chat requests, the same capture interval).</li>
<li><b>Our own builds are not rebuilt packages.</b> The plan asks for packages built with the nightly recipe (<code>make deb</code>, all models). Our builds use the same compiler and options with two models. So "our build" stands for the same source in another binary, not for a repeat of the nightly build.</li>
<li><b>Level L2 differs from the nightly in known points.</b> 4 rounds per run instead of 10. Prompts of random words instead of the prompts of the test project. 11 huge pages of 1 GB per card, the most that the account may lock. The CPU list for the server threads is my choice, because the list of the platform service is not readable for the account.</li>
<li><b>Order of the arms.</b> It was drawn at random for every cell of every pass, at both levels.</li>
<li><b>The nightly machine and the CI machines were not used.</b> The nightly packages came from the package server, through delphi-3b35.</li>
<li><b>The fix test of the plan (section 5.4 step 5) ran in another form.</b> No tron source was changed. The stack position test changes the position of the stack frames with a glibc setting, and it has a counted part by the decision rule.</li>
<li><b>Not run:</b> the run at several prompt lengths (step 6), and everything of section 5.5 (the nightly machine).</li>
</ul>""" % num


def sec_path(D, G, step4):
    """The four steps of the work as a row of cards. step4: (title, result line, pill class, pill text)."""
    a11 = load(D, "andoria-11", "analysis-L3-look1.json")
    ea = load(D, "andoria-07", "analysis-L2-ea-look1.json") if exists(D, "andoria-07", "analysis-L2-ea-look1.json") else None
    l2name = "analysis-L2-look2.json" if exists(D, "andoria-11", "analysis-L2-look2.json") else "analysis-L2-look1.json"
    l2 = load(D, "andoria-11", l2name) if exists(D, "andoria-11", l2name) else None
    cards = []
    g = a11["cells"]["G"]["pairs"]["x_y"]
    cards.append(("Step 1", "Our own builds with runtron", "Build y against build x, Muse Glimmer: %s on andoria-11. No loss on either machine." % G.pct(g["mean"]),
                  "ok", "not reproduced"))
    if l2 and ea:
        g11, l11 = l2["cells"]["G"]["pairs"]["x_y"], l2["cells"]["L"]["pairs"]["x_y"]
        g07 = ea["cells"]["G"]["pairs"]["x_y"]
        cards.append(("Step 2", "The nightly files, started by hand",
                      "Nov 26 file against Nov 25 file. Muse Glimmer: %s on andoria-07 (\"%s\") and %s on andoria-11 (\"%s\"). llama-3.1-8b with 32 users: %s on andoria-11 (\"%s\")." % (
                          G.pct(g07["mean"]), g07["verdict"], G.pct(g11["mean"]), g11["verdict"], G.pct(l11["mean"]), l11["verdict"]),
                      "bad", "loss reproduced"))
    elif ea:
        r = ea["cells"]["G"]["pairs"]["x_y"]
        cards.append(("Step 2", "The nightly files, started by hand", "Nov 26 file against Nov 25 file, Muse Glimmer: %s on andoria-07." % G.pct(r["mean"]),
                      "bad" if r["verdict"] == "loss" else "open", "loss reproduced" if r["verdict"] == "loss" else r["verdict"]))
    if ea:
        r = ea["cells"]["G"]["pairs"]["X_Y"]
        y = ea["cells"]["G"]["pairs"]["y_Y"]
        cards.append(("Step 3", "Nightly files next to our own builds", "Our build of commit y against our build of commit x: %s. Our build is %s faster than the nightly file of the same commit." % (
            G.pct(r["mean"]), G.pct(y["mean"]).replace("+", "")), "ok", "only the nightly file is slow"))
    if step4:
        cards.append(("Step 4",) + tuple(step4))
    html = ['<div class="flow">']
    for k, t, r, cls, pill in cards:
        html.append('<div class="step"><div class="k">%s</div><div class="t">%s</div><div class="r">%s</div><div class="v"><span class="pill %s">%s</span></div></div>' % (
            k, G.E(t), r, cls, G.E(pill)))
    html.append("</div>")
    return "\n".join(html)


TLS_BYTES = {"x": 17856, "y": 19968, "X": 14464, "Y": 16512}
FRAME_BYTES = {"x": 9408, "y": 13824, "X": 9408, "Y": 13824}
FILE_NAMES = {"x": "Nightly file of Nov 25 (commit 73ab1891)", "y": "Nightly file of Nov 26 (commit d78690db)",
              "X": "Our build of commit 73ab1891", "Y": "Our build of commit d78690db"}


def sec_cause(C, D, G, num, host="andoria-07"):
    """The cause: the position of the stack frames of the worker threads (stack position test, scan, samples)."""
    f = D.RES / host / "l2" / "logs" / "tls-test-G.json"
    if not f.exists():
        return ""
    rows = json.loads(f.read_text())
    def run(arm, spare, nth=0):
        v = [r for r in rows if r["arm"] == arm and r["spare"] == spare and r.get("sw")]
        return v[nth] if len(v) > nth else None
    def pos(r):
        return r["sp"][0]["mod4096"] if r.get("sp") else None
    base = {a: run(a, 512) for a in "xyXY"}
    y_moved, Y_moved, y_ctl = run("y", 1152), run("Y", 3968), run("y", 4608)
    if not (all(base.values()) and y_moved and Y_moved and y_ctl):
        return ""
    P_slow, P_fast = pos(base["y"]), pos(base["Y"])
    def pt(r, series):
        return {"value": r["sw"], "series": series, "text": "%.1f us" % r["sw"],
                "tip": "stack pointer modulo 4096 = %s, %.1f us per layer, %.2f TPS" % (pos(r), r["sw"], r["rate"] or 0)}
    chart = C.pairdots([
        {"label": FILE_NAMES["y"], "sub": "the slow nightly file", "points": [pt(y_moved, 0), pt(base["y"], 1)]},
        {"label": FILE_NAMES["Y"], "sub": "same source, our build", "points": [pt(base["Y"], 0), pt(Y_moved, 1)]},
        {"label": "Nightly file of Nov 26, moved by one whole page", "sub": "control: same position inside the page", "points": [pt(y_ctl, 1)]}],
        224, 236, 2, "time of one software-attention layer, microseconds (the axis does not start at 0)",
        "Layer time of two files of one commit at two stack positions")
    trow = "".join("<tr><td>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%.1f</td><td class=n>%.2f</td></tr>" % (
        FILE_NAMES[a] + (" (also Nov 27 and Nov 28)" if a == "y" else ""), "{:,}".format(TLS_BYTES[a]), "{:,}".format(FRAME_BYTES[a]), pos(base[a]),
        base[a]["sw"], base[a]["rate"]) for a in "xyXY")
    xm = [r for r in rows if r["arm"] in "xX" and r["spare"] not in (512, 4608) and r.get("sw")]
    xctl = run("x", 4608)
    extra = sorted([r for r in rows if r["arm"] == "y" and r.get("sw")], key=lambda r: pos(r) or 0)
    erow = "".join("<tr><td>%s</td><td class=n>%d</td><td class=n>%s</td><td class=n>%.1f</td><td class=n>%.1f</td><td class=n>%s</td></tr>" % (
        FILE_NAMES[r["arm"]], r["spare"], pos(r), r["sw"], r["hw"], ("%.2f" % r["rate"]) if r.get("rate") else "-")
        for r in sorted([q for q in rows if q.get("sw")], key=lambda q: (q["arm"].lower() != "y", q["arm"], pos(q) or 0)))
    out = ["""<h2>%d. The cause: where the stack frames of the worker threads lie</h2>
<ul>
<li><b>The attention kernel works in its stack frame.</b> The kernel is the function that computes software attention for one page of K and V. Its stack frame holds two arrays of 4,096 bytes each: the scores of the page, and a copy of the 16 query vectors of one KV head __REF_FRAME__.</li>
<li><b>Its speed depends on where that frame lies inside a memory page of 4,096 bytes.</b> The test below shows it.</li>
<li><b>The file sets the position.</b> The C library (glibc) puts the thread-local storage block (TLS) of the program at the top of every thread stack. A larger block moves every stack frame of the thread down by the same number of bytes.</li>
<li><b>PR 5022 moved the frames.</b> It made the TLS block about 2,000 bytes larger (2,048 in our builds, 2,112 in the nightly files) and the frame of the kernel 4,416 bytes larger. Our builds of the commit before PR 5022 and of PR 5022 itself show both steps.</li>
<li><b>One source, two positions.</b> The nightly files hold all models, so their TLS block is larger than the block of our builds. The same source therefore gives another position in the nightly file than in our build.</li>
</ul>
<div class="card scroll"><table>
<tr><th>File</th><th>TLS block (bytes)</th><th>Stack frame of the kernel (bytes)</th><th>Stack pointer in the kernel, modulo 4096 (measured)</th><th>One software-attention layer (us)</th><th>Decode rate (TPS)</th></tr>
%s
</table></div>
<h3>The proof: swap the positions, and the speeds swap</h3>
<ul>
<li><b>Method.</b> glibc has a setting that adds spare bytes to the TLS block of a program (<code>GLIBC_TUNABLES=glibc.rtld.optional_static_tls</code>, default 512 bytes). It is an environment variable. No file changes. More spare bytes move the stack frames of all threads down.</li>
<li>Every run of this test has tron's attention timers on. A profiler sample of the stack pointer proves the position: the measured value matches the computed one in all 14 runs.</li>
</ul>
<div class="card"><div class="legend"><span><span class="sw"></span>stack pointer in the kernel at %d (the position of our build)</span>
<span><span class="sw" style="background:#c2570c"></span>stack pointer at %d (the position of the nightly file)</span></div>
<div class="scroll">%s</div>
<p class="take">At the position of the nightly file, our build needs %.1f us per layer, as the nightly file does (%.1f us). At the position of our build, the nightly file needs %.1f us, as our build does (%.1f us).</p></div>
<ul>
<li><b>The decode rate follows.</b> The slow position gives %.1f TPS and %.1f TPS. The fast position gives %.1f TPS and %.1f TPS.</li>
<li><b>The setting alone changes nothing.</b> With 4,096 more spare bytes the frames lie one whole page lower, at the same place inside the page. The nightly file stays slow: %.1f us per layer.</li>
<li><b>The older commit reacts too.</b> At another position (stack pointer %s) the nightly file of Nov 25 needs %s us per layer and our build of the same commit %s us. At their own positions both need %.1f us __REF_TLS__.</li>
<li>The layers with attention on the FPGA cards take %.1f us to %.1f us in all runs of this test.</li>
<li>These pilot runs carry the stack pointer sampling. It adds est. 3 us per layer to all of them: the fast files show 225.5 us to 227.0 us here and 222.6 us to 223.5 us without the sampling.</li>
</ul>""" % (num, trow, P_fast, P_slow, chart, Y_moved["sw"], base["y"]["sw"], y_moved["sw"], base["Y"]["sw"],
            base["y"]["rate"], Y_moved["rate"], y_moved["rate"], base["Y"]["rate"], y_ctl["sw"],
            pos(xm[0]) if xm else "-", " and ".join("%.1f" % r["sw"] for r in xm if r["arm"] == "x") or "-",
            " and ".join("%.1f" % r["sw"] for r in xm if r["arm"] == "X") or "-", base["x"]["sw"],
            min(r["hw"] for r in rows if r.get("hw")), max(r["hw"] for r in rows if r.get("hw")))]
    # the counted test by the decision rule: x, y, and t = the file of y at the fast position
    if exists(D, host, "analysis-L2-fix.json"):
        fa = load(D, host, "analysis-L2-fix.json")
        fp = fa["cells"]["G"]["pairs"]
        if all(k in fp and "lo" in fp[k] for k in ("x_y", "y_t", "x_t")):
            flabels = {"x_y": "Nov 26 file against Nov 25 file, both as shipped", "y_t": "Nov 26 file at the fast position against the same file as shipped",
                       "x_t": "Nov 26 file at the fast position against Nov 25 file"}
            fsubs = {"x_y": "the nightly loss again", "y_t": "one file, two stack positions", "x_t": "is anything left of the loss?"}
            frows = [{"head": "Cell G: Muse Glimmer, 2 engines of 4 cards, 8 users in total, prompt 1024"}]
            frows += D.forest_rows(fa, "G", ["x_y", "y_t", "x_t"], flabels, fsubs, plain=("y_t",))
            import math
            flo = math.floor((min(r["lo"] for r in frows if "lo" in r) - 0.3) * 2) / 2
            fhi = math.ceil((max(r["hi"] for r in frows if "hi" in r) + 0.3) * 2) / 2
            fchart = C.forest(frows, flo, fhi, 0.5, "Paired differences of the counted stack position test, " + host, left=430, width=1030)
            ld = fa["cells"]["G"]
            out.append("""<h3>The counted test: at a fast position the nightly file gets its rate back</h3>
<ul>
<li>This is a counted comparison by the decision rule of the plan, without any measurement tool: 4 passes of 4 rounds, the read-out of the nightly test. Three arms: the nightly file of Nov 25, the nightly file of Nov 26, and the nightly file of Nov 26 started with 1,152 spare TLS bytes (the position of our build).</li>
</ul>
<div class="card">%s<div class="scroll">%s</div>
<p class="take">As shipped, the Nov 26 file loses %s against the Nov 25 file. At the fast position the same file gains %s, and its difference to the Nov 25 file is %s (interval %s).</p></div>
<ul>
<li>Verdicts of the decision rule: Nov 26 against Nov 25 as shipped "%s". Nov 26 at the fast position against Nov 25 "%s".</li>
<li>Rates (mean of 4 passes): Nov 25 file %.2f TPS, Nov 26 file %.2f TPS, Nov 26 file at the fast position %.2f TPS.</li>
<li><b>A small difference remains.</b> Its interval excludes 0. Two things can cause it, and this test cannot split them: the tested position is not the fastest of the scan, and the two files hold the code of two commits. Insufficient data. The measurement that would resolve it: the same test at the fastest position of the scan.</li>
</ul>
<details><summary>Exact numbers of the counted test</summary><div class="scroll">%s</div><div class="scroll">%s</div></details>""" % (
                LEGEND, fchart, G.pct(fp["x_y"]["mean"]).replace("\u2212", ""), G.pct(fp["y_t"]["mean"]).replace("+", ""), G.pct(fp["x_t"]["mean"]), G.interval(fp["x_t"]),
                fp["x_y"]["verdict"], fp["x_t"]["verdict"],
                statistics.fmean(ld["rates"]["x"].values()), statistics.fmean(ld["rates"]["y"].values()), statistics.fmean(ld["rates"]["t"].values()),
                G.pair_table(fa, ["G"], ["x_y", "y_t", "x_t"], {"G": "G at level L2"}),
                G.rate_table(fa, ["G"], {"G": "G at level L2"}, {"x": "nightly file of Nov 25", "y": "nightly file of Nov 26", "t": "nightly file of Nov 26, 1,152 spare TLS bytes"})))
    # the same test on the second machine, with both models (placed after the scan and the samples)
    second_html = ""
    h2 = "andoria-11"
    second = {c: D.RES / h2 / "l2" / "logs" / ("tls-test-%s.json" % c) for c in ("G", "L")}
    if all(f.exists() for f in second.values()):
        cellname = {"G": "Muse Glimmer (cell G)", "L": "llama-3.1-8b, 32 users (cell L)"}
        srows, sents = [], []
        for c in ("G", "L"):
            rr = [r for r in json.loads(second[c].read_text()) if r.get("sw")]
            bypos = {}
            for r in sorted(rr, key=lambda r: (r["arm"] != "y", r["spare"])):
                sp = r["sp"][0]["mod4096"] if r.get("sp") else None
                srows.append("<tr><td>%s</td><td>%s</td><td class=n>%d</td><td class=n>%s</td><td class=n>%.1f</td><td class=n>%s</td></tr>" % (
                    cellname[c], FILE_NAMES[r["arm"]], r["spare"], sp if sp is not None else "-", r["sw"], ("%.2f" % r["rate"]) if r.get("rate") else "-"))
                bypos.setdefault(sp, []).append((r["arm"], r["sw"]))
            groups = sorted(((k, v) for k, v in bypos.items() if k is not None and len(set(a for a, _ in v)) == 2), key=lambda kv: statistics.fmean(x for _, x in kv[1]))
            if len(groups) >= 2:
                fastg, slowg = groups[0], groups[-1]
                rng = lambda v: "%.1f us to %.1f us" % (min(x for _, x in v), max(x for _, x in v))  # noqa: E731
                sents.append("<li><b>%s.</b> At stack pointer %d the two files need %s per layer (%d runs). At stack pointer %d they need %s (%d runs).</li>" % (
                    cellname[c], fastg[0], rng(fastg[1]), len(fastg[1]), slowg[0], rng(slowg[1]), len(slowg[1])))
        lscan = ""
        fl = D.RES / h2 / "l2" / "logs" / "tls-scan-L.json"
        if fl.exists():
            lr = [r for r in json.loads(fl.read_text()) if r.get("sw")]
            xs = [r["sw"] for r in lr if r["arm"] == "x"]
            ys = sorted(((2304 - (r["spare"] - 512)) % 4096, r["sw"]) for r in lr if r["arm"] == "y")
            if xs and len(ys) >= 4:
                best = min(ys, key=lambda q: q[1])
                worst = max(ys, key=lambda q: q[1])
                lrows = "".join("<tr><td>Nightly file of Nov 26</td><td class=n>%d</td><td class=n>%.1f</td><td class=n>%s</td></tr>" % (
                    pos_, v, ("%+.1f %%" % (100 * (v / statistics.fmean(xs) - 1))).replace("-", "&minus;")) for pos_, v in ys)
                lrows += "".join("<tr><td>Nightly file of Nov 25, as shipped (run %d)</td><td class=n>-</td><td class=n>%.1f</td><td class=n>reference</td></tr>" % (i + 1, v) for i, v in enumerate(xs))
                xm = statistics.fmean(xs)
                shipped = dict(ys).get(2304, float("nan"))
                lscan = """<h3>A short scan of the llama-3.1-8b kernel: the position matters, but it does not explain the loss of this cell</h3>
<ul>
<li>The question: is there a position at which the Nov 26 file is as fast as the Nov 25 file in the llama-3.1-8b cell? Eight positions of the Nov 26 file, 512 bytes apart, ran as pilot runs with tron's attention timers (1 round each), with the Nov 25 file as shipped before and after.</li>
<li><b>The position matters here too.</b> The Nov 26 file needs %.1f us per layer at its fastest tested position (stack pointer %d) and %.1f us at its slowest (%d). That is a range of %.1f %%.</li>
<li><b>No tested position reaches the Nov 25 file.</b> The Nov 25 file needs %s us. As shipped (stack pointer 2304) the Nov 26 file needs %.1f us, which is %.1f %% more, and that is already one of its two fastest tested positions.</li>
<li><b>So the loss of 1.1 %% in this cell is not explained.</b> Insufficient data. Two readings fit: a faster position lies between the tested ones, or the code of the llama-3.1-8b kernel of commit d78690db is about 1 %% slower at every position. The measurement that would resolve it: a scan of all 64 positions for both files in this cell, with counted passes at the fastest position of each.</li>
<li>These are single pilot runs, not counted passes.</li>
</ul>
<div class="card scroll"><table>
<tr><th>File</th><th>Stack pointer in the kernel, modulo 4096</th><th>One layer (us)</th><th>Against the mean of the Nov 25 file</th></tr>
%s
</table></div>""" % (best[1], best[0], worst[1], worst[0], 100 * (worst[1] / best[1] - 1), " and ".join("%.1f" % v for v in xs), shipped, 100 * (shipped / xm - 1), lrows)
        if srows:
            second_html = ("""<h3>The second machine and the second model</h3>
<ul>
<li>The same test ran on %s in both cells: the nightly file of Nov 26 and our build of the same commit, each at its own position and at the position of the other. The llama-3.1-8b kernel has another stack frame (10,752 bytes), so its positions differ from those of the Muse Glimmer kernel. All layers of llama-3.1-8b on two cards use software attention.</li>
%s
<li><b>In the llama-3.1-8b cell the roles are the other way round.</b> There our build has the slow position, and the nightly file the faster one. Each file takes the speed of the position that it is moved to, in both cells.</li>
<li><b>What this test does not show.</b> It does not show that the loss of 1.1 %% of the nightly file in the llama-3.1-8b cell is a position effect. For that, the Nov 26 file must be as fast as the Nov 25 file at some position.%s</li>
</ul>
<div class="card scroll"><table>
<tr><th>Cell</th><th>File</th><th>Spare TLS bytes</th><th>Stack pointer in the kernel, modulo 4096</th><th>One software-attention layer (us)</th><th>Decode rate, second round (TPS)</th></tr>
%s
</table></div>
%s""" % (h2, "".join(sents), " The short scan below looks for such a position and does not find one." if lscan else " Insufficient data. The measurement that would resolve it: a scan of the positions of the llama-3.1-8b kernel.", "".join(srows), lscan))
    # the position scan
    fs = D.RES / host / "l2" / "logs" / "tls-scan-G.json"
    if fs.exists():
        scan = [r for r in json.loads(fs.read_text()) if r.get("sw")]
        pts = [{"x": (3136 - (r["spare"] - 512)) % 4096, "y": r["sw"], "tip": "stack pointer modulo 4096 = %d: %.1f us per layer" % ((3136 - (r["spare"] - 512)) % 4096, r["sw"])} for r in scan]
        if len(pts) >= 8:
            lo, hi = min(q["y"] for q in pts), max(q["y"] for q in pts)
            import math
            ymin, ymax = 2 * math.floor(lo / 2), 2 * math.ceil(hi / 2)
            cv = C.curve(pts, [{"x": P_slow, "text": "nightly file of Nov 26: %d" % P_slow, "series": 1, "side": "left"},
                               {"x": P_fast, "text": "our build of the same commit: %d" % P_fast, "series": 0, "side": "left", "row": 1}],
                         0, 4096, 512, ymin, ymax, 2, "stack pointer inside the attention kernel, modulo 4096 bytes",
                         "time of one software-attention layer, us (the axis does not start at 0)", "Layer time of the nightly file of Nov 26 at %d stack positions" % len(pts))
            slow = sorted(pts, key=lambda q: -q["y"])
            n_slow = sum(1 for q in pts if q["y"] > lo + 0.5 * (hi - lo))
            med = statistics.median(q["y"] for q in pts)
            zone = sorted(q["x"] for q in pts if q["y"] > lo + 0.5 * (hi - lo))
            out.append("""<h3>The scan for Muse Glimmer: one slow zone inside the page</h3>
<div class="card"><div class="scroll">%s</div>
<p class="take">The layer time of the nightly file of Nov 26 runs from %.1f us to %.1f us over the positions. The slowest position is %d. The file has position %d when it starts without the setting.</p></div>
<ul>
<li>One dot is one pilot run of the nightly file of Nov 26 with tron's attention timers, 1 round, no profiler. The positions are 128 bytes apart and ran in random order __REF_SCAN__.</li>
<li><b>Most positions are fast.</b> The median over the %d positions is %.1f us. %d positions are in the upper half of the range, and they lie together: stack pointer %d to %d. So a build has a chance of about %d in %d to land in the slow zone by accident.</li>
<li><b>Where the zone is.</b> In the slow zone the two arrays of the kernel start 0 to 640 bytes after a page boundary. Arrays that start 768 bytes or more after a boundary are fast.</li>
<li>The curve belongs to the code of commit d78690db. Another frame layout (another commit) has another curve.</li>
</ul>""" % (cv, lo, hi, slow[0]["x"], P_slow, len(pts), med, n_slow, zone[0], zone[-1], n_slow, len(pts)))
    # what the processor does differently
    L = D.RES / host / "l2" / "logs"
    key = "loop 1: Q times K (dot products) | huge pages (K, V, activations)"
    msrc = [("perfmem-G-p84-y-slow.json", "y", FILE_NAMES["y"], "slow (%d)" % P_slow), ("perfmem-G-p81-yY.json", "y", FILE_NAMES["y"], "slow (%d), second run" % P_slow),
            ("perfmem-G-p83-Y-slow.json", "Y", FILE_NAMES["Y"], "slow (%d)" % P_slow), ("perfmem-G-p82-y-fast.json", "y", FILE_NAMES["y"], "fast (%d)" % P_fast),
            ("perfmem-G-p81-yY.json", "Y", FILE_NAMES["Y"], "fast (%d)" % P_fast)]
    mrows, slow_miss, fast_miss = [], [], []
    for fname, arm, label, where in msrc:
        if not (L / fname).exists():
            continue
        c = json.loads((L / fname).read_text())[arm]["cells"].get(key)
        if not c:
            continue
        miss = 100.0 * (1 - c.get("lvl L1 hit", 0) / c["loads"])
        (slow_miss if where.startswith("slow") else fast_miss).append(miss)
        mrows.append("<tr><td>%s</td><td>%s</td><td class=n>%.1f %%</td><td class=n>%d</td><td class=n>%.1f %%</td><td class=n>%s</td></tr>" % (
            label, where, miss, c.get("hitm", 0), 100.0 * c.get("slow loads (30 cycles or more)", 0) / c["loads"], "{:,}".format(c["loads"])))
    if slow_miss and fast_miss:
        out.append("""<h3>What the processor does differently at the slow position</h3>
<ul>
<li>A sampling of the memory reads of the pool workers (AMD instruction-based sampling, 8 s per run) looked at both files at both positions. The table gives the reads of K rows in the dot-product loop of the kernel.</li>
</ul>
<div class="card scroll"><table>
<tr><th>File</th><th>Stack position</th><th>K-row reads that miss the first-level cache</th><th>K-row reads served by the cache of another core (samples)</th><th>K-row reads that wait 30 CPU cycles or more</th><th>Sampled K-row reads</th></tr>
%s
</table></div>
<ul>
<li><b>The misses follow the position, not the file.</b> At the slow position %.1f %% to %.1f %% of the K-row reads miss the first-level cache. At the fast position it is %.1f %% to %.1f %%.</li>
<li>The reads of the two stack arrays hit the first-level cache in 99.9 %% of the samples at both positions.</li>
<li><span class="hyp">Hypothesis</span> The processor loads K rows into the first-level cache ahead of use (hardware prefetch), and this works less well when the stack arrays of the kernel start just after a page boundary. The measurement that would confirm or reject it: counters of the prefetch events, or a run with the prefetchers switched off. Both need root on the machine __REF_MEM__.</li>
</ul>""" % ("".join(mrows), min(slow_miss), max(slow_miss), min(fast_miss), max(fast_miss)))
    if second_html:
        out.append(second_html)
    out.append("""<h3>What follows from it</h3>
<ul>
<li><b>For Muse Glimmer, no commit of the six is slow by its logic.</b> PR 5022 changed two sizes, and the nightly build landed at a slow position. Our own build of the same source landed at a fast one.</li>
<li><b>For llama-3.1-8b the question is open.</b> The position effect exists there, but the nightly file sits near its best tested position and is still about 1 % slower than the file of Nov 25.</li>
<li><b>The nightly series can jump again.</b> Any commit that changes the size of the TLS block or the frame of the kernel moves the position. For this kernel the positions differ by up to 3.5 % in the time of a software-attention layer (229.2 us against 221.4 us in the scan).</li>
<li><b>A/B tests of our own builds have the same risk.</b> Two builds that differ in the TLS size compare two positions as well as two sources.</li>
<li><b>A build can be checked without a run.</b> On the two test machines the stack pointer in the kernel, modulo 4096, is 64 minus the TLS block size (rounded up to 64 bytes) minus the frame size of the kernel, modulo 4096. The 14 runs of the test match this rule. <code>readelf -lW</code> gives the TLS size, and the first instructions of the kernel give the frame size.</li>
<li><b>The CI machine was not measured.</b> The same files lose 1.6 % to 1.9 % there and 2.9 % to 3.4 % here in the Muse Glimmer series. Insufficient data to say why the sizes differ. The measurement that would resolve it: one profiler sample of the stack pointer on andoria-b1a3, and tron's attention timers there.</li>
<li><b>Fix options, for your decision.</b> (1) Give the two arrays a fixed place inside the page, so that the TLS size no longer moves them: keep them in per-worker memory at a fixed offset, or align the frame to 4,096 bytes and add a fixed offset. The scan shows the fast places. A start right at a page boundary lies in the slow zone, so plain page alignment is not enough. (2) As a stopgap, start the server with the glibc setting. It must be chosen again for every build, so it is fragile.</li>
<li>I changed no tron source and opened no PR.</li>
</ul>""")
    out.append('<details><summary>All runs of the stack position test</summary><div class="scroll"><table>'
               '<tr><th>File</th><th>Spare TLS bytes</th><th>Stack pointer in the kernel, modulo 4096</th><th>Software-attention layer (us)</th>'
               '<th>Layer with attention on the cards (us)</th><th>Decode rate, second round (TPS)</th></tr>%s</table></div></details>' % erow)
    return "\n".join(out)


def sec_layers(C, D, G, host="andoria-07", passes=("57", "58")):
    """tron's own attention timers and the layer timeline from the traces: which layers lose the time, and which
    step inside them. Returns HTML, or an empty string when the files are not there yet."""
    a = D.attn_timers(host, list(passes))
    if not all(k in a for k in "xyXY"):
        return ""
    mean = lambda arm, key: statistics.fmean(r[key] for r in a[arm])  # noqa: E731
    nsw, nhw = a["x"][0]["sw_layers"], a["x"][0]["hw_layers"]
    names = {"x": ("nightly file of Nov 25 (fast)", "commit 73ab1891"), "y": ("nightly file of Nov 26 (slow)", "commit d78690db"),
             "X": ("our build of commit 73ab1891", ""), "Y": ("our build of commit d78690db", "same source as the slow file")}
    def rows(key, n):
        return [{"label": names[k][0], "sub": names[k][1], "values": [r[key] / n for r in a[k]], "passes": ["engine %d" % (i + 1) for i in range(len(a[k]))],
                 "unit": "us"} for k in "xyXY"]
    sw_all = [r["sw_period"] / nsw for k in "xyXY" for r in a[k]]
    hw_all = [r["hw_period"] / nhw for k in "xyXY" for r in a[k]]
    lo = 5 * int(min(sw_all + hw_all) // 5)
    hi = 5 * (int(max(sw_all + hw_all) // 5) + 1)
    dots = C.ratedots([{"head": "One layer with software attention (%d of the 52 layers)" % nsw}] + rows("sw_period", nsw) +
                      [{"head": "One layer with attention on the FPGA cards (13 of the 52 layers)"}] + rows("hw_period", nhw),
                      lo, hi, 5, "time of one layer, microseconds, from tron's own timers (the axis does not start at 0)",
                      "Time of one model layer by kind of attention, four binaries, " + host, fmt="%.1f")
    swx, swy, hwx, hwy = mean("x", "sw_period") / nsw, mean("y", "sw_period") / nsw, mean("x", "hw_period") / nhw, mean("y", "hw_period") / nhw
    trow = lambda label, key, scale=1.0, fmt="%.0f": "<tr><td>%s</td>%s</tr>" % (label, "".join("<td class=n>%s</td>" % (fmt % (mean(k, key) * scale)) for k in "xyXY"))  # noqa: E731
    table = "".join([
        trow("Decode step (all 52 layers), microseconds", "T1", 1.0, "%.0f"),
        "<tr><td>One layer with software attention, microseconds</td>%s</tr>" % "".join("<td class=n>%.1f</td>" % (mean(k, "sw_period") / nsw) for k in "xyXY"),
        "<tr><td>One layer with attention on the cards, microseconds</td>%s</tr>" % "".join("<td class=n>%.1f</td>" % (mean(k, "hw_period") / nhw) for k in "xyXY"),
        trow("Compute time of all pool workers per decode step, milliseconds", "compute", 1e-3, "%.1f"),
        trow("Join wait of all pool workers per decode step, milliseconds", "wait", 1e-3, "%.1f")])
    rates = {}
    for k in "xyXY":
        v = []
        for p in passes:
            f = D.RES / host / "l2" / ("G__%s__p%s.json" % (k, p))
            if f.exists():
                v += [q["tps_all_tokens"] for q in json.loads(f.read_text())["requests"] if q["round"] == 1]
        rates[k] = statistics.fmean(v) if v else float("nan")
    out = ["""<h3>The loss sits in the layers that compute attention in software</h3>
<ul>
<li>tron has its own attention timers (switch <code>TRON_ATTN_STATS=1</code>). They need no profiler and no tracer. With the timers on, the four binaries kept their order: %.1f, %.1f, %.1f and %.1f TPS in the second round (Nov 25 file, Nov 26 file, our build of 73ab1891, our build of d78690db).</li>
<li>Muse Glimmer has 52 layers. In 39 layers the pool workers of the CPU compute the attention (software attention). In 13 layers the FPGA cards compute it, and the workers have next to no work.</li>
</ul>
<div class="card">%s<div class="scroll">%s</div>
<p class="take">A layer with software attention takes %.1f us in the slow file and %.1f us in the fast file. A layer with attention on the cards takes %.1f us and %.1f us.</p></div>
<ul>
<li><b>The software-attention layers hold the whole loss.</b> 39 layers times %.1f us is %.0f us. The decode step of the slow file is %.0f us longer (%.0f us against %.0f us, +%.1f %%).</li>
<li><b>The workers compute for the same time and wait longer.</b> All pool workers together compute for %.1f ms per decode step in the fast file and %.1f ms in the slow file. They wait in the join for %.1f ms and %.1f ms.</li>
<li>Every dot is one engine: 2 pilot runs per binary with 2 engines each, about 3,100 decode steps per engine __REF_ATTN__.</li>
</ul>
<div class="card scroll"><table>
<tr><th>tron's own timers, mean of 4 engines</th><th>Nightly Nov 25 (fast)</th><th>Nightly Nov 26 (slow)</th><th>Our build of 73ab1891</th><th>Our build of d78690db</th></tr>
%s
</table></div>""" % (rates["x"], rates["y"], rates["X"], rates["Y"], DOTLEGEND.replace("the rate of one pass", "one engine").replace("mean of the arm", "mean of the binary"), dots,
                     swy, swx, hwy, hwx, swy - swx, 39 * (swy - swx), mean("y", "T1") - mean("x", "T1"), mean("y", "T1"), mean("x", "T1"),
                     100 * (mean("y", "T1") / mean("x", "T1") - 1), mean("x", "compute") / 1e3, mean("y", "compute") / 1e3, mean("x", "wait") / 1e3, mean("y", "wait") / 1e3, table)]
    # the timeline of one software-attention layer from the traces
    t = D.trace_steps(host, "timeline")
    if all(k in t for k in "xyXY"):
        def lane_set(arm, slow):
            s = {k: v["mean"] for k, v in t[arm].items()}
            ref = {k: v["mean"] for k, v in t["x"].items()}
            tip = lambda what, a0, a1: "%s: %.1f us to %.1f us after the Q matrix job was sent" % (what, a0, a1)  # noqa: E731
            last_end = s["last_ready_end"]
            lanes = [
                {"label": "FPGA cards", "sub": "matrix job for Q", "bars": [{"t0": 0, "t1": s["q_rope_start"], "kind": "work", "tip": tip("Q matrix job on 4 cards", 0, s["q_rope_start"])}]},
                {"label": "4 helper workers", "sub": "rotate Q (RoPE)", "bars": [{"t0": s["q_rope_start"], "t1": s["q_rope_end"], "kind": "work", "tip": tip("Q rotation", s["q_rope_start"], s["q_rope_end"])}]},
                {"label": "Forward thread", "sub": "saves the new K and V", "bars": [{"t0": s["save_k_start"], "t1": s["save_v_end"], "kind": "work", "tip": tip("Save K and Save V", s["save_k_start"], s["save_v_end"])}]},
                {"label": "A typical pool worker (1 of 64)", "sub": "ready section, then waits for the slowest",
                 "bars": [{"t0": s["median_ready_start"], "t1": s["median_ready_end"], "kind": "work", "tip": tip("ready section of the median worker", s["median_ready_start"], s["median_ready_end"])},
                          {"t0": s["median_ready_end"], "t1": last_end, "kind": "wait", "tip": tip("the median worker waits", s["median_ready_end"], last_end)}]},
                {"label": "Slowest ready section of the layer", "sub": "another worker in every layer",
                 "bars": ([{"t0": s["last_ready_start"], "t1": ref["last_ready_end"], "kind": "work", "tip": tip("slowest ready section", s["last_ready_start"], last_end)},
                           {"t0": ref["last_ready_end"], "t1": last_end, "kind": "crit", "tip": "ends %.1f us later than in the fast file" % (last_end - ref["last_ready_end"]),
                            "text": "ends at %.1f us: +%.1f us" % (last_end, last_end - ref["last_ready_end"])}] if slow else
                          [{"t0": s["last_ready_start"], "t1": last_end, "kind": "work", "tip": tip("slowest ready section", s["last_ready_start"], last_end), "text": "ends at %.1f us" % last_end}])},
                {"label": "4 workers with pending sections", "sub": "they need the new K and V",
                 "bars": [{"t0": s["first_pending_start"], "t1": s["last_pending_end"], "kind": "work", "tip": tip("pending sections", s["first_pending_start"], s["last_pending_end"]),
                           "text": "ends at %.1f us" % s["last_pending_end"]}]},
                {"label": "8 workers fold the results (join)", "sub": "starts when a head has all its sections",
                 "bars": ([{"t0": s["first_join_start"], "t1": ref["last_join_end"], "kind": "work", "tip": tip("join", s["first_join_start"], s["last_join_end"])},
                           {"t0": ref["last_join_end"], "t1": s["last_join_end"], "kind": "crit", "tip": "ends %.1f us later than in the fast file" % (s["last_join_end"] - ref["last_join_end"]),
                            "text": "ends at %.1f us: +%.1f us" % (s["last_join_end"], s["last_join_end"] - ref["last_join_end"])}] if slow else
                          [{"t0": s["first_join_start"], "t1": s["last_join_end"], "kind": "work", "tip": tip("join", s["first_join_start"], s["last_join_end"]), "text": "ends at %.1f us" % s["last_join_end"]}])},
                {"label": "Next matrix job (o_proj)", "sub": "waits for the attention output",
                 "bars": [{"t0": s["o_job_wait_start"], "t1": s["o_job_sent"], "kind": "wait", "tip": tip("the o_proj job waits for its input", s["o_job_wait_start"], s["o_job_sent"]),
                           "text": ("sent at %.1f us: +%.1f us" % (s["o_job_sent"], s["o_job_sent"] - ref["o_job_sent"])) if slow else "sent at %.1f us" % s["o_job_sent"]}]},
            ]
            return lanes
        chart = C.lanes([{"title": "Fast file: nightly of Nov 25 (commit 73ab1891)", "lanes": lane_set("x", False)},
                         {"title": "Slow file: nightly of Nov 26 (commit d78690db)", "lanes": lane_set("y", True)}],
                        0, 110, 10, "microseconds after the Q matrix job of the layer was sent to the cards (wall clock, to scale)",
                        "Wall-clock lanes of one software-attention layer, fast file against slow file")
        tx, ty, tX, tY = ({k: v["mean"] for k, v in t[arm].items()} for arm in "xyXY")
        steps = [("K and V matrix jobs sent", "v_job_sent"), ("Q rotation starts", "q_rope_start"), ("Q rotation ends", "q_rope_end"),
                 ("Ready sections start (median worker)", "median_ready_start"), ("Save K starts", "save_k_start"), ("Save V ends", "save_v_end"),
                 ("First pending section starts", "first_pending_start"), ("Ready section of the median worker ends", "median_ready_end"),
                 ("Last pending section ends", "last_pending_end"), ("Slowest ready section ends", "last_ready_end"),
                 ("Join starts (first head)", "first_join_start"), ("Join ends (last head)", "last_join_end"), ("o_proj matrix job sent", "o_job_sent"),
                 ("Q matrix job of the next layer sent", "next_q_job_sent"), ("Length of the mean ready section", "ready_mean"),
                 ("Length of the longest ready section", "ready_longest")]
        srows = "".join("<tr><td>%s</td>%s<td class=n>%s</td></tr>" % (
            label, "".join("<td class=n>%.1f</td>" % d[key] for d in (tx, ty, tX, tY)), ("%+.1f" % (ty[key] - tx[key])).replace("-", "&minus;")) for label, key in steps)
        out.append("""<h3>Inside a software-attention layer: the slowest section ends later</h3>
<div class="card"><div class="legend"><span><span class="sw" style="border-radius:3px;width:16px"></span>solid block = work</span>
<span><span class="swd" style="border-color:var(--ink3)"></span>dashed outline = waiting</span>
<span><span class="sw" style="border-radius:3px;width:16px;background:#c93a3a"></span>red = the part that the slow file adds</span></div>
<div class="scroll">%s</div>
<p class="take">Both files have the same timing up to the ready sections. In the slow file the slowest ready section of the layer ends %.1f us later, and the join, the next matrix job and the next layer are late by about the same time.</p></div>
<ul>
<li><b>How to read it.</b> One lane per group of threads, and the time axis is to scale. The values are medians over the software-attention layers of 4 trace captures per file (about 15,900 layers per file) __REF_TIMELINE__.</li>
<li><b>How a layer runs.</b> The cards compute Q. Four helper workers rotate Q. Then 64 pool workers each compute one ready section, which is attention over stored pages of K and V. Four workers also compute the pending sections, which need the K and V of the current tokens. When a head has all its sections, 8 workers fold the partial results (the join). The next matrix job waits for that output.</li>
<li><b>The mean section is not slower.</b> The mean ready section takes %.1f us in the fast file and %.1f us in the slow file. The longest ready section of a layer takes %.1f us and %.1f us.</li>
<li><b>A layer waits for its slowest section.</b> So the layer is late by what the slowest section adds, although the workers compute for the same time in total.</li>
<li><b>The tracer changes the size, not the place.</b> With the tracer on, the layer of the slow file is %.1f us longer. Without it, tron's timers give %.1f us.</li>
<li>Our own builds: the slowest ready section ends at %.1f us (commit 73ab1891) and %.1f us (commit d78690db).</li>
</ul>
<details><summary>Exact numbers of the layer timeline</summary><div class="scroll"><table>
<tr><th>Step, microseconds after the Q matrix job was sent (median)</th><th>Nightly Nov 25 (fast)</th><th>Nightly Nov 26 (slow)</th><th>Our build of 73ab1891</th><th>Our build of d78690db</th><th>Slow minus fast</th></tr>
%s
</table></div><p>In the layers with attention on the cards, no step differs by more than 0.3 us between the two nightly files.</p></details>""" % (
            chart, ty["last_ready_end"] - tx["last_ready_end"], tx["ready_mean"], ty["ready_mean"], tx["ready_longest"], ty["ready_longest"],
            ty["next_q_job_sent"] - tx["next_q_job_sent"], swy - swx, tX["last_ready_end"], tY["last_ready_end"], srows))
    # single sections that run long
    ex = D.excess_shares(host)
    if all(k in ex for k in "xyXY"):
        allv = [v for k in "xyXY" for _, v in ex[k]]
        edots = C.ratedots([{"label": names[k][0], "sub": names[k][1], "values": [v for _, v in ex[k]], "passes": [n for n, _ in ex[k]], "unit": "%"} for k in "xyXY"],
                           int(min(allv)), int(max(allv)) + 1, 1, "share of the ready sections that ran more than 4 us longer than normal, percent (the axis does not start at 0)",
                           "Share of slow attention sections per trace capture, four binaries", fmt="%.1f")
        m = {k: statistics.fmean(v for _, v in ex[k]) for k in "xyXY"}
        cx, cy = D.c2c_counts(host, "G__x__p71.0-2"), D.c2c_counts(host, "G__y__p71.0-2")
        hint = ""
        if cx and cy:
            hint = ("<li><b>A hint from one sampling run per file.</b> The Linux profiler sampled the memory reads of the pool workers of one engine for 12 s. "
                    "In the slow file %s of %s sampled reads found their data modified in the cache of another core. In the fast file it was %s of %s. "
                    "That is %.0f %% more. One run per file is not a result. It names the next measurement __REF_C2C__.</li>") % (
                        "{:,}".format(cy["hitm_local"]), "{:,}".format(cy["loads"]), "{:,}".format(cx["hitm_local"]), "{:,}".format(cx["loads"]),
                        100 * (cy["hitm_local"] / cy["loads"] / (cx["hitm_local"] / cx["loads"]) - 1))
        out.append("""<h3>Single sections run long more often in the slow file</h3>
<div class="card">%s<div class="scroll">%s</div>
<p class="take">In the slow file %.1f %% of the ready sections run more than 4 us longer than normal. In the three fast binaries it is %.1f %% to %.1f %%.</p></div>
<ul>
<li><b>What "normal" means.</b> For every worker thread the script takes its median time per dot product. The normal time of a section is that value times the dot products of the section. Every dot is one trace capture.</li>
<li><b>Why a small share matters.</b> A layer has 64 ready sections and waits for the slowest. A few more slow sections per hundred move the end of most layers.</li>
<li><b>No worker is slow all the time.</b> The median section time per thread is not higher in the slow file. The slow sections come and go on all workers.</li>
%s
</ul>""" % (DOTLEGEND.replace("the rate of one pass", "one trace capture").replace("mean of the arm", "mean of the binary"), edots, m["y"], min(m["x"], m["X"], m["Y"]), max(m["x"], m["X"], m["Y"]), hint))
    return "\n".join(out)


def sec_mech(C, D, G, num, host="andoria-07", extra_html=""):
    """Where the slow nightly file loses the time: pilot measurements (profiles, counters, traces)."""
    L = D.RES / host / "l2" / "logs"
    T = D.RES / host / "l2" / "traces"
    need = [L / "perf-compare-G-x-y.json", L / "perf-compare-G-y-Y.json", L / "perfstat-G-set1.json", L / "perfstat-G-set2.json",
            L / "perf-threads-G-p39-40.json", T / "compare-G-x-y.json"]
    if not all(p.exists() for p in need):
        return ""
    xy, yY = json.loads(need[0].read_text()), json.loads(need[1].read_text())
    s1, s2 = json.loads(need[2].read_text()), json.loads(need[3].read_text())
    th = json.loads(need[4].read_text())
    tr = json.loads(need[5].read_text())
    def fn(d, name):
        return next(r for r in d["functions"] if r["function"].endswith(name))
    jxy, jyY = fn(xy, "run_joins<>()"), fn(yY, "run_joins<>()")
    kxy, kyY = fn(xy, "apply_page_range<>()"), fn(yY, "apply_page_range<>()")
    # the two own builds come from their own comparison file when it exists
    XY = json.loads((L / "perf-compare-G-X-Y.json").read_text()) if (L / "perf-compare-G-X-Y.json").exists() else None
    jX = fn(XY, "run_joins<>()")["a_mcycles"] if XY else None
    bars = C.bars([
        {"label": "nightly file of Nov 25 (fast)", "sub": "commit 73ab1891", "value": jxy["a_mcycles"], "note": "%.0f million cycles" % jxy["a_mcycles"]},
        {"label": "nightly file of Nov 26 (slow)", "sub": "commit d78690db", "value": jxy["b_mcycles"], "note": "%.0f million cycles" % jxy["b_mcycles"]},
        {"label": "our build of commit 73ab1891", "sub": "", "value": jX, "note": "%.0f million cycles" % jX},
        {"label": "our build of commit d78690db", "sub": "same source as the slow file", "value": jyY["b_mcycles"], "note": "%.0f million cycles" % jyY["b_mcycles"]}],
        150, 25, "CPU cycles of the pool workers in the join wait loop (run_joins), million per decode step",
        "CPU cycles of the pool workers in the join wait loop per decode step, four binaries")
    groups = {}
    for r in th:
        arm = r["file"].split("__")[1]
        for g, v in r["groups"].items():
            groups.setdefault(g, {}).setdefault(arm, []).append(v["mcycles_per_pass"])
    def gm(g, arm):
        v = groups.get(g, {}).get(arm)
        return "%.1f" % (sum(v) / len(v)) if v else "-"
    rows = "".join("<tr><td>%s</td>%s</tr>" % (label, "".join("<td class=n>%s</td>" % gm(g, a) for a in "xyXY")) for g, label in (
        ("pool workers", "Pool workers (attention sections and joins, about 70 threads)"), ("forward thread", "Thread of the forward pass (1 thread)"),
        ("driver TX", "Driver threads that send jobs to the cards (4 threads)"), ("driver RX", "Driver threads that collect results (4 threads)")))
    def ev(d, key, arm, scale=1e6, fmt="%.1f"):
        k = next(k for k in d if k.startswith(key))
        return fmt % (d[k][arm]["mean"] / scale)
    crow = lambda label, d, key, scale=1e6, fmt="%.1f": "<tr><td>%s</td>%s</tr>" % (label, "".join("<td class=n>%s</td>" % ev(d, key, a, scale, fmt) for a in "xyXY"))
    ctab = "".join([crow("CPU cycles, million", s1, "cycles"), crow("Instructions, million", s1, "instructions"), crow("Branches, million", s1, "branches"),
                    crow("Branch misses, thousand", s1, "branch-misses", 1e3), crow("Misses of the instruction cache, thousand", s1, "L1-icache", 1e3),
                    crow("Misses of the first data cache (L1), million", s2, "L1-dcache", 1e6, "%.2f"),
                    crow("Misses of the second cache (L2), million", s2, "cache-misses", 1e6, "%.2f")])
    aj = {}
    for a in ("x", "y"):
        f = T / ("attnjobs-G-%s-p21-0.json" % a)
        if f.exists():
            aj[a] = json.loads(f.read_text())[0]
    s = """<h2>%d. How the loss shows inside the engine</h2>
<p>These are pilot runs on andoria-07 with Muse Glimmer: one measurement tool per run, 2 runs per binary and tool. A pilot run is not counted as a rate.</p>
__LAYERS__
<h3>The hot code is the same in the slow nightly file and in our build</h3>
<div class="card scroll"><table>
<tr><th>Function of our build of commit d78690db</th><th>Size</th><th>In the nightly file of the same commit</th></tr>
<tr><td>Attention kernel (<code>apply_page_range</code>)</td><td class=n>13,181 bytes</td><td>byte-for-byte, at one place</td></tr>
<tr><td>Generated model function of Muse Glimmer (<code>state::run</code>)</td><td class=n>717,825 bytes</td><td>byte-for-byte, at one place. It is also the same in both commits.</td></tr>
<tr><td>Attention job (<code>run_attention_job</code>)</td><td class=n>4,731 bytes</td><td>byte-for-byte, at one place</td></tr>
<tr><td>Attention join (<code>run_joins</code>)</td><td class=n>2,688 bytes</td><td>517 of 518 instructions equal. The other one differs only in the offset of a thread-local variable.</td></tr>
</table></div>
<p>The comparison leaves out the bytes that depend on the position of the code (calls, addresses of data) __REF_BYTES__.</p>
<h3>The profiler shows the same from the CPU side</h3>
<div class="card"><div class="scroll">%s</div>
<p class="take">In the slow file the pool workers spend __JY__ million cycles per decode step in the join wait loop. The three fast binaries spend __JX__ to __JYY__ million.</p></div>
<ul>
<li><b>What the loop is.</b> A worker that is done with its sections polls a counter until all sections of its head are done. So the loop measures how long the workers wait for the slowest section.</li>
<li><b>All of the extra CPU time is in this loop.</b> Pool workers of the slow file use __WD__ million cycles more per decode step than those of the fast nightly file (+__WDP__ %%), and the join loop alone has +__JD__ million. The attention kernel has __KX__ against __KY__ million cycles.</li>
<li><b>No other thread uses more CPU.</b> The table gives the cycles per decode step by thread group.</li>
</ul>
<div class="card scroll"><table>
<tr><th>CPU cycles per decode step, million (profiles of all threads)</th><th>Nightly Nov 25 (fast)</th><th>Nightly Nov 26 (slow)</th><th>Our build of 73ab1891</th><th>Our build of d78690db</th></tr>
%s
</table></div>
<div class="card scroll"><table>
<tr><th>Pool workers, events per decode step (counted, not sampled)</th><th>Nightly Nov 25 (fast)</th><th>Nightly Nov 26 (slow)</th><th>Our build of 73ab1891</th><th>Our build of d78690db</th></tr>
%s
</table></div>
<ul>
<li>The slow file executes __ID__ %% more instructions and __BD__ times the branches per decode step. That is the polling. Branch misses and instruction cache misses are not higher.</li>
<li>Misses of the second cache are __CD__ %% higher than in our build of the same commit. Every poll of a counter that another core just changed is such a miss, so this fits more polling. It does not show a cause.</li>
</ul>
<h3>Ruled out by a measurement</h3>
<ul>
<li><b>Other code.</b> The four hot functions are the same bytes in the slow file and in our build (table above).</li>
<li><b>More compute.</b> The compute time of the workers is the same in all four binaries (tron's timers), and the attention kernel uses the same CPU cycles (profile).</li>
<li><b>Slower cards or a slower driver path.</b> The layers with attention on the cards take the same time in all four binaries. The Q rotation, the K and V saves and the first sections start at the same time in the slow and in the fast file.</li>
<li><b>Kernel time, page faults, thread switches.</b> All threads of an engine use __KX2__ to __KY2__ million kernel cycles per decode step, and the ranges of the binaries overlap. Page faults are about 1 per decode step in all four. Thread switches over a whole run are not higher for the slow file __REF_KERNEL__.</li>
<li><b>Interrupts.</b> Timer interrupts, calls from other CPUs and requests to drop address translations (TLB shootdowns) have the same rates with all four binaries: about 163,000, 4,200 and 1,200 per second for the whole machine.</li>
<li><b>Memory on the wrong CPU socket.</b> Every engine has its huge pages and its other memory on its own NUMA node, in all binaries (<code>numa_maps</code> after every run).</li>
<li><b>Other CPU lists.</b> Every pool worker is pinned to its own CPU, and the lists are the same for all binaries.</li>
<li><b>Core frequency.</b> The worker CPUs run at 3,564 MHz to 3,598 MHz (mean per run) with every binary.</li>
<li><b>Other work split across the FPGA cards.</b> Two cards get 315 matrix jobs per decode step and two get 367, in the fast and in the slow file.</li>
<li><b>Three suspects in the data layout.</b> The flag of the AMX check, the switches of the trace points and the request counter of the driver have no frequently written neighbour in their cache line, in neither binary.</li>
</ul>
__NOTFOUND__
%s""" % (num, bars, rows, ctab, extra_html)
    notfound = ("<p><b>Not found:</b> why single attention sections run long more often in the slow file. Insufficient data. "
                "The measurement that would resolve it is a sampling of the memory reads of all engine threads with the data address of every read "
                "(which data the slow sections wait for, and which thread wrote it last). It is queued on andoria-07.</p>")
    if (D.RES / host / "l2" / "logs" / "tls-test-G.json").exists():
        notfound = ("<p><b>The reason for the slow sections</b> is the position of the stack frames of the worker threads (section __CAUSESEC__). "
                    "The measurements of this section were made before that test. They show how the loss reaches the decode rate.</p>")
    trj = ""
    if "x" in aj and "y" in aj:
        trj = ("<li>One trace of each nightly file: the attention jobs of a decode step take %.0f microseconds in the slow file and %.0f in the fast file. "
               "The slowest section of a job takes %.1f against %.1f microseconds. The mean section takes %.1f against %.1f microseconds.</li>"
               "<li>The workers start together in both files: the last worker starts %.1f microseconds after the first one (mean), against %.1f.</li>") % (
                   aj["y"]["wall_sum_per_pass_us"], aj["x"]["wall_sum_per_pass_us"], aj["y"]["work_max"]["mean"], aj["x"]["work_max"]["mean"],
                   aj["y"]["work_mean"]["mean"], aj["x"]["work_mean"]["mean"], aj["y"]["start_gap"]["mean"], aj["x"]["start_gap"]["mean"])
    rep = {"__JY__": "%.0f" % jxy["b_mcycles"], "__JX__": "%.0f" % min(jxy["a_mcycles"], jX, jyY["b_mcycles"]), "__JYY__": "%.0f" % max(jxy["a_mcycles"], jX, jyY["b_mcycles"]),
           "__WD__": "%.0f" % (xy["b"]["mcycles_per_pass"] - xy["a"]["mcycles_per_pass"]),
           "__WDP__": "%.1f" % (100 * (xy["b"]["mcycles_per_pass"] / xy["a"]["mcycles_per_pass"] - 1)), "__JD__": "%.0f" % jxy["diff"],
           "__KX__": "%.0f" % kxy["a_mcycles"], "__KY__": "%.0f" % kxy["b_mcycles"],
           "__ID__": "%.0f" % (100 * (s1[next(k for k in s1 if k.startswith("instructions"))]["y"]["mean"] / s1[next(k for k in s1 if k.startswith("instructions"))]["x"]["mean"] - 1)),
           "__BD__": "%.1f" % (s1[next(k for k in s1 if k.startswith("branches"))]["y"]["mean"] / s1[next(k for k in s1 if k.startswith("branches"))]["x"]["mean"]),
           "__CD__": "%.0f" % (100 * (s2[next(k for k in s2 if k.startswith("cache-misses"))]["y"]["mean"] / s2[next(k for k in s2 if k.startswith("cache-misses"))]["Y"]["mean"] - 1)),
           "__LAYERS__": sec_layers(C, D, G, host), "__NOTFOUND__": notfound}
    ak = L / "perfstat-G-all-kernel.json"
    if ak.exists():
        kd = json.loads(ak.read_text())["cycles (kernel)"]
        rep["__KX2__"] = "%.1f" % (min(v["mean"] for v in kd.values()) / 1e6)
        rep["__KY2__"] = "%.1f" % (max(v["mean"] for v in kd.values()) / 1e6)
    else:
        rep["__KX2__"], rep["__KY2__"] = "22", "24"
    for k, v in rep.items():
        s = s.replace(k, v)
    return s


def sec_nightly(D, G, num):
    n = [r for r in D.nightly(last=6) if r["date"] >= "2026-11-24"]
    rows = "".join("<tr><td>%s</td><td class=m>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td></tr>" % (
        r["date"], (r["version"] or "").lstrip("v"), "%.2f" % r["G"] if r["G"] else "-", "%.2f" % r["L"] if r["L"] else "-",
        "%.2f" % r["C"] if r["C"] else "-") for r in n)
    if not any(r["date"] == "2026-11-28" for r in n):   # the watch file may end one night earlier
        rows += "<tr><td>2026-11-28</td><td class=m>2026.11.28-d78690db</td><td class=n>78.24</td><td class=n>29.57</td><td class=n>not read</td></tr>"
    return """<h2>%d. What the nightly test showed</h2>
<div class="card scroll"><table>
<tr><th>Night on the CI machine andoria-b1a3</th><th>Nightly package</th><th>Muse Glimmer, 8 users (TPS)</th><th>llama-3.1-8b, 32 users (TPS)</th><th>llama-3.1-8b, 8 users (TPS)</th></tr>
%s
</table></div>
<ul>
<li>The two series in the middle fell with the first package of commit <code>d78690db</code>. The series at the right did not move. The values are decode rates per user __REF_NIGHTLY__.</li>
<li>The plan had three families of causes: the build, the state of the CI machine, or the two together. The tests below separate them.</li>
<li>These values are context only. No rate of the CI machine is compared with a rate of a test machine.</li>
</ul>""" % (num, rows)


def sec_open(num, have_d2, block2_running, have_cause=False):
    if have_cause:
        items = ["<li><b>The fix is your decision.</b> The section about the cause lists two options. I changed no tron source.</li>",
                 "<li><b>The exact processor mechanism.</b> The samples show more first-level cache misses on K rows at the slow position, for both files. Why the position has this effect is a hypothesis so far.</li>",
                 "<li><b>The loss of the llama-3.1-8b cell (1.1 %) is not explained.</b> The position effect is larger than the loss in this cell, but the nightly file sits near its best tested position. A full scan of both files in this cell would show whether a faster position exists or whether the code is slower.</li>",
                 "<li><b>The nightly series stays low</b> until a commit moves the stack position again, or until a fix makes the kernel independent of it. The nightly watch reports the series.</li>",
                 "<li><b>Level L1 and the CI machine</b> are not needed to explain the loss. Root on a test machine and access to andoria-b1a3 stay your decisions, and I used neither.</li>"]
    else:
        items = ["<li><b>The reason for the slow attention sections.</b> See the section about the slow file. Without it, no fix can be named.</li>",
                 "<li><b>A rebuild with the nightly recipe.</b> A package of commit <code>d78690db</code> built again with <code>make deb</code> would show whether every full build of this commit is slow, or only the three nightly builds. It needs the model exports of all models, which the CI builder has.</li>",
                 "<li><b>The next nightly package of a new commit.</b> A new commit moves code and data in the file. If the two series return with it, the loss was tied to the layout of the d78690db builds. The nightly watch reports it.</li>",
                 "<li><b>Level L1 and the CI machine.</b> Not needed any more to place the loss: the nightly files show it on two other machines. Root on a test machine and access to andoria-b1a3 stay your decisions, and I did not use either.</li>"]
    if block2_running:
        items.insert(0, "<li><b>Second block on andoria-11.</b> Muse Glimmer and the control cell were \"open\" at the first look there. Passes 5 to 8 run now. This page gets the second look when they are done.</li>")
    if not have_d2:
        items.append("<li><b>The same-build control at the runtron level.</b> The test for it (two copies of one file in three memory states) is queued on andoria-07.</li>")
    return "<h2>%d. What is open</h2><ul>%s</ul>" % (num, "".join(items))


REFS = """<h2>References</h2>
<ol class="refs">
<li>[Ref1] The plan: <code>intel-AMX/muse-glimmer/status/debug-amd-regression.md</code> (sections 4.4 levels, 4.7 decision rule, 5.4 step 1).</li>
<li>[Ref2] Test folder <code>intel-AMX/exec/amd-regress-20261127/</code> (scripts and README) and results <code>intel-AMX/exec/results/amd-regress-20261127/</code>.</li>
<li>[Ref3] Level L3: <code>&lt;host&gt;/analysis-L3-look1.txt</code> and <code>.json</code>, run records <code>&lt;host&gt;/rt-results.txt</code>, logs <code>&lt;host&gt;/rt/</code>.</li>
<li>[Ref4] Level L2 on andoria-11: <code>andoria-11/analysis-L2-look1.txt</code>; run records and request lists in <code>andoria-11/l2/</code>.</li>
<li>[Ref5] Nightly files against own builds: <code>andoria-07/analysis-L2-ea-look1.txt</code>; builds <code>build-rinzler-3b35.sh</code>, records in <code>build-rinzler/</code>.</li>
<li>[Ref6] Byte comparison of functions: <code>find-function.py</code>; results <code>packages/attention-function-in-packages.txt</code>, <code>packages/model-run-function-in-packages.txt</code>, <code>packages/join-functions-in-packages.txt</code>.</li>
<li>[Ref7] Profiles and counters: <code>andoria-07/l2/logs/perf-compare-G.txt</code>, <code>perfstat-G-set1.json</code>, <code>perfstat-G-set2.json</code>, <code>perf-threads-G-p39-40.txt</code>; scripts <code>perf-funcs.py</code>, <code>perf-compare.py</code>, <code>perf-threads.py</code>.</li>
<li>[Ref8] Traces: <code>andoria-07/l2/traces/</code> (<code>trace-all-G.txt</code>, <code>attnjobs-G-*.txt</code>); scripts <code>trace-summary.py</code>, <code>trace-compare.py</code>, <code>trace-attn-jobs.py</code>.</li>
<li>[Ref9] Nightly values: <code>muse-glimmer/pr5022-nightly-watch/data/nights.json</code>; the night of Nov 28 from the Talos session of that night.</li>
<li>[Ref10] Machine profiles <code>profile-andoria-11-20261128T0648Z.txt</code>, <code>profile-andoria-07-20261128T0615Z.txt</code>; memory throughput <code>&lt;host&gt;/membw-&lt;host&gt;.txt</code>.</li>
<li>[Ref11] tron's own attention timers: <code>andoria-07/l2/logs/attnstats-G-p57-58.json</code>, raw values in <code>logs/G__&lt;arm&gt;__p57.&lt;engine&gt;.attnstats</code> and <code>p58</code>; script <code>attnstats-summary.py</code>. The timers are defined in the tron source, <code>h/tron/models/attn_stats.hpp</code>.</li>
<li>[Ref12] Layer timeline from the traces: <code>andoria-07/l2/traces/timeline-*.json</code>, <code>lastsec-*.json</code>, <code>excess-*.json</code>; scripts <code>trace-layer-timeline.py</code>, <code>trace-last-section.py</code>, <code>trace-section-excess.py</code>.</li>
<li>[Ref13] Kernel counters: <code>andoria-07/l2/logs/&lt;run&gt;.kernel</code> with <code>kernel-delta.py</code>; cycles in user and kernel mode of all engine threads in <code>logs/perfstat-G-all-kernel.json</code>; thread switches in <code>logs/&lt;run&gt;.&lt;engine&gt;.switches</code>.</li>
<li>[Ref14] Sampling of shared cache lines (<code>perf c2c</code>): <code>andoria-07/l2/logs/G__x__p71.0-2.c2c.txt</code> and <code>G__y__p71.0-2.c2c.txt</code>.</li>
<li>[Ref15] Stack position test: <code>andoria-07/l2/logs/tls-test-G.txt</code> and <code>.json</code>; queue <code>queue-andoria-07j.sh</code>; script <code>tls-test-summary.py</code>; stack pointer samples <code>logs/&lt;run&gt;.&lt;engine&gt;.sp.gz</code>; the applied setting in every run record (<code>extra environment</code>).</li>
<li>[Ref16] Position scan: <code>andoria-07/l2/logs/tls-scan-G.json</code>; queue <code>queue-andoria-07k.sh</code>.</li>
<li>[Ref17] Samples of memory reads (AMD IBS): <code>andoria-07/l2/logs/perfmem-G-p81-yY.json</code>, <code>perfmem-G-p82-y-fast.json</code>, <code>perfmem-G-p83-Y-slow.json</code>, <code>perfmem-G-p84-y-slow.json</code>; raw samples <code>logs/G__&lt;arm&gt;__p81.&lt;engine&gt;.mem.gz</code> to <code>p84</code>; script <code>perf-mem-summary.py</code>; queue <code>queue-andoria-07l.sh</code>.</li>
<li>[Ref18] Sizes: the TLS block from the program header <code>PT_TLS</code> of each <code>rinzler</code> file (<code>readelf -lW</code>); the frame of the kernel from its first instructions (<code>sub rsp,0x24c0</code> and <code>sub rsp,0x3600</code>); the arrays <code>s_pages</code> and <code>dot_q</code> in the tron source <code>h/tron/models/self_attention.hpp</code>.</li>
<li>[Ref19] Page-cache test at the runtron level: <code>andoria-07/analysis-L3-d2.txt</code> and <code>.json</code>.</li>
</ol>"""


def page(C, D, G):
    ea = exists(D, "andoria-07", "analysis-L2-ea-look1.json")
    l2name = "analysis-L2-look2.json" if exists(D, "andoria-11", "analysis-L2-look2.json") else "analysis-L2-look1.json"
    l2 = exists(D, "andoria-11", l2name)
    parts, n = [], [0]
    def num():
        n[0] += 1
        return n[0]
    parts.append(sec_nightly(D, G, num()))
    if l2:
        parts.append(sec_l2(C, D, G, num(), name=l2name))
    if ea:
        parts.append(sec_ea(C, D, G, num()))
    cause = sec_cause(C, D, G, num())
    cause_num = n[0]
    if cause:
        parts.append(cause)
    else:
        n[0] -= 1
    mech_num = num()
    extra = ""
    if "sec_attn" in globals():
        extra = globals()["sec_attn"](C, D, G)
    mech = sec_mech(C, D, G, mech_num, extra_html=extra)
    if mech:
        parts.append(mech)
    else:
        n[0] -= 1
    l3num = num()
    parts.append(sec_l3(C, D, G, l3num))
    d2 = globals()["sec_d2"](C, D, G, num()) if "sec_d2" in globals() else ""
    d2num = n[0]
    if d2:
        parts.append(d2)
    else:
        n[0] -= 1
    parts.append(sec_machines(C, D, G, num()))
    parts.append(sec_notrun(num()))
    parts.append(sec_open(num(), bool(d2), not exists(D, "andoria-11", "analysis-L2-look2.json"), bool(cause)))
    step4 = ("Where the slow file loses the time", "Same hot code and same compute time as our build. Each layer with software attention waits longer for its slowest attention section. The reason is not found yet.",
             "open", "cause of the slow sections open") if mech else None
    if cause:
        step4 = ("The cause: a stack position", "The stack frames of the worker threads lie at a slow place in the nightly file. Our build is as slow at that place, and the nightly file is as fast at the place of our build. For llama-3.1-8b a part stays open.",
                 "ok", "cause found for Muse Glimmer")
    body = "\n".join(parts)
    body = body.replace("__REF_L3__", "[Ref3]").replace("__D2SEC__", str(d2num) if d2 else "\"What is open\"").replace("__REF_BYTES__", "[Ref6]")
    body = body.replace("__REF_NIGHTLY__", "[Ref9]").replace("__NEXTSEC__", "\"What is open\"")
    body = body.replace("__REF_FRAME__", "[Ref18]").replace("__REF_TLS__", "[Ref15]").replace("__REF_SCAN__", "[Ref16]").replace("__REF_MEM__", "[Ref17]")
    body = body.replace("__CAUSESEC__", str(cause_num) if cause else "\"What is open\"").replace("__REF_D2__", "[Ref19]")
    body = body.replace("__REF_ATTN__", "[Ref11]").replace("__REF_TIMELINE__", "[Ref12]").replace("__REF_KERNEL__", "[Ref13]").replace("__REF_C2C__", "[Ref14]")
    short = globals()["short_version"](D, G) if "short_version" in globals() else ""
    head = HEAD.replace("__CHARTCSS__", C.CSS)
    return (head + '<div class="wrap">\n<h1>Where does the decode slowdown of the AMD nightly come from?</h1>\n'
            '<p class="sub">Execution of the reviewed debug plan on the AMD test machines andoria-11 and andoria-07, 2026-11-28, from 06:06 UTC. State of this page: __STATE__.</p>\n'
            + short + WORDS + sec_path(D, G, step4) + body + REFS + "\n</div>\n")


def short_version(D, G):
    ea = load(D, "andoria-07", "analysis-L2-ea-look1.json")
    l2name = "analysis-L2-look2.json" if exists(D, "andoria-11", "analysis-L2-look2.json") else "analysis-L2-look1.json"
    l2 = load(D, "andoria-11", l2name)
    g07 = ea["cells"]["G"]["pairs"]["x_y"]["mean"]
    own = ea["cells"]["G"]["pairs"]["X_Y"]["mean"]
    g11 = l2["cells"]["G"]["pairs"]["x_y"]["mean"]
    l11 = l2["cells"]["L"]["pairs"]["x_y"]["mean"]
    first = ("The slowdown of the AMD nightly test repeats on two other AMD machines when the nightly server file of Nov 26 runs there by hand: "
             "Muse Glimmer loses %.1f %% and %.1f %%, and llama-3.1-8b with 32 users loses %.1f %%." % (abs(g07), abs(g11), abs(l11)))
    f = D.RES / "andoria-07" / "l2" / "logs" / "tls-test-G.json"
    if f.exists():
        rows = json.loads(f.read_text())
        get = lambda arm, spare: next(r for r in rows if r["arm"] == arm and r["spare"] == spare and r.get("sw"))  # noqa: E731
        y0, y1, Y0, Y1 = get("y", 512), get("y", 1152), get("Y", 512), get("Y", 3968)
        second = ("For Muse Glimmer the cause is a memory layout and not the logic of a commit: the software attention code runs slower when the stack frames of its worker threads lie at certain places "
                  "inside a 4,096-byte memory page, PR 5022 changed two sizes that moved the nightly file to such a place, and moved to the place of our own build the same file gets its rate back "
                  "(%.1f us against %.1f us per attention layer, as our build with %.1f us)." % (y1["sw"], y0["sw"], Y0["sw"]))
        third = ("For llama-3.1-8b the same effect exists and is larger than the loss, but the nightly file already sits near its best tested place and stays about 1 % slower, so the loss of that cell is not explained yet.")
    else:
        second = ("Our own builds of the same commits do not show it (%s for Muse Glimmer), so the loss belongs to the nightly build of commit d78690db, "
                  "and not to the CI machine and not to PR 5022 as we build it." % G.pct(own))
        third = "The slow file runs the same hot code as our build, and the reason for its loss is not found yet."
    return """<div class="short"><h2>Short version</h2>
<p>%s
%s
%s</p></div>
""" % (first, second, third)
