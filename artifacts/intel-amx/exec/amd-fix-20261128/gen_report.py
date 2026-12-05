#!/usr/bin/env python3
"""amd-fix-20261128: build the result page (HTML, light theme) from the result files.

Words: tron = the inference program under test. Pilot run = a run with tron's own attention timers. Layer time = the
time of one software-attention layer in microseconds (us). Scan = one pilot run per setting; it decides nothing.
Pilot comparison = 4 or 8 fresh pairs of pilot runs with a 97.5 % interval. Counted pass = every arm runs a cell
once, with the read-out of the nightly test.

Usage: python3 -B gen_report.py        (writes exec/results/amd-fix-20261128/report.html)
The texts that change with every stage (the short version, the state of the steps, what was not run, the open
decisions) are in report_state.py. Every number of the page comes from a result file. A section whose result file
does not exist yet is left out or says "not run yet".
"""
import datetime
import glob
import html
import json
import os
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report_charts as C  # noqa: E402
import report_state as S  # noqa: E402

RES = Path("/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128")
T_HOST = "andoria-11"
L2 = RES / T_HOST / "l2"
E = html.escape


def load(path):
    p = RES / path
    return json.loads(p.read_text()) if p.exists() else None


def num(v, digits=1):
    return ("%.*f" % (digits, v)).replace("-", "−")


def signed(v, digits=2, unit=""):
    return (("%+.*f" % (digits, v)) + (" " + unit if unit else "")).replace("-", "−")


def pill(text, cls):
    return '<span class="pill %s">%s</span>' % (cls, E(text))


def table(head, rows, cls=""):
    return ('<div class="scroll"><table class="%s"><tr>%s</tr>%s</table></div>' % (
        cls, "".join("<th>%s</th>" % h for h in head),
        "".join("<tr>%s</tr>" % "".join("<td%s>%s</td>" % ((' class="n"' if isinstance(c, tuple) else ""), c[0] if isinstance(c, tuple) else c)
                                        for c in r) for r in rows)))


def n(v):
    """A numeric table cell."""
    return (v,)


# ---------------------------------------------------------------- load of the machine, from the run records
def run_loads(host):
    """Per run record of a host: busy share and largest foreign process before and after the run."""
    out = []
    for rec in sorted(glob.glob(str(RES / host / "l2" / "*__*__p*.txt"))):
        text = open(rec, errors="replace").read()
        a = re.search(r"busy_all=([0-9.]+)%.*?foreign_max=([0-9.]+)%", text)
        b = re.search(r"load after the run: busy_all=([0-9.]+)%.*?foreign_max=([0-9.]+)%", text)
        if a:
            out.append({"run": os.path.basename(rec)[:-4], "busy": float(a.group(1)), "foreign": float(a.group(2)),
                        "busy_after": float(b.group(1)) if b else None, "foreign_after": float(b.group(2)) if b else None,
                        "ok": os.path.exists(rec[:-4] + ".ok")})
    return out


def chain_counts(host):
    p = RES / host / "l2-chain.log"
    if not p.exists():
        return None
    t = p.read_text(errors="replace")
    return {"refused": len(re.findall(r"refused \(try", t)), "void": len(re.findall(r"void: foreign load", t)),
            "failed": len(re.findall(r"end \S+ rc=1\b", t)), "runs_ok": len(re.findall(r"end \S+ rc=0\b", t))}


def load_section():
    rows = []
    for host in (T_HOST, "andoria-07"):
        runs = [r for r in run_loads(host) if r["ok"]]
        cc = chain_counts(host)
        if not runs or not cc:
            continue
        busy = [r["busy"] for r in runs]
        fa = [r["foreign_after"] for r in runs if r["foreign_after"] is not None]
        rows.append([E(host), n(str(len(runs))), n("%s %% to %s %%" % (num(min(busy), 2), num(max(busy), 2))),
                     n("%s %%" % num(max(r["foreign"] for r in runs), 1)), n("%s %%" % num(max(fa), 1) if fa else "not recorded"),
                     n(str(cc["refused"])), n(str(cc["void"])), n(str(cc["failed"]))])
    t = table(["Machine", "Complete runs", "All CPUs busy before a run", "Largest process of another account before a run (of one CPU)",
               "The same after a run", "Refused starts", "Void runs", "Failed attempts"], rows) if rows else "<p>No run record yet.</p>"
    d = (RES / "delphi-3b35" / "rt-results.txt")
    extra = ""
    if d.exists():
        ours = [float(x) for x in re.findall(r"our_app_cores_busy=([0-9.]+)%", d.read_text())]
        s0 = [float(x) for x in re.findall(r"socket0_busy=([0-9.]+)%", d.read_text())]
        refused = len(re.findall(r"RUN-REFUSED", d.read_text()))
        if ours:
            extra = ("<p>delphi-3b35 (Intel test machine, %d runtron runs so far): our application CPUs were %s %% to %s %% busy before a "
                     "run, and the CPU socket of the other users was %s %% to %s %% busy. Refused starts: %d [Ref6].</p>" % (
                         len(ours), num(min(ours), 1), num(max(ours), 1), num(min(s0), 1), num(max(s0), 1), refused))
    return t + extra


# ---------------------------------------------------------------- S1
def scan_points(scan, arm):
    a = scan["arms"].get(arm)
    return sorted((int(k), v) for k, v in a["points"].items()) if a else []


def s1_section():
    pos = load("%s/l2/logs/s1a-positions.json" % T_HOST)
    scan = load("%s/l2/logs/s1b-scan.json" % T_HOST)
    out = []
    if pos:
        rows = []
        for r in pos:
            sp = r["sp"]
            rows.append(["nightly file %s" % r["arm"], n(str(sp[0]["mod4096"])), n("%d of %d" % (sum(1 for s in sp if s["mod4096"] == sp[0]["mod4096"]), len(sp))),
                         n("%d to %d" % (min(s["samples"] for s in sp), max(s["samples"] for s in sp))),
                         n("%s us" % num(r["sw"], 1))])
        out.append("<h3>S1a. Where the worker stack frames lie at the default setting</h3>")
        out.append(table(["File", "Sampled position (bytes)", "Engines with that position", "Samples inside the kernel, per engine",
                          "Layer time of this run (with the sampler)"], rows))
        out.append("<p>The plan predicted position 384 for nightly file x. The sample confirms it. So the position formula of the plan "
                   "holds for both commits in this kernel, with the constant 256 [Ref2].</p>")
    if scan:
        px, py = scan_points(scan, "x"), scan_points(scan, "y")
        allv = [v for _, v in px + py]
        if allv:
            lo, hi = 10 * int(min(allv) // 10), 10 * (int(max(allv) // 10) + 1)
            marks = [{"x": scan["arms"]["x"]["default_position"], "text": "file x at its default (384)", "series": 0, "row": 1},
                     {"x": scan["arms"]["y"]["default_position"], "text": "file y at its default (2304)", "series": 1, "row": 0}]
            sel = scan["arms"]["y"].get("selected_fastest")
            if sel is not None and S.S1B_COMPLETE:
                marks.append({"x": sel, "text": "selected for file y (%d)" % sel, "series": 1, "row": 2, "dash": "2 3"})
            series = [{"name": "nightly file x", "points": [{"x": p, "y": v, "tip": "file x at position %d: %.1f us" % (p, v)} for p, v in px]},
                      {"name": "nightly file y", "points": [{"x": p, "y": v, "tip": "file y at position %d: %.1f us" % (p, v)} for p, v in py]}]
            out.append("<h3>S1b. Exploring scan of both nightly files over the 64 positions</h3>")
            if not S.S1B_COMPLETE:
                out.append('<p>%s The scan is still running: %d of 64 points of file x and %d of 64 points of file y are in.</p>' % (
                    pill("running", "open"), len(px), len(py)))
            out.append('<div class="card"><div class="legend"><span><i class="sw" style="background:%s"></i>nightly file x (Nov 25)</span>'
                       '<span><i class="sw" style="background:%s"></i>nightly file y (Nov 26)</span>'
                       '<span>one dot = one pilot run of 1 round</span></div><div class="scroll">%s</div>' % (
                           C.SERIES[0], C.SERIES[1],
                           C.curves(series, marks, 0, 4096, 512, lo, hi, 10, "position: stack pointer inside the attention kernel, modulo 4096 (bytes)",
                                    "time of one software-attention layer (us); the axis starts at %d us" % lo,
                                    "Layer time of nightly files x and y against the stack position in cell L", scale=(scan["T_us"], "T = %.1f us" % scan["T_us"]))))
            take = S.S1B_TAKE
            if S.S1B_COMPLETE and sel is not None:
                rx = [q["layer_us"] for q in scan["refs"]["x"]["runs"] if q["ok"]]
                ry = [q["layer_us"] for q in scan["refs"]["y"]["runs"] if q["ok"]]
                dxs, dys = dict(px), dict(py)
                take = take.format(ref_x=num(statistics.fmean(rx), 1), ref_y=num(statistics.fmean(ry), 1),
                                   diff=num(statistics.fmean(ry) - statistics.fmean(rx), 1), sel=sel, y_sel=num(dys[sel], 1),
                                   x_sel=num(dxs[sel], 1), n_ref=len(rx))
            out.append('<p class="take">%s</p></div>' % take)
            refs = []
            for arm in ("x", "y"):
                r = scan["refs"].get(arm)
                if r:
                    vals = ["%s us" % num(q["layer_us"], 1) for q in r["runs"] if q["ok"]]
                    refs.append(["nightly file %s at its default" % arm, n(", ".join(vals)), n("%s us" % num(r["span_us"], 1) if r["span_us"] is not None else "one run so far"),
                                 "noisy (above T)" if r["noisy"] else "inside T"])
            out.append("<p>Reference runs of this queue (start, middle, end), by rule 4 of the plan:</p>")
            out.append(table(["Arm", "Layer time of the reference runs", "Span", "Against T = %.1f us" % scan["T_us"]], refs))
            rows = []
            for arm in ("x", "y"):
                a = scan["arms"][arm]
                pts = scan_points(scan, arm)
                if not pts:
                    continue
                v = [q for _, q in pts]
                d = dict(pts)
                rows.append(["nightly file %s" % arm, n(str(len(pts))), n("%s us to %s us" % (num(min(v), 1), num(max(v), 1))), n("%s us" % num(statistics.median(v), 1)),
                             n("%d (%s us)" % (a["raw_fastest"], num(d[a["raw_fastest"]], 1))),
                             n("%d (%s us)" % (a["selected_fastest"], num(d[a["selected_fastest"]], 1)) if a["selected_fastest"] is not None else "no stable setting"),
                             n("%d (%s us)" % (a["selected_slowest"], num(d[a["selected_slowest"]], 1)) if a["selected_slowest"] is not None else "no stable setting")])
            out.append("<p>The scan per file. Rule 5 of the plan takes a point only when its two neighbours differ from it by at most T:</p>")
            out.append(table(["Arm", "Points", "Range of the layer time", "Median", "Fastest single point", "Fastest by rule 5", "Slowest by rule 5"], rows))
            xs = sorted(set(p for p, _ in px + py))
            dx, dy = dict(px), dict(py)
            out.append("<details><summary>All points of the scan (layer time in us)</summary>%s</details>" % table(
                ["Position (bytes)", "Nightly file x", "Nightly file y"],
                [[n(str(p)), n(num(dx[p], 1) if p in dx else "-"), n(num(dy[p], 1) if p in dy else "-")] for p in xs]))
            if scan.get("skipped"):
                out.append("<p>Left out: %s. %s</p>" % (", ".join("<code>%s</code>" % E(x) for x in scan["skipped"]), S.S1B_SKIP_NOTE))
            if S.S1B_COMPLETE and len(px) == 64 and len(py) == 64:
                out.append(curve_form(dx, dy, scan["T_us"]))
    for look, name in (("1", "first look, 4 passes"), ("2", "second look, 8 passes")):
        a = load("%s/analysis-s1c-look%s.json" % (T_HOST, look))
        if not a or "L" not in a["cells"]:
            continue
        c = a["cells"]["L"]
        rows = []
        want = {"x_y": ("file x to file y", "needed: loss"), "y_t": ("file y to the moved file y", "needed: the whole interval above 0"),
                "x_t": ("file x to the moved file y", "needed: no loss of the nightly size")}
        for key, (label, sub) in want.items():
            r = c["pairs"].get(key)
            if not r or "lo" not in r:
                continue
            good = {"x_y": r["verdict"] == "loss", "y_t": r["lo"] > 0, "x_t": r["verdict"] == "no loss of the nightly size"}[key]
            verdict = r["verdict"] if key != "y_t" else ("interval above 0" if r["lo"] > 0 else "interval not above 0")
            rows.append({"label": label, "sub": sub, "diffs": r["diffs"], "mean": r["mean"], "lo": r["lo"], "hi": r["hi"],
                         "limits": [-c["limit"]], "verdict": verdict, "good": good, "passes": r["passes"]})
        out.append("<h3>S1c. Counted test of hypothesis H1 (%s)</h3>" % name)
        # the values that a take of S1C_TAKE names, e.g. {x_y} = "-0.91 % (interval -1.56 % to -0.25 %)"
        iv = {key: "%s (interval %s to %s)" % (signed(r["mean"], 2, "%"), signed(r["lo"], 2, "%"), signed(r["hi"], 2, "%"))
              for key, r in c["pairs"].items() if "lo" in r}
        allv = [d for r in rows for d in r["diffs"]] + [r["lo"] for r in rows] + [r["hi"] for r in rows]
        lo, hi = min(-2.0, 0.5 * int(min(allv) // 0.5)), max(2.0, 0.5 * (int(max(allv) // 0.5) + 1))
        out.append('<div class="card"><div class="legend"><span><i class="sw"></i>difference of one pass</span><span><i class="swl"></i>mean and 97.5 %% interval</span>'
                   '<span><i class="swd"></i>limit of the verdict (−%.2f %%)</span></div><div class="scroll">%s</div><p class="take">%s</p></div>' % (
                       c["limit"], C.forest(rows, lo, hi, 0.5, "Counted test of H1 in cell L"), S.S1C_TAKE.get(look, "").format(**iv)))
        rates = [[E({"x": "nightly file x", "y": "nightly file y", "t": "moved file y"}.get(arm, arm)),
                  n("%s TPS" % num(statistics.fmean(v.values()), 3)), n(" ".join(num(v[k], 3) for k in sorted(v, key=int)))] for arm, v in c["rates"].items()]
        out.append(table(["Arm", "Mean decode rate per user", "Per pass (TPS)"], rates))
    return "\n".join(out)


def curve_form(dx, dy, T):
    """The form of the two curves of the scan S1b: how well the curve of file y equals the curve of file x after a
    shift of the position. An exploring read: it decides nothing."""
    P = sorted(dx)
    def corr(a, b):
        ma, mb = statistics.fmean(a), statistics.fmean(b)
        den = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5
        return sum((p - ma) * (q - mb) for p, q in zip(a, b)) / den
    rows, best = [], None
    for shift in (-128, -64, 0, 64, 128):
        a, b = [dy[p] for p in P], [dx[(p + shift) % 4096] for p in P]
        rms = statistics.fmean((p - q) ** 2 for p, q in zip(a, b)) ** 0.5
        c = corr(a, b)
        rows.append([n(signed(shift, 0, "bytes")), n(num(c, 3)), n("%s us" % num(rms, 1))])
        if best is None or rms < best[1]:
            best = (shift, rms, c)
    fx, fy = sum(v <= min(dx.values()) + T for v in dx.values()), sum(v <= min(dy.values()) + T for v in dy.values())
    out = ["<h3>The form of the two curves (an exploring read, recorded for step S6)</h3>"]
    out.append("<p>Each row compares file y at position p with file x at position p plus the shift, over all 64 positions:</p>")
    out.append(table(["Shift", "Correlation of the two curves", "Root mean square difference"], rows))
    out.append("<ul><li>The two curves have the same form. The curve of file y equals the curve of file x after a shift of %s bytes: "
               "the correlation is %s and the root mean square difference is %s us.</li>"
               "<li>The mean over all 64 positions is %s us for file x and %s us for file y.</li>"
               "<li>%d of the 64 positions of file x and %d of file y are at most T = %.1f us above the fastest position of that file.</li>"
               "<li>%s</li></ul>" % (signed(best[0], 0), num(best[2], 3), num(best[1], 1), num(statistics.fmean(dx.values()), 1),
                                    num(statistics.fmean(dy.values()), 1), fx, fy, T, S.S1B_FORM_NOTE))
    return "\n".join(out)


# ---------------------------------------------------------------- S3
def ref_levels(scan):
    """The mean layer time of the reference runs of files x and y of a scan, as levels for its chart."""
    out = {}
    for arm in ("x", "y"):
        r = scan["refs"].get(arm)
        vals = [q["layer_us"] for q in r["runs"] if q["ok"]] if r else []
        if vals:
            out[arm] = statistics.fmean(vals)
    return out


def scan_block(b):
    """One exploring scan. b: file, xname, series [(arm, label, color index)], title, take, T, marks.
    The take may use: {min} {max} (range of the first series), {ref_x} {ref_y} (mean of the reference runs),
    {cand} {fast_lo} {fast_hi} (candidate offset and its range, offset scans), {fastest} {slowest} {fastest_us}
    {slowest_us} (rule 5)."""
    scan = load(b["file"])
    if not scan:
        return ""
    T = b["T"]
    series, allv = [], []
    for arm, label, color in b["series"]:
        pts = scan_points(scan, arm)
        allv += [v for _, v in pts]
        series.append({"name": label, "color": color, "points": [{"x": p, "y": v, "tip": "%s, %s %d: %.1f us" % (label, b["xname"], p, v)} for p, v in pts]})
    if not allv:
        return ""
    lev = ref_levels(scan)
    levels = [{"y": lev[arm], "text": "file %s: %.1f us" % (arm, lev[arm]),
               "tip": "nightly file %s at its default setting, mean of %d reference runs of this queue: %.1f us" % (arm, len(scan["refs"][arm]["runs"]), lev[arm])} for arm in lev]
    both = allv + list(lev.values())
    step = 2 if max(both) - min(both) < 30 else 10
    lo, hi = step * int(min(both) // step), step * (int(max(both) // step) + 1)
    xmax = 4096 if scan["key"] != "glibc" else 4608
    xmin = 0 if scan["key"] != "glibc" else 512
    first = scan["arms"][b["series"][0][0]]
    pts0 = dict(scan_points(scan, b["series"][0][0]))
    f = {"min": num(min(pts0.values()), 1), "max": num(max(pts0.values()), 1), "ref_x": num(lev["x"], 1) if "x" in lev else "-", "ref_y": num(lev["y"], 1) if "y" in lev else "-"}
    cand = first.get("candidate")
    marks = list(b.get("marks", ()))
    if cand and cand.get("candidate") is not None:
        f.update(cand=n_int(cand["candidate"]), fast_lo=n_int(cand["longest"][0]), fast_hi=n_int(cand["longest"][1]))
    for key in ("fastest", "slowest"):
        sel = first.get("selected_" + key)
        f[key] = n_int(sel) if sel is not None else "none"
        f[key + "_us"] = num(pts0[sel], 1) if sel is not None else "-"
    legend = "".join('<span><i class="sw" style="background:%s"></i>%s</span>' % (C.SERIES[color], E(label)) for _, label, color in b["series"])
    out = ["<h3>%s</h3>" % b["title"]]
    out.append('<div class="card"><div class="legend">%s<span>one dot = one pilot run of 1 round</span><span><i class="swg"></i>nightly file x or y at its default setting: mean of the 3 reference runs of the same queue</span></div>'
               '<div class="scroll">%s</div><p class="take">%s</p></div>' % (
                   legend, C.curves(series, marks, xmin, xmax, 512, lo, hi, step, b["xname"] + " (bytes)",
                                    "time of one software-attention layer (us); the axis starts at %d us" % lo, b["title"], scale=(T, "T = %.1f us" % T), levels=levels),
                   b["take"].format(**f)))
    refs = []
    for arm in ("x", "y"):
        r = scan["refs"].get(arm)
        if r and r["runs"]:
            refs.append(["nightly file %s at its default" % arm, n(", ".join("%s us" % num(q["layer_us"], 1) for q in r["runs"] if q["ok"])),
                         n("%s us" % num(r["span_us"], 1) if r["span_us"] is not None else "-"), "noisy (above T)" if r["noisy"] else "inside T"])
    if refs:
        out.append(table(["Reference arm", "Layer time (start, middle, end)", "Span", "Against T = %.1f us" % T], refs))
    xs = sorted(set(int(k) for a in scan["arms"].values() for k in a["points"]))
    out.append("<details><summary>All points of this scan (layer time in us)</summary>%s</details>" % table(
        [b["xname"].capitalize() + " (bytes)"] + [E(label) for _, label, _ in b["series"]],
        [[n(str(p))] + [n(num(scan["arms"][arm]["points"][str(p)], 1) if str(p) in scan["arms"][arm]["points"] else "-") for arm, _, _ in b["series"]] for p in xs]))
    return "\n".join(out)


def n_int(v):
    return "{:,}".format(int(v))


def compare_block(b):
    """Pilot comparisons of one queue. b: files [(file, label, sub, wanted verdict)], title, take, T.
    The wanted verdict is "slower" (differs, and side A is slower), "same", or None (the result is recorded).
    The take may use per row i: {m<i>} {lo<i>} {hi<i>} (mean and interval in us), {v<i>} (verdict), {n<i>} (pairs)."""
    T = b["T"]
    rows, f, refs, noisy = [], {}, None, False
    for i, (path, label, sub, want) in enumerate(b["files"]):
        c = load(path)
        if not c:
            continue
        v = c["verdict"]
        good = None
        if want == "slower" and v != "open":
            good = v == "differs, side A is slower"
        if want == "same" and v != "open":
            good = v == "same"
        rows.append({"label": label, "sub": sub, "diffs": c["differences_us"], "mean": c["mean_us"], "lo": c["interval_us"][0], "hi": c["interval_us"][1],
                     "limits": [-T, T], "verdict": "%s (%d pairs)" % (v, c["pairs"]), "good": good,
                     "tips": ["pair %d: %s minus %s = %+.2f us" % (k + 1, x["run"], y["run"], d) for k, (x, y, d) in enumerate(zip(c["a"], c["b"], c["differences_us"]))]})
        f.update({"m%d" % i: signed(c["mean_us"], 2), "lo%d" % i: signed(c["interval_us"][0], 2), "hi%d" % i: signed(c["interval_us"][1], 2),
                  "v%d" % i: E(v), "n%d" % i: str(c["pairs"]), "zero%d" % i: "contains 0" if c["contains_zero"] else "does not contain 0"})
        refs = c.get("refs") or refs
        noisy = noisy or c.get("noisy", False)
    if not rows:
        return ""
    allv = [d for r in rows for d in r["diffs"]] + [r["lo"] for r in rows] + [r["hi"] for r in rows] + [-T, T]
    step = 1 if max(allv) - min(allv) < 16 else 2 if max(allv) - min(allv) < 40 else 5
    lo, hi = step * int(min(allv) // step) - step, step * (int(max(allv) // step) + 1) + step
    out = ['<h3>%s</h3><div class="card"><div class="legend"><span><i class="sw"></i>difference of one pair</span><span><i class="swl"></i>mean and 97.5 %% interval</span>'
           '<span><i class="swd"></i>limits of the verdict (±%.1f us)</span></div><div class="scroll">%s</div><p class="take">%s</p></div>' % (
               b["title"], T, C.intervals(rows, lo, hi, step, "difference of the layer time: side A minus side B (us)", "us", b["title"]), b["take"].format(**f))]
    out.append(table(["Comparison (side A against side B)", "Pairs", "Mean of A − B", "97.5 % interval", "0 inside the interval", "Verdict"],
                     [[E(r["label"]), n(f["n%d" % i]), n(f["m%d" % i] + " us"), n("%s to %s us" % (f["lo%d" % i], f["hi%d" % i])),
                       "yes" if f["zero%d" % i] == "contains 0" else "no", f["v%d" % i]] for i, r in enumerate(rows)]))
    if refs:
        rr = [["nightly file %s at its default" % arm, n(", ".join("%s us" % num(v, 1) for v in r["layer_us"])),
               n("%s us" % num(r["span_us"], 1) if r["span_us"] is not None else "-"), "noisy (above T)" if r["noisy"] else "inside T"] for arm, r in refs.items()]
        out.append("<p>Reference runs of this queue (start, middle, end), by rule 4 of the plan%s:</p>" % (
            ". The queue is noisy, so its verdicts are not used" if noisy else ""))
        out.append(table(["Reference arm", "Layer time", "Span", "Against T = %.1f us" % T], rr))
    return "\n".join(out)


def overlay_block(b):
    """Cell L: the scan of build E over the offset of s_pages (S3a) beside the scans of the nightly files x and y
    (S1b), with the positions of the nightly files converted to the offset of s_pages. b: title, take, frame bytes.
    An exploring read: it decides nothing. The take may use {cx} {cy} (correlation), {rx} {ry} (root mean square
    difference in us), {bx} {by} (the shift with the highest correlation)."""
    s1b, s3 = load("%s/l2/logs/s1b-scan.json" % T_HOST), load("%s/l2/logs/s3a-L-s.json" % T_HOST)
    if not s1b or not s3:
        return ""
    cur = {arm: dict(scan_points(s1b, arm)) for arm in ("x", "y")}
    e = dict(scan_points(s3, "E"))
    if len(cur["x"]) != 64 or len(cur["y"]) != 64 or not e:
        return ""
    offs = sorted(e)
    def corr(a, c):
        ma, mc = statistics.fmean(a), statistics.fmean(c)
        return sum((p - ma) * (q - mc) for p, q in zip(a, c)) / (sum((p - ma) ** 2 for p in a) * sum((q - mc) ** 2 for q in c)) ** 0.5
    f, rows = {}, []
    for arm in ("x", "y"):
        fb = b["frame"][arm]
        res = []
        for shift in range(0, 4096, 64):
            a, c = [e[o] for o in offs], [cur[arm][(o - shift) % 4096] for o in offs]
            res.append((corr(a, c), statistics.fmean((p - q) ** 2 for p, q in zip(a, c)) ** 0.5, shift))
        best = max(res)
        mine = [r for r in res if r[2] == fb][0]
        f.update({"c" + arm: num(mine[0], 3), "r" + arm: num(mine[1], 1), "b" + arm: n_int(best[2])})
        for r in sorted(res, reverse=True)[:3]:
            rows.append(["nightly file %s" % arm, n(n_int(r[2]) + (" (the frame byte of the listing)" if r[2] == fb else "")), n(num(r[0], 3)), n("%s us" % num(r[1], 1))])
    series = [{"name": "nightly file x", "color": 0, "points": [{"x": o, "y": cur["x"][(o - b["frame"]["x"]) % 4096], "tip": "file x, s_pages at offset %d (position %d): %.1f us" % (
                   o, (o - b["frame"]["x"]) % 4096, cur["x"][(o - b["frame"]["x"]) % 4096])} for o in range(0, 4096, 64)]},
              {"name": "nightly file y", "color": 1, "points": [{"x": o, "y": cur["y"][(o - b["frame"]["y"]) % 4096], "tip": "file y, s_pages at offset %d (position %d): %.1f us" % (
                   o, (o - b["frame"]["y"]) % 4096, cur["y"][(o - b["frame"]["y"]) % 4096])} for o in range(0, 4096, 64)]},
              {"name": "build E", "color": 2, "points": [{"x": o, "y": e[o], "tip": "build E, s_pages at offset %d: %.1f us" % (o, e[o]), "big": True} for o in offs]}]
    allv = [q["y"] for s in series for q in s["points"]]
    lo, hi = 10 * int(min(allv) // 10), 10 * (int(max(allv) // 10) + 1)
    legend = "".join('<span><i class="sw" style="background:%s"></i>%s</span>' % (C.SERIES[s["color"]], E(text)) for s, text in zip(series, (
        "nightly file x: the whole stack moves (scan S1b, 64 positions)", "nightly file y: the whole stack moves (scan S1b, 64 positions)",
        "build E: only s_pages moves (scan S3a, 32 offsets)")))
    out = ["<h3>%s</h3>" % b["title"]]
    out.append('<div class="card"><div class="legend">%s</div><div class="scroll">%s</div><p class="take">%s</p></div>' % (
        legend, C.curves(series, list(b.get("marks", ())), 0, 4096, 512, lo, hi, 10, "offset of s_pages: its start address modulo 4096 (bytes)",
                         "time of one software-attention layer (us); the axis starts at %d us" % lo, b["title"], scale=(s3["T_us"], "T = %.1f us" % s3["T_us"])),
        b["take"].format(**f)))
    out.append("<p>How well the curve of build E equals the curve of a nightly file, for the three best of the 64 possible shifts between position and offset:</p>")
    out.append(table(["Nightly file", "Shift: offset of s_pages minus position (bytes)", "Correlation with build E", "Root mean square difference"], rows))
    return "\n".join(out)


# ---------------------------------------------------------------- S5 and S7: counted comparisons
NEED = {"loss": '"loss"', "noloss": '"no loss of the nightly size"', "above0": "the whole interval above 0", "stable": '"stable"',
        "ttft": "the whole interval below +1.0 %"}
TTFT_LIMIT = 1.0


def judge(lo, hi, need, lim):
    """One interval against what its check needs: "pass", "fail" or "open"."""
    if need == "loss":
        return "pass" if hi < -lim else "fail" if lo > -lim else "open"
    if need == "noloss":
        return "pass" if lo > -lim else "fail" if hi < -lim else "open"
    if need == "above0":
        return "pass" if lo > 0 else "fail" if hi < 0 else "open"
    if need == "stable":
        return "pass" if lo > -lim and hi < lim else "fail" if hi < -lim or lo > lim else "open"
    if need == "ttft":
        return "pass" if hi < TTFT_LIMIT else "fail" if lo > TTFT_LIMIT else "open"
    raise ValueError(need)


def state_text(st, extra, final):
    """The state of a row in words. An extra pair is no check: it has an expectation. final: no further block runs."""
    if st == "open":
        return "not decided" if final else "open"
    if extra:
        return "as expected" if st == "pass" else "not as expected"
    return st


def state_pill(text):
    return pill(text, {"pass": "ok", "as expected": "ok", "fail": "bad", "not as expected": "bad"}.get(text, "open"))


def limits_of(need, lim):
    return {"loss": [-lim], "noloss": [-lim], "stable": [-lim, lim], "ttft": [TTFT_LIMIT]}.get(need, [])


def axis_of(rows, step_small=0.5):
    """Range and step of the x axis of an interval chart, from all dots, intervals and limits."""
    allv = [d for r in rows if "head" not in r for d in r["diffs"] + [r["lo"], r["hi"]] + r["limits"]] + [0.0]
    span = max(allv) - min(allv)
    step = step_small if span < 6 else 1.0
    return step * (int(min(allv) // step) - 1), step * (int(max(allv) // step) + 2), step


def s5_cell(cell, camp):
    """The newest look of the counted passes of one campaign (a fixed build with its arms) for one cell:
    (cell record, number of the look, final, file, passes)."""
    best = None
    for look, path in enumerate(camp["looks"], 1):
        d = load(path)
        if d and cell in d["cells"]:
            c = d["cells"][cell]
            n_pass = max(len(v) for v in c["rates"].values())
            if best is None or n_pass > best[3]:
                best = (c, look, path, n_pass)
    if not best:
        return None
    return best[0], best[1], best[3] >= 8, best[2], best[3]


def s5_rows(cell, camp):
    """Per row of camp["rows"][cell]: the interval, the verdict of the rule and the state against the check."""
    got = s5_cell(cell, camp)
    if not got:
        return None
    c, look, final, path, n_pass = got
    final = final or camp["final"].get(cell, False)
    lim = c["limit"]
    name = camp["arms"][cell]
    out = []
    for check, key, need, extra in camp["rows"][cell]:
        if key.startswith("ttft:"):
            r = c.get("ttft_pairs", {}).get(key[5:])
            a, b = key[5:].split("_")
            label, verdict = "TTFT: %s to %s" % (name[a], name[b]), None
        else:
            r = c["pairs"].get(key)
            a, b = key.split("_")
            label, verdict = "%s to %s" % (name[a], name[b]), r["verdict"] if r else None
        if not r:
            continue
        st = state_text(judge(r["lo"], r["hi"], need, lim), extra, final) if need else "recorded"
        out.append({"check": check, "key": key, "label": label, "need": need, "extra": extra, "r": r, "verdict": verdict, "state": st,
                    "limits": limits_of(need, lim), "zero": r["lo"] <= 0 <= r["hi"]})
    return {"rows": out, "cell": c, "look": look, "final": final, "file": path, "passes": n_pass, "limit": lim}


def counted_block(b):
    """The counted passes of step S5 for one cell. b: cell, title, take, rate_axis (min, max, step), heads {check: text}.
    The take may use {<pair>_m} {<pair>_lo} {<pair>_hi} (percent, for example {x_y_m}), {r_<arm>} (mean rate in TPS),
    {passes} and {runs}."""
    camp = S.CAMPAIGNS[b.get("campaign", "F")]
    got = s5_rows(b["cell"], camp)
    if not got:
        return ""
    c, rows = got["cell"], got["rows"]
    name = camp["arms"][b["cell"]]
    passes = sorted(int(k) for k in next(iter(c["rates"].values())))
    # the rates of the arms
    rrows = [{"label": name[a], "sub": camp["arm_sub"][b["cell"]][a], "values": [c["rates"][a][str(q)] for q in sorted(int(k) for k in c["rates"][a])],
              "passes": sorted(int(k) for k in c["rates"][a])} for a in camp["order"] if a in c["rates"]]
    lo, hi, step = b["rate_axis"]
    out = ["<h3>%s</h3>" % b["title"]]
    out.append('<div class="card"><div class="legend"><span><i class="sw"></i>decode rate of one pass</span><span><i class="swl"></i>mean of the arm</span></div>'
               '<div class="scroll">%s</div></div>' % C.ratedots(rrows, lo, hi, step, "decode rate per user (TPS); the axis starts at %g TPS" % lo, b["title"] + ", rates"))
    # the comparisons of the checks
    irows, last = [], None
    for r in rows:
        if r["check"] != last:
            irows.append({"head": b["heads"][r["check"]]})
            last = r["check"]
        q = r["r"]
        if not r["need"]:
            vt = '"%s", recorded' % r["verdict"]
        elif r["state"] in ("open", "not decided"):
            vt = "open after %d passes" % q["n"] + (": not decided" if r["state"] == "not decided" else "")
        else:
            vt = "%s: %s" % ('"%s"' % r["verdict"] if r["verdict"] else "below +1.0 %", r["state"])
        irows.append({"label": r["label"], "sub": ("expected: " if r["extra"] else "needed: ") + NEED[r["need"]] if r["need"] else "recorded, no check",
                      "diffs": q["diffs"], "mean": q["mean"], "lo": q["lo"], "hi": q["hi"], "limits": r["limits"], "verdict": vt,
                      "good": True if r["state"] in ("pass", "as expected") else False if r["state"] in ("fail", "not as expected") else None,
                      "tips": ["pass %d: %+.2f %%" % (p, d) for p, d in zip(q["passes"], q["diffs"])]})
    x0, x1, xs = axis_of(irows)
    f = {"passes": str(len(passes)), "runs": str(sum(len(v) for v in c["rates"].values()))}
    checks = [r for r in rows if r["need"] and not r["extra"]]
    by = {st: sorted(set(r["check"] for r in checks if r["state"] == st)) for st in ("fail", "open", "not decided")}
    if by["fail"]:
        f["state"] = "After %d passes a check of this cell fails: %s." % (len(passes), ", ".join(by["fail"]))
    elif by["not decided"]:
        f["state"] = "After %d passes no check of this cell fails, and %s %s not decided." % (len(passes), " and ".join(by["not decided"]), "is" if len(by["not decided"]) == 1 else "are")
    elif by["open"]:
        f["state"] = "After %d passes no check of this cell fails, and %s %s open. The second block of 4 passes decides." % (
            len(passes), " and ".join(by["open"]), "is" if len(by["open"]) == 1 else "are")
    else:
        f["state"] = "After %d passes every check of this cell passes." % len(passes)
    for key, q in c["pairs"].items():
        f.update({key + "_m": signed(q["mean"], 2), key + "_lo": signed(q["lo"], 2), key + "_hi": signed(q["hi"], 2)})
    for a, v in c["rates"].items():
        f["r_" + a] = num(statistics.fmean(v.values()), 2)
    out.append('<div class="card"><div class="legend"><span><i class="sw"></i>difference of one pass</span><span><i class="swl"></i>mean and 97.5 %% interval</span>'
               '<span><i class="swd"></i>limit of the check</span></div><div class="scroll">%s</div><p class="take">%s</p></div>' % (
                   C.intervals(irows, x0, x1, xs, "difference of the second arm against the first (percent of the decode rate, or of TTFT)", "%", b["title"] + ", comparisons"),
                   b["take"].format(**f)))
    out.append(table(["Check", "Pair (first arm to second arm)", "Passes", "Difference", "97.5 % interval", "0 inside", "Verdict of the rule", "Needed", "State"],
                     [[E(r["check"]), E(r["label"]), n(str(r["r"]["n"])), n(signed(r["r"]["mean"], 2) + " %"),
                       n("%s %% to %s %%" % (signed(r["r"]["lo"], 2), signed(r["r"]["hi"], 2))), "yes" if r["zero"] else "no",
                       E(r["verdict"] or "-"), E(("expected: " if r["extra"] else "") + NEED[r["need"]]) if r["need"] else "recorded", state_pill(r["state"]) if r["need"] else "recorded"]
                      for r in rows]))
    arms = [a for a in camp["order"] if a in c["rates"]]
    out.append("<details><summary>Decode rate of every run of this cell (TPS)</summary>%s</details>" % table(
        ["Arm"] + ["pass %d" % q for q in passes] + ["mean"],
        [[E(name[a])] + [n(num(c["rates"][a][str(q)], 3) if str(q) in c["rates"][a] else "-") for q in passes] + [n(num(statistics.fmean(c["rates"][a].values()), 3))] for a in arms]))
    return "\n".join(out)


def checks_block(b):
    """The acceptance checks A1 to A12 at a glance. The states of A1 to A7 come from the looks of step S5; the texts
    of the other checks come from report_state.py (b: rows after A7 as (check, what it asks, html))."""
    camp = S.CAMPAIGNS[b.get("campaign", "F")]
    cells = {k: s5_rows(k, camp) for k in ("G", "L", "C")}
    if not any(cells.values()):
        return ""
    rows = []
    for check, ask in camp["check_text"]:
        row = [E(check), ask]
        for k in ("G", "L", "C"):
            mine = [r for r in cells[k]["rows"] if r["check"] == check and not r["extra"]] if cells[k] else []
            if not mine:
                row.append('<span class="pill idle">does not apply</span>')
                continue
            if all(r["need"] is None for r in mine):
                row.append("recorded: " + ", ".join('"%s"' % E(r["verdict"]) for r in mine))
                continue
            states = [r["state"] for r in mine if r["need"]]
            st = "fail" if "fail" in states else "not decided" if "not decided" in states else "open" if "open" in states else "pass"
            worst = [r for r in mine if r["state"] == st] or mine
            text = "; ".join("%s: %s %% (%s to %s)" % (E(r["label"]), signed(r["r"]["mean"], 2), signed(r["r"]["lo"], 2), signed(r["r"]["hi"], 2)) for r in (worst if st != "pass" else mine))
            row.append("%s<br><span style=\"color:var(--ink2);font-size:12.5px\">%s</span>" % (state_pill(st), text))
        rows.append(row)
    looks = ", ".join("cell %s: %d passes" % (k, cells[k]["passes"]) for k in ("G", "L", "C") if cells[k])
    out = [table(["Check", "What it asks", "Cell G (Muse Glimmer, 8 users)", "Cell L (llama-3.1-8b, 32 users)", "Cell C (llama-3.1-8b, 8 users, control)"], rows)]
    out.append("<p>Passes read so far: %s. \"open\" means that the second block of 4 passes decides. \"not decided\" means that the check is open after 8 passes.</p>" % looks)
    f = {}
    d = load(camp["a11_file"])
    if d and d["cells"]["l8b"]["tps"].get("n", 0) >= 2:
        q = d["cells"]["l8b"]["tps"]
        f = {"a11_m": signed(q["mean"], 2), "a11_lo": signed(q["lo"], 2), "a11_hi": signed(q["hi"], 2), "a11_n": str(q["n"])}
    out.append(table(["Check", "What it asks", "Result", "State"], [[E(a), q, r.format(**f), state_pill(s) if s in ("pass", "fail", "open", "not decided") else pill(s, "idle")]
                                                                    for a, q, r, s in b["more"]]))
    return "\n".join(out)


def rtscan_block(b):
    """The exploring scan of build M over glibc settings on the Intel machine (gscan-summary). b: file, title, take.
    One runtron run per cell, AMX mode and setting. The take may use {lo_<cell>_<mode>} {hi_<cell>_<mode>} (TPS) and
    {spread_<cell>_<mode>} (percent)."""
    d = load(b["file"])
    if not d:
        return ""
    groups = {}
    for r in d["runs"]:
        m = re.match(r"gs-(\w+?)__m__amx(\w+)__s(\d+)", r["run"])
        if m and r.get("complete"):
            groups.setdefault((m.group(1), m.group(2)), []).append((int(m.group(3)), r["tps"]))
    names = {"glm": "Muse Glimmer, 8 users, prompt 1024", "l8b": "llama-3.1-8b, 32 users, prompt 4096, CPU attention"}
    rows, f = [], {}
    for (cell, mode), v in sorted(groups.items()):
        t = [x[1] for x in v]
        spread = 100.0 * (max(t) - min(t)) / min(t)
        f.update({"lo_%s_%s" % (cell, mode): num(min(t), 3), "hi_%s_%s" % (cell, mode): num(max(t), 3), "spread_%s_%s" % (cell, mode): num(spread, 2)})
        rows.append([E(names.get(cell, cell)), "AMX " + mode, n(str(len(v))), n(str(len(set(x[0] for x in v)))), n("%s TPS" % num(min(t), 3)), n("%s TPS" % num(max(t), 3)), n("%s %%" % num(spread, 2))])
    if not rows:
        return ""
    return "<h3>%s</h3>%s<p>%s</p>" % (b["title"], table(["Cell", "Mode", "Runs", "glibc settings", "Lowest rate", "Highest rate", "Highest against lowest"], rows), b["take"].format(**f))


def rt_block(b):
    """Counted comparisons of runtron decode rates on the Intel machine (rt-pairs.py). b: title, take, rows: a dict with
    "head", or (file, cell, measure "tps" or "ttft", label, sub, need or None, limit or None).
    The take may use per comparison row i: {m<i>} {lo<i>} {hi<i>} {n<i>} {s<i>} (state)."""
    irows, trows, f, i = [], [], {}, 0
    for row in b["rows"]:
        if isinstance(row, dict):
            irows.append(row)
            continue
        path, cell, measure, label, sub, need, lim = row
        d = load(path)
        if not d or cell not in d["cells"] or d["cells"][cell][measure].get("n", 0) < 2:
            continue
        c = d["cells"][cell]
        q = c[measure]
        lim = c["limit"] if lim is None else lim
        final = q["n"] >= 8 or b.get("final", False)
        st = state_text(judge(q["lo"], q["hi"], need, lim), not b.get("checks", True) or row in b.get("extra", ()), final) if need else "recorded"
        a, z = d["pair"]
        irows.append({"label": label, "sub": sub, "diffs": q["diffs"], "mean": q["mean"], "lo": q["lo"], "hi": q["hi"], "limits": limits_of(need, lim),
                      "verdict": ("%s after %d passes" % (st, q["n"])) if need else "recorded (%d passes)" % q["n"],
                      "good": True if st in ("pass", "as expected") else False if st in ("fail", "not as expected") else None,
                      "tips": ["pass %s: %+.2f %%" % (p, v) for p, v in zip(q["passes"], q["diffs"])]})
        rates = "" if measure != "tps" else "%s and %s TPS" % tuple(num(statistics.fmean(v["tps"] for v in c["runs"][k].values()), 3) for k in (a, z))
        trows.append([E(label), E(sub), n(str(q["n"])), n(rates or "-"), n(signed(q["mean"], 2) + " %"), n("%s %% to %s %%" % (signed(q["lo"], 2), signed(q["hi"], 2))),
                      "yes" if q["lo"] <= 0 <= q["hi"] else "no", state_pill(st) if need else "recorded"])
        f.update({"m%d" % i: signed(q["mean"], 2), "lo%d" % i: signed(q["lo"], 2), "hi%d" % i: signed(q["hi"], 2), "n%d" % i: str(q["n"]), "s%d" % i: st})
        i += 1
    if not trows:
        return ""
    x0, x1, xs = axis_of(irows)
    out = ["<h3>%s</h3>" % b["title"]]
    lim_legend = '<span><i class="swd"></i>limit of the check</span>' if any(r.get("limits") for r in irows) else ""
    out.append('<div class="card"><div class="legend"><span><i class="sw"></i>difference of one pass</span><span><i class="swl"></i>mean and 97.5 %% interval</span>'
               '%s</div><div class="scroll">%s</div><p class="take">%s</p></div>' % (
                   lim_legend, C.intervals(irows, x0, x1, xs, "difference of the second build against the first (percent)", "%", b["title"]), b["take"].format(**f)))
    out.append(table(["Comparison", "What it is", "Passes", "Mean rate of the two builds", "Difference", "97.5 % interval", "0 inside", "State"], trows))
    return "\n".join(out)


def rt_text(path, cell, need="noloss", measure="tps", check=True):
    """One comparison of rt-pairs.py as a table cell: the difference, its interval and the state against the rule
    of check A11. check=False: the comparison is a lead, so the verdict of the rule is given in words and without
    a state. Empty when the file or the cell has no interval yet."""
    d = load(path)
    if not d or cell not in d["cells"] or d["cells"][cell][measure].get("n", 0) < 2:
        return ""
    c = d["cells"][cell]
    q = c[measure]
    text = "%s %% (%s %% to %s %%, %d passes)" % (signed(q["mean"], 2), signed(q["lo"], 2), signed(q["hi"], 2), q["n"])
    if not check:
        return '%s: "%s" by the rule of the check' % (text, E(c["verdict"]))
    return "%s %s" % (text, state_pill(state_text(judge(q["lo"], q["hi"], need, c["limit"]), False, q["n"] >= 8)))


def camp_text(key, cell, pairs):
    """The state of the checks of one campaign in one cell, with the differences of the named pairs."""
    got = s5_rows(cell, S.CAMPAIGNS[key])
    if not got:
        return ""
    checks = [r for r in got["rows"] if r["need"] and not r["extra"]]
    states = [r["state"] for r in checks]
    st = "fail" if "fail" in states else "not decided" if "not decided" in states else "open" if "open" in states else "pass"
    names = sorted(set(r["check"] for r in checks))
    which = sorted(set(r["check"] for r in checks if r["state"] == st)) if st != "pass" else names
    lead = "%s %s after %d passes" % (" and ".join(which) if st != "pass" else "%s to %s" % (names[0], names[-1]) if len(names) > 1 else names[0], state_pill(st), got["passes"])
    nums = []
    for key2, label in pairs:
        r = got["cell"]["pairs"].get(key2)
        if r and "lo" in r:
            nums.append("%s: %s %% (%s %% to %s %%)" % (label, signed(r["mean"], 2), signed(r["lo"], 2), signed(r["hi"], 2)))
    return lead + ("<br>" + "<br>".join(nums) if nums else "")


def pilot_text(path, T):
    """One pilot comparison as a table cell."""
    c = load(path)
    if not c:
        return ""
    return "%s us per layer (%s to %s us, %d pairs): \"%s\" against T = %.1f us" % (
        signed(c["mean_us"], 2), signed(c["interval_us"][0], 2), signed(c["interval_us"][1], 2), c["pairs"], E(c["verdict"]), T)


def candidates_block(b):
    """The forms of the fix side by side. b: rows [(aspect, {candidate: text})], order, heads. A text may hold fields
    in braces, which are filled from the result files. A field without a result yet is replaced by b["pending"][field]."""
    f = {
        "F_G": camp_text("F", "G", [("x_F", "x to F-default"), ("O_K", "M-slow to F-slow")]),
        "F_L": camp_text("F", "L", [("x_F", "x to F-default"), ("M_F", "M-default to F-default"), ("y_F", "y to F-default")]),
        "S_G": camp_text("S", "G", [("x_S", "x to S-default"), ("O_V", "M-slow to S-slow"), ("F_S", "F-default to S-default")]),
        "S_L": camp_text("S", "L", [("M_S", "M-default to S-default"), ("x_S", "x to S-default"), ("x_y", "x to y")]),
        "F7_G": camp_text("F7", "G", [("x_F", "x to F-default"), ("O_K", "M-slow to F-slow")]),
        "I_G": pilot_text(T_HOST + "/l2/logs/i-G-compare.json", 2.6), "I_L": pilot_text(T_HOST + "/l2/logs/i-L-compare.json", 5.3),
        "I_Gpos": pilot_text(T_HOST + "/l2/logs/i-G-pos-compare.json", 2.6), "I_Lpos": pilot_text(T_HOST + "/l2/logs/i-L-pos-compare.json", 5.3),
        "F_glm": rt_text("delphi-3b35/s7-amxon-look1.json", "glm"), "F_l8b": rt_text("delphi-3b35/s7-amxon-look2.json", "l8b"),
        "S_glm": rt_text("delphi-3b35/s7-S-look1.json", "glm"), "S_l8b": rt_text("delphi-3b35/s7-S-look1.json", "l8b"),
        "I_glm": rt_text("delphi-3b35/s7-buildI-glm-m-i.json", "glm", check=False), "I_l8b": rt_text("delphi-3b35/s7-buildI-m-i.json", "l8b", check=False),
    }
    for k, v in f.items():
        if not v:
            f[k] = b["pending"].get(k, "no result yet")
    rows = [[aspect] + [texts[c].format(**f) for c in b["order"]] for aspect, texts in b["rows"]]
    return "<h3>%s</h3>%s" % (b["title"], table(["", *b["heads"]], rows))


# ---------------------------------------------------------------- the page
HEAD = """<meta name="claude:viewport-fit-sides" content="cover">
<title>AMD Slowdown Fix</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>
/* layout: one reading column of 980 px; white cards hold charts and tables on a cool grey ground */
:root{--bg:#f4f6f9;--surface:#ffffff;--ink:#17212b;--ink2:#4b5967;--ink3:#74818e;--rule:#d9e0e8;--grid:#e7ecf1;
--blue:#257de0;--goodbg:#e4f5e7;--goodink:#075e14;--badbg:#fbe6e6;--badink:#8f1d1e;
--notebg:#fdf1d3;--noteink:#6b4b00;--link:#1757ac;
--body:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif;--head:"Space Grotesk","Inter",system-ui,sans-serif;
--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;color-scheme:light}
body{background:var(--bg);color:var(--ink);font:15px/1.55 var(--body);margin:0}
.wrap{max-width:980px;margin:0 auto;padding-block:28px 56px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font:600 27px/1.2 var(--head);margin:0 0 6px;letter-spacing:-.01em;text-wrap:balance}
h2{font:600 19px/1.3 var(--head);margin:34px 0 10px;text-wrap:balance}
h3{font:600 15px/1.3 var(--body);margin:22px 0 6px}
p{margin:8px 0;max-width:78ch}ul,ol{margin:8px 0;padding-left:20px;max-width:78ch}li{margin:4px 0}
.sub{color:var(--ink2);margin:0 0 18px}
.short{background:var(--surface);border:1px solid var(--rule);border-left:4px solid var(--blue);border-radius:8px;padding:14px 18px}
.short h2{margin:0 0 6px;font-size:16px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:14px 16px;margin:12px 0;min-width:0}
.scroll{overflow-x:auto}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--ink2);font-size:13px;margin:2px 0 8px}
.sw{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px;background:var(--blue)}
.swl{display:inline-block;width:18px;height:3px;border-radius:2px;margin-right:6px;vertical-align:3px;background:var(--ink)}
.swd{display:inline-block;width:18px;height:0;border-top:2px dashed var(--badink);margin-right:6px;vertical-align:3px}
.swg{display:inline-block;width:18px;height:0;border-top:2px dotted var(--ink3);margin-right:6px;vertical-align:3px}
.take{font-weight:500;margin:10px 0 2px}
table{border-collapse:collapse;width:100%;font-size:13.5px;background:var(--surface)}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
th{color:var(--ink2);font-weight:600;font-size:12.5px}
td.n{font-variant-numeric:tabular-nums}
.pill{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;font-weight:500;white-space:nowrap}
.ok{background:var(--goodbg);color:var(--goodink)}.bad{background:var(--badbg);color:var(--badink)}.open{background:var(--notebg);color:var(--noteink)}
.idle{background:var(--grid);color:var(--ink2)}
details{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:10px 16px;margin:14px 0}
summary{cursor:pointer;font-weight:600}
code{font-family:var(--mono);font-size:.92em}
.refs li{color:var(--ink2);font-size:13.5px;overflow-wrap:anywhere}
a{color:var(--link)}
__CHARTCSS__
</style>
"""


def page():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    o = [HEAD.replace("__CHARTCSS__", C.CSS), '<div class="wrap">']
    o.append("<h1>Fix of the AMD decode slowdown: tests and results</h1>")
    o.append('<p class="sub">%s Built %s. All times are UTC.</p>' % (E(S.STATE_LINE), stamp))
    o.append('<div class="short"><h2>Short version</h2>%s</div>' % "".join("<p>%s</p>" % s for s in S.SHORT))
    o.append("<details><summary>Words used here</summary><ul>%s</ul></details>" % "".join("<li>%s</li>" % w for w in S.WORDS))
    o.append("<h2>1. The steps of the plan and their state</h2>")
    cls = {"done": "ok", "running": "open", "queued": "open", "not run": "idle", "stopped": "bad", "passed": "ok", "failed": "bad", "partly done": "open", "stop point": "bad"}
    o.append(table(["Step", "What it is", "State", "Result so far"], [[E(a), b, pill(c, cls.get(c, "idle")), d] for a, b, c, d in S.STEPS]))
    o.append("<h2>2. Preparation (step S0)</h2>")
    o.append(S.S0_HTML)
    o.append("<h2>3. llama-3.1-8b with the nightly files (step S1)</h2>")
    o.append(S.S1_INTRO)
    o.append(s1_section() or "<p>No result yet.</p>")
    o.append("<h2>4. The experimental build E (step S2)</h2>")
    o.append(S.S2_HTML)
    o.append("<h2>5. Controlled tests of hypothesis H0 (step S3)</h2>")
    o.append(S.S3_INTRO)
    kinds = {"scan": scan_block, "compare": compare_block, "overlay": overlay_block, "html": lambda b: b["html"],
             "counted": counted_block, "checks": checks_block, "rt": rt_block, "rtscan": rtscan_block, "candidates": candidates_block}
    blocks = [kinds[b["kind"]](b) for b in S.S3_BLOCKS]
    o.append("\n".join(b for b in blocks if b) or "<p>%s Not run yet.</p>" % pill("not run", "idle"))
    shown = 0
    for title, body in S.LATER_SECTIONS:   # a body is HTML text, or a list of blocks like S3_BLOCKS
        if not isinstance(body, str):
            parts = [(b["kind"], kinds[b["kind"]](b)) for b in body]
            if any(k != "html" for k, _ in parts) and not any(x for k, x in parts if k != "html"):
                continue                   # a section whose result blocks are all empty waits for its first result
            body = "\n".join(x for _, x in parts if x)
        shown += 1
        o.append("<h2>%s</h2>%s" % (title, body))
    o.append("<h2>%d. Load of the machines</h2>" % (6 + shown))
    o.append(S.LOAD_INTRO)
    o.append(load_section())
    o.append("<h2>%d. What was not run, and where data is missing</h2><ul>%s</ul>" % (7 + shown, "".join("<li>%s</li>" % x for x in S.NOT_RUN)))
    o.append("<h2>%d. Decisions that are open</h2>%s<ul>%s</ul>" % (
        8 + shown, "\n".join(x for x in (kinds[b["kind"]](b) for b in getattr(S, "DECISION_BLOCKS", ())) if x),
        "".join("<li>%s</li>" % x for x in S.DECISIONS)))
    o.append('<h2>References</h2><ol class="refs">%s</ol>' % "".join("<li>[Ref%d] %s</li>" % (i + 1, r) for i, r in enumerate(S.REFS)))
    o.append("</div>")
    return "\n".join(o)


if __name__ == "__main__":
    text = page()
    # a placeholder that was not filled, like __S3B_G_TAKE__ (a run name like G__E__p990 is none)
    left = sorted(set(re.findall(r"(?<![A-Za-z0-9])__[A-Z][A-Z0-9_]{3,}__", text)))
    assert not left, left
    out = RES / "report.html"
    out.write_text(text)
    print("wrote", out, len(text), "bytes")
