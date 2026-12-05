#!/usr/bin/env python3
"""amd-mech-20261130: busy time of the attention workers per key token, from tron's own timers (pilot runs).

Words: tron = the inference program under test. Pilot run = a run with tron's attention timers (TRON_ATTN_STATS=1).
Worker = a pool thread that computes attention on the CPU. Busy cycles = time-stamp counter ticks (2.4 GHz on these
machines) that the workers spent inside the attention kernel, summed by tron over all workers of an engine
(counter busy_cycles of the section decode_like_totals). K token = one key token of one KV page visit (counters
ready_avx_k_tokens and pending_avx_k_tokens). Join wait = ticks that a worker waited for another worker before two
partial results were joined (counter join_wait_cycles), per attention job (attn_jobs).

The work of a run is fixed by the load: the same prompts give the same number of jobs, visits and K tokens. So the
busy cycles per K token compare the cost of the kernel itself between two settings of one binary. The layer time
that the pilot comparisons use (timer T4) is a wall time, and it also holds parts that do not change.
This number was not part of any rule that was fixed before the runs. It is a second look at the same runs.

Usage: busy-per-token.py --l2 DIR --cell G --a "E:9201 E:9203" --b "E:9202 E:9204" [--name TEXT]
       busy-per-token.py --l2 DIR --cell G --runs "T:15200 T:15201 ..."      (one line per run)
"""
import glob
import json
import os
import statistics
import sys


def totals(l2, cell, arm, p):
    """Sums over the engines of one run, or None."""
    files = sorted(glob.glob(os.path.join(l2, "logs", "%s__%s__p%d.*.attnstats" % (cell, arm, p))))
    if not files or not os.path.exists(os.path.join(l2, "%s__%s__p%d.ok" % (cell, arm, p))):
        return None
    tot = {}
    for f in files:
        sec = None
        for line in open(f):
            line = line.rstrip("\n")
            if line.startswith("== "):
                sec = line.rsplit("/attention/", 1)[-1]
            elif sec == "decode_like_totals" and line.startswith("{"):
                for k, v in json.loads(line).items():
                    if isinstance(v, (int, float)):
                        tot[k] = tot.get(k, 0) + v
    if not tot.get("busy_cycles"):
        return None
    kt = tot["ready_avx_k_tokens"] + tot["pending_avx_k_tokens"]
    return {"busy_per_k_token": tot["busy_cycles"] / kt, "join_wait_per_job": tot["join_wait_cycles"] / tot["attn_jobs"],
            "k_tokens": kt, "jobs": tot["attn_jobs"], "visits": tot["ready_avx_visits"] + tot["pending_avx_visits"]}


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, cell = opt("--l2"), opt("--cell", "G")

    def rows(text):
        out = []
        for el in text.split():
            arm, p = el.split(":")
            out.append((el, totals(l2, cell, arm, int(p))))
        return out
    if opt("--runs"):
        for el, t in rows(opt("--runs")):
            print("%-10s %s" % (el, "%8.2f busy cycles per K token, %8.0f join wait cycles per job, %d K tokens" % (
                t["busy_per_k_token"], t["join_wait_per_job"], t["k_tokens"]) if t else "no timers"))
        return
    a, b = rows(opt("--a")), rows(opt("--b"))
    if any(t is None for _, t in a + b):
        raise SystemExit("a run has no timers: %s" % " ".join(el for el, t in a + b if t is None))
    work = set((t["k_tokens"], t["jobs"], t["visits"]) for _, t in a + b)
    d = [x["busy_per_k_token"] - y["busy_per_k_token"] for (_, x), (_, y) in zip(a, b)]
    ma, mb = statistics.fmean(t["busy_per_k_token"] for _, t in a), statistics.fmean(t["busy_per_k_token"] for _, t in b)
    sd = statistics.stdev(d) if len(d) > 1 else float("nan")
    ja, jb = statistics.fmean(t["join_wait_per_job"] for _, t in a), statistics.fmean(t["join_wait_per_job"] for _, t in b)
    print("%s: busy cycles per K token A %.1f, B %.1f, A - B %+.1f (%+.2f %%), sd of the pair differences %.1f, %d pairs; join wait per job A %.0f, B %.0f (%+.1f %%); %s" % (
        opt("--name", ""), ma, mb, ma - mb, 100.0 * (ma - mb) / mb, sd, len(d), ja, jb, 100.0 * (ja - jb) / jb,
        "equal work on both sides" if len(work) == 1 else "the work differs between the runs: %s" % sorted(work)))


if __name__ == "__main__":
    main()
