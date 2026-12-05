#!/usr/bin/env python3
"""gen_capture_page.py - write the result page of the Intel capture of 2026-12-04 on delphi-3b35 (record
../intel-capture.md): one HTML file with a light theme, in the two-part layout of an investigation report.

Words: capture = CPU counters and load samples taken with perf while a test runs. Read-out = the stored output of
a read-out script (JSON and text). Slow and fast side = the two array places that a capture compares.

Rules of this generator:
- Every number of a chart or a table is read from a stored read-out. The text of the page is in capture_text.py
  beside this file. A text names a number as {name}. A name that no reader declared stops the generator.
- A read-out that does not exist gives "no read-out yet" in its place.
- CAPTURE_INPUTS names another results folder. It is for layout trials with stand-in numbers, never for the page
  itself. The page then carries a red mark.

Usage: gen_capture_page.py [output file]
Check of the print layout: python3 -B exec/intel-amd-diff-20261202/print_check.py <page>
"""
import html
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TASK = os.path.dirname(HERE)
EXEC = os.path.dirname(TASK)
RES = os.path.join(EXEC, "results", "intel-amd-followup-20261203")
RD = os.environ.get("CAPTURE_INPUTS") or os.path.join(RES, "delphi-3b35")
STAND_IN = bool(os.environ.get("CAPTURE_INPUTS"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RES, "intel-capture-result.html")
sys.path.insert(0, HERE)
import capture_chart as CC  # noqa: E402

NO_READOUT = "no read-out yet"

# Short labels of the measures. A counter measure is a count per 1,000 K-row reads.
LABELS = {
    "visit_time": "visit time without perf, ns",
    "ctr_cycles": "clock cycles",
    "ctr_instructions": "instructions",
    "ctr_l1_hit": "loads served by L1",
    "ctr_l1_miss": "loads that missed L1",
    "ctr_fb_hit": "loads that found their line in a fill buffer",
    "ctr_l2_miss": "loads that missed L2",
    "ctr_l3_miss": "loads that missed L3",
    "ctr_bound_on_loads": "cycles stopped, a load outstanding",
    "ctr_stlb_hit": "loads that missed the first TLB level",
    "ctr_walk_done": "completed page walks for loads",
    "ctr_walk_active": "cycles with a page walk in work",
    "ctr_stalls_total": "cycles in which execution stood still",
    "ctr_addr_alias": "loads blocked: store with the same low 12 bits",
    "ctr_store_fwd_blk": "loads blocked: store not forwarded",
    "ctr_stalls_l1d_miss": "cycles stopped, an L1 miss outstanding",
    "ctr_fb_full": "cycles without a free fill buffer",
    "ctr_cycles_mem_any": "cycles with a load outstanding",
    "k_not_l1": "K-row loads not served by L1, %",
    "k_beyond_lfb": "K-row loads served by L2, L3 or memory, %",
    "k_stlb_miss": "K-row loads that missed both TLB levels, %",
    "k_blocked": "K-row loads blocked by a store, %",
    "k_cache_lat": "cache latency of a K-row load, cycles",
    "k_instr_lat": "instruction latency of a K-row load, cycles",
    "k_l1_miss_precise": "K-row loads that missed L1, per 1,000 (precise)",
    "k_dtlb_miss_precise": "K-row loads: first TLB level missed, per 1,000",
}
ORDER = ["visit_time", "ctr_cycles", "ctr_l1_miss", "ctr_fb_hit", "ctr_l2_miss", "ctr_l3_miss", "ctr_stlb_hit", "ctr_walk_done", "ctr_addr_alias",
         "k_not_l1", "k_beyond_lfb", "k_cache_lat", "k_instr_lat", "k_l1_miss_precise", "k_dtlb_miss_precise",
         "ctr_stalls_l1d_miss", "ctr_bound_on_loads", "ctr_cycles_mem_any", "ctr_stalls_total", "ctr_fb_full", "ctr_walk_active", "ctr_store_fwd_blk",
         "ctr_l1_hit", "ctr_instructions", "k_stlb_miss", "k_blocked"]


def esc(t):
    return html.escape(str(t), quote=True)


def load(rel):
    """A stored JSON read-out, or None."""
    path = os.path.join(RD, rel)
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return None


def read_text(rel):
    try:
        return open(os.path.join(RD, rel), errors="replace").read()
    except OSError:
        return None


def rows_of(measures, order=ORDER, labels=LABELS, only_main=False):
    """[(label, measure, main)] in the order of the page."""
    names = [n for n in order if n in measures] + [n for n in measures if n not in order]
    out = []
    for n in names:
        m = measures[n]
        if only_main and not (m.get("main") or n == "visit_time"):
            continue
        out.append((labels.get(n, m.get("title", n)), m, bool(m.get("main"))))
    return out


def figure(chart, take, caption, legend=True):
    return '<figure>%s%s<p class="take">%s</p><figcaption>%s</figcaption></figure>' % (CC.LEGEND if legend else "", chart, take, caption)


def table(head, rows, num_from=1, cls=""):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i >= num_from else "", esc(c)) for i, c in enumerate(head))
    tr = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i >= num_from else "", c) for i, c in enumerate(r)) for r in rows)
    return '<div class="scroll"><table%s><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (' class="%s"' % cls if cls else "", th, tr)


class Numbers(dict):
    """The numbers that the text may name as {name}. Every entry has a source text for the record."""

    def __init__(self):
        super().__init__()
        self.how = {}
        self.used = []

    def put(self, name, value, source):
        self[name] = value
        self.how[name] = source

    def __missing__(self, name):
        raise KeyError("the text names {%s}, and no reader declared it" % name)

    def fill(self, text):
        import re
        for n in re.findall(r"\{([a-zA-Z0-9_]+)\}", text):
            if n not in self.used:
                self.used.append(n)
        return text.format_map(self)


CSS = """
:root { --bg: #fbfcfd; --ink: #1b1f24; --muted: #5b6570; --rule: #dfe4ea; --panel: #ffffff; --note: #f3f6f9; --intel: #257de0;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif; --display: "Space Grotesk", "Inter", system-ui, sans-serif; }
html { color-scheme: light; } body { margin: 0; padding: 0; background: var(--bg); color: var(--ink); font-family: var(--body); font-size: 15px; line-height: 1.55; }
.wrap { max-width: 900px; margin: 0 auto; padding-block: 28px 56px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: flex; flex-direction: column; gap: 26px; }
header { display: flex; flex-direction: column; gap: 8px; }
h1 { font-family: var(--display); font-size: 28px; line-height: 1.2; margin: 0; text-wrap: balance; }
h2 { font-family: var(--display); font-size: 19px; margin: 0 0 8px; text-wrap: balance; }
h3 { font-family: var(--display); font-size: 15px; margin: 6px 0 0; }
section { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
p { margin: 0; max-width: 76ch; } ul, ol { margin: 0; padding-left: 20px; max-width: 76ch; } li { margin: 3px 0; }
.meta { color: var(--muted); font-size: 13px; }
.short { background: var(--note); border-left: 4px solid var(--intel); padding: 12px 16px; border-radius: 4px; gap: 4px; }
figure { margin: 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
figure .scroll > svg { width: 100%; height: auto; display: block; font-family: var(--body); font-variant-numeric: tabular-nums; min-width: 640px; }
figcaption { color: var(--muted); font-size: 13px; }
.take { font-weight: 600; }
.legend2 { display: flex; gap: 6px 18px; flex-wrap: wrap; font-size: 12.5px; color: var(--ink); }
.legend2 span { display: inline-flex; align-items: center; gap: 6px; }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%; }
th, td { text-align: left; padding: 5px 10px 5px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-weight: 600; } td.num, th.num { text-align: right; }
table.cmp { font-size: 12px; } table.cmp td.num { white-space: normal; }
details { border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; background: var(--panel); }
details > ul, details > div { margin-top: 10px; }
summary { cursor: pointer; font-weight: 600; }
pre { margin: 0; font-size: 12.5px; line-height: 1.4; background: var(--note); padding: 10px 12px; border-radius: 4px; overflow-x: auto; }
code { font-size: 12.5px; background: var(--note); padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
blockquote { margin: 0; }
#tip { position: fixed; pointer-events: none; background: var(--ink); color: #ffffff; font-size: 12px; padding: 6px 9px; border-radius: 4px; max-width: 340px; z-index: 5; }
.hit:hover { fill-opacity: 0.06; fill: #1b1f24; }
.standin { border: 3px solid #b3261e; color: #b3261e; font-weight: 700; padding: 8px 14px; border-radius: 4px; }
.prompt { border-left: 3px solid var(--muted); background: var(--note); border-radius: 3px; padding: 6px 12px; font-size: 13px; }
.prompt .pt { font-weight: 600; } .prompt p.q { color: var(--ink); }
.part1 { display: flex; flex-direction: column; gap: 12px; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 22px 26px 16px; min-width: 0; }
.part1 h1 { font-size: 22px; } .part1 h2 { font-size: 15.5px; margin: 0; }
.endpart { display: flex; align-items: center; gap: 12px; font-family: var(--display); font-weight: 600; font-size: 13px; margin-top: 2px; }
.endpart::before, .endpart::after { content: ""; flex: 1; border-top: 2px solid var(--ink); }
.parthead h2 { font-size: 24px; margin: 0; }
.flow { font-size: 12.5px; }
@page { size: letter; margin: 0.5in; }
@media print {
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  body { background: #ffffff; font-size: 11.5px; line-height: 1.3; }
  .wrap { display: block; max-width: none; padding: 0; } .wrap > * { margin-bottom: 14px; }
  .part1 { border: 0; border-radius: 0; padding: 0; gap: 7px; } .part1 h1 { font-size: 17px; } .part1 h2 { font-size: 12.5px; }
  .part1 figure { padding: 6px 8px; gap: 3px; } .part1 figcaption, .part1 .legend2 { font-size: 10px; } .part1 .take { font-size: 10.6px; }
  .prompt { font-size: 10.4px; padding: 3px 10px; } .meta { font-size: 10px; }
  .parthead { break-before: page; }
  .scroll { overflow: visible; } figure .scroll > svg { min-width: 0; }
  table { font-size: 9.6px; } table.cmp { font-size: 8.8px; } th, td { padding: 2px 6px 2px 0; }
  pre { white-space: pre-wrap; font-size: 8.6px; } p, ul, ol { max-width: none; }
  figure, tr { break-inside: avoid; } h2, h3 { break-after: avoid; break-inside: avoid; }
  details > ul, details > div { display: block; }
  #tip { display: none; }
}
"""

SCRIPT = """
(function () {
  var tip = document.getElementById('tip');
  function show(e) { var t = e.target.getAttribute && e.target.getAttribute('data-tip'); if (!t) { tip.hidden = true; return; }
    tip.textContent = t; tip.hidden = false;
    var x = Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8), y = e.clientY + 16;
    if (y + tip.offsetHeight > window.innerHeight - 8) { y = e.clientY - tip.offsetHeight - 10; }
    tip.style.left = Math.max(8, x) + 'px'; tip.style.top = Math.max(8, y) + 'px'; }
  document.addEventListener('mousemove', show);
  document.addEventListener('click', show);
  document.addEventListener('mouseleave', function () { tip.hidden = true; });
})();
"""


def load_text_module(name="capture_text"):
    path = os.path.join(HERE, name + ".py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    made = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    D = {"kvcap": load("hello-cap3/kvcap-readout.json"), "pair": load("hello-cap3/kvpair-readout.json"), "pairph": load("hello-cap3/kvpair-readout-posthoc.json"),
         "tron": load("tron-cap/icap-readout.json"),
         "c4": load("hello-cap/perf-c4-L4.json"), "c3": load("hello-cap/perf-c3-L3.json"),
         "m4": load("hello-cap/mem-m4-L4.json"), "m3": load("hello-cap/mem-m3-L3.json")}
    T = load_text_module()
    N = Numbers()
    N.put("made", made, "the clock of the machine that made the page")
    if T is None:   # no text yet: a plain page with every chart and table, for a look at the layout
        parts = ['<header><h1>Intel capture: layout trial</h1><p class="meta">made %s</p></header>' % made]
        if D["kvcap"]:
            for q, ms in D["kvcap"]["measures"].items():
                rows = rows_of(ms)
                parts.append("<section><h2>Copy load, qsrc at %s</h2>%s%s</section>" % (
                    esc(q), figure(CC.chart(rows, "slow against fast W place, qsrc at %s" % q), esc(D["kvcap"]["verdict"].get(q, "")), "counters: per 1,000 K-row reads"), CC.table(rows)))
        if D["tron"]:
            rows = rows_of(D["tron"]["measures"])
            parts.append("<section><h2>tron</h2>%s%s</section>" % (figure(CC.chart(rows, "tron, slow against fast offset"), esc(str(D["tron"].get("verdict"))), ""), CC.table(rows)))
    else:
        parts = T.build(D, N, sys.modules[__name__])
    page = ['<!DOCTYPE html>', '<html lang="en">', '<head>', '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
            '<title>%s</title>' % esc(getattr(T, "TITLE", "Intel capture: layout trial")), '<meta name="claude:viewport-fit-sides" content="cover">',
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">',
            "<style>%s</style>" % CSS, '</head>', '<body>', '<div class="wrap">']
    if STAND_IN:
        page.append('<p class="standin">LAYOUT TEST WITH STAND-IN NUMBERS. This page must not be published.</p>')
    page += parts
    page += ["</div>", '<div id="tip" hidden></div>', "<script>%s</script>" % SCRIPT, '</body>', '</html>']
    open(OUT, "w", encoding="utf-8").write("\n".join(page) + "\n")
    print("wrote %s (%d bytes)" % (OUT, os.path.getsize(OUT)))
    print("read-outs found: %s; not there: %s" % (", ".join(k for k, v in D.items() if v) or "none", ", ".join(k for k, v in D.items() if not v) or "none"))
    if N.used:
        with open(os.path.splitext(OUT)[0] + "-numbers.tsv", "w", encoding="utf-8") as f:
            f.write("# Every number that the text of the page names, in the order of its first use. Made %s by gen_capture_page.py.\n" % made)
            f.write("name\tvalue\tsource\n")
            for n in N.used:
                f.write("%s\t%s\t%s\n" % (n, N[n], N.how.get(n, "")))


if __name__ == "__main__":
    main()
