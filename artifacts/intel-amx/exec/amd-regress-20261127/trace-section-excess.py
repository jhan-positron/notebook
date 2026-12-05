#!/usr/bin/env python3
"""amd-regress-20261127: how often an attention section runs longer than normal, inside one trace capture.

Words: tron = the inference program under test. Trace capture = tron's own recording of its application events.
Ready section = the attention work of one pool worker over stored K and V pages in one model layer (trace span
"Attention Ready"). Dot product = one query vector times one K vector, the unit of the work of a section.

For every worker thread the script takes its median time per dot product over all its ready sections with 500 or
more dot products. The normal time of a section is that median times the dot products of the section. The excess
of a section is its real time minus its normal time. Output: the share of the sections with an excess above 1, 2,
3, 4, 5, 6, 8, 10, 15, 20, 30, 50 and 100 microseconds, and quantiles of the excess.
It needs the Python package "perfetto" and the pinned trace processor (see trace-summary.py). Runs on delphi-3b35.

Usage: trace-section-excess.py TRACE OUT.json
"""
import sys, collections, statistics, json, os
from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
TP="/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell"
path=sys.argv[1]
with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP, load_timeout=600)) as tp:
    q = """SELECT s.ts AS ts, s.dur AS dur, t.name AS tname,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = 'debug.dot products') AS dots
           FROM slice s JOIN thread_track tt ON s.track_id = tt.id JOIN thread t USING (utid)
           WHERE s.dur >= 0 AND s.name = 'Attention Ready' ORDER BY s.ts"""
    rows = [(r.ts, r.dur, (r.tname or "").strip(), r.dots or 0) for r in tp.query(q)]
per = collections.defaultdict(list)
for ts, dur, tn, dots in rows:
    if dots >= 500: per[tn].append((ts, dur, dots))
# expected duration of a section = dots x the thread's median time per dot
exc = []; rel = []
bythr = {}
for tn, v in per.items():
    med = statistics.median(d / k for _, d, k in v)
    e = [(d - med * k) / 1e3 for _, d, k in v]
    exc += e; rel += [d / (med * k) for _, d, k in v]
    bythr[tn] = {"n": len(v), "median_ns_per_dot": med, "share_over_3us": sum(1 for x in e if x > 3) / len(e), "share_over_8us": sum(1 for x in e if x > 8) / len(e)}
n = len(exc); exc.sort()
out = {"trace": os.path.basename(path), "sections": n,
       "share_over": {str(t): sum(1 for x in exc if x > t) / n for t in (1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50, 100)},
       "quantiles_us": {str(q): exc[int(q * (n - 1))] for q in (0.5, 0.75, 0.9, 0.95, 0.98, 0.99, 0.995, 0.999)},
       "mean_excess_us": statistics.fmean(exc), "mean_positive_excess_us": sum(x for x in exc if x > 0) / n,
       "sum_excess_over_3_us_per_section": sum(x for x in exc if x > 3) / n, "threads": bythr}
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(out["trace"], n, "sections; share with an excess over 2/3/4/6/8/10/15/20/50 us:", " ".join("%.2f%%" % (100 * out["share_over"][str(t)]) for t in (2, 3, 4, 6, 8, 10, 15, 20, 50)),
      "| quantiles 90/95/98/99/99.5/99.9: " + " ".join("%.1f" % out["quantiles_us"][str(q)] for q in (0.9, 0.95, 0.98, 0.99, 0.995, 0.999)))
