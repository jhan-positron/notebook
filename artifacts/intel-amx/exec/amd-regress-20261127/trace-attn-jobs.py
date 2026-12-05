#!/usr/bin/env python3
"""amd-regress-20261127: timing of the CPU attention jobs inside one tron trace capture, worker by worker.

Words: tron = the inference program under test. Trace capture = tron's own recording of its application events.
Attention job = the attention of one model layer in one forward pass (one decode step). The job is split into
sections; pool workers compute the sections in parallel (span "Attention Ready") and then join the partial results
(span "attention: join", which names the layer and the worker). A worker that is done with its sections waits in
the join until all workers are done with theirs. So the wall time of a job is set by the worker that finishes last.

For every job the script takes the workers' section spans and reports, as medians and means over all jobs:
  wall      = from the first section start to the last join end of the job
  start gap = from the first section start of the job to the start of the worker that starts last
  work      = the longest and the mean time that one worker spends in its sections
  end gap   = from the end of the worker whose sections end at the median to the end of the last worker
  workers   = workers with a section in the job
It needs the Python package "perfetto" and the pinned trace processor (see trace-summary.py). Runs on delphi-3b35.

Usage: trace-attn-jobs.py TRACE... [--json FILE]
"""
import json
import os
import statistics
import sys

TP_BIN = os.environ.get(
    "TRON_TP_BIN", "/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell")


def analyze(path):
    from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
    with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP_BIN, load_timeout=600)) as tp:
        q = """SELECT s.ts AS ts, s.dur AS dur, s.name AS name, tt.utid AS utid,
                      (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = 'debug.layer') AS layer
               FROM slice s JOIN thread_track tt ON s.track_id = tt.id
               WHERE s.dur >= 0 AND (s.name = 'Attention Ready' OR s.name = 'attention: join' OR s.name = 'forward')
               ORDER BY s.ts"""
        rows = [(r.ts, r.dur, r.name, r.utid, r.layer) for r in tp.query(q)]
    forwards = [(ts, ts + dur) for ts, dur, name, utid, layer in rows if name == "forward"]
    per_thread = {}
    for ts, dur, name, utid, layer in rows:
        if name != "forward":
            per_thread.setdefault(utid, []).append((ts, dur, name, layer))
    # Sections of a thread belong to the layer of the thread's next join span.
    jobs = {}   # (forward index, layer) -> {utid: {"sec": [(ts, dur)], "join": [(ts, dur)]}}
    import bisect
    fstarts = [f[0] for f in forwards]
    for utid, ev in per_thread.items():
        pending = []
        for ts, dur, name, layer in ev:
            if name == "Attention Ready":
                pending.append((ts, dur))
                continue
            fi = bisect.bisect_right(fstarts, ts) - 1
            if fi < 0 or ts > forwards[fi][1]:
                pending = []
                continue
            w = jobs.setdefault((fi, layer), {}).setdefault(utid, {"sec": [], "join": []})
            w["sec"] += [p for p in pending if p[0] >= forwards[fi][0]]
            w["join"].append((ts, dur))
            pending = []
    out = {"wall": [], "start_gap": [], "work_max": [], "work_mean": [], "end_gap": [], "workers": [], "sections": [], "join_tail": []}
    for (fi, layer), ws in jobs.items():
        if fi == 0 or fi == len(forwards) - 1:
            continue    # the first and the last forward of the window can be cut
        secw = {u: w for u, w in ws.items() if w["sec"]}
        if len(secw) < 2:
            continue
        starts = [min(s[0] for s in w["sec"]) for w in secw.values()]
        ends = sorted(max(s[0] + s[1] for s in w["sec"]) for w in secw.values())
        work = [sum(s[1] for s in w["sec"]) for w in secw.values()]
        t0 = min(starts)
        jend = max(j[0] + j[1] for w in ws.values() for j in w["join"])
        out["wall"].append((jend - t0) / 1e3)
        out["start_gap"].append((max(starts) - t0) / 1e3)
        out["work_max"].append(max(work) / 1e3)
        out["work_mean"].append(statistics.fmean(work) / 1e3)
        out["end_gap"].append((ends[-1] - ends[len(ends) // 2]) / 1e3)
        out["join_tail"].append((jend - ends[-1]) / 1e3)
        out["workers"].append(len(secw))
        out["sections"].append(sum(len(w["sec"]) for w in secw.values()))
    res = {"trace": path, "forwards": len(forwards), "jobs": len(out["wall"])}
    for k, v in out.items():
        if v:
            res[k] = {"mean": statistics.fmean(v), "median": statistics.median(v), "p90": sorted(v)[int(0.9 * (len(v) - 1))]}
    n_fw = max(1, len(forwards) - 2)
    res["wall_sum_per_pass_us"] = sum(out["wall"]) / n_fw
    return res


def main():
    argv = sys.argv[1:]
    js = argv[argv.index("--json") + 1] if "--json" in argv else None
    paths = [a for a in argv if not a.startswith("--") and a != js]
    allr = []
    for p in paths:
        r = analyze(p)
        allr.append(r)
        print("== %s: %d forward passes, %d attention jobs with two or more workers; job wall time summed per pass %.0f us" % (
            os.path.basename(p), r["forwards"], r["jobs"], r["wall_sum_per_pass_us"]))
        for k in ("wall", "start_gap", "work_max", "work_mean", "end_gap", "join_tail", "workers", "sections"):
            if k in r:
                print("   %-10s mean %8.1f  median %8.1f  p90 %8.1f %s" % (k, r[k]["mean"], r[k]["median"], r[k]["p90"], "" if k in ("workers", "sections") else "us"))
    if js:
        json.dump(allr, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
