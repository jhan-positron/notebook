#!/usr/bin/env python3
"""intel-amd-diff-20261202: exploring read-out of the software-attention layers of stored pairs on andoria-b1a3.

Words: software-attention layer = a layer without a pass of the FPGA cards. Its join wait is a wait for the other
workers only. Join wait per job, own time per CPU key token and the layer time are the quantities of
exec/amd-mech-20261130/join-wait-pairs.py (population "sw"). Side A = both work arrays at offset 512. Side B = both
at 2304. Pair k = the runs <cell>__<arm>__p<base + 2k - 1> (side A) and p<base + 2k> (side B).
The script prints side A minus side B for the three quantities, and how much of the layer-time difference the
join wait per job holds. Every value is exploring. It decides nothing.

Usage: sw-own-join.py <cell> <arm> <base pass> "<sets>" [--intel] [--json FILE]
  --intel   the runs of delphi-3b35 (Intel CPU, engine 1-2) in place of the runs of andoria-b1a3 (AMD CPU, engine 0-2)
"""
import importlib.util, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("test1_readout", os.path.join(HERE, "test1-readout.py"))
T1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T1)
argv = [a for a in sys.argv[1:] if a != "--intel"]
ENGINE = "0-2"
if "--intel" in sys.argv:
    T1.L2 = os.path.join(HERE, "..", "results", "intel-amd-diff-20261202", "delphi-3b35", "l2")
    ENGINE = "1-2"
js = None
if "--json" in argv:
    js = argv[argv.index("--json") + 1]
    del argv[argv.index("--json"):argv.index("--json") + 2]
if len(argv) != 4:
    raise SystemExit(__doc__)
cell, arm, base, sets = argv[0], argv[1], int(argv[2]), [int(x) for x in argv[3].split()]
pairs = T1.pairs_of(base, sets)
print("exploring read-out of the software-attention layers, read %s" % os.popen("date -u +%FT%TZ").read().strip())
print("%s, engine %s, cell %s, arm %s, passes from %d, sets %s" % (
    "delphi-3b35 (Intel CPU)" if ENGINE == "1-2" else "andoria-b1a3 (AMD CPU)", ENGINE, cell, arm, base, " ".join(map(str, sets))))
print()
out = {"cell": cell, "arm": arm, "base": base, "sets": sets, "engine": ENGINE}
for name, key, unit in (("layer", T1.PILOT, "us"), ("join", T1.JOIN, "ticks"), ("own", "own time per CPU key token, ticks", "ticks")):
    out[name] = T1.compare(key, cell, pairs, ENGINE, key=key, unit=unit, arm=arm)
    r = out[name]
    pct = [100.0 * (a - b) / b for a, b in zip(r["a"], r["b"])]
    out[name]["pct"] = pct
    print("    in percent of side B, pair by pair: %s" % " ".join("%+.2f" % x for x in pct))
    print("    mean %+.2f %%, sd %.2f points, pairs above zero: %d of %d" % (
        statistics.fmean(pct), statistics.stdev(pct), sum(1 for x in pct if x > 0), len(pct)))
    print()
hz = T1.JW.totals(T1.L2, cell, arm, pairs[0][0], "sw", ENGINE)["hz"]
join_us = out["join"]["mean"] / hz * 1e6
out["hz"], out["join_us"], out["join_share_of_loss"] = hz, join_us, 100.0 * join_us / out["layer"]["mean"]
print("tick rate %.4f GHz. The join wait per job grows by %.1f ticks = %.3f us. The layer time grows by %.3f us." % (
    hz / 1e9, out["join"]["mean"], join_us, out["layer"]["mean"]))
print("So the growth of the join wait per job is %.0f %% of the growth of the layer time." % out["join_share_of_loss"])


def split(p):
    """The parts of the layer period of one run, pooled over its software-attention layers, in ticks.
    T3 = wall time of the attention job on worker 0, entry to return, every wait included (field wall_cycles_w0).
    T4 = the layer period on worker 0 (field period_cycles_w0). Busy per job = timer T2, the mean over the workers."""
    lv = T1.JW.leaves(os.path.join(T1.L2, "logs", "%s__%s__p%d.%s.attnstats" % (cell, arm, p, ENGINE)))
    sw = [v for k, v in lv.items() if re.match(r"decode_like_layer_\d+$", k) and v["fpga_query_passes"] == 0 and v["period_cycles_w0"] > 0]
    t = {}
    for v in sw:
        T1.JW.add(t, v)
    n, jobs = t["period_count_w0"], t["attn_jobs"]
    return {"T4, the layer period on worker 0": t["period_cycles_w0"] / n,
            "T3, the wall time of the job on worker 0": t["wall_cycles_w0"] / n,
            "T4 minus T3, from the return of the job to the next job": (t["period_cycles_w0"] - t["wall_cycles_w0"]) / n,
            "T3 minus busy per job, the wait before the compute": t["wall_cycles_w0"] / n - t["busy_cycles"] / jobs,
            "busy per job (T2), mean over the workers": t["busy_cycles"] / jobs,
            "join wait per job (T5)": t["join_wait_cycles"] / jobs,
            "own ticks per job (T2 minus T5)": (t["busy_cycles"] - t["join_wait_cycles"]) / jobs}


print()
print("the parts of the layer period, pooled over the software-attention layers, in ticks (us at the tick rate above):")
SA, SB = [split(a) for a, _ in pairs], [split(b) for _, b in pairs]
out["split"] = {}
for k in SA[0]:
    a, b = statistics.fmean(x[k] for x in SA), statistics.fmean(x[k] for x in SB)
    d = [x[k] - y[k] for x, y in zip(SA, SB)]
    out["split"][k] = {"a": a, "b": b, "d": d, "mean": statistics.fmean(d), "sd": statistics.stdev(d), "above_zero": sum(1 for x in d if x > 0)}
    print("  %-58s side A %9.1f  side B %9.1f  A - B %+8.1f ticks (%+.2f %%) = %+.3f us, sd %.1f, pairs above zero %d of %d" % (
        k, a, b, a - b, 100 * (a - b) / b, (a - b) / hz * 1e6, statistics.stdev(d), sum(1 for x in d if x > 0), len(d)))
if js:
    json.dump(out, open(js, "w"), indent=1)
