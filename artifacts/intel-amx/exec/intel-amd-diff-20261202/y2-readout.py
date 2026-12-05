#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of the tests 3 and 7 of the plan
muse-glimmer/status/PR5666-intel-amd-difference.md (probe build Y2), and of their smoke and calibration runs.

Words: as in test2-readout.py of this folder (tron, cell H, visit, ready pass, loop, block, softmax step, tick,
layer time, pair). Build Y2 = probe build Y plus three switches (record README.md, section "Build Y2").
Setting = one set of values of the new switches. Each test runs one comparison of test 2 (two offsets of the array
that the softmax step writes: side A is the slow offset of the AMD CPU, side B the fast one) under three settings:
  test 3   base, XA (4 extra cache line reads per key token over 4 memory pages), XB (the same reads inside 1 page)
  test 7   base, T (a wait at every key token), V (the control: the same total wait once per page visit)

Test 3 uses the quantities, limits and verdict words of test 2 for every setting (test2-readout.py): the share of
slow blocks in points, the mean block in percent of side B, the layer time in percent of side B.
Test 7 uses two quantities per setting, with limits that its design fixes before its first run (they are options
here, with no default):
  quantity B   the mean time of a block in ticks. Pair difference A - B in ticks. Limit --limit-block.
  quantity L   the layer time in us. Pair difference A - B in us. Limit --limit-layer.
  interval     mean +- f x sd of the pair differences, f = 1.00 for 8 pairs (the factor of the stored comparisons).
  verdict      "differs, side A is higher" (whole interval above the limit), "differs, side A is lower" (whole
               interval below minus the limit), "same" (whole interval inside), "open" (every other case).
  noisy queue  the three reference runs of one nightly file span more than 1.17 % of their mean. Then no verdict of
               the queue is valid.
Every other block of the output is an exploring read-out. It decides nothing.

Usage: y2-readout.py intel 3 [--comparison A] [--pairs 8] [--json FILE]
       y2-readout.py amd 7 --limit-block TICKS --limit-layer US [--comparison A] [--pairs 8] [--json FILE]
       y2-readout.py <intel|amd> <3|7> --runs "53991 54991 55991"     table of single runs (smoke, calibration);
                                                                       the first run is the base of the differences.
                                                                       --cell G --arm Y reads stored runs of build Y
                                                                       --target-ns 84.52 adds the pace of each run
                                                                       against that pace (calibration of test 7)
"""
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
BASES = {("intel", "3"): 53000, ("amd", "7"): 56000, ("amd", "3"): 60000, ("intel", "7"): 63000}
NAMES = {"3": ["base", "XA", "XB"], "7": ["base", "T", "V"]}
TEXT = {"base": "no new switch", "XA": "4 extra reads per key token over 4 memory pages (16 KiB per visit)",
        "XB": "4 extra reads per key token inside 1 memory page", "T": "a wait at every key token",
        "V": "the control: the same total wait once per page visit"}


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


T2 = module("test2_readout", os.path.join(HERE, "test2-readout.py"))
# The cell and the build of the runs. The options --cell and --arm change them, for a check on stored runs.
CELL, ARM = "H", "Y2"


def folder(machine):
    if machine == "intel":
        return os.path.join(RES, "intel-amd-diff-20261202", "delphi-3b35", "l2")
    return os.path.join(RES, "amd-mech-20261130", "andoria-b1a3", "l2")


def single_runs(l2, passes, cell="H", arm="Y2", target_ns=None):
    """One line per run. The differences are against the first run of the list. With target_ns (the pace of the
    Intel loop in ns per key token) it also prints the pace of every run and its distance to that pace."""
    rows = [T2.one_run(l2, cell, arm, p) for p in passes]
    hz = rows[0]["hz"]
    print("tick rate %.4f GHz. Differences are against run p%d." % (hz / 1e9, passes[0]))
    if target_ns:
        print("pace = mean block / 16 at the tick rate of the run. Target pace %.2f ns per key token." % target_ns)
        for p, r in zip(passes, rows):
            pace = r["block"] / 16 / r["hz"] * 1e9
            print("p%-7d pace %7.2f ns per key token, %+6.2f ns (%+6.2f %%) against the target" % (
                p, pace, pace - target_ns, 100.0 * (pace - target_ns) / target_ns))
    print("%-8s %10s %12s %12s %14s %14s %12s %10s" % ("run", "layer us", "block ticks", "per token", "loop / visit", "softmax / v.", "own / token", "AMX %"))
    base = rows[0]
    for p, r in zip(passes, rows):
        print("p%-7d %10.2f %12.1f %12.2f %14.1f %14.1f %12.1f %10.2f" % (
            p, r["layer_us"], r.get("block", float("nan")), r.get("block", float("nan")) / 16, r.get("loop", float("nan")),
            r.get("softmax", float("nan")), r["own"], r["amx_share"]))
    print("differences to the first run:")
    for p, r in zip(passes[1:], rows[1:]):
        db, dl = r["block"] - base["block"], r["loop"] - base["loop"]
        print("p%-7d layer %+7.2f us (%+.2f %%), block %+8.1f ticks = %+7.2f ticks (%.2f ns) per key token, loop per ready visit %+9.1f ticks = %+7.2f per key token of a full page, softmax step %+7.1f ticks" % (
            p, r["layer_us"] - base["layer_us"], 100.0 * (r["layer_us"] - base["layer_us"]) / base["layer_us"], db, db / 16,
            db / 16 / hz * 1e9, dl, dl / 64, r["softmax"] - base["softmax"]))
    return rows


def setting_7(name, l2, pairs, limit_block, limit_layer, excess=None):
    print("setting %s (%s)" % (name, TEXT[name]))
    print("  runs of side A: %s" % " ".join("p%d" % a for a, _ in pairs))
    print("  runs of side B: %s" % " ".join("p%d" % b for _, b in pairs))
    A = [T2.one_run(l2, CELL, ARM, a) for a, _ in pairs]
    B = [T2.one_run(l2, CELL, ARM, b) for _, b in pairs]
    hz = statistics.fmean(x["hz"] for x in A + B)
    out = {"pairs": pairs, "hz": hz}
    loads = [x["load"] for x in A + B if x["load"]]
    if loads:
        print("  CPU use sampled before each run: " + ", ".join(
            "%s %.2f to %.2f %%" % (k, min(v[k] for v in loads), max(v[k] for v in loads)) for k in sorted(loads[0])))
    ba, bb = [x["block"] for x in A], [x["block"] for x in B]
    out["block"] = T2.table("QUANTITY B, mean time of a block in ticks", ba, bb, [x - y for x, y in zip(ba, bb)], "ticks",
                            "ticks", limit_block, digits=1)
    print("    per key token: side A %.2f ticks (%.2f ns), side B %.2f ticks (%.2f ns)" % (
        statistics.fmean(ba) / 16, statistics.fmean(ba) / 16 / hz * 1e9, statistics.fmean(bb) / 16, statistics.fmean(bb) / 16 / hz * 1e9))
    la, lb = [x["layer_us"] for x in A], [x["layer_us"] for x in B]
    out["layer"] = T2.table("QUANTITY L, layer time in us", la, lb, [x - y for x, y in zip(la, lb)], "us", "us", limit_layer)
    print("  exploring read-outs of the same runs (they decide nothing)")
    if all("hist" in x for x in A + B):
        # Slow block of this setting: at or above the middle class of side B of the setting plus `excess` classes.
        # `excess` is the distance that the default rule of test 2 gives for the base setting. A wait inside the
        # blocks moves the middle class up, and the limit moves with it.
        hb = [sum(x["hist"][i] for x in B) for i in range(32)]
        mc = T2.BT.median_class(hb)
        if excess is None:
            excess = min((3 * (mc + 1) + 1) // 2, 31) - mc
        lc = min(mc + excess, 31)
        out.update(median_class=mc, excess_classes=excess, limit_ticks=lc * T2.CLASS)
        share = lambda x: 100.0 * sum(x["hist"][lc:]) / max(sum(x["hist"]), 1)
        sa, sb = [share(x) for x in A], [share(x) for x in B]
        print("  middle class of side B: %d to %d ticks. Slow block here: %d ticks or more (the middle class plus %d classes)" % (
            mc * T2.CLASS, (mc + 1) * T2.CLASS - 1, lc * T2.CLASS, excess))
        out["slow"] = T2.table("share of slow blocks in percent of the blocks of the ready pass", sa, sb,
                               [x - y for x, y in zip(sa, sb)], "%", "points")
    for key, title in (("loop", "the loop, ticks per ready visit"), ("softmax", "the softmax step with the V sum, ticks per ready visit"),
                       ("join", "join wait per job in the software-attention layers, ticks"), ("own", "own time of the workers per key token, ticks")):
        va, vb = statistics.fmean(x[key] for x in A), statistics.fmean(x[key] for x in B)
        out[key] = {"a": va, "b": vb}
        print("  %s: side A %.1f, side B %.1f, A - B %+.1f (%+.2f %%)" % (title, va, vb, va - vb, 100.0 * (va - vb) / vb))
    return out


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    global CELL, ARM
    machine, test = (argv + ["", ""])[:2]
    if (machine, test) not in BASES:
        raise SystemExit(__doc__)
    CELL, ARM = opt("--cell", "H"), opt("--arm", "Y2")
    l2, base = folder(machine), BASES[(machine, test)]
    print("read %s, run folder %s" % (os.popen("date -u +%FT%TZ").read().strip(), os.path.normpath(l2)))
    if "--runs" in argv:
        single_runs(l2, [int(p) for p in opt("--runs").split()], CELL, ARM, float(opt("--target-ns", "0")) or None)
        return
    key, n = opt("--comparison", "A"), int(opt("--pairs", "8"))
    where = "delphi-3b35 (Intel CPU), AMX off" if machine == "intel" else "andoria-b1a3 (AMD CPU)"
    name = "test %s: build %s on %s, cell %s, %s" % (test, ARM, where, CELL, T2.TITLES[key])
    print(name)
    print()
    out = {"machine": machine, "test": test, "comparison": key, "l2": os.path.normpath(l2)}
    out["references"], noisy = T2.references(l2, CELL, [("x", [base + 901, base + 902, base + 903]), ("y", [base + 901, base + 902, base + 903])])
    out["noisy"] = noisy
    print()
    complete = True
    for j, s in enumerate(NAMES[test]):
        pairs = [(base + 1000 * j + 2 * k - 1, base + 1000 * j + 2 * k) for k in range(1, n + 1)]
        try:
            if test == "3":
                print("SETTING %s (%s)" % (s, TEXT[s]))
                out[s] = T2.comparison(key, l2, CELL, ARM, pairs)
            else:
                out[s] = setting_7(s, l2, pairs, float(opt("--limit-block")), float(opt("--limit-layer")),
                                   out.get("base", {}).get("excess_classes"))
        except SystemExit as e:
            complete = False
            print("setting %s\n  NOT COMPLETE: %s" % (s, e))
        print()
    if complete:
        print("the settings side by side (means over the pairs)")
        b = out["base"]
        for s in NAMES[test]:
            c = out[s]
            if test == "3":
                print("  %-4s layer time: side A %.2f us, side B %.2f us. Mean block: side A %.1f, side B %.1f ticks. Side B against the base setting: block %+.1f ticks, layer %+.2f us" % (
                    s, c["layer"]["mean_a"], c["layer"]["mean_b"], c["block_ticks"]["a"], c["block_ticks"]["b"],
                    c["block_ticks"]["b"] - b["block_ticks"]["b"], c["layer"]["mean_b"] - b["layer"]["mean_b"]))
            else:
                print("  %-4s layer time: side A %.2f us, side B %.2f us. Mean block: side A %.1f, side B %.1f ticks. Side B against the base setting: block %+.1f ticks (%+.2f per key token), loop per ready visit %+.1f ticks (%+.2f per key token of a full page), layer %+.2f us" % (
                    s, c["layer"]["mean_a"], c["layer"]["mean_b"], c["block"]["mean_a"], c["block"]["mean_b"],
                    c["block"]["mean_b"] - b["block"]["mean_b"], (c["block"]["mean_b"] - b["block"]["mean_b"]) / 16,
                    c["loop"]["b"] - b["loop"]["b"], (c["loop"]["b"] - b["loop"]["b"]) / 64, c["layer"]["mean_b"] - b["layer"]["mean_b"]))
        print()
    if noisy or not complete:
        print("NO VALID VERDICT: %s" % ("the queue is noisy by the rule" if noisy else "a setting is not complete"))
    else:
        print("VERDICTS (%s):" % name)
        out["verdicts"] = {}
        for s in NAMES[test]:
            c = out[s]
            if test == "3":
                v = {"slow blocks": c["slow"]["verdict"], "mean block": c["block"]["verdict"], "layer time": c["layer"]["verdict"]}
            else:
                v = {"mean block": c["block"]["verdict"], "layer time": c["layer"]["verdict"]}
            out["verdicts"][s] = v
            print("  setting %-4s %s" % (s, "; ".join("%s: \"%s\"" % kv for kv in v.items())))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
