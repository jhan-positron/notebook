#!/usr/bin/env python3
"""intel-amd-diff-20261202: exploring read-out of the stage timers of the probe builds Y and Y2, side A against side B.

Words: worker = a CPU thread of an engine that computes attention. Attention job = the work of one worker for one
attention layer of one forward. The stages of a job, in their order (tron's statistics, build Z and later):
  entry      from the entry of the job to the start of the ready pass (a wait)
  ready      the ready pass: the visits of the pages that were complete before the forward
  upstream   the wait for the new K and V rows of the layer between the two passes
  pending    the pending pass: the visits of the newest page, after its K and V rows came
  join       the join and the rest of the job. It holds the join wait (timer T5).
Software-attention layer = a layer without a pass of the FPGA cards. Side A = the slow array offset of the
comparison, side B = the fast one. Pending worker = a worker with more than 0.5 pending visits per job.
"Sections done" of a worker = ready + upstream + pending: the ticks from the start of its ready pass until its
own sections of the layer are complete.
Every value is exploring. It decides nothing.

Usage: stage-split.py <cell> <arm> "<a:b a:b ...>" [--intel] [--json FILE]
  each a:b names one pair: pass a is side A, pass b is side B.
"""
import json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
argv = [a for a in sys.argv[1:] if a != "--intel"]
intel = "--intel" in sys.argv
js = None
if "--json" in argv:
    js = argv[argv.index("--json") + 1]
    del argv[argv.index("--json"):argv.index("--json") + 2]
if len(argv) != 3:
    raise SystemExit(__doc__)
cell, arm = argv[0], argv[1]
pairs = [tuple(int(x) for x in p.split(":")) for p in argv[2].split()]
L2 = os.path.normpath(os.path.join(HERE, "..", "results", *(("intel-amd-diff-20261202", "delphi-3b35", "l2") if intel else
                                                             ("amd-mech-20261130", "andoria-b1a3", "l2"))))
ENGINE = "1-2" if intel else "0-2"
STAGES = ("entry", "ready", "upstream", "pending", "join")


def leaves(p):
    out, name = {}, None
    for line in open(os.path.join(L2, "logs", "%s__%s__p%d.%s.attnstats" % (cell, arm, p, ENGINE))):
        if line.startswith("== "):
            name = line.strip().rsplit("/attention/", 1)[-1]
        elif name and line.startswith("{"):
            out[name] = json.loads(line)
            name = None
    return out


def run(p):
    lv = leaves(p)
    sw = [v for k, v in lv.items() if re.match(r"decode_like_layer_\d+$", k) and v["fpga_query_passes"] == 0 and v["period_cycles_w0"] > 0]
    jobs = sum(v["attn_jobs"] for v in sw)
    layer = {s: sum(v["stage_%s_cycles" % s] for v in sw) / jobs for s in STAGES}
    layer["join wait (T5)"] = sum(v["join_wait_cycles"] for v in sw) / jobs
    layer["join without the join wait"] = layer["join"] - layer["join wait (T5)"]
    layer["kernel of the ready pass"] = sum(v["kernel_ready_cycles"] for v in sw) / jobs
    layer["kernel of the pending pass"] = sum(v["kernel_pending_cycles"] for v in sw) / jobs
    layer["layer period (T4)"] = sum(v["period_cycles_w0"] for v in sw) / sum(v["period_count_w0"] for v in sw)
    ws = {}
    for k, v in lv.items():
        m = re.match(r"decode_like_worker_(\d+)$", k)
        if m and v["attn_jobs"] > 50000:
            j = v["attn_jobs"]
            r = {s: v["stage_%s_cycles" % s] / j for s in STAGES}
            r["done"] = r["ready"] + r["upstream"] + r["pending"]
            r["join wait"] = v["join_wait_cycles"] / j
            r["pending visits"] = v["pending_avx_visits"] / j
            ws[int(m.group(1))] = r
    return {"layer": layer, "workers": ws, "hz": float(lv["summary"]["tsc_hz"])}


A, B = [run(a) for a, _ in pairs], [run(b) for _, b in pairs]
hz = statistics.fmean(r["hz"] for r in A + B)
us = lambda t: t / hz * 1e6
print("exploring read-out of the stage timers, read %s" % os.popen("date -u +%FT%TZ").read().strip())
print("%s, engine %s, cell %s, arm %s, pairs (side A:side B) %s, tick rate %.4f GHz" % (
    "delphi-3b35 (Intel CPU)" if intel else "andoria-b1a3 (AMD CPU)", ENGINE, cell, arm, " ".join("%d:%d" % p for p in pairs), hz / 1e9))
print()
print("software-attention layers, ticks per job, mean over the workers (us in brackets):")
out = {"cell": cell, "arm": arm, "pairs": pairs, "engine": ENGINE, "hz": hz, "layer": {}, "classes": {}}
for k in A[0]["layer"]:
    a, b = statistics.fmean(r["layer"][k] for r in A), statistics.fmean(r["layer"][k] for r in B)
    d = [x["layer"][k] - y["layer"][k] for x, y in zip(A, B)]
    out["layer"][k] = {"a": a, "b": b, "d": d, "mean": statistics.fmean(d), "above_zero": sum(1 for x in d if x > 0)}
    print("  %-28s side A %9.1f  side B %9.1f  A - B %+8.1f ticks (%+6.2f %%) = %+.3f us, pairs above zero %d of %d" % (
        k, a, b, a - b, 100 * (a - b) / b if b else 0.0, us(a - b), sum(1 for x in d if x > 0), len(d)))
print()
common = sorted(set.intersection(*[set(r["workers"]) for r in A + B]))
pend = [w for w in common if statistics.fmean(r["workers"][w]["pending visits"] for r in B) > 0.5]
rest = [w for w in common if w not in pend]
print("all layers, ticks per job, by class of worker. Pending workers (more than 0.5 pending visits per job): %s. Other workers: %d" % (
    " ".join(map(str, pend)) or "none", len(rest)))
for title, group in (("pending workers", pend), ("other workers", rest)):
    if not group:
        continue
    out["classes"][title] = {}
    for k in ("ready", "upstream", "pending", "done", "join", "join wait"):
        a = statistics.fmean(r["workers"][w][k] for r in A for w in group)
        b = statistics.fmean(r["workers"][w][k] for r in B for w in group)
        d = [statistics.fmean(x["workers"][w][k] for w in group) - statistics.fmean(y["workers"][w][k] for w in group) for x, y in zip(A, B)]
        out["classes"][title][k] = {"a": a, "b": b, "d": d, "above_zero": sum(1 for x in d if x > 0)}
        print("  %-16s %-10s side A %9.1f  side B %9.1f  A - B %+8.1f ticks (%+6.2f %%) = %+.3f us, pairs above zero %d of %d" % (
            title, k, a, b, a - b, 100 * (a - b) / b if b else 0.0, us(a - b), sum(1 for x in d if x > 0), len(d)))
print()
print("the workers whose sections are done last (mean of side B), with the change on side A:")
rows = []
for w in common:
    b = statistics.fmean(r["workers"][w]["done"] for r in B); a = statistics.fmean(r["workers"][w]["done"] for r in A)
    rows.append((w, b, a - b, statistics.fmean(r["workers"][w]["join wait"] for r in B),
                 statistics.fmean(r["workers"][w]["join wait"] for r in A) - statistics.fmean(r["workers"][w]["join wait"] for r in B),
                 statistics.fmean(r["workers"][w]["pending visits"] for r in B)))
print("%6s %12s %9s %12s %9s %9s" % ("worker", "done B", "A - B", "join wait B", "A - B", "pending"))
for r in sorted(rows, key=lambda r: -r[1])[:12]:
    print("%6d %12.0f %+9.0f %12.0f %+9.0f %9.2f" % r)
d = [r[2] for r in rows]
print("change of \"sections done\" over all %d workers: mean %+.0f, median %+.0f, lowest %+.0f, highest %+.0f ticks" % (
    len(d), statistics.fmean(d), statistics.median(d), min(d), max(d)))
out["rows"] = rows
if js:
    json.dump(out, open(js, "w"), indent=1)
