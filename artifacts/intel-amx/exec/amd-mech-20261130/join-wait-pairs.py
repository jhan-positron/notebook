#!/usr/bin/env python3
"""amd-mech-20261130: join wait and own time of the attention workers at two array offsets, from stored runs.

Words: tron = the inference program under test. Worker = a pool thread of tron that computes attention on the CPU.
Attention job = the work of one worker for one attention layer of one forward. Join wait = the ticks of the CPU
time stamp counter that a worker waited in the join with no join progress (counter join_wait_cycles of tron's own
statistics, TRON_ATTN_STATS=1, timer T5). In a layer that uses the FPGA cards this wait also ends when a card pass
is ready, so it is not a wait for other workers only. Busy ticks = the ticks that the workers spent in the
attention job (counter busy_cycles, tron's timer T2). T2 includes the join wait, so the own time of the workers is
busy ticks minus join wait. CPU key token = one key token of one page visit that the CPU computes. Layer period =
the time from the attention job of one layer to the job of the next layer on worker 0 (timer T4). Side A and
side B = the two settings of a comparison. A pair = one run of side A and the run of side B that follows it.

The script reads the statistics leaves of the forward class decode_like of both sides, for two populations of
layers:

  sw    the software-attention layers: the layers without a card pass (fpga_query_passes == 0) that have a layer
        period (period_cycles_w0 > 0). This is the population of the layer time of the pilot comparisons
        (b1a3/scan-summary.py, function run_record). The values are sums over the leaves decode_like_layer_<n>.
  all   every layer, from the leaf decode_like_totals. It mixes the layers with card passes into the join wait.
        Every value comes from that one leaf. The script checks that the leaf equals the sum of the layer leaves.

Two ways to average. The script prints both for the layer period of the population sw, because they are not the same
measure:

  pooled      the total ticks of all layers and engines read, divided by their total count (periods, jobs or key
              tokens). An engine or a layer with more periods has more weight. Every quantity with the word
              "pooled" or with "per job" or "per CPU key token" is of this kind.
  pilot       the layer time of the pilot comparisons: the mean period of each layer (its ticks over the forwards
              of the class, in us at the tick rate of the engine), then the mean over the software-attention layers
              of an engine, then the mean over the engines. Every layer and every engine has the same weight. This
              line reproduces the stored verdict files. The pooled layer period does not: in the 8 pairs of build E
              it gives +5.393 us where the pilot calculation gives +5.398 us.

For one engine alone the two ways give the same value only when every layer read has the same count of periods and
that count equals the forwards of the engine. One engine alone does not make that true. join-wait-readout.py prints
both counts for the runs that it reads.

It prints, per quantity, the mean of each side, the mean of the pair differences in percent of side B, the
standard deviation of the pair differences, and the interval that the rule of the pilot comparisons uses (mean +-
2.09 x sd for 4 pairs, mean +- 1.00 x sd for 8 pairs). A third line gives the pair differences and the same interval
in the unit of the quantity. No rule and no limit were fixed for these quantities before the runs, so the output is
an exploring read-out. It decides nothing.

A run with two engines has one statistics file per engine. Without --engine the script reads the files of both
engines of a run. With --engine it reads the file of that one engine only.

The tick rate differs between machines. So compare the percent values across machines, not the ticks.

Usage: join-wait-pairs.py --l2 DIR --cell G --arm E --first "9201 9217" [--pairs 4] [--name TEXT] [--layers "sw all"]
                          [--engine 0-2]
       (each first pass starts a block of pairs: side A has the passes first, first + 2, ..., side B the passes between)
"""
import glob
import json
import os
import re
import statistics
import sys

FACTOR = {4: 2.09, 8: 1.00}   # half width of the 97.5 % interval in units of the sd, as in pilot-compare.py
POOLED_PERIOD = "layer period on worker 0, pooled, ticks"
PILOT_TIME = "layer time, pilot calculation, us"
QUANTITIES = ("join wait per job, ticks", "own time per CPU key token, ticks",
              "busy ticks per CPU key token (T2, holds the join wait)", POOLED_PERIOD, PILOT_TIME)
TITLE = {"sw": "software-attention layers (no card pass, with a layer period)",
         "all": "all layers (leaf decode_like_totals)"}


def leaves(path):
    """{leaf name: parsed JSON} of one statistics file."""
    out, name = {}, None
    for line in open(path):
        line = line.rstrip("\n")
        if line.startswith("== "):
            name = line.rsplit("/attention/", 1)[-1]
        elif name and line.startswith("{"):
            out[name] = json.loads(line)
    return out


def add(tot, leaf):
    for k, v in leaf.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            tot[k] = tot.get(k, 0) + v


USED = ("join_wait_cycles", "busy_cycles", "attn_jobs", "period_cycles_w0", "period_count_w0",
        "ready_avx_k_tokens", "pending_avx_k_tokens", "ready_amx_k_tokens", "pending_amx_k_tokens")


def totals(l2, cell, arm, p, population, engine=None):
    files = sorted(glob.glob(os.path.join(l2, "logs", "%s__%s__p%d.*.attnstats" % (cell, arm, p))))
    if engine:
        files = [f for f in files if f.split(".")[-2] == engine]
    if not files or not os.path.exists(os.path.join(l2, "%s__%s__p%d.ok" % (cell, arm, p))):
        raise SystemExit("run %s__%s__p%d: no statistics file or no marker .ok" % (cell, arm, p))
    tot, n_layers, pilot, periods, hzs, fwd = {}, [], [], [], [], []
    for f in files:
        lv = leaves(f)
        hzs.append(float(lv["summary"]["tsc_hz"]))
        layer = [v for k, v in lv.items() if re.match(r"decode_like_layer_\d+$", k)]
        sw = [v for v in layer if v["fpga_query_passes"] == 0 and v["period_cycles_w0"] > 0]
        if population == "sw":
            for v in sw:
                add(tot, v)
            n_layers.append(len(sw))
            periods.append(tuple(sorted(set(v["period_count_w0"] for v in sw))))
            # the pilot calculation of b1a3/attnstats-summary.py and scan-summary.py: us per forward of each layer,
            # then the mean over the layers of this engine
            hz, forwards = hzs[-1], float(lv["decode_like_forwards"]["forwards"])
            fwd.append(lv["decode_like_forwards"]["forwards"])
            pilot.append(statistics.fmean(v["period_cycles_w0"] / hz * 1e6 / forwards for v in sw))
        else:
            # one source for every value: the totals leaf. It must equal the sum of the layer leaves.
            for key in USED:
                if lv["decode_like_totals"][key] != sum(v[key] for v in layer):
                    raise SystemExit("%s: the totals leaf and the layer leaves differ in %s" % (f, key))
            add(tot, lv["decode_like_totals"])
            n_layers.append(len(layer))
    kt = tot["ready_avx_k_tokens"] + tot["pending_avx_k_tokens"] + tot["ready_amx_k_tokens"] + tot["pending_amx_k_tokens"]
    return {"join wait per job, ticks": tot["join_wait_cycles"] / tot["attn_jobs"],
            "own time per CPU key token, ticks": (tot["busy_cycles"] - tot["join_wait_cycles"]) / kt,
            "busy ticks per CPU key token (T2, holds the join wait)": tot["busy_cycles"] / kt,
            POOLED_PERIOD: tot["period_cycles_w0"] / tot["period_count_w0"],
            PILOT_TIME: statistics.fmean(pilot) if pilot else None,     # the mean over the engines. None for "all".
            "work": (kt, tot["attn_jobs"]), "engines": len(files), "layers": tuple(n_layers),
            # per engine: the counts of periods that its software-attention layers have, and its forwards (the divisor of
            # the pilot calculation). hz: the mean tick rate of the files.
            "periods": tuple(periods), "forwards": tuple(fwd), "hz": statistics.fmean(hzs)}


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, cell, arm, engine = opt("--l2"), opt("--cell", "G"), opt("--arm", "E"), opt("--engine")
    per_block = int(opt("--pairs", "4"))
    print(opt("--name", ""))
    for population in opt("--layers", "sw all").split():
        a, b = [], []
        for first in opt("--first").split():
            for i in range(per_block):
                a.append(totals(l2, cell, arm, int(first) + 2 * i, population, engine))
                b.append(totals(l2, cell, arm, int(first) + 2 * i + 1, population, engine))
        n = len(a)
        work = set(t["work"] for t in a + b)
        layers = sorted(set(t["layers"] for t in a + b))
        print("  %s: %d pairs, %d engine(s) per run, layers per engine %s, %s"
              % (TITLE[population], n, a[0]["engines"], " or ".join(str(list(x)) for x in layers),
                 "equal work on both sides" if len(work) == 1 else "the work differs between the runs (%d kinds)" % len(work)))
        for key in QUANTITIES:
            if a[0][key] is None:
                continue
            unit, digits = ("us", 3) if key.endswith(", us") else ("ticks", 1)
            ma, mb = statistics.fmean(t[key] for t in a), statistics.fmean(t[key] for t in b)
            d = [100.0 * (x[key] - y[key]) / y[key] for x, y in zip(a, b)]
            m, sd = statistics.fmean(d), statistics.stdev(d)
            f = FACTOR.get(n)
            interval = "interval %+.2f to %+.2f %%" % (m - f * sd, m + f * sd) if f else "no interval factor for %d pairs" % n
            print("    %-56s A %10.*f  B %10.*f  A - B %+8.*f %s = %+6.2f %% of B, sd of the pairs %.2f points, %s"
                  % (key, digits, ma, digits, mb, digits, ma - mb, unit, m, sd, interval))
            print("    %-56s pair differences in %%: %s" % ("", " ".join("%+.2f" % x for x in d)))
            dt = [x[key] - y[key] for x, y in zip(a, b)]
            mt, sdt = statistics.fmean(dt), statistics.stdev(dt)
            print("    %-56s pair differences in %s: %s, sd %.*f %s%s"
                  % ("", unit, " ".join("%+.*f" % (digits, x) for x in dt), digits, sdt, unit,
                     ", interval %+.*f to %+.*f %s" % (digits, mt - f * sdt, digits, mt + f * sdt, unit) if f else ""))


if __name__ == "__main__":
    main()
