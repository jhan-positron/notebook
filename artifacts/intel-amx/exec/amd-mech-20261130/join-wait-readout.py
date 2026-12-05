#!/usr/bin/env python3
"""amd-mech-20261130: write the read-out file intel-amd-join-wait-20261202.txt from the stored runs of both machines.

Words: see join-wait-pairs.py, which does the reading. This script only fixes the list of comparisons, so that the
result file can be written again with one command. Engine 0-2 and engine 1-2 = the two engines of a run of cell G on
andoria-b1a3 (the first number is the engine, the second the count of engines). Tick rate = the ticks of the CPU
time stamp counter per second, from the leaf "summary" of the statistics file (field tsc_hz).

Usage: join-wait-readout.py > results/amd-mech-20261130/intel-amd-join-wait-20261202.txt
"""
import importlib.util
import json
import os
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EXEC = os.path.dirname(HERE)
AMD = os.path.join(EXEC, "results/amd-mech-20261130/andoria-b1a3/l2")
INTEL = os.path.join(EXEC, "results/pr5666-intel-amd-20261201/delphi-3b35/l2")
PAIRS = os.path.join(HERE, "join-wait-pairs.py")

spec = importlib.util.spec_from_file_location("join_wait_pairs", PAIRS)
jw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jw)

# name, run folder, cell, arm, first passes, pairs per block, populations, engine
BLOCKS = [
    ("AMD CPU (andoria-b1a3), build E in rinzler (sha256 fbd8a277d9bb7059), both arrays at 512 (A) against 2,304 (B), "
     "2 engines, 8 users, passes 9201 to 9208 and 9217 to 9224", AMD, "G", "E", "9201 9217", 4, "sw all", None),
    ("The same AMD runs of build E, engine 0-2 alone (the engine of the first socket)", AMD, "G", "E", "9201 9217", 4, "sw", "0-2"),
    ("The same AMD runs of build E, engine 1-2 alone (the engine of the second socket)", AMD, "G", "E", "9201 9217", 4, "sw", "1-2"),
    ("AMD CPU (andoria-b1a3), build J in rinzler, one array at 512 (A) against 2,304 (B), 2 engines, 8 users, "
     "passes 22101 to 22108", AMD, "G", "J", "22101", 4, "sw all", None),
    ("Intel CPU (delphi-3b35), the same rinzler file of build E, AMX off, both arrays at 512 (A) against 2,304 (B), "
     "1 engine, 4 users, passes 31001 to 31008", INTEL, "H", "E", "31001", 4, "sw all", None),
    ("Intel CPU (delphi-3b35), nightly file of 2026-11-26, AMX off, its own offset 512 (A) against 3,968 (B, glibc setting "
     "1,152), 1 engine, 4 users, passes 31101 to 31116", INTEL, "H", "y", "31101 31109", 4, "sw all", None),
]


def tick_hz(l2, cell, arm, p):
    """The tick rate of the first engine of one run, from the leaf summary."""
    f = sorted(f for f in os.listdir(os.path.join(l2, "logs")) if f.startswith("%s__%s__p%d." % (cell, arm, p)) and f.endswith(".attnstats"))[0]
    return jw.leaves(os.path.join(l2, "logs", f))["summary"]["tsc_hz"]


def sides(l2, cell, arm, first, per_block, population, engine):
    a, b = [], []
    for f in first.split():
        for i in range(per_block):
            a.append(jw.totals(l2, cell, arm, int(f) + 2 * i, population, engine))
            b.append(jw.totals(l2, cell, arm, int(f) + 2 * i + 1, population, engine))
    return a, b


def main():
    hz_amd, hz_intel = tick_hz(AMD, "G", "E", 9201), tick_hz(INTEL, "H", "E", 31001)
    print("join wait and own time of the attention workers at two array offsets, from stored runs")
    print("read %s on the agent machine with exec/amd-mech-20261130/join-wait-readout.py, which calls join-wait-pairs.py (stored files only)"
          % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    print("This is the sixth version of this file. Version 1 (2026-12-02T04:39:02Z) held the population \"all layers\" only.")
    print("Version 2 (05:07:45Z) added the population \"software-attention layers\" (review of the handoff, finding R1 of round 1).")
    print("Version 3 (05:38:48Z) followed round 2 of that review. R9: the population \"all layers\" took the layer period from two sources")
    print("and counted it twice (ticks and counts both, so no printed value changed). It comes from the leaf decode_like_totals alone now.")
    print("R3: build E is read for each engine alone. R4: build J is read for both populations. New third line per quantity: ticks.")
    print("Version 4 follows round 3 (finding R11): the layer period has two lines now, because two ways to average it are in use.")
    print("  \"layer period on worker 0, pooled\": the total ticks of the layers and engines read, over their total count of periods.")
    print("  \"layer time, pilot calculation\": the mean period of each layer, then the mean over the software-attention layers of an")
    print("  engine, then the mean over the engines (b1a3/scan-summary.py). Only this line reproduces the stored verdict files.")
    print("  The join wait per job and the times per CPU key token are pooled values too. The line names of versions 2 and 3 said")
    print("  \"layer period on worker 0, ticks\" for the pooled value, and their header called it the layer time of the pilot comparisons.")
    print("Version 5 (same round) adds the last block: the count of periods per layer and engine, and the largest difference between")
    print("the two ways in one run. It shows why they differ: the pooled value gives the engine with more periods more weight.")
    print("Version 6 follows round 4 (finding R11 again): the last block gives the forwards beside the periods, and it says when the two")
    print("ways agree for one engine alone.")
    print("Exploring read-out: no rule and no limit were fixed for these quantities before the runs. Ticks are ticks of the CPU time stamp")
    print("counter: {:,} per second on andoria-b1a3 and {:,} per second on delphi-3b35 (leaf summary of the statistics files).".format(int(hz_amd), int(hz_intel)))
    print("The interval is the one of the pilot comparisons: mean +- 2.09 x sd for 4 pairs, mean +- 1.00 x sd for 8 pairs.")
    print("Side A is the slow offset of the AMD CPU, side B the fast one.")
    for name, l2, cell, arm, first, per_block, layers, engine in BLOCKS:
        print("")
        cmd = [sys.executable, PAIRS, "--l2", l2, "--cell", cell, "--arm", arm, "--first", first, "--pairs", str(per_block),
               "--layers", layers, "--name", name] + (["--engine", engine] if engine else [])
        sys.stdout.write(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)
        sys.stdout.flush()

    print("")
    print("Own time per CPU key token at the fast offset (side B), build E on both machines:")
    for population in ("sw", "all"):
        own = {}
        for label, l2, cell, first, hz in (("AMD", AMD, "G", "9201 9217", hz_amd), ("Intel (AMX off)", INTEL, "H", "31001", hz_intel)):
            _, b = sides(l2, cell, "E", first, 4, population, None)
            t = statistics.fmean(x["own time per CPU key token, ticks"] for x in b)
            own[label] = (t, t / hz * 1e9)
        print("  %-62s AMD %.2f ticks = %.2f ns, Intel (AMX off) %.2f ticks = %.2f ns, Intel / AMD = %.3f"
              % (jw.TITLE[population] + ":", own["AMD"][0], own["AMD"][1], own["Intel (AMX off)"][0], own["Intel (AMX off)"][1],
                 own["Intel (AMX off)"][1] / own["AMD"][1]))

    print("")
    print("Software-attention layers, A - B per pair. Pooled values in ticks and in us (us = ticks / tick rate). Interval as above.")
    print("The share is the pooled join wait difference over the pooled layer period difference.")
    rows = [("AMD build E, both engines", AMD, "G", "E", "9201 9217", None, hz_amd),
            ("AMD build E, engine 0-2", AMD, "G", "E", "9201 9217", "0-2", hz_amd),
            ("AMD build E, engine 1-2", AMD, "G", "E", "9201 9217", "1-2", hz_amd),
            ("AMD build J, both engines", AMD, "G", "J", "22101", None, hz_amd),
            ("Intel build E", INTEL, "H", "E", "31001", None, hz_intel),
            ("Intel nightly file", INTEL, "H", "y", "31101 31109", None, hz_intel)]
    for label, l2, cell, arm, first, engine, hz in rows:
        a, b = sides(l2, cell, arm, first, 4, "sw", engine)
        f = jw.FACTOR[len(a)]
        out, mean, resolved = [], {}, True
        for key, name in (("join wait per job, ticks", "join wait per job, pooled"), (jw.POOLED_PERIOD, "layer period, pooled")):
            d = [x[key] - y[key] for x, y in zip(a, b)]
            m, sd = statistics.fmean(d), statistics.stdev(d)
            mean[key] = m
            resolved = resolved and not (m - f * sd <= 0 <= m + f * sd)
            us = lambda v: v / hz * 1e6
            out.append("%s %+.1f ticks = %+.2f us (sd %.2f us, interval %+.2f to %+.2f us)"
                       % (name, m, us(m), us(sd), us(m - f * sd), us(m + f * sd)))
        d = [x[jw.PILOT_TIME] - y[jw.PILOT_TIME] for x, y in zip(a, b)]
        m, sd = statistics.fmean(d), statistics.stdev(d)
        out.append("layer time, pilot calculation %+.3f us (sd %.2f us, interval %+.2f to %+.2f us)" % (m, sd, m - f * sd, m + f * sd))
        # the share is given only when both pooled intervals lie apart from zero
        share = ("Share: %.2f" % (mean["join wait per job, ticks"] / mean[jw.POOLED_PERIOD])) if resolved \
            else "No share: an interval holds zero"
        print("  %-26s %d pairs: %s. %s. %s. %s" % (label + ",", len(a), out[0], out[1], out[2], share))

    print("")
    print("The two ways to average the layer period, per run, software-attention layers. Periods = the count of layer periods of one")
    print("layer on worker 0. Forwards = the count of forwards of the class decode_like of the engine, which the pilot calculation divides by.")
    print("Difference = |pooled layer period - layer time by the pilot calculation|, in us at the tick rate of the run.")
    print("For one engine alone the two ways agree when every layer read has the same count of periods and that count equals the forwards.")
    gap = lambda t: abs(t[jw.POOLED_PERIOD] / t["hz"] * 1e6 - t[jw.PILOT_TIME])
    lines, holds = [], True
    for label, l2, cell, arm, first, engine, hz in rows:
        if engine:
            continue
        passes = [int(f) + i for f in first.split() for i in range(8)]
        start = "%s__%s__p%d." % (cell, arm, passes[0])
        engines = sorted(f.split(".")[-2] for f in os.listdir(os.path.join(l2, "logs")) if f.startswith(start) and f.endswith(".attnstats"))
        counts, fwd, worst_all, worst_one = {e: set() for e in engines}, {e: set() for e in engines}, 0.0, 0.0
        for p in passes:
            worst_all = max(worst_all, gap(jw.totals(l2, cell, arm, p, "sw")))
            for e in engines:
                one = jw.totals(l2, cell, arm, p, "sw", e)
                counts[e].update(one["periods"][0])
                fwd[e].add(one["forwards"][0])
                worst_one = max(worst_one, gap(one))
        both = lambda s: " or ".join("{:,}".format(c) for c in sorted(s))
        per_engine = ", ".join("engine %s %s (forwards %s)" % (e, both(counts[e]), both(fwd[e])) for e in engines)
        holds = holds and all(counts[e] == fwd[e] and len(counts[e]) == 1 for e in engines)
        lines.append("  %-26s %2d runs. Periods per layer: %s. Largest difference of one run: all engines %.4f us, one engine alone %.4f us"
                     % (label + ",", len(passes), per_engine, worst_all, worst_one))
    print(("That holds in the runs below." if holds else "That does NOT hold in every run below.")
          + " It is a property of the runs. One engine alone does not make it true for other data.")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
