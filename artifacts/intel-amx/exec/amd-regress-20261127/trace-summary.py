#!/usr/bin/env python3
"""amd-regress-20261127: summary of one tron trace capture, per span name, per forward pass.

Words: tron = the inference program under test. Trace capture = tron's own recording of its application events
(Perfetto format), started through the statistics mount of a running engine (l2-run.sh with CAPTURE). Span = one
named, timed section of the code (for example "forward" = one pass of the model over all layers). Forward pass =
one decode step of an engine: every user of the engine gets one token.

Per trace the script prints and stores:
  - the capture window and the number of forward passes in it, their mean duration and their mean period
    (start to start),
  - for every span name: the count and the summed duration, both per forward pass.
Spans of several threads overlap, so the sums per pass do not add up to the step time. They show which span got
longer or more frequent between two captures.

It needs the Python package "perfetto" and a trace processor program. The program is pinned: the file of the Nix
store that tron's development shell uses (version 57.2). It exists on delphi-3b35.

Usage: trace-summary.py TRACE... [--json FILE] [--top N]
"""
import json
import os
import sys

TP_BIN = os.environ.get(
    "TRON_TP_BIN", "/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell")


def summarize(path):
    from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
    out = {"trace": path, "bytes": os.path.getsize(path)}
    with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP_BIN, load_timeout=600)) as tp:
        def rows(sql):
            return [dict(r.__dict__) for r in tp.query(sql)]
        b = rows("SELECT start_ts, end_ts FROM trace_bounds")[0]
        out["bounds_ms"] = (b["end_ts"] - b["start_ts"]) / 1e6
        marks = rows("SELECT name, ts FROM slice WHERE name IN ('capture_start', 'capture_stop') ORDER BY ts")
        t0 = next((m["ts"] for m in marks if m["name"] == "capture_start"), b["start_ts"])
        t1 = next((m["ts"] for m in marks if m["name"] == "capture_stop"), b["end_ts"])
        out["window_ms"] = (t1 - t0) / 1e6
        fw = rows("SELECT ts, dur FROM slice WHERE name = 'forward' AND dur >= 0 AND ts >= %d AND ts + dur <= %d ORDER BY ts" % (t0, t1))
        out["forward_passes"] = len(fw)
        if len(fw) > 2:
            out["forward_mean_ms"] = sum(f["dur"] for f in fw) / len(fw) / 1e6
            periods = sorted(fw[i + 1]["ts"] - fw[i]["ts"] for i in range(len(fw) - 1))
            out["period_mean_ms"] = sum(periods) / len(periods) / 1e6
            out["period_median_ms"] = periods[len(periods) // 2] / 1e6
            # spans that lie inside the range of the complete forward passes
            lo, hi = fw[0]["ts"], fw[-1]["ts"]  # from the first start to the last start: len(fw) - 1 whole periods
            n = len(fw) - 1
            spans = rows("SELECT category, name, COUNT(*) AS n, SUM(dur) AS total FROM slice "
                         "WHERE dur >= 0 AND ts >= %d AND ts < %d GROUP BY category, name" % (lo, hi))
            out["spans"] = {"%s | %s" % (s["category"], s["name"]): {"per_pass": s["n"] / n, "us_per_pass": s["total"] / n / 1e3}
                            for s in spans}
            # What the thread of the forward pass does inside the pass: its direct child spans by name, and the
            # time of the pass that no child span covers ("self").
            kids = rows("SELECT c.name AS name, COUNT(*) AS n, SUM(c.dur) AS total FROM slice c JOIN slice f ON c.parent_id = f.id "
                        "WHERE f.name = 'forward' AND f.dur >= 0 AND c.dur >= 0 AND f.ts >= %d AND f.ts < %d GROUP BY c.name" % (lo, hi))
            fsum = sum(f["dur"] for f in fw[:-1])
            out["forward_children"] = {k["name"]: {"per_pass": k["n"] / n, "us_per_pass": k["total"] / n / 1e3} for k in kids}
            out["forward_self_us_per_pass"] = (fsum - sum(k["total"] for k in kids)) / n / 1e3
            # The same one level deeper, for the largest children.
            kids2 = rows("SELECT p.name AS parent, c.name AS name, COUNT(*) AS n, SUM(c.dur) AS total FROM slice c JOIN slice p ON c.parent_id = p.id "
                         "JOIN slice f ON p.parent_id = f.id WHERE f.name = 'forward' AND f.dur >= 0 AND c.dur >= 0 AND p.dur >= 0 "
                         "AND f.ts >= %d AND f.ts < %d GROUP BY p.name, c.name" % (lo, hi))
            out["forward_grandchildren"] = {"%s > %s" % (k["parent"], k["name"]): {"per_pass": k["n"] / n, "us_per_pass": k["total"] / n / 1e3} for k in kids2}
            args = rows("SELECT s.name AS name, a.key AS key, AVG(a.int_value) AS mean, COUNT(*) AS n FROM slice s JOIN args a USING (arg_set_id) "
                        "WHERE s.ts >= %d AND s.ts < %d AND a.int_value IS NOT NULL AND s.name IN ('forward', 'forward args') "
                        "GROUP BY s.name, a.key" % (lo, hi))
            out["forward_args"] = {"%s.%s" % (a["name"], a["key"]): a["mean"] for a in args}
    return out


def main():
    argv = sys.argv[1:]
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 40
    js = argv[argv.index("--json") + 1] if "--json" in argv else None
    skip = {js, str(top)} if js else {str(top)}
    paths = [a for a in argv if not a.startswith("--") and a not in skip]
    res = []
    for p in paths:
        s = summarize(p)
        res.append(s)
        print("== %s (%.1f MB)" % (p, s["bytes"] / 1e6))
        print("   capture window %.1f ms; forward passes %d; mean forward %.3f ms; period mean %.3f ms, median %.3f ms" % (
            s["window_ms"], s["forward_passes"], s.get("forward_mean_ms", float("nan")),
            s.get("period_mean_ms", float("nan")), s.get("period_median_ms", float("nan"))))
        print("   forward args (mean): %s" % ", ".join("%s=%.1f" % kv for kv in sorted(s.get("forward_args", {}).items())))
        if "forward_children" in s:
            print("   inside the forward pass, on its own thread (self = %.1f us per pass):" % s["forward_self_us_per_pass"])
            for name, v in sorted(s["forward_children"].items(), key=lambda kv: -kv[1]["us_per_pass"])[:14]:
                print("      %-52s %9.2f per pass %11.1f us per pass" % (name[:52], v["per_pass"], v["us_per_pass"]))
        for name, v in sorted(s.get("spans", {}).items(), key=lambda kv: -kv[1]["us_per_pass"])[:top]:
            print("   %-58s %9.2f per pass %11.1f us per pass" % (name[:58], v["per_pass"], v["us_per_pass"]))
    if js:
        with open(js, "w") as f:
            json.dump(res, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
