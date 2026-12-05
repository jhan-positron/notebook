#!/usr/bin/env python3
"""amd-mech-20261130: where the time of one attention job goes, from tron's attention statistics.

Words: tron = the inference program under test. Attention job = the work of one worker thread for one attention
layer of one forward. T2 = the time of one job on one worker without the wait for new K/V rows. T5 = the part of T2
in which the worker waits in the join. T3 = the wall time of the job on worker 0. T4 = the layer period on worker 0.
Ready pass = the pass over the KV pages that were complete before the forward. Pending pass = the pass over the
pages with the new tokens. Tick = one tick of the CPU time stamp counter (tsc_hz of the statistics, 2.4 GHz on
andoria-b1a3).

The tool reads the files <run>.<engine>.attnstats of the runs of side A and side B and prints, per engine and layer
period: T4, T3, the sum over the workers of T2 minus T5 and of T5, and (probe build Z only) the five stages of the
job, the time inside the kernel per pass, and the part of T5 that began while results of other workers were missing.
It prints the mean of each side, the difference, and the standard deviation of the pair differences (pair i = run i
of side A against run i of side B).

Usage:
  stage-table.py --l2 <l2 folder> --cell G --a "Z:20101 Z:20103" --b "Z:20102 Z:20104" [--cls decode_like]
                 [--workers] [--name TEXT]
"""
import argparse
import glob
import json
import os
import statistics
import sys

STAGES = ["entry", "ready", "upstream", "pending", "join"]


def read(l2, run, cls):
    workers, totals, summary = {}, {}, {}
    for path in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.attnstats"))):
        eng = path.split(".")[-2]
        sec = None
        for line in open(path):
            line = line.rstrip("\n")
            if line.startswith("== "):
                sec = line.rsplit("/attention/", 1)[-1]
            elif line.startswith("{") and sec:
                if sec.startswith(cls + "_worker_"):
                    d = json.loads(line)
                    workers[(eng, d["worker"])] = d
                elif sec == cls + "_totals":
                    totals[eng] = json.loads(line)
                elif sec == "summary":
                    summary[eng] = json.loads(line)
    return workers, totals, summary


def run_values(l2, run, cls):
    """Per engine and layer period, averaged over the engines of the run."""
    workers, totals, summary = read(l2, run, cls)
    if not totals:
        return None
    n_eng = len(totals)
    per = sum(t["period_count_w0"] for t in totals.values())
    if per == 0:
        return None
    s = lambda key: sum(t.get(key, 0) for t in totals.values())
    kt_ready = s("ready_avx_k_tokens") + s("ready_amx_k_tokens")
    kt_pending = s("pending_avx_k_tokens") + s("pending_amx_k_tokens")
    v = {
        "T4 layer period": s("period_cycles_w0") / per,
        "T3 wall of the job on worker 0": s("wall_cycles_w0") / per,
        "T2 minus T5, sum of the workers": (s("busy_cycles") - s("join_wait_cycles")) / per,
        "T5 join wait, sum of the workers": s("join_wait_cycles") / per,
        "K tokens of the ready pass": kt_ready / per,
        "K tokens of the pending pass": kt_pending / per,
        "jobs (one per worker and minibatch)": s("attn_jobs") / per,
    }
    has_stages = "stage_ready_cycles" in next(iter(totals.values()))
    if has_stages:
        for st in STAGES:
            v["stage %s, sum of the workers" % st] = s("stage_%s_cycles" % st) / per
        v["T5 that began with results of other workers missing"] = s("join_wait_sw_missing_cycles") / per
        v["kernel time of the ready pass"] = s("kernel_ready_cycles") / per
        v["kernel time of the pending pass"] = s("kernel_pending_cycles") / per
        v["kernel ticks per K token, ready pass"] = s("kernel_ready_cycles") / max(kt_ready, 1)
        v["kernel ticks per K token, pending pass"] = s("kernel_pending_cycles") / max(kt_pending, 1)
        # The slowest worker of each stage, per engine, as the mean over the periods (a worker row is a sum over the
        # periods, so this is the worker with the largest mean, not the mean of the largest value per period).
        for st in ("ready", "pending", "join"):
            worst = []
            for eng, t in totals.items():
                rows = [d for (e, w), d in workers.items() if e == eng and d.get("attn_jobs", 0) > 0]
                if rows:
                    worst.append(max(d["stage_%s_cycles" % st] for d in rows) / t["period_count_w0"])
            if worst:
                v["stage %s, the worker with the largest mean" % st] = statistics.mean(worst)
    v["_engines"] = n_eng
    v["_tsc_hz"] = next(iter(summary.values())).get("tsc_hz", 0) if summary else 0
    v["_workers"] = workers
    v["_totals"] = totals
    return v


def parse_runs(text, cell):
    out = []
    for item in text.split():
        arm, p = item.split(":")
        out.append("%s__%s__p%s" % (cell, arm, p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", required=True)
    ap.add_argument("--cell", required=True)
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--cls", default="decode_like")
    ap.add_argument("--name", default="")
    ap.add_argument("--workers", action="store_true", help="also print the stages per worker of the first engine")
    args = ap.parse_args()
    A = parse_runs(args.a, args.cell)
    B = parse_runs(args.b, args.cell)
    ra = [(r, run_values(args.l2, r, args.cls)) for r in A]
    rb = [(r, run_values(args.l2, r, args.cls)) for r in B]
    missing = [r for r, v in ra + rb if v is None]
    if missing:
        print("runs without statistics (left out): " + " ".join(missing))
    pairs = [(a, b) for (_, a), (_, b) in zip(ra, rb) if a is not None and b is not None]
    if not pairs:
        print("no complete pair")
        return 1
    hz = pairs[0][0]["_tsc_hz"] or 2.4e9
    print("%s" % (args.name or "stage table"))
    print("forward class %s, %d pairs, %d engines per run, tick = 1 / %.4f GHz. All values per engine and layer period."
          % (args.cls, len(pairs), pairs[0][0]["_engines"], hz / 1e9))
    print("side A: " + " ".join(A))
    print("side B: " + " ".join(B))
    print("%-58s %14s %14s %12s %9s %12s" % ("read-out", "side A", "side B", "A - B", "A-B in %", "sd of pairs"))
    keys = [k for k in pairs[0][0] if not k.startswith("_")]
    for k in keys:
        a = [p[0][k] for p in pairs]
        b = [p[1][k] for p in pairs]
        d = [x - y for x, y in zip(a, b)]
        ma, mb = statistics.mean(a), statistics.mean(b)
        sd = statistics.stdev(d) if len(d) > 1 else float("nan")
        pct = 100.0 * (ma - mb) / mb if mb else float("nan")
        fmt = "%-58s %14.1f %14.1f %+12.1f %+8.2f%% %12.1f" if max(abs(ma), abs(mb)) < 5000 else "%-58s %14.0f %14.0f %+12.0f %+8.2f%% %12.0f"
        print(fmt % (k, ma, mb, statistics.mean(d), pct, sd))
    if args.workers and "stage ready, sum of the workers" in pairs[0][0]:
        eng = sorted(pairs[0][0]["_totals"].keys())[0]
        print("")
        print("per worker of engine %s, mean over the pairs, ticks per layer period: stage entry, ready, upstream, pending, join | T5 | "
              "T5 with software missing | kernel ready, pending | K tokens ready, pending. First line side A, second line side B." % eng)
        wk = sorted({w for (e, w) in pairs[0][0]["_workers"] if e == eng})
        for w in wk:
            lines = []
            for side in (0, 1):
                acc = {}
                n = 0
                for p in pairs:
                    d = p[side]["_workers"].get((eng, w))
                    per = p[side]["_totals"][eng]["period_count_w0"]
                    if d is None:
                        continue
                    n += 1
                    for key in ["stage_%s_cycles" % st for st in STAGES] + ["join_wait_cycles", "join_wait_sw_missing_cycles", "kernel_ready_cycles",
                                                                             "kernel_pending_cycles", "ready_avx_k_tokens", "pending_avx_k_tokens"]:
                        acc[key] = acc.get(key, 0.0) + d.get(key, 0) / per
                if n == 0:
                    continue
                g = lambda key: acc[key] / n
                lines.append("%8.0f %8.0f %8.0f %8.0f %8.0f | %8.0f | %8.0f | %8.0f %8.0f | %6.0f %5.0f" % (
                    g("stage_entry_cycles"), g("stage_ready_cycles"), g("stage_upstream_cycles"), g("stage_pending_cycles"), g("stage_join_cycles"),
                    g("join_wait_cycles"), g("join_wait_sw_missing_cycles"), g("kernel_ready_cycles"), g("kernel_pending_cycles"),
                    g("ready_avx_k_tokens"), g("pending_avx_k_tokens")))
            if lines:
                print("  w%-3d A %s" % (w, lines[0]))
                if len(lines) > 1:
                    print("       B %s" % lines[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
