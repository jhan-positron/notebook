#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of test 2 of the plan muse-glimmer/status/PR5666-intel-amd-difference.md
(probe build Y on the Intel CPU with AMX off), and of the same runs on the AMD CPU.

Words: tron = the inference program under test. Build Y = the newest probe build of tron (arm Y of the run
scripts). Its timers are in tron's attention statistics. Cell H = Muse Glimmer 30B on one engine with 4 users.
Visit = one call of the attention kernel for one KV page (a 64-token block of stored keys and values) and one
query token. Ready pass = the visits of the pages that were complete before the forward. Loop = the part of the
kernel that computes the dot products with the stored key vectors (K rows). Block = 16 key tokens in a row inside
the loop of a visit. One block reads one memory page of K rows. Softmax step = the part of the kernel after the
loop, with the sum over the V data. Tick = one tick of the CPU time stamp counter. Class = one class of the block
histogram, 256 ticks wide. The last class holds every block of 7,936 ticks or more. Layer time = the time of one
software-attention layer in microseconds (us), from tron's own timers. Join wait = the time that a worker waits
for the other workers of its layer. Pair = one run of side A and one run of side B, one directly after the other.

Two comparisons, with the settings of the AMD block XG (exec/amd-mech-20261130/README.md):
  U   the softmax step writes an array of its own, in one piece. Side A: that array at offset 512. Side B: at 1280.
      The score array and the query copies are at 2304 on both sides.
  A   tron as it is (one array for the scores and for the softmax step). Side A: the array at 512. Side B: at 2304.

The rule of test 2 (fixed in the record README.md of this folder before the first run):
  slow block   a block of the ready pass at or above the limit L. L = 1.5 times the upper edge of the middle class
               of side B (all blocks of all complete runs of side B of the comparison), rounded up to a class edge.
               This is the default rule of exec/amd-mech-20261130/block-table.py. On the stored AMD runs it gives
               3,072 ticks.
  quantity 1   the share of slow blocks in percent of the blocks. Pair difference A - B in points.
  quantity 2   the mean time of a block in ticks. Pair difference A - B in percent of side B of the pair.
  quantity 3   the layer time. Pair difference A - B in percent of side B of the pair.
  interval     mean +- f x sd of the pair differences. f = 1.00 for 8 pairs and 2.09 for 4 pairs, the factors of the
               stored comparisons.
  limits       quantity 1: half of the difference of the same comparison in the stored AMD block XG (U 2.12 points,
               A 1.12 points). Quantity 2: the same (U 3.08 %, A 1.75 %). Quantity 3: 1.17 %, the limit of the stored
               Intel comparisons.
  verdict      "differs, side A is higher" (whole interval above the limit), "differs, side A is lower" (whole
               interval below minus the limit), "same" (whole interval inside), "open" (every other case).
  noisy queue  the three reference runs of one nightly file span more than 1.17 % of their mean. Then no verdict of
               the queue is valid.
Every other block of the output is an exploring read-out. It decides nothing.

Usage: test2-readout.py intel [--pairs 8] [--json FILE]    test 2 on delphi-3b35 (passes 51001.. and 52001..)
       test2-readout.py amd [--pairs 4] [--json FILE]      the same settings on andoria-b1a3, cell H (46001.., 47001..)
       test2-readout.py stored                             the functions on the stored AMD runs of block XG (cell G)
"""
import importlib.util
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.join(HERE, "..", "amd-mech-20261130")
RES = os.path.join(HERE, "..", "results")
CLASS = 256
T_LAYER = 1.17
# Half of the difference of the same comparison in the stored AMD block XG (build Y, cell G, 2 runs per setting):
# share of slow blocks +4.24 and +2.23 points, mean block +6.15 and +3.50 %.
LIMITS = {"U": {"slow": 2.12, "block": 3.08}, "A": {"slow": 1.12, "block": 1.75}}
TITLES = {"U": "comparison U: the softmax array alone at 512 (side A) against 1280 (side B)",
          "A": "comparison A: tron as it is, the array at 512 (side A) against 2304 (side B)"}
PLACES = ["first", "second", "third", "later"]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


JW = module("join_wait_pairs", os.path.join(MECH, "join-wait-pairs.py"))
BT = module("block_table", os.path.join(MECH, "block-table.py"))
PT = module("probe_table", os.path.join(MECH, "probe-table.py"))
T1 = module("test1_readout", os.path.join(HERE, "test1-readout.py"))


def one_run(l2, cell, arm, p, cls="decode_like"):
    """Every quantity of one complete run. SystemExit when the run is missing or not complete."""
    run = "%s__%s__p%d" % (cell, arm, p)
    t = JW.totals(l2, cell, arm, p, "sw")
    out = {"run": run, "layer_us": t[JW.PILOT_TIME], "join": t["join wait per job, ticks"],
           "own": t["own time per CPU key token, ticks"], "hz": t["hz"], "engines": t["engines"]}
    amx = avx = 0
    for path in sorted(os.path.join(l2, "logs", f) for f in os.listdir(os.path.join(l2, "logs")) if f.startswith(run + ".") and f.endswith(".attnstats")):
        tot = JW.leaves(path)["decode_like_totals"]
        amx += tot.get("ready_amx_k_tokens", 0) + tot.get("pending_amx_k_tokens", 0)
        avx += tot.get("ready_avx_k_tokens", 0) + tot.get("pending_avx_k_tokens", 0)
    out["amx_share"] = 100.0 * amx / max(amx + avx, 1)
    text = open(os.path.join(l2, run + ".txt"), errors="replace").read()
    m = re.search(r"^load: (.*)$", text, re.M)
    out["load"] = {k: float(v) for k, v in re.findall(r"(busy_\w+)=([0-9.]+)%", m.group(1))} if m else {}
    d = BT.read(l2, run, cls, "_probe5")
    if d:
        out["hist"] = [sum(d["blk_hist_%d" % b][i] for b in range(4)) for i in range(32)]
        out["block"] = sum(d["blk_cycles"]) / max(sum(d["blk_count"]), 1)
        out["blocks"] = sum(d["blk_count"])
    q = PT.read(l2, run, cls)
    if q and "phase_cycles_ready" in q:
        n = max(sum(q["fill_visits_ready"]), 1)
        out["loop"], out["softmax"] = q["phase_cycles_ready"][1] / n, q["phase_cycles_ready"][2] / n
    if q and "seq_phase_cycles_ready" in q:
        vis = q["seq_visits_ready"]
        out["places"] = [[q["seq_cycles_ready"][k] / max(vis[k], 1), q["seq_phase_cycles_ready"][3 * k + 1] / max(vis[k], 1),
                          q["seq_phase_cycles_ready"][3 * k + 2] / max(vis[k], 1)] for k in range(4)]
    return out


def verdict_of(lo, hi, limit):
    if lo > limit:
        return "differs, side A is higher"
    if hi < -limit:
        return "differs, side A is lower"
    if -limit < lo and hi < limit:
        return "same"
    return "open"


def table(title, a, b, d, unit_abs, unit_diff, limit=None, digits=2):
    r = T1.interval(d)
    r.update(title=title, a=a, b=b, d=d, mean_a=statistics.fmean(a), mean_b=statistics.fmean(b))
    print("  %s" % title)
    print("    side A %s" % " ".join("%.*f" % (digits, x) for x in a))
    print("    side B %s" % " ".join("%.*f" % (digits, x) for x in b))
    print("    A - B  %s   (%s)" % (" ".join("%+.3f" % x for x in d), unit_diff))
    print("    mean of side A %.*f %s, of side B %.*f %s" % (digits + 1, r["mean_a"], unit_abs, digits + 1, r["mean_b"], unit_abs))
    print("    A - B: mean %+.3f, sd %.3f, interval %+.3f to %+.3f %s (factor %.4f, %d pairs)" % (
        r["mean"], r["sd"], r["lo"], r["hi"], unit_diff, r["factor"], r["n"]))
    if limit is not None:
        r["limit"], r["verdict"] = limit, verdict_of(r["lo"], r["hi"], limit)
        print("    VERDICT against the limit %.2f %s: %s" % (limit, unit_diff, r["verdict"]))
    return r


def comparison(key, l2, cell, arm, pairs):
    print(TITLES[key])
    print("  runs of side A: %s" % " ".join("p%d" % a for a, _ in pairs))
    print("  runs of side B: %s" % " ".join("p%d" % b for _, b in pairs))
    A = [one_run(l2, cell, arm, a) for a, _ in pairs]
    B = [one_run(l2, cell, arm, b) for _, b in pairs]
    out = {"pairs": pairs}
    hz = statistics.fmean(x["hz"] for x in A + B)
    out["hz"] = hz
    print("  tick rate %.4f GHz. Share of the key tokens of the CPU that the AMX code worked on: %.2f to %.2f %% of a run"
          % (hz / 1e9, min(x["amx_share"] for x in A + B), max(x["amx_share"] for x in A + B)))
    loads = [x["load"] for x in A + B if x["load"]]
    if loads:
        print("  CPU use sampled before each run: " + ", ".join(
            "%s %.2f to %.2f %%" % (k, min(v[k] for v in loads), max(v[k] for v in loads)) for k in sorted(loads[0])))
    if all("hist" in x for x in A + B):
        hb = [sum(x["hist"][i] for x in B) for i in range(32)]
        mc = BT.median_class(hb)
        lc = min((3 * (mc + 1) + 1) // 2, 31)
        out.update(median_class=mc, limit_class=lc, limit_ticks=lc * CLASS)
        print("  the usual block of side B: its middle class is %d to %d ticks (%.1f to %.1f ns for 16 key tokens)" % (
            mc * CLASS, (mc + 1) * CLASS - 1, mc * CLASS / hz * 1e9, (mc + 1) * CLASS / hz * 1e9))
        print("  limit of a slow block by the rule: %d ticks (%.1f ns)" % (lc * CLASS, lc * CLASS / hz * 1e9))
        share = lambda x: 100.0 * sum(x["hist"][lc:]) / max(sum(x["hist"]), 1)
        sa, sb = [share(x) for x in A], [share(x) for x in B]
        out["slow"] = table("QUANTITY 1, share of slow blocks in percent of the blocks of the ready pass", sa, sb,
                            [x - y for x, y in zip(sa, sb)], "%", "points", LIMITS[key]["slow"])
        ba, bb = [x["block"] for x in A], [x["block"] for x in B]
        out["block"] = table("QUANTITY 2, mean time of a block in ticks", ba, bb,
                             [100.0 * (x - y) / y for x, y in zip(ba, bb)], "ticks", "percent of side B", LIMITS[key]["block"], digits=1)
        out["block_ticks"] = {"a": statistics.fmean(ba), "b": statistics.fmean(bb)}
        print("    in ticks: A - B %+.1f. Per key token on side B: %.1f ticks, which is %.2f ns" % (
            statistics.fmean(ba) - statistics.fmean(bb), statistics.fmean(bb) / 16, statistics.fmean(bb) / 16 / hz * 1e9))
        ta, tb = sum(sum(x["hist"]) for x in A), sum(sum(x["hist"]) for x in B)
        ha = [sum(x["hist"][i] for x in A) for i in range(32)]
        print("  histogram of the block times, percent of the blocks of each side (all runs summed): class, side A, side B")
        for i in range(32):
            if ha[i] + hb[i] == 0:
                continue
            label = "%5d to %5d" % (i * CLASS, (i + 1) * CLASS - 1) if i < 31 else "%5d and more" % (i * CLASS)
            print("    %-14s %6.2f %6.2f%s" % (label, 100.0 * ha[i] / ta, 100.0 * hb[i] / tb, "   <- limit" if i == lc else ""))
    else:
        print("  no block timers in these runs: the quantities 1 and 2 cannot be read")
    la, lb = [x["layer_us"] for x in A], [x["layer_us"] for x in B]
    out["layer"] = table("QUANTITY 3, layer time in us", la, lb, [100.0 * (x - y) / y for x, y in zip(la, lb)], "us",
                         "percent of side B", T_LAYER)
    r = T1.interval([x - y for x, y in zip(la, lb)])
    out["layer_us"] = dict(r, a=la, b=lb)
    print("    in us: A - B mean %+.3f, sd %.3f, interval %+.3f to %+.3f us" % (r["mean"], r["sd"], r["lo"], r["hi"]))
    print("  exploring read-outs of the same runs (they decide nothing)")
    ja, jb = [x["join"] for x in A], [x["join"] for x in B]
    out["join"] = table("join wait per job in the software-attention layers, ticks", ja, jb,
                        [100.0 * (x - y) / y for x, y in zip(ja, jb)], "ticks", "percent of side B", digits=0)
    oa, ob = [x["own"] for x in A], [x["own"] for x in B]
    out["own"] = {"a": statistics.fmean(oa), "b": statistics.fmean(ob)}
    print("  own time of the workers per key token of the CPU: side A %.1f ticks (%.1f ns), side B %.1f ticks (%.1f ns)" % (
        out["own"]["a"], out["own"]["a"] / hz * 1e9, out["own"]["b"], out["own"]["b"] / hz * 1e9))
    if all("loop" in x for x in A + B):
        for name in ("loop", "softmax"):
            va, vb = statistics.fmean(x[name] for x in A), statistics.fmean(x[name] for x in B)
            out[name] = {"a": va, "b": vb}
            print("  %s, ticks per ready visit: side A %.1f, side B %.1f, A - B %+.1f (%+.2f %%)" % (
                "the loop" if name == "loop" else "the softmax step with the V sum", va, vb, va - vb, 100.0 * (va - vb) / vb))
    if all("places" in x for x in A + B):
        pa = [[statistics.fmean(x["places"][k][c] for x in A) for c in range(3)] for k in range(4)]
        pb = [[statistics.fmean(x["places"][k][c] for x in B) for c in range(3)] for k in range(4)]
        out["places"] = {"a": pa, "b": pb}
        print("  ready visits by their place in the call, ticks per visit. Columns: visit, loop, softmax step with the V sum")
        for name, v in (("side A", pa), ("side B", pb)):
            print("    %-7s %s" % (name, " | ".join("%-6s %7.0f %7.0f %7.0f" % (PLACES[k], v[k][0], v[k][1], v[k][2]) for k in range(4))))
        print("    %-7s %s" % ("A - B", " | ".join("%-6s %+7.0f %+7.0f %+7.0f" % (
            PLACES[k], pa[k][0] - pb[k][0], pa[k][1] - pb[k][1], pa[k][2] - pb[k][2]) for k in range(4))))
    return out


def references(l2, cell, items):
    """items: list of (arm, [passes]). Returns the noise flag: a span above 1.17 % of the mean, or a missing run."""
    noisy, out = False, {}
    print("reference runs (nightly files x and y at their default setting): layer time in us")
    for arm, passes in items:
        vals = []
        for p in passes:
            try:
                vals.append(JW.totals(l2, cell, arm, p, "sw")[JW.PILOT_TIME])
            except SystemExit:
                vals.append(None)
        got = [v for v in vals if v is not None]
        span = 100.0 * (max(got) - min(got)) / statistics.fmean(got) if len(got) == len(vals) and len(got) > 1 else None
        flag = span is None or span > T_LAYER
        noisy = noisy or flag
        out[arm] = {"layer_us": vals, "span_percent": span, "noisy": flag}
        print("  file %s: %s   span %s%s" % (arm, "  ".join("%.2f" % v if v is not None else "missing" for v in vals),
                                             "%.2f %% of the mean" % span if span is not None else "- (not every run is complete)",
                                             "   NOISY (above %.2f %%)" % T_LAYER if flag else ""))
    return out, noisy


def result(out):
    """The outcome words of test 2 from the verdicts of quantity 1 (slow blocks) and quantity 3 (layer time)."""
    lines = []
    for key in ("U", "A"):
        c = out.get(key)
        if not c or "slow" not in c:
            lines.append("%s: no verdict (no block timers)" % key)
            continue
        s, l = c["slow"]["verdict"], c["layer"]["verdict"]
        if s == "same":
            text = "no more slow blocks at the slow offset"
        elif s == "differs, side A is higher":
            text = "more slow blocks at the slow offset, and the layer time is \"%s\"" % l
        elif s == "differs, side A is lower":
            text = "fewer slow blocks at the slow offset (a reversal), and the layer time is \"%s\"" % l
        else:
            text = "the share of slow blocks is undecided (\"open\")"
        lines.append("%s: %s" % (key, text))
    return lines


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    mode = argv[0] if argv else ""
    if mode == "intel":
        n = int(opt("--pairs", "8"))
        l2, cell, arm = os.path.join(RES, "intel-amd-diff-20261202", "delphi-3b35", "l2"), "H", "Y"
        cmps = {"U": [(51000 + 2 * k - 1, 51000 + 2 * k) for k in range(1, n + 1)],
                "A": [(52000 + 2 * k - 1, 52000 + 2 * k) for k in range(1, n + 1)]}
        refs = [("x", [51901, 51902, 51903]), ("y", [51901, 51902, 51903])]
        name = "test 2: build Y on delphi-3b35 (Intel CPU), AMX off, cell H"
    elif mode == "amd":
        n = int(opt("--pairs", "4"))
        l2, cell, arm = os.path.join(RES, "amd-mech-20261130", "andoria-b1a3", "l2"), "H", "Y"
        cmps = {"U": [(46000 + 2 * k - 1, 46000 + 2 * k) for k in range(1, n + 1)],
                "A": [(47000 + 2 * k - 1, 47000 + 2 * k) for k in range(1, n + 1)]}
        refs = [("x", [46901, 46902, 46903]), ("y", [46901, 46902, 46903])]
        name = "the settings of test 2 on andoria-b1a3 (AMD CPU), build Y, cell H"
    elif mode == "stored":
        l2, cell, arm = os.path.join(RES, "amd-mech-20261130", "andoria-b1a3", "l2"), "G", "Y"
        cmps = {"U": [(34061, 34051), (34062, 34052)], "A": [(34101, 34111), (34102, 34112)]}
        refs = [("x", [34931, 34932]), ("y", [34931, 34932])]
        name = "check on stored runs: block XG of the root-cause work, build Y on andoria-b1a3, cell G (2 runs per setting)"
    else:
        raise SystemExit(__doc__)
    print(name)
    print("read %s, run folder %s" % (os.popen("date -u +%FT%TZ").read().strip(), os.path.normpath(l2)))
    print()
    out = {"mode": mode, "l2": os.path.normpath(l2)}
    out["references"], noisy = references(l2, cell, refs)
    out["noisy"] = noisy
    print()
    complete = True
    for key in ("U", "A"):
        try:
            out[key] = comparison(key, l2, cell, arm, cmps[key])
        except SystemExit as e:
            complete = False
            print("%s\n  NOT COMPLETE: %s" % (TITLES[key], e))
        print()
    if mode == "stored":
        print("The stored block has 2 runs per setting and 2 reference runs per file. The verdict words above decide nothing.")
    elif noisy or not complete:
        print("NO VALID VERDICT: %s" % ("the queue is noisy by the rule" if noisy else "a comparison is not complete"))
    else:
        out["result"] = result(out)
        print("RESULT (%s):" % name)
        for line in out["result"]:
            print("  comparison %s" % line)
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
