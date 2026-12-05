#!/usr/bin/env python3
"""intel-amd-diff-20261202: exploring read-out of the per-worker records of stored runs on andoria-b1a3.

Words: tron = the inference program under test. Engine = one server process of tron. Worker = a CPU thread of an
engine that computes attention. Key token = one earlier token whose key vector the worker reads. Busy ticks = the
ticks of the CPU clock that a worker spends inside its attention jobs (field busy_cycles of the statistics file).
They hold the join wait. Join wait = the ticks that a worker waits for the other workers of its layer (field
join_wait_cycles). Own ticks = busy ticks minus join wait: the time that the worker computes (the definition of
"own time per CPU key token" in exec/amd-mech-20261130/join-wait-pairs.py).
Side A = both work arrays at offset 512 (slow on the AMD CPU). Side B = both at 2304. Pair k of a part = the runs
<cell>__<arm>__p<base + 2k - 1> (side A) and p<base + 2k> (side B).
The statistics file of a run (logs/<run>.0-2.attnstats) holds one record per worker. This script sums them.
Every value is exploring. It decides nothing.

Usage: worker-totals.py <cell> <arm> <base pass> "<pairs>" [--workers] [--json FILE]
  worker-totals.py I B 44000 "1 2 3 4"        totals over all workers, side A against side B
  --workers                                    also one line per worker (own ticks per key token on both sides)
  --json FILE                                  also write the values to FILE
"""
import json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
L2 = os.path.normpath(os.path.join(HERE, "..", "results", "amd-mech-20261130", "andoria-b1a3", "l2"))
argv = [a for a in sys.argv[1:] if a != "--workers"]
js = None
if "--json" in argv:
    js = argv[argv.index("--json") + 1]
    del argv[argv.index("--json"):argv.index("--json") + 2]
if len(argv) != 4:
    raise SystemExit(__doc__)
cell, arm, base, ks = argv[0], argv[1], int(argv[2]), [int(x) for x in argv[3].split()]


def run(p):
    f = os.path.join(L2, "logs", "%s__%s__p%d.0-2.attnstats" % (cell, arm, p))
    busy = tok = join = jobs = 0
    per, name = {}, None
    for line in open(f):
        if line.startswith("== "):
            m = re.search(r"decode_like_worker_(\d+)$", line.strip())
            name = int(m.group(1)) if m else None
        elif name is not None and line.startswith("{"):
            d = json.loads(line)
            t = d["ready_avx_k_tokens"] + d["pending_avx_k_tokens"]
            busy += d["busy_cycles"]; tok += t; join += d["join_wait_cycles"]; jobs += d["attn_jobs"]
            if t > 1000000:
                per[name] = ((d["busy_cycles"] - d["join_wait_cycles"]) / t, d["join_wait_cycles"] / max(d["attn_jobs"], 1), t / 1e6)
            name = None
    return {"own_per_tok": (busy - join) / tok, "join_per_tok": join / tok, "join_share": 100.0 * join / busy, "tok": tok / 1e6,
            "own_total": (busy - join) / 1e9, "join_total": join / 1e9, "jobs": jobs / 1e6, "per": per}


A = [run(base + 2 * k - 1) for k in ks]
B = [run(base + 2 * k) for k in ks]
m = lambda rows, key: statistics.fmean(r[key] for r in rows)
ws = sorted(set.intersection(*[set(r["per"]) for r in A + B]))
print("exploring read-out, read %s" % os.popen("date -u +%FT%TZ").read().strip())
print("cell %s, arm %s, passes from %d, pairs %s (%d pairs). Workers with more than 1e6 key tokens in every run: %d" % (
    cell, arm, base, " ".join(map(str, ks)), len(ks), len(ws)))
for key, unit in (("own_per_tok", "own ticks per key token, all workers"), ("join_per_tok", "join wait per key token, all workers"),
                  ("own_total", "own ticks of all workers, 1e9"), ("join_total", "join wait of all workers, 1e9 ticks"),
                  ("join_share", "join wait in % of the busy ticks"), ("tok", "key tokens, 1e6"), ("jobs", "attention jobs, 1e6")):
    a, b = m(A, key), m(B, key)
    print("  %-40s side A %10.3f   side B %10.3f   A - B %+9.3f (%+.2f %%)" % (unit, a, b, a - b, 100 * (a - b) / b))
pair_pct = {}
for key, name in (("own_per_tok", "own ticks per key token"), ("join_per_tok", "join wait per key token")):
    d = [100.0 * (a[key] - b[key]) / b[key] for a, b in zip(A, B)]
    pair_pct[key] = d
    print("  %s, side A against side B, pair by pair in %%: %s" % (name, " ".join("%+.2f" % x for x in d)))
    print("      mean %+.2f %%, sd %s, lowest %+.2f %%, highest %+.2f %%, pairs above zero: %d of %d" % (
        statistics.fmean(d), "%.2f points" % statistics.stdev(d) if len(d) > 1 else "-", min(d), max(d), sum(1 for x in d if x > 0), len(d)))
rows = []
for w in ws:
    a = statistics.fmean(r["per"][w][0] for r in A); b = statistics.fmean(r["per"][w][0] for r in B)
    rows.append((w, a, b, 100 * (a - b) / b, statistics.fmean(r["per"][w][1] for r in A), statistics.fmean(r["per"][w][1] for r in B),
                 statistics.fmean(r["per"][w][2] for r in B)))
d = [r[3] for r in rows]
print("  own ticks per key token of one worker, side A against side B: mean %+.2f %%, median %+.2f %%, lowest %+.2f %%, highest %+.2f %%, "
      "sd %.2f points. Workers that are slower on side A: %d of %d" % (
          statistics.fmean(d), statistics.median(d), min(d), max(d), statistics.stdev(d), sum(1 for x in d if x > 0), len(d)))
if "--workers" in sys.argv:
    print("%6s %12s %12s %9s %10s %10s %9s" % ("worker", "A ticks/tok", "B ticks/tok", "A-B %", "join A", "join B", "Mtok B"))
    for r in sorted(rows, key=lambda r: -r[3]):
        print("%6d %12.2f %12.2f %+8.2f%% %10.0f %10.0f %9.2f" % r)
if js:
    keys = ("own_per_tok", "join_per_tok", "own_total", "join_total", "join_share", "tok", "jobs")
    json.dump({"cell": cell, "arm": arm, "base": base, "pairs": ks, "workers": len(ws),
               "totals": {k: {"a": m(A, k), "b": m(B, k)} for k in keys}, "pair_pct": pair_pct,
               "per_worker": {"mean_pct": statistics.fmean(d), "median_pct": statistics.median(d), "min_pct": min(d), "max_pct": max(d),
                              "sd_points": statistics.stdev(d), "slower_on_a": sum(1 for x in d if x > 0), "n": len(d)},
               "rows": [dict(zip(("worker", "own_a", "own_b", "pct", "join_a", "join_b", "mtok_b"), r)) for r in rows]},
              open(js, "w"), indent=1)
