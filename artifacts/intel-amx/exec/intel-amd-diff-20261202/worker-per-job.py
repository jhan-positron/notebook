#!/usr/bin/env python3
"""intel-amd-diff-20261202: exploring table of own time and join wait per attention job, one line per worker.

Words: worker = a CPU thread of an engine that computes attention. Attention job = the work of one worker for one
attention layer of one forward. Join wait = the ticks that a worker waits in the join with no join progress (field
join_wait_cycles, tron's timer T5). Own ticks = busy ticks (field busy_cycles, timer T2) minus join wait: compute
plus fold. The worker records sum over all layers, also over the layers with a pass of the FPGA cards. In such a
layer the join also ends when a card pass is ready. Pending visit = a page visit of the second pass of a job, after
the K and V values of the layer came from the cards. Side A = both work arrays at offset 512. Side B = both at 2304.
Pair k = the runs <cell>__<arm>__p<base + 2k - 1> (side A) and p<base + 2k> (side B). Set s = the pairs 4s - 3 to 4s.
The table is sorted by the join wait of side B: the workers that the others wait for come first.
Every value is exploring. It decides nothing.

Usage: worker-per-job.py <cell> <arm> <base pass> "<sets>"
"""
import json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.normpath(os.path.join(HERE, "..", "results", "amd-mech-20261130", "andoria-b1a3", "l2", "logs"))
if len(sys.argv) != 5:
    raise SystemExit(__doc__)
cell, arm, base, sets = sys.argv[1], sys.argv[2], int(sys.argv[3]), [int(x) for x in sys.argv[4].split()]
ks = [k for s in sets for k in range(4 * s - 3, 4 * s + 1)]


def load(p):
    out, name = {}, None
    for line in open(os.path.join(LOGS, "%s__%s__p%d.0-2.attnstats" % (cell, arm, p))):
        if line.startswith("== "):
            m = re.search(r"decode_like_worker_(\d+)$", line.strip())
            name = int(m.group(1)) if m else None
        elif name is not None and line.startswith("{"):
            out[name] = json.loads(line)
            name = None
    return out


A = [load(base + 2 * k - 1) for k in ks]
B = [load(base + 2 * k) for k in ks]
ws = sorted(w for w in A[0] if all(w in r and r[w]["attn_jobs"] > 50000 for r in A + B))
own = lambda d: (d["busy_cycles"] - d["join_wait_cycles"]) / d["attn_jobs"]
join = lambda d: d["join_wait_cycles"] / d["attn_jobs"]
tok = lambda d: (d["ready_avx_k_tokens"] + d["pending_avx_k_tokens"]) / d["attn_jobs"]
pend = lambda d: d["pending_avx_visits"] / d["attn_jobs"]
rows = []
for w in ws:
    f = lambda rs, g: statistics.fmean(g(r[w]) for r in rs)
    do = [own(a[w]) - own(b[w]) for a, b in zip(A, B)]
    dj = [join(a[w]) - join(b[w]) for a, b in zip(A, B)]
    rows.append((w, f(B, own), statistics.fmean(do), sum(1 for x in do if x > 0), f(B, join), statistics.fmean(dj),
                 sum(1 for x in dj if x > 0), f(B, tok), f(B, pend)))
print("exploring table, read %s" % os.popen("date -u +%FT%TZ").read().strip())
print("cell %s, arm %s, passes from %d, sets %s (%d pairs), engine 0-2. Workers with more than 50,000 jobs in every run: %d" % (
    cell, arm, base, " ".join(map(str, sets)), len(ks), len(ws)))
print("columns: own ticks per job on side B, its change A - B, pairs with a higher value on side A; the same three for the join wait;")
print("key tokens per job and pending visits per job on side B")
print("%6s %10s %9s %5s %10s %9s %5s %8s %8s" % ("worker", "own B", "A - B", "pairs", "join B", "A - B", "pairs", "tokens", "pending"))
for r in sorted(rows, key=lambda r: r[4]):
    print("%6d %10.0f %+9.0f %5d %10.0f %+9.0f %5d %8.1f %8.2f" % r)
do, dj = [r[2] for r in rows], [r[5] for r in rows]
print("change of the own ticks per job, over the workers: mean %+.0f, lowest %+.0f, highest %+.0f ticks. Workers with a higher value on side A: %d of %d" % (
    statistics.fmean(do), min(do), max(do), sum(1 for x in do if x > 0), len(do)))
print("change of the join wait per job, over the workers: mean %+.0f, lowest %+.0f, highest %+.0f ticks. Workers with a higher value on side A: %d of %d" % (
    statistics.fmean(dj), min(dj), max(dj), sum(1 for x in dj if x > 0), len(dj)))
