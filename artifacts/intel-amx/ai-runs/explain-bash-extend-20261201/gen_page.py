#!/usr/bin/env python3
"""Write explain-bash-extension.html (the result page of the skill extension) beside this script.

Usage: python3 -B gen_page.py
Reads summary.json (words, tokens and checks of every test run) and, when it exists, trigger.json (the result of
the trigger test). The page is a fragment for the Artifact tool: no doctype, html, head or body tags.
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OLD, D1, D2, NEW = "k7", "m3", "p9", "t4"   # folder names of the four skill texts under variants/

# (case folder, first label line, second label line, lines of the file)
ROWS = [
    ("py-script", "Python, script", "gc_after_publication.py", 97),
    ("py-library", "Python, library file", "attention_geometry.py", 76),
    ("makefile-classic", "Makefile, plain rules", "test_i2c/Makefile", 54),
    ("makefile-functions", "Makefile, make functions", "asimov-address-map/Makefile", 42),
    ("cmake-target", "CMake, builds a program", "rinzler/CMakeLists.txt", 63),
    ("cmake-module", "CMake, functions only", "model_selection.cmake", 129),
    ("bash-script", "Bash, script (control)", "b1a3-state.sh", 55),
]
ADDED = [("Draft 1", 19, 982), ("Draft 2", 9, 406), ("Draft 3, installed", 4, 309)]

C_OLD, C_NEW, C_DRAFT, C_LINK = "#84b9f3", "#1757ac", "#8b98a5", "#b9c3cd"


def n(value):
    return f"{value:,}"


def chart(cases):
    width, x0, x1, top, row_h = 720, 160, 590, 30, 44
    scale = (x1 - x0) / 1500.0

    def x(words):
        return x0 + words * scale

    out = []
    ys = {}
    y = top + 22
    for case, _, _, _ in ROWS:
        ys[case] = y
        y += row_h
    y += 26                      # room for the note under the bash row
    y_mean = y
    bottom = y_mean + 24
    height = bottom + 24
    out.append(f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Answer length in words for 7 test files, '
               'old skill text against installed skill text. The exact numbers are in the table below.">')
    for tick in range(0, 1501, 250):
        out.append(f'<line class="grid" x1="{x(tick):.1f}" y1="{top}" x2="{x(tick):.1f}" y2="{bottom}"/>')
        out.append(f'<text class="tk" x="{x(tick):.1f}" y="{bottom + 13}" text-anchor="middle">{n(tick)}</text>')
    out.append(f'<text class="hd" x="{x0}" y="{top - 16}">Answer length (words)</text>')
    out.append(f'<text class="hd" x="{width}" y="{top - 16}" text-anchor="end">Fact checks passed</text>')
    out.append(f'<text class="tk" x="{width}" y="{top - 4}" text-anchor="end">old → installed</text>')

    def row(yc, label, sub, words, checks, bold=False):
        old, d1, d2, new = words
        out.append(f'<text class="{"rlb" if bold else "rl"}" x="0" y="{yc - 1}">{html.escape(label)}</text>')
        if sub:
            out.append(f'<text class="vi" x="0" y="{yc + 11}">{html.escape(sub)}</text>')
        out.append(f'<line x1="{x(old):.1f}" y1="{yc}" x2="{x(new):.1f}" y2="{yc}" stroke="{C_LINK}" stroke-width="2"/>')
        for name, value in (("draft 1", d1), ("draft 2", d2)):
            if value is None:
                continue
            out.append(f'<circle cx="{x(value):.1f}" cy="{yc}" r="3" fill="#fff" stroke="{C_DRAFT}" stroke-width="1.3">'
                       f'<title>{html.escape(label)}, {name}: {n(value)} words</title></circle>')
        out.append(f'<circle cx="{x(old):.1f}" cy="{yc}" r="6" fill="{C_OLD}"><title>{html.escape(label)}, old text: '
                   f'{n(old)} words</title></circle>')
        out.append(f'<circle cx="{x(new):.1f}" cy="{yc}" r="4.6" fill="{C_NEW}" stroke="#fff" stroke-width="1.2">'
                   f'<title>{html.escape(label)}, installed text: {n(new)} words</title></circle>')
        out.append(f'<text class="vm" x="{x(old):.1f}" y="{yc - 10}" text-anchor="middle">{n(old)}</text>')
        out.append(f'<text class="vm" x="{x(new):.1f}" y="{yc + 18}" text-anchor="middle">{n(new)}</text>')
        out.append(f'<text class="{"ckb" if checks[2] else "ck"}" x="{width}" y="{yc + 4}" text-anchor="end">'
                   f'{checks[0]} → {checks[1]}</text>')

    totals = {v: [0, 0, 0] for v in (OLD, D1, D2, NEW)}
    for case, label, sub, _ in ROWS:
        c = cases[case]
        for v in totals:
            totals[v][0] += c[v]["words"]
            totals[v][1] += c[v]["checks_passed"]
            totals[v][2] += c[v]["checks"]
        differs = c[OLD]["checks_passed"] != c[NEW]["checks_passed"]
        row(ys[case], label, sub, [c[v]["words"] for v in (OLD, D1, D2, NEW)],
            (f'{c[OLD]["checks_passed"]} of {c[OLD]["checks"]}', f'{c[NEW]["checks_passed"]} of {c[NEW]["checks"]}', differs))

    # the spread of the four bash answers: the bash rules are the same text in all four skill versions
    bash = [cases["bash-script"][v]["words"] for v in (OLD, D1, D2, NEW)]
    yb = ys["bash-script"] + 27
    out.append(f'<path d="M{x(min(bash)):.1f} {yb - 4}V{yb}H{x(max(bash)):.1f}V{yb - 4}" fill="none" stroke="#17212b" stroke-width="1.1"/>')
    out.append(f'<text class="an" x="{x(min(bash)) - 6:.1f}" y="{yb + 3}" text-anchor="end">same bash rules in all 4 runs: '
               f'{n(min(bash))} to {n(max(bash))} words</text>')

    out.append(f'<line class="axis" x1="0" y1="{y_mean - 20}" x2="{width}" y2="{y_mean - 20}"/>')
    means = [round(totals[v][0] / len(ROWS)) for v in (OLD, D1, D2, NEW)]
    row(y_mean, "Mean of the 7 files", "", means,
        (f"{totals[OLD][1]} of {totals[OLD][2]}", f"{totals[NEW][1]} of {totals[NEW][2]}", False), bold=True)
    out.append("</svg>")
    return "\n".join(out), means, totals


def table(cases, means, totals):
    rows = []
    for case, label, sub, lines in ROWS:
        c = cases[case]
        rows.append(
            f"<tr><td>{html.escape(label)} <span class=r>· {html.escape(sub)}, {lines} lines</span></td>"
            + "".join(f'<td class=num>{n(c[v]["words"])}</td>' for v in (OLD, D1, D2))
            + f'<td class=num><b>{n(c[NEW]["words"])}</b></td>'
            + f'<td class=num>{c[OLD]["checks_passed"]} of {c[OLD]["checks"]}</td>'
            + f'<td class=num><b>{c[NEW]["checks_passed"]} of {c[NEW]["checks"]}</b></td></tr>')
    rows.append("<tr><td><b>Mean (words), total (checks)</b></td>"
                + "".join(f"<td class=num>{n(m)}</td>" for m in means[:3])
                + f"<td class=num><b>{n(means[3])}</b></td>"
                + f"<td class=num>{totals[OLD][1]} of {totals[OLD][2]}</td>"
                + f"<td class=num><b>{totals[NEW][1]} of {totals[NEW][2]}</b></td></tr>")
    return ("<table class=nums><thead><tr><th rowspan=2>Test file</th><th colspan=4 class=grp>Answer length (words)</th>"
            "<th colspan=2 class=grp>Fact checks passed</th></tr>"
            "<tr><th class=num>old text</th><th class=num>draft 1</th><th class=num>draft 2</th><th class=num>installed</th>"
            "<th class=num>old text</th><th class=num>installed</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def narrowing():
    biggest = max(words for _, _, words in ADDED)
    notes = [
        "Answers grew. The CMake file with functions only went from 573 to 1,099 words (92% longer). "
        "Sentences of the rules appeared in the answers.",
        "The rules on argument handling still produced a table of all 8 switches of that CMake file (924 words).",
        "Mean answer length equals the old text (778 against 775 words). The same CMake file: 736 words.",
    ]
    out = ['<div class="narrow">',
           '<div class="nh">Draft</div><div class="nh">Rules in the new section, words added to the file</div><div class="nh">What the test round showed</div>']
    for (name, rules, words), note in zip(ADDED, notes):
        last = "installed" in name
        out.append(f'<div class="{"nb" if last else ""}">{name}</div>')
        out.append(f'<div><span class="bar" style="width:{words / biggest * 34:.1f}%"></span>'
                   f'<span class="bl">{rules} rules, {n(words)} words added</span></div>')
        out.append(f'<div class="out">{note}</div>')
    out.append("</div>")
    return "\n".join(out)


def trigger_section():
    path = os.path.join(HERE, "trigger.json")
    if not os.path.exists(path):
        return ""
    data = json.load(open(path, encoding="utf-8"))
    rows = []
    for r in data["rows"]:
        pill = "ok" if r["as_expected"] else "und"
        rows.append(f'<tr><td>{r["request"]}</td><td>{r["expected"]}</td>'
                    f'<td><span class="pill {pill}">{r["picked"]}</span></td><td>{r["answer"]}</td></tr>')
    return ("<h2>Does the agent pick the skill without being told?</h2>\n"
            f"<p>{data['intro']}</p>\n"
            '<div class="scroll"><table class="trig"><thead><tr><th>Request, as a user types it</th><th>Expected</th><th>Skill picked</th>'
            "<th>Form of the answer</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>\n"
            f"<p class=note>{data['note']}</p>\n")


CSS = """
:root{--ground:#eef1f5;--surface:#ffffff;--ink:#17212b;--ink2:#4b5967;--ink3:#74818e;--rule:#d9e0e8;--grid:#e7ecf1;
--blue:#257de0;--blue-d:#1757ac;--blue-l:#84b9f3;--tint:#f2f7fe;--tint-rule:#cfe0f6;--band:#f1f4f8;
--good-bg:#e4f5e7;--good-ink:#075e14;--note-bg:#fdf1d3;--note-ink:#6b4b00;--link:#1757ac;
--body:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
--head:"Space Grotesk","Inter",system-ui,sans-serif;--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;color-scheme:light}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{background:var(--ground);color:var(--ink);font:12.4px/1.46 var(--body);margin:0;-webkit-text-size-adjust:100%}
.sheet{max-width:816px;margin:18px auto;background:var(--surface);border:1px solid var(--rule);border-radius:3px;
padding-block:34px 38px;padding-left:max(48px,env(safe-area-inset-left,0px));padding-right:max(48px,env(safe-area-inset-right,0px))}
h1{font:600 21px/1.2 var(--head);letter-spacing:-.01em;margin:0 0 2px;text-wrap:balance}
.meta{color:var(--ink2);font-size:11.2px;margin:0 0 9px}
h2{font:600 14.5px/1.25 var(--head);margin:12px 0 4px;padding-top:8px;border-top:1px solid var(--rule);text-wrap:balance}
p{margin:4px 0}ul{margin:4px 0;padding-left:16px}li{margin:1.5px 0}
code{font-family:var(--mono);font-size:.9em}
a{color:var(--link)}
.r{color:var(--ink3);font-size:.87em}
.short{background:var(--tint);border:1px solid var(--tint-rule);border-radius:6px;padding:7px 13px 8px}
.short p{margin:0;font-size:13px;line-height:1.47}.short b{font-family:var(--head);font-weight:600}
.scroll{overflow-x:auto}
.scroll>svg,.scroll>table,.scroll>.narrow,.scroll>.tree{min-width:640px}
table{border-collapse:collapse;width:100%;font-size:11.5px;line-height:1.42}
th,td{text-align:left;padding:3.5px 12px 3.5px 0;border-bottom:1px solid var(--rule);vertical-align:top}
th:last-child,td:last-child{padding-right:0}
th{font-weight:600;color:var(--ink2);font-size:10.6px;padding-top:0}
td b{font-weight:600}
.nums td.num,.nums th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.nums th.grp{text-align:right;border-bottom:0;padding-bottom:0;color:var(--ink)}
.pill{display:inline-block;border-radius:999px;padding:0 7px;font-size:10.2px;font-weight:600;line-height:1.5;white-space:nowrap}
.ok{background:var(--good-bg);color:var(--good-ink)}.und{background:var(--note-bg);color:var(--note-ink)}
.note{color:var(--ink2);font-size:11.5px;margin:4px 0 0}
details{border:1px solid var(--rule);border-radius:6px;padding:3px 12px;margin:8px 0 0;font-size:11.6px}
summary{cursor:pointer;font-weight:600}
details ul{margin:4px 0 6px}
figure{margin:6px 0 0}
figcaption{color:var(--ink2);font-size:11.1px;line-height:1.44;margin-top:4px}
figcaption b{color:var(--ink);font-weight:600}
.legend{display:flex;flex-wrap:wrap;gap:1px 16px;color:var(--ink2);font-size:10.6px;margin:2px 0 3px}
.legend i{display:inline-block;margin-right:5px;border-radius:50%;vertical-align:-1px}
/* figure 1: the two parts of the skill file */
.tree{display:grid;grid-template-columns:minmax(0,.8fr) 92px minmax(0,1.5fr);align-items:stretch;font-size:11.3px;line-height:1.4}
.card{border:1px solid var(--rule);border-radius:6px;padding:6px 10px 7px;background:var(--surface)}
.card.new{border-color:var(--tint-rule);background:var(--tint)}
.card h3{font:600 12px/1.3 var(--head);margin:0 0 1px}
.card .sz{color:var(--ink2);font-size:10.6px;margin:0 0 4px}
.card ul{margin:0;padding-left:14px}
.via{display:flex;flex-direction:column;justify-content:center;align-items:center;color:var(--ink2);font-size:10.4px;text-align:center;padding:0 4px}
.via svg{width:76px;height:12px;margin:3px 0}
/* figure 2: the three drafts */
.narrow{display:grid;grid-template-columns:118px minmax(0,1fr) minmax(0,1.25fr);column-gap:14px;font-size:11.3px;line-height:1.4}
.narrow>div{padding:4px 0;border-top:1px solid var(--grid)}
.narrow>.nh{border-top:0;padding:0 0 3px;font-size:10.5px;font-weight:600;color:var(--ink2)}
.nb{font-weight:600}
.bar{display:inline-block;height:9px;background:var(--blue);border-radius:0 3px 3px 0;vertical-align:-1px;margin-right:7px}
.bl{font-variant-numeric:tabular-nums;white-space:nowrap}
.out{color:var(--ink2)}
/* chart */
svg{display:block;width:100%;height:auto;font-family:var(--body)}
.grid{stroke:var(--grid);stroke-width:1}.axis{stroke:#b9c3cd;stroke-width:1}
.tk{fill:var(--ink3);font-size:9.8px;font-variant-numeric:tabular-nums}
.hd{fill:var(--ink);font-size:10.3px;font-weight:600}
.rl{fill:var(--ink);font-size:10.8px}.rlb{fill:var(--ink);font-size:10.8px;font-weight:600}
.vm{fill:var(--ink);font-size:10.2px;font-weight:600;font-variant-numeric:tabular-nums}
.vi{fill:var(--ink3);font-size:9.6px}
.an{fill:var(--ink);font-size:10px;font-weight:500}
.ck{fill:var(--ink2);font-size:10.4px;font-variant-numeric:tabular-nums}
.ckb{fill:var(--ink);font-size:10.4px;font-weight:600;font-variant-numeric:tabular-nums}
.cmp td:first-child{white-space:nowrap}
.trig th:nth-child(1){width:44%}.trig th:nth-child(2),.trig td:nth-child(2),.trig th:nth-child(3){white-space:nowrap}
.refs{margin:4px 0 0;padding-left:0;list-style:none;color:var(--ink2);font-size:10.7px;line-height:1.44;overflow-wrap:anywhere}
.refs li{margin:1px 0}
@media (max-width:700px){.sheet{margin:0;border:0;border-radius:0;padding-block:20px 28px;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
@page{size:letter;margin:0.5in}
@media print{body{background:#fff}.sheet{margin:0;border:0;padding:0;max-width:none}
figure,tr,.short,li,details{break-inside:avoid}details:not([open]){display:none}h2{margin-top:8px;padding-top:6px}.refs{font-size:10.2px}h2{break-after:avoid}a{color:inherit;text-decoration:none}}
"""


def main():
    cases = json.load(open(os.path.join(HERE, "summary.json"), encoding="utf-8"))["cases"]
    svg, means, totals = chart(cases)
    W = "/home/jhan/workspace/ai-runs/explain-bash-extend-20261201"
    page = f"""<meta charset="utf-8">
<meta name="claude:viewport-fit-sides" content="cover">
<title>explain-bash Extension</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">

<style>{CSS}</style>

<div class="sheet">
<h1>The explain-script skill (before: explain-bash) now covers Python files, Makefiles and CMake files</h1>
<p class="meta">2026-12-01 · renamed to explain-script on 2026-12-02 · installed for Claude Code and for Codex · tested on 7 real files with 4 skill texts, and on 5 requests without a named skill</p>

<div class="short"><p><b>Short version.</b> The skill explain-script (named explain-bash until 2026-12-02, an instruction file that tells the agent how to explain
a script in plain English) now also covers Python files, Makefiles and CMake files, and its bash rules are unchanged. The
new part is one paragraph that applies the bash rules to the other file types, plus four rules for the cases where a file type
differs from bash. In the tests the agent picked the skill by itself for 4 of 4 requests on the new file types, and the answers
on 7 real files were as correct and as long as with the old text ({totals[NEW][1]} of {totals[NEW][2]} fact checks for both,
{n(means[3])} against {n(means[0])} words on average).</p></div>

<details><summary>Words used here</summary><ul>
<li><b>Skill</b>: a folder with a file <code>SKILL.md</code>. The file holds a description line and instructions. The agent reads the description of every skill and loads the instructions when a request fits.</li>
<li><b>Old text, installed text</b>: the skill file before this work and the one in use now. Drafts 1 and 2 are the two earlier versions of the new text.</li>
<li><b>Fact check</b>: one statement that a correct answer must contain. I graded each answer against the source file.</li>
<li><b>Run</b>: one fresh agent that reads one skill text and explains one file.</li>
<li><b>Target</b>: a thing that make or CMake builds, for example a program. The default target is the first one in a Makefile.</li>
<li><b>Library file</b>: a file that only defines functions for other files, and does no work when it is started.</li>
<li><b>Codex</b>: a second coding agent, which keeps its own copy of the skill.</li>
<li><b>Control</b>: a test file where no change is expected. The bash rules are identical in all four texts.</li>
</ul></details>

<h2>What the skill file holds now</h2>
<figure>
<div class="scroll"><div class="tree">
<div class="card"><h3>Bash rules</h3><p class="sz">270 words, every rule unchanged</p>
<ul><li>How to translate a command into a sentence</li><li>Structure: Purpose, then Main flow</li><li>Line by line mode</li></ul></div>
<div class="via">the same rules apply<svg viewBox="0 0 76 12" aria-hidden="true"><path d="M0 6H68" stroke="#74818e" stroke-width="1.4" fill="none"/><path d="M66 1.5L75 6L66 10.5Z" fill="#74818e"/></svg>read &quot;command&quot; as a statement, a make rule or a CMake call</div>
<div class="card new"><h3>Other file types</h3><p class="sz">new section of 272 words</p>
<ul><li><b>Shared paragraph.</b> How to read the bash rules for these files. An embedded shell command follows the bash rules.</li>
<li><b>Python, 1 rule.</b> A file that runs nothing is a library: &quot;What it provides&quot; replaces Main flow.</li>
<li><b>Makefile, 1 rule.</b> Main flow is what a plain <code>make</code> does, from the default target on. Then the targets that a user calls by name.</li>
<li><b>CMake, 2 rules.</b> Gather the commands about one target in one place. A file with functions only is a library.</li></ul></div>
</div></div>
<figcaption><b>Figure 1.</b> The two parts of the skill file. The file grew from 300 to 609 words. The other 37 new words are
one sentence that points to the new section, and the three new file types in the description line. The agent reads the
description line to decide when it picks the skill [Ref1].</figcaption>
</figure>

<h2>Three drafts: fewer rules gave the same result</h2>
<figure>
<div class="scroll">{narrowing()}</div>
<figcaption><b>Figure 2.</b> Bar length is the number of words added, to scale. <b>The bash rules already work on the other
file types once the text says that they apply.</b> Extra rules mostly made the answers longer. The four rules that stayed
are the cases where the bash rules give the wrong structure [Ref3].</figcaption>
</figure>

<h2>Test on 7 real files: old text against installed text</h2>
<figure>
<div class="legend"><span><i style="width:11px;height:11px;background:{C_OLD}"></i>old text (bash rules only)</span>
<span><i style="width:9px;height:9px;background:{C_NEW}"></i>installed text</span>
<span><i style="width:7px;height:7px;border:1.3px solid {C_DRAFT}"></i>drafts 1 and 2</span></div>
<div class="scroll">{svg}</div>
<figcaption><b>Figure 3.</b> One row per test file. In every run the agent was told to read one skill text and to follow it.
<b>The installed text gives answers of the same length as the old text.</b> Each difference per file is smaller than the
spread of the bash row, where all four runs used identical rules. One file shows a steady difference: all three new texts gave
a shorter answer for the Python library file (308 to 358 words) than the old text (488 words) [Ref3].</figcaption>
</figure>

<p>The fact checks do not separate the two texts. Each check is one statement that a correct answer must contain, for
example &quot;a plain <code>make</code> runs the target <code>deps</code>&quot;. The differences are in the structure of the answers [Ref4]:</p>
<div class="scroll"><table class="cmp"><thead><tr><th>Test file</th><th>Old text</th><th>Installed text</th></tr></thead><tbody>
<tr><td>Python, library file</td><td>A &quot;Main flow&quot; of 7 steps, for a file that runs nothing</td><td>&quot;What it provides&quot;, one entry per public function</td></tr>
<tr><td>CMake, builds a program</td><td>10 steps in the order of the file</td><td>6 steps, the commands gathered by subject</td></tr>
<tr><td>Makefile, plain rules</td><td>A plain <code>make</code> first, then the targets <code>run</code> and <code>clean</code></td><td>The same structure. The Makefile rule shows no effect on this file.</td></tr>
</tbody></table></div>

{trigger_section()}
<h2>Exact numbers</h2>
<div class="scroll">{table(cases, means, totals)}</div>
<p class="note">The two failed checks: the old text on the CMake file that builds a program does not say that CMake itself
compiles nothing. The installed text on the Python library file does not say that the order of the list is kept [Ref3].</p>

<h2>Not done and not tested</h2>
<ul class="tight">
<li>Each cell is one run. The bash row shows that the answer length varies by up to 431 words between runs with identical rules.</li>
<li>Line by line mode was tested on one Makefile. It was not tested on a Python file or a CMake file.</li>
<li>The answer to the single CMake command was not compared with the answer to a single bash command. So the bullets in it are not shown to come from the new part.</li>
<li>The answers are long with every skill text (358 to 1,406 words with the installed text). The cause is not measured.
Hypothesis: the general writing rules of the user and the reading of other repository files add the length. A run without those rules would test it.</li>
<li>The copy of the skill in the notebook repository still holds the old text. It was left as it is.</li>
<li>The rename of 2026-12-02 changed the skill name, the folder names and the title line. All tests on this page ran before it. The spelling &quot;explaination&quot; in the bash part is unchanged.</li>
</ul>
<h2>References</h2>
<ul class="refs">
<li>[Ref1] Installed skill: /home/jhan/.claude/skills/explain-script/SKILL.md and /home/jhan/.codex/skills/explain-script/SKILL.md (identical files, 53 lines, 609 words when tested, 610 words since the rename).</li>
<li>[Ref2] Copy of the skill files before the extension: /home/jhan/workspace/ai-runs/skills-backup-20261201/. Copy before the rename: /home/jhan/workspace/ai-runs/skills-backup-20261202/</li>
<li>[Ref3] Numbers of all 28 runs: {W}/summary.json. Checks and grades per run: {W}/iteration-3/</li>
<li>[Ref4] All answers side by side, old text against installed text: {W}/answers-old-vs-installed.html</li>
<li>[Ref5] The four skill texts: {W}/variants/ (k7 is the old text, m3 is draft 1, p9 is draft 2, t4 is the installed text). Test files and requests: {W}/cases.json</li>
<li>[Ref6] Trigger test, answers and skill calls per agent: {W}/runs/trigger/ and {W}/trigger.json</li>
</ul>
</div>
"""
    target = os.path.join(HERE, "explain-bash-extension.html")
    with open(target, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", target, len(page), "bytes")


if __name__ == "__main__":
    main()
