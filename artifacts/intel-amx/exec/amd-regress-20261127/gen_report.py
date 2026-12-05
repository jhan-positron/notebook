#!/usr/bin/env python3
"""amd-regress-20261127: build the result page (HTML, light theme) from the result files.

Words: level L3 = runtron with our own builds. Level L2 = the rinzler file of a nightly package or of our own
build, started by hand, with the load and the read-out of the nightly test. Arm = one binary under test. Look = the
analysis after 4 passes (first look) or after 8 passes (second look), with the decision rule of section 4.7 of the
plan (analyze.py).

Usage: python3 -B gen_report.py ["state of the page"]   (writes exec/results/amd-regress-20261127/report.html)
The text blocks are in report_text.py. Every number of the page comes from a result file.
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_charts as C  # noqa: E402
import report_data as D  # noqa: E402

E = html.escape


def pct(v, digits=2):
    return ("%+.*f %%" % (digits, v)).replace("-", "−")


def interval(r, digits=2):
    return ("%+.*f %% to %+.*f %%" % (digits, r["lo"], digits, r["hi"])).replace("-", "−")


def pair_table(a, cells, pairs, names):
    """Exact numbers of the pairs of an analysis: one row per cell and pair."""
    rows = []
    for cell in cells:
        c = a["cells"].get(cell)
        if not c:
            continue
        for key in pairs:
            r = c["pairs"].get(key)
            if not r or "lo" not in r:
                continue
            cls = {"loss": "bad", "gain": "bad", "open": "open"}.get(r["verdict"], "ok")
            rows.append("<tr><td>%s</td><td>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%.2f %%</td><td class=n>%s</td>"
                        "<td><span class=\"pill %s\">%s</span></td><td>%s</td></tr>" % (
                            E(names.get(cell, cell)), E(r["label"]), pct(r["mean"]), interval(r), r["sd"],
                            " ".join(pct(d).replace(" %", "") for d in r["diffs"]), cls, E(r["verdict"]), E(r["sign"])))
    return ("<table><tr><th>Cell</th><th>Pair (second arm against first arm)</th><th>Mean difference</th><th>97.5 % interval</th>"
            "<th>sd</th><th>Per pass (%)</th><th>Verdict</th><th>Against 0</th></tr>" + "".join(rows) + "</table>")


def rate_table(a, cells, names, arm_names):
    rows = []
    for cell in cells:
        c = a["cells"].get(cell)
        if not c:
            continue
        for arm, r in c["rates"].items():
            vals = [r[k] for k in sorted(r, key=int)]
            rows.append("<tr><td>%s</td><td>%s</td><td class=n>%.3f</td><td class=n>%s</td></tr>" % (
                E(names.get(cell, cell)), E(arm_names.get(arm, arm)), sum(vals) / len(vals), " ".join("%.3f" % v for v in vals)))
    return "<table><tr><th>Cell</th><th>Arm</th><th>Mean (TPS)</th><th>Per pass (TPS)</th></tr>" + "".join(rows) + "</table>"


def build(state=None):
    import datetime
    import report_text as T
    state = state or (sys.argv[1] if len(sys.argv) > 1 else "tests still run")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    page = T.page(C, D, sys.modules[__name__]).replace("__STATE__", "%s, built %s" % (html.escape(state), stamp))
    left = sorted(set(re.findall(r"__[A-Z0-9_]+__", page)))
    assert not left, left
    out = D.RES / "report.html"
    out.write_text(page)
    print("wrote", out, len(page), "bytes")


if __name__ == "__main__":
    build()
