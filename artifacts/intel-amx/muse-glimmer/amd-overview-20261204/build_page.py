#!/usr/bin/env python3
"""amd-overview-20261204: build the result page of the prompt of 2026-12-04 21:25 UTC (out/index.html).

Words: tron = the inference program under test. Front = one line of work on the AMD slowdown of Muse Glimmer.
Inputs, all in data/:
  nightly_table.json   one record per nightly session of the two CI machines (read from the Talos service)
  fronts.json          facts of all work fronts with their sources (collected from the records of the sessions)
  tonight.json         read-out of the run window of 2026-12-04 on andoria-b1a3 (exec/kprefetch-pr-20261204/readout.py --json)
  content.py           the hand-written texts of the page (in this folder)
Usage: python3 -B build_page.py [--tonight FILE] [--out FILE]
"""
import html
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import svgkit as K  # noqa: E402

esc = html.escape


def load(name, default=None):
    p = os.path.join(HERE, "data", name)
    return json.load(open(p)) if os.path.exists(p) else default


def content():
    spec = importlib.util.spec_from_file_location("content", os.path.join(HERE, "content.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CSS = """
:root {
  /* Layout idea: one reading column of about 70 characters; charts and tables may use the full page width. */
  --paper: #f8f9fb; --panel: #ffffff; --ink: #18222d; --muted: #586675; --rule: #d9e0e8;
  --blue: #257de0; --orange: #f47230; --aqua: #00b894; --soft: #eef2f7; --amber: #a25c00; --amber-bg: #fff4dd;
  --body: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; --mono: "IBM Plex Mono", ui-monospace, Menlo, monospace;
  color-scheme: light;
}
* { box-sizing: border-box; }
html { background: var(--paper); }
body { margin: 0; background: var(--paper); color: var(--ink); font-family: var(--body); font-size: 16px; line-height: 1.5; }
main { max-width: 1120px; margin: 0 auto; padding: 28px 20px 64px; }
h1 { font-size: 30px; line-height: 1.2; margin: 0 0 6px; text-wrap: balance; font-weight: 600; }
h2 { font-size: 22px; line-height: 1.25; margin: 44px 0 10px; text-wrap: balance; font-weight: 600; border-top: 2px solid var(--ink); padding-top: 14px; }
h3 { font-size: 17px; margin: 28px 0 8px; font-weight: 600; text-wrap: balance; }
h4 { font-size: 15px; margin: 18px 0 6px; font-weight: 600; }
p, ul, ol { max-width: 72ch; margin: 8px 0; }
li { margin: 4px 0; }
.meta { color: var(--muted); font-size: 14px; }
blockquote.prompt { margin: 16px 0; padding: 12px 16px; background: var(--panel); border-left: 4px solid var(--ink); max-width: 84ch; font-family: var(--mono); font-size: 13.5px; white-space: pre-wrap; }
.item { font-family: var(--mono); font-size: 13px; color: var(--muted); margin: 0 0 4px; }
.short { background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px 18px; margin: 14px 0; max-width: 84ch; }
.short h2 { border: 0; margin: 0 0 6px; padding: 0; font-size: 17px; }
.short p { margin: 6px 0; max-width: none; }
details { background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; margin: 12px 0; max-width: 100%; }
details > summary { cursor: pointer; font-weight: 600; }
details > summary:focus-visible, a:focus-visible { outline: 2px solid var(--blue); outline-offset: 2px; }
details dl { display: grid; grid-template-columns: minmax(130px, 220px) 1fr; gap: 4px 16px; margin: 10px 0 4px; font-size: 14.5px; }
details dt { font-weight: 600; } details dd { margin: 0; }
figure { margin: 16px 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px 16px 10px; }
figure svg { width: 100%; height: auto; display: block; }
figcaption { font-size: 14px; color: var(--muted); margin-top: 8px; max-width: 90ch; }
figcaption b, .take b { color: var(--ink); }
.take { font-size: 15px; margin: 8px 0 0; max-width: 90ch; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 13.5px; margin: 0 0 6px; color: var(--ink); }
.legend span.sw { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }
.sw.slow { background: var(--orange); } .sw.fast { background: var(--blue); } .sw.night { background: var(--aqua); } .sw.ink { background: var(--ink); }
.tablewrap { overflow-x: auto; margin: 12px 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th, td { text-align: left; vertical-align: top; padding: 7px 10px; border-bottom: 1px solid var(--rule); }
th { font-weight: 600; background: var(--soft); }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; font-family: var(--mono); font-size: 13px; white-space: nowrap; }
th.num { white-space: normal; min-width: 64px; }
tr:last-child td { border-bottom: 0; }
code, .mono { font-family: var(--mono); font-size: 0.9em; }
pre { background: var(--panel); color: var(--ink); border: 1px solid var(--rule); padding: 14px 16px; border-radius: 6px; overflow-x: auto; font-family: var(--mono); font-size: 13px; line-height: 1.45; margin: 12px 0; }
pre .add { display: inline-block; min-width: 100%; background: #e3f4e6; color: #0d4f25; } pre .hunk { color: #1559a8; font-weight: 600; }
.chip { display: inline-block; padding: 1px 8px; border-radius: 10px; font-size: 12.5px; font-weight: 600; white-space: nowrap; border: 1px solid var(--ink); }
.chip.differs { background: var(--ink); color: #fff; }
.chip.same { background: var(--panel); color: var(--ink); }
.chip.open { background: var(--amber-bg); color: var(--amber); border-color: var(--amber); }
.chip.none { background: var(--soft); color: var(--muted); border-color: var(--rule); }
.grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; }
.grid2 > * { min-width: 0; }
.refs { font-size: 14px; } .refs li { margin: 3px 0; }
a { color: #1559a8; }
.warn { border-left: 4px solid var(--amber); background: var(--amber-bg); padding: 10px 14px; margin: 12px 0; max-width: 84ch; border-radius: 0 6px 6px 0; }
/* chart classes */
svg text { font-family: var(--body); fill: var(--ink); }
svg .tick { font-size: 11px; fill: var(--muted); font-variant-numeric: tabular-nums; }
svg .axis { font-size: 11.5px; fill: var(--muted); }
svg .rowname { font-size: 13px; font-weight: 600; }
svg .rowsub { font-size: 11.5px; fill: var(--muted); }
svg .ptitle { font-size: 13px; font-weight: 600; }
svg .val { font-size: 12px; font-variant-numeric: tabular-nums; font-family: var(--mono); }
svg .gap { font-size: 12px; font-weight: 600; }
svg .note { font-size: 12px; font-weight: 600; }
svg .grid { stroke: var(--rule); stroke-width: 1; }
svg .link { stroke: #8d9aa8; stroke-width: 2; }
svg .rule { stroke: var(--orange); stroke-width: 1.5; stroke-dasharray: 4 3; }
svg .dot { stroke: var(--panel); stroke-width: 2; }
svg .dot.slow { fill: var(--orange); } svg .dot.fast { fill: var(--blue); } svg .dot.night { fill: var(--aqua); }
svg .dot.era1, svg .dot.era2 { fill: var(--ink); }
svg .line { fill: none; stroke: var(--ink); stroke-width: 2; }
svg .zero { stroke: var(--ink); stroke-width: 1.2; } svg .whisker { stroke: #8d9aa8; stroke-width: 2; } svg .pt { stroke: var(--muted); stroke-width: 1.5; }
svg .mean { stroke: var(--muted); stroke-width: 1.5; stroke-dasharray: 5 4; }
svg .lane { fill: var(--soft); } svg .block { fill: var(--blue); } svg .block.tonight { fill: var(--orange); }
svg .lanename { font-size: 12.5px; font-weight: 600; } svg .lanefind { font-size: 11.5px; fill: var(--muted); }
@media (max-width: 560px) { details dl { grid-template-columns: 1fr; } h1 { font-size: 25px; } }
"""


def chip(v):
    v = v or "runs not complete"
    cls = "differs" if v.startswith("differs") else "same" if v == "same" else "open" if v == "open" else "none"
    return '<span class="chip %s">%s</span>' % (cls, esc(v))


def table(head, rows, num_cols=()):
    out = ['<div class="tablewrap"><table><thead><tr>']
    for i, h in enumerate(head):
        out.append('<th%s>%s</th>' % (' class="num"' if i in num_cols else "", h))
    out.append("</tr></thead><tbody>")
    for r in rows:
        out.append("<tr>" + "".join('<td%s>%s</td>' % (' class="num"' if i in num_cols else "", c) for i, c in enumerate(r)) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def nightly_section(C):
    t = load("nightly_table.json")
    panels, rows = [], []
    for dut, cpu in (("andoria-b1a3", "AMD EPYC 9654"), ("delphi-3bda", "Intel Xeon 6962P")):
        mine = sorted([r for r in t if r["dut"] == dut and r.get("glimmer")], key=lambda r: r["date"])
        xs = [r["date"] for r in mine]
        ys = [float(r["glimmer"]["tps"]) for r in mine]
        split = next(i for i, d in enumerate(xs) if d >= "2026-11-26")
        m1, m2 = sum(ys[:split]) / split, sum(ys[split:]) / (len(ys) - split)
        panels.append({"title": "%s (%s)" % (dut, cpu), "subtitle": "Muse Glimmer 30B, 8 users, tokens/s per user", "x": xs, "y": ys, "split": split,
                       "unit": "tokens/s per user", "digits": 2,
                       "note": "%.2f before PR 5022, %.2f with it: %+.2f %%" % (m1, m2, 100 * (m2 - m1) / m1)})
        for r in mine:
            rows.append([r["date"], dut, esc(r["tron_version"]), r["glimmer"]["tps"], (r.get("llama32") or {}).get("tps", "-")])
    fig = ('<figure><div class="legend"><span><span class="sw ink"></span>one nightly test</span><span>dashed grey line: mean of the nights before and of the nights with PR 5022</span>'
           '<span>dashed orange line: first nightly package with PR 5022 (2026-11-26)</span></div>%s<figcaption>%s</figcaption></figure>'
           % (K.line_panels(panels, label="Nightly decode rate of Muse Glimmer on the AMD and on the Intel CI machine, 2026-11-20 to 2026-12-04"), C.NIGHTLY_CAPTION))
    tab = "<details><summary>Table: all 30 nightly values</summary>%s</details>" % table(
        ["Night (UTC date)", "Machine", "tron package", "Muse Glimmer, 8 users (tokens/s per user)", "llama-3.1-8b, 32 users (tokens/s per user)"], rows, num_cols=(3, 4))
    return fig + tab


KIND_TEXT = {"b@slow": "base build, copy 1, slow place", "c@slow": "base build, copy 2, slow place", "f@slow": "fix build, copy 1, slow place",
             "g@slow": "fix build, copy 2, slow place", "b@fast": "base build, fast place", "f@fast": "fix build, fast place",
             "b@night": "base build, place of the nightly package", "f@night": "fix build, place of the nightly package"}


def tonight_group(g, C):
    """Dumbbell chart and tables of one cell and one measure."""
    cell, measure, unit = g["cell"], g["measure"], g["unit"]
    cmp_ = {c["no"]: c for c in g["comparisons"]}
    digits = 2 if measure == "pilot" else 3
    vunit = "us per layer" if measure == "pilot" else "tokens/s per user"
    title = "%s, %s" % (C.CELL_NAME[cell], "layer time (1 round with timers)" if measure == "pilot" else "decode rate (%s)" % C.COUNTED_NOTE.get(cell, "4 rounds, no timers"))
    out = ["<h4>%s</h4>" % esc(title)]
    places = C.PLACES[cell]
    if all(cmp_.get(n, {}).get("pairs") for n in (1, 2)):
        rows = []
        for n, name in ((1, "Base build"), (2, "Fix build")):
            c = cmp_[n]
            row = {"name": name, "sub": "%s, %d block passes" % ("tron main" if n == 1 else "tron main + prefetch request", c["pairs"]),
                   "a": (c["mean_a"], "slow", "slow place"), "b": (c["mean_b"], "fast", "fast place"),
                   "gap": "slow - fast: %+.2f %s: %s" % (c["mean"], unit, c["plain"].replace(", side A is", ",").replace("differs,", "differs, slow place is"))}
            night = g["kinds"].get(("b" if n == 1 else "f") + "@night")
            if night and night.get("mean") is not None:
                row["c"] = (night["mean"], "night", "place of the nightly package")
                # With a third dot the gap label stands right of the plot, where a long text is cut: short form.
                row["gap"] = "slow - fast: %+.2f %s (%s)" % (c["mean"], unit, c["plain"].split(",")[0])
            rows.append(row)
        third = ('<span><span class="sw night"></span>place of the nightly package (%s)</span>' % esc(places["night"])) if any(r.get("c") for r in rows) else ""
        out.append('<figure><div class="legend"><span><span class="sw slow"></span>slow place (%s)</span><span><span class="sw fast"></span>fast place (%s)</span>%s'
                   '<span>each dot: mean of the block passes of its row</span></div>%s<figcaption>%s</figcaption></figure>' % (
                       esc(places["slow"]), esc(places["fast"]), third,
                       K.dumbbell(rows, vunit, digits, title, better="low" if measure == "pilot" else "high", w=900, pad_left=300),
                       C.dumbbell_caption(g, cmp_)))
    rows, notes = [], []
    for c in g["comparisons"]:
        if c.get("pairs"):
            looks = "%d" % c["pairs"]
            if c.get("first_look"):
                fl = c["first_look"]
                looks = "8 (second look)"
                notes.append("Comparison %d was open after the first look of 4 block passes: %+.3f %s (%+.3f to %+.3f %s). By the rule it got 4 more block passes, and the table shows the read-out of all 8." % (
                    c["no"], fl["mean"], unit, fl["lo"], fl["hi"], unit))
            if c.get("extra"):
                ex = c["extra"]
                notes.append("Comparison %d was decided by the first look. Its kinds ran in the block passes %s too. With all %d pairs the mean is %+.3f %s (sd %.3f). This is information. The verdict of the first look stays." % (
                    c["no"], " to ".join(str(x) for x in (ex["passes"][0], ex["passes"][-1])), ex["pairs_all"], ex["mean_all"], unit, ex["sd_all"]))
            rows.append([str(c["no"]), esc(c["name"]), looks, ("%." + str(digits) + "f") % c["mean_a"], ("%." + str(digits) + "f") % c["mean_b"],
                         "%+.3f %s" % (c["mean"], unit), "%+.3f to %+.3f %s" % (c["lo"], c["hi"], unit), chip(c["plain"].replace(", side A is", ": A"))])
        else:
            rows.append([str(c["no"]), esc(c["name"]), "-", "-", "-", "-", "-", chip(None)])
    out.append(table(["No.", "Comparison (side A against side B)", "Block passes", "Side A", "Side B", "Mean of A - B", "97.5 % interval", "Verdict"],
                     rows, num_cols=(2, 3, 4, 5, 6)))
    out.append('<p class="meta">Values in %s. Limit of the rule: %s %s.</p>' % (esc(vunit), g["limit"], unit))
    if notes:
        out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % esc(n) for n in notes))
    # per kind and block pass
    passes = sorted({p for d in g["kinds"].values() for p in d["passes"]})
    kr = []
    for k in sorted(g["kinds"], key=lambda k: list(KIND_TEXT).index(k)):
        d = g["kinds"][k]
        at = dict(zip(d["passes"], d["values"]))
        kr.append([esc(KIND_TEXT[k]), str(d["setting"])] + [("%." + str(digits) + "f") % at[p] if p in at else "-" for p in passes]
                  + [("%." + str(digits) + "f") % d["mean"] if d["mean"] is not None else "-"])
    refs = ""
    for arm, r in sorted(g["refs"].items()):
        for q, rq in sorted((r.get("by_queue") or {"": r}).items()):
            if rq["values"]:
                refs += "<p>Reference runs of nightly package %s (%s)%s: %s us, span %s. %s</p>" % (
                    arm, C.PACKAGE[arm], (" in queue %s" % esc(q)) if q else "", ", ".join("%.2f" % v for v in rq["values"]),
                    "%.2f us" % rq["span"] if rq["span"] is not None else "-",
                    "The span is above the limit. By the rule the layer-time verdicts of this queue are not used." if rq["noisy"] else "The span is below the limit of %s us, so the queue is not noisy." % g["limit"])
    nc = "".join("<li>%s: %s</li>" % (esc(n["run"]), esc(n["why"])) for n in g["not_counted"])
    out.append("<details><summary>Table: every run (%s)</summary>%s%s%s</details>" % (
        esc(vunit), table(["Kind of run", "C library setting"] + ["Block pass %d" % p for p in passes] + ["Mean"], kr, num_cols=tuple(range(1, 3 + len(passes)))),
        refs, ("<p>Runs that do not count:</p><ul>%s</ul>" % nc) if nc else ""))
    return "\n".join(out)


def tonight_section(C, tonight):
    if not tonight:
        return '<p class="warn">No read-out file yet.</p>'
    order = [("G", "pilot"), ("G", "counted"), ("L", "pilot"), ("L", "counted")]
    groups = {(g["cell"], g["measure"]): g for g in tonight["groups"]}
    out = []
    if tonight.get("fake"):
        out.append('<p class="warn"><b>MADE-UP VALUES.</b> This page was built from test values of the read-out script. It is not a result.</p>')
    for key in order:
        if key in groups:
            out.append(tonight_group(groups[key], C))
    return "\n".join(out)


def explore_section(C, explore):
    """Exploring runs: other forms of the request at the slow place. A dot with a whisker per form, and a table."""
    if not explore:
        return ""
    out = []
    for q in explore["queues"]:
        left = {d["kind"]: d for d in q["differences"] if d["against"] == "b@fast"}
        vsfix = {d["kind"]: d for d in q["differences"] if d["against"] == "f@slow"}
        order = [k for k in C.EXPLORE_ORDER if k in left]
        if not order:
            continue
        rows = []
        for k in order:
            d = left[k]
            name, sub = C.EXPLORE_NAME[k]
            lo, hi = C.I2.mean_interval(d)
            rows.append({"name": name, "sub": sub, "value": d["mean"], "lo": lo, "hi": hi, "points": d["differences"],
                         "cls": "slow" if k == "b@slow" else "fast" if k == "f@slow" else "night",
                         "tag": "%+.2f us" % d["mean"]})
        title = "Layer time at the slow place minus the base build at the fast place, by form of the request (%s)" % C.CELL_NAME[q["cell"]]
        out.append("<h4>%s</h4>" % esc(C.EXPLORE_TITLE[q["queue"]]))
        out.append('<figure><div class="legend"><span><span class="sw slow"></span>base build, no request</span><span><span class="sw fast"></span>fix build</span>'
                   '<span><span class="sw night"></span>exploring build</span><span>dot: mean of the block passes; small ticks: single block passes; line: 97.5 %% interval of the mean</span></div>%s<figcaption>%s</figcaption></figure>' % (
                       K.dot_interval(rows, "us per layer above the base build at the fast place (0 = no loss left)", 2, title,
                                      zero_label="base build at the fast place"), C.EXPLORE_CAPTION[q["queue"]]))
        trows = []
        for k in order:
            d, v, kd = left[k], vsfix.get(k), q["kinds"].get(k, {})
            name, sub = C.EXPLORE_NAME[k]
            trows.append(["%s<br><span class=\"meta\">%s</span>" % (esc(name), esc(sub)),
                          "%.2f" % kd["mean"] if kd.get("mean") is not None else "-", str(len(d["differences"])),
                          "%+.2f" % d["mean"], "%+.2f to %+.2f" % C.I2.mean_interval(d),
                          ("%+.2f" % v["mean"]) if v else "-", ("%+.2f to %+.2f" % C.I2.mean_interval(v)) if v else "-"])
        out.append(table(['<span style="display:inline-block;min-width:230px">Form of the request</span>', "Layer time, slow place", "Passes", "Left of the loss", "97.5 % interval",
                          "Against the fix build", "97.5 % interval"], trows, num_cols=(1, 2, 3, 4, 5, 6)))
        out.append('<p class="meta">All values in us per layer. Exploring runs: no rule and no verdict. "Left of the loss": the form at the slow place minus the base build at the fast place, '
                   'paired inside a block pass. Interval: the 97.5 % interval of the mean of the pair differences (mean plus and minus 2.09 times their standard deviation for 4 block passes), as in the rule of the test.</p>')
    return "\n".join(out)


def code_html(C):
    """The code change with its surrounding code, from data/final.diff (git diff -U14 of the PR work tree)."""
    p = os.path.join(HERE, "data", "final.diff")
    if not os.path.exists(p):
        return '<p class="warn">The diff file is missing.</p>'
    lines = open(p).read().split("\n")
    # Keep the include hunk short: the added line with two lines around it. Keep the loop hunk whole.
    out, hunk, keep = [], 0, []
    for ln in lines:
        if ln.startswith("@@"):
            hunk += 1
            keep.append(('<span class="hunk">%s</span>' % esc(ln)))
            continue
        if hunk == 0:
            continue
        keep.append(('<span class="add">%s</span>' % esc(ln)) if ln.startswith("+") else esc(ln))
    first = keep.index(next(k for k in keep if "cstdint" in k))
    second = next(i for i, k in enumerate(keep) if i > 0 and k.startswith('<span class="hunk">'))
    body = keep[:1] + ["  ..."] + keep[first - 2:first + 3] + ["  ..."] + keep[second:]
    return getattr(C, "CODE_INTRO", "") + "<pre>%s</pre>" % "\n".join(body).rstrip() + getattr(C, "CODE_AFTER", "")


def lanes(fronts, C):
    """Work fronts over the days: one lane per front, one block per active day."""
    import datetime as dt
    days = []
    d = dt.date(2026, 11, 25)
    while d <= dt.date(2026, 12, 5):
        days.append(d.isoformat()); d += dt.timedelta(days=1)
    w, left, right, top, lane_h = 1080, 300, 14, 30, 40
    h = top + lane_h * len(fronts) + 12
    colw = (w - left - right) / len(days)
    out = [K.svg_open(w, h, "Work fronts on the AMD slowdown over the days 2026-11-25 to 2026-12-05")]
    for i, day in enumerate(days):
        x = left + colw * i
        out.append(K.text(x + colw / 2, 14, day[5:], "tick", "middle"))
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="grid"/>' % (x, top - 8, x, h - 8))
    for j, f in enumerate(fronts):
        y = top + lane_h * j
        out.append('<rect x="%d" y="%.1f" width="%.1f" height="%d" class="lane" rx="3"/>' % (left, y + 4, w - left - right, lane_h - 10))
        out.append(K.text(6, y + 17, C.LANE_NAME.get(f["id"], f["title"])[:44], "lanename"))
        out.append(K.text(6, y + 31, C.LANE_FIND.get(f["id"], "")[:52], "lanefind"))
        for day in f.get("active_days", []):
            if day in days:
                i = days.index(day)
                out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%d" class="block%s" rx="3"><title>%s: %s</title></rect>' % (
                    left + colw * i + 2, y + 7, colw - 4, lane_h - 16, " tonight" if f["id"] == C.TONIGHT_ID else "", esc(f["title"]), day))
    out.append("</svg>")
    return "\n".join(out)


def build(tonight_file=None, out_file=None):
    C = content()
    tonight = json.load(open(tonight_file)) if tonight_file else load("tonight.json")
    fronts = load("fronts.json")
    parts, entries = [], []
    parts.append("<h1>%s</h1>" % esc(C.TITLE))
    parts.append('<p class="meta">%s</p>' % C.META)
    parts.append('<p class="meta">The prompt that this page answers:</p><blockquote class="prompt">%s</blockquote>' % esc(C.PROMPT))
    parts.append('<section class="short"><h2>Short version</h2>%s</section>' % C.SHORT)
    parts.append("<details><summary>Words used here</summary><dl>%s</dl></details>" % "".join("<dt>%s</dt><dd>%s</dd>" % (esc(a), b) for a, b in C.WORDS))
    # item 1
    parts.append('<h2 id="item-1"><span class="item">Prompt item 1</span><br>%s</h2>' % esc(C.ITEM1))
    parts.append(C.ITEM1_INTRO)
    parts.append("<h3>What the nightly test shows</h3>")
    parts.append(nightly_section(C))
    if fronts:
        fl = [f for f in fronts["fronts"]]
        parts.append("<h3>The work fronts over time</h3>")
        parts.append('<figure><div class="legend"><span>one block: a day with runs or written results of this front</span></div>%s<figcaption>%s</figcaption></figure>' % (lanes(fl, C), C.LANES_CAPTION))
        entries, ref = C.source_refs(fronts, len(C.REFS) + 1)
        parts.append(C.fronts_html(fronts, table, chip, ref))
    else:
        parts.append('<p class="warn">The facts of the work fronts are not collected yet.</p>')
    # item 2
    parts.append('<h2 id="item-2"><span class="item">Prompt item 2</span><br>%s</h2>' % esc(C.ITEM2))
    parts.append(C.ITEM2_ANSWER)
    if fronts and hasattr(C, "candidates_html"):
        parts.append("<h3>The candidate fixes of all fronts</h3>")
        parts.append(getattr(C, "CANDIDATES_INTRO", ""))
        parts.append(C.candidates_html(fronts, table, ref, getattr(C, "VERDICT_B", "DRAFT")))
    parts.append("<h3>The fix as code</h3>")
    parts.append(C.CODE if C.CODE != "<p>DRAFT</p>" else code_html(C))
    parts.append("<h3>Test of the fix on andoria-b1a3, 2026-12-04 and 2026-12-05</h3>")
    parts.append(C.TONIGHT_INTRO)
    parts.append(tonight_section(C, tonight))
    parts.append(C.TONIGHT_AFTER)
    if getattr(C, "EXPLORE_INTRO", ""):
        parts.append("<h3>Exploring: other forms of the request</h3>")
        parts.append(C.EXPLORE_INTRO)
        parts.append(explore_section(C, load("explore-readout.json")))
        parts.append(getattr(C, "EXPLORE_AFTER", ""))
        parts.append(C.vform_html(table) if hasattr(C, "vform_html") else "")
    parts.append(C.rest_html(table) if hasattr(C, "rest_html") else C.REST)
    parts.append('<h2 id="references">References</h2><ol class="refs">%s</ol>' % "".join('<li id="ref%d">%s</li>' % (i + 1, r) for i, r in enumerate(list(C.REFS) + entries)))
    page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;600&display=swap">
<style>%s</style></head><body><main>
%s
</main></body></html>
""" % (esc(C.TITLE), CSS, "\n".join(parts))
    out_file = out_file or os.path.join(HERE, "out", "index.html")
    open(out_file, "w").write(page)
    print("wrote %s: %d bytes" % (out_file, len(page)))


if __name__ == "__main__":
    a = sys.argv[1:]
    build(a[a.index("--tonight") + 1] if "--tonight" in a else None, a[a.index("--out") + 1] if "--out" in a else None)
