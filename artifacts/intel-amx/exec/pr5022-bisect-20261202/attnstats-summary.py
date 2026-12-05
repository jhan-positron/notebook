#!/usr/bin/env python3
"""amd-regress-20261127: tron's own attention timers of pilot runs with TRON_ATTN_STATS=1, per decode step and per arm.

Words: tron = the inference program under test. Arm = one rinzler file under test. Engine = one rinzler process.
Decode step (forward pass of the class "decode_like") = one pass of the model in which every user gets one token.
Attention job = the attention of one layer in one decode step. Pool worker = one thread of the engine's worker pool.
TSC = the time stamp counter of the CPU. All timers are TSC ticks, and the file gives the tick rate (tsc_hz).

The timers (names of tron's attn_stats.hpp):
  T1 = wall time of one decode step
  T2 = busy time of one attention job on one worker (its sections and its part of the join)
  T3 = wall time of one attention job as worker 0 sees it
  T4 = layer period on worker 0: from the start of the attention job of one layer to the start of the next layer's
       job. The last layer has no period.
  T5 = time a worker waits in the join with no join progress (inside T2). T2 - T5 = compute and fold.
l2-run.sh stores the statistics leaves of every engine after the load (<run>.<engine>.attnstats). The values count
from the start of the engine, so they cover the whole run. Only the class "decode_like" is read here.

Output per arm: the mean over the engines of all given passes, in microseconds per decode step, and the range of
the single engines. With --workers it also lists the workers with the largest compute time and join wait.

Usage: attnstats-summary.py --l2 DIR --passes "57 58" [--cell G] [--arms "x y X Y"] [--json FILE] [--workers]
"""
import collections
import glob
import json
import os
import re
import statistics
import sys

CLASS = "decode_like"


def read_leaves(path):
    """{leaf name: parsed JSON} of one .attnstats file."""
    out, name, buf = {}, None, []
    def close():
        if name is not None:
            text = "".join(buf).strip()
            try:
                out[name] = json.loads(text) if text else {}
            except ValueError:
                out[name] = {"unparsed": text[:200]}
    for line in open(path, errors="replace"):
        if line.startswith("== "):
            close()
            name, buf = line[3:].strip().rsplit("/", 1)[-1], []
        else:
            buf.append(line)
    close()
    return out


def engine_record(path):
    lv = read_leaves(path)
    s = lv.get("summary", {})
    fw = lv.get(CLASS + "_forwards", {})
    if not s.get("on") or not fw.get("forwards"):
        return None
    hz, n = float(s["tsc_hz"]), float(fw["forwards"])
    us = lambda cycles: cycles / hz * 1e6 / n       # microseconds per decode step
    layers, workers = {}, {}
    for k, v in lv.items():
        m = re.match(CLASS + r"_layer_(\d+)$", k)
        if m:
            layers[int(m.group(1))] = v
        m = re.match(CLASS + r"_worker_(\d+)$", k)
        if m:
            workers[int(m.group(1))] = v
    rec = {"file": os.path.basename(path), "forwards": n, "tsc_hz": hz, "n_workers": s.get("n_workers"),
           "attn_workers": [fw.get("n_attn_workers_min"), fw.get("n_attn_workers_max")],
           "T1_us": us(fw["wall_cycles"]), "T1_max_us": fw["wall_max_cycles"] / hz * 1e6}
    rec["T3_us"] = us(sum(v.get("wall_cycles_w0", 0) for v in layers.values()))
    rec["T4_us"] = us(sum(v.get("period_cycles_w0", 0) for v in layers.values()))
    # T3 of the layers that have a period (all but the last one), so that T4 - T3 is the rest of the layer
    with_period = [v for v in layers.values() if v.get("period_count_w0")]
    rec["T3_of_layers_with_period_us"] = us(sum(v.get("wall_cycles_w0", 0) for v in with_period))
    rec["rest_of_layer_us"] = rec["T4_us"] - rec["T3_of_layers_with_period_us"]
    rec["T2_us"] = us(sum(v.get("busy_cycles", 0) for v in workers.values()))
    rec["T5_us"] = us(sum(v.get("join_wait_cycles", 0) for v in workers.values()))
    rec["compute_us"] = rec["T2_us"] - rec["T5_us"]
    rec["attn_jobs_per_step"] = sum(v.get("attn_jobs", 0) for v in workers.values()) / n
    rec["workers"] = {w: {"jobs": v.get("attn_jobs", 0) / n, "T2_us": us(v.get("busy_cycles", 0)), "T5_us": us(v.get("join_wait_cycles", 0)),
                          "compute_us": us(v.get("busy_cycles", 0) - v.get("join_wait_cycles", 0))}
                      for w, v in workers.items() if v.get("attn_jobs")}
    rec["layers"] = {l: {"T3_us": us(v.get("wall_cycles_w0", 0)), "T4_us": us(v.get("period_cycles_w0", 0)),
                         "T3_max_us": v.get("wall_max_cycles_w0", 0) / hz * 1e6,
                         "fpga_query_passes": v.get("fpga_query_passes", 0) / n,
                         "fpga_k_tokens": v.get("fpga_k_tokens", 0) / n} for l, v in layers.items()}
    # software work of the class, summed over workers: visits and K tokens of the AVX path
    keys = collections.Counter()
    for v in workers.values():
        for k, val in v.items():
            if k.endswith("_visits") or k.endswith("_k_tokens"):
                keys[k] += val
    rec["work"] = {k: val / n for k, val in keys.items() if val}
    rec["fpga_query_passes"] = sum(v.get("fpga_query_passes", 0) for v in layers.values()) / n
    rec["fpga_k_tokens"] = sum(v.get("fpga_k_tokens", 0) for v in layers.values()) / n
    return rec


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, passes, cell = opt("--l2"), opt("--passes").split(), opt("--cell", "G")
    arms = opt("--arms", "x y X Y").split()
    recs = collections.defaultdict(list)
    for p in passes:
        for arm in arms:
            for f in sorted(glob.glob(os.path.join(l2, "logs", "%s__%s__p%s.*.attnstats" % (cell, arm, p)))):
                r = engine_record(f)
                if r:
                    recs[arm].append(r)
    rows = [("T1 decode step, wall", "T1_us"), ("T4 layer periods, summed (all layers but the last)", "T4_us"),
            ("T3 attention jobs, wall on worker 0, summed", "T3_us"), ("rest of the layers (T4 minus T3 of those layers)", "rest_of_layer_us"),
            ("T2 busy time, summed over workers", "T2_us"), ("T5 join wait, summed over workers", "T5_us"),
            ("T2 - T5 compute and fold, summed over workers", "compute_us"), ("attention jobs of all workers per step", "attn_jobs_per_step"),
            ("FPGA attention passes per step (pass x query)", "fpga_query_passes"), ("K tokens on the FPGA per step", "fpga_k_tokens")]
    out = {"arms": {}, "rows": [r[1] for r in rows]}
    print("%-52s" % "microseconds per decode step (mean, range of engines)" + "".join("%28s" % ("arm " + a + " (n=%d)" % len(recs[a])) for a in arms))
    for label, key in rows:
        line = "%-52s" % label
        for a in arms:
            v = [r[key] for r in recs[a]]
            if not v:
                line += "%28s" % "-"
                continue
            out["arms"].setdefault(a, {})[key] = {"mean": statistics.fmean(v), "min": min(v), "max": max(v), "n": len(v)}
            line += "%12.1f (%.1f to %.1f)" % (statistics.fmean(v), min(v), max(v))
        print(line)
    for a in arms:
        if recs[a]:
            out["arms"][a]["forwards"] = [r["forwards"] for r in recs[a]]
            out["arms"][a]["attn_workers"] = recs[a][0]["attn_workers"]
            out["arms"][a]["work"] = {k: statistics.fmean(r["work"].get(k, 0) for r in recs[a]) for k in recs[a][0]["work"]}
            # per worker and per layer: mean over the engines
            ws = sorted(set(w for r in recs[a] for w in r["workers"]))
            out["arms"][a]["workers"] = {w: {k: statistics.fmean(r["workers"][w][k] for r in recs[a] if w in r["workers"])
                                             for k in ("jobs", "T2_us", "T5_us", "compute_us")} for w in ws}
            ls = sorted(set(l for r in recs[a] for l in r["layers"]))
            out["arms"][a]["layers"] = {l: {k: statistics.fmean(r["layers"][l][k] for r in recs[a] if l in r["layers"])
                                            for k in ("T3_us", "T4_us", "T3_max_us", "fpga_query_passes", "fpga_k_tokens")} for l in ls}
    print("decode steps per engine: " + "; ".join("%s %s" % (a, " ".join("%d" % r["forwards"] for r in recs[a])) for a in arms if recs[a]))
    print("attention workers (min, max): " + "; ".join("%s %s" % (a, recs[a][0]["attn_workers"]) for a in arms if recs[a]))
    for a in arms:
        if recs[a]:
            print("software work per step, arm %s: %s" % (a, ", ".join("%s %.0f" % kv for kv in sorted(out["arms"][a]["work"].items()))))
    if "--workers" in argv:
        for a in arms:
            if not recs[a]:
                continue
            w = out["arms"][a]["workers"]
            comp = sorted(w.items(), key=lambda kv: -kv[1]["compute_us"])
            wait = sorted(w.items(), key=lambda kv: -kv[1]["T5_us"])
            print("arm %s: %d workers with attention jobs; compute per worker: mean %.1f us, largest %s" % (
                a, len(w), statistics.fmean(v["compute_us"] for v in w.values()),
                ", ".join("w%d %.1f" % (k, v["compute_us"]) for k, v in comp[:8])))
            print("        join wait per worker: mean %.1f us, largest %s; smallest %s" % (
                statistics.fmean(v["T5_us"] for v in w.values()), ", ".join("w%d %.1f" % (k, v["T5_us"]) for k, v in wait[:8]),
                ", ".join("w%d %.1f" % (k, v["T5_us"]) for k, v in wait[-4:])))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
