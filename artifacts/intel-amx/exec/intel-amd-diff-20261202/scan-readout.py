#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of test 2b of the plan muse-glimmer/status/PR5666-intel-amd-difference.md
(one pilot run per offset of the array that the softmax step writes), and of the stored AMD scan ES with the same
functions.

Words: as in test2-readout.py of this folder (tron, cell, visit, ready pass, block, tick, layer time, join wait).
Offset = the distance in bytes from the start of a 4096-byte memory page to the start of the array e_pages.
Slow block = a block of the ready pass at or above the limit L. L = 1.5 times the upper edge of the middle class of
the blocks of all runs of the scan, rounded up to a class edge (the default rule of test 2).
The scan has one run per offset. So every value of it is an exploring read-out, and it decides nothing.
A candidate is an offset whose layer time lies more than 1.17 % above the median of the scan (1.17 % is the limit
of the Intel comparisons). A candidate is tested afterwards with pairs, by the rule of test 2.

Usage: scan-readout.py intel [--json FILE]     test 2b on delphi-3b35: build Y, cell H, AMX off, passes 64000..
       scan-readout.py amd [--json FILE]       test 2b, AMD side, on andoria-b1a3: build Y, cell H, passes 65000..
       scan-readout.py amd-stored              the stored scan ES on andoria-b1a3: build D, cell G, passes 30000..
"""
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
T_LAYER = 1.17


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


T2 = module("test2_readout", os.path.join(HERE, "test2-readout.py"))


def main():
    argv = sys.argv[1:]
    mode = argv[0] if argv else ""
    if mode == "intel":
        l2, cell, arm, first = os.path.join(RES, "intel-amd-diff-20261202", "delphi-3b35", "l2"), "H", "Y", 64000
        refs, name = [64931, 64932, 64933, 64934], "test 2b: scan of the offset of e_pages on delphi-3b35 (Intel CPU), build Y, cell H, AMX off"
    elif mode == "amd":
        l2, cell, arm, first = os.path.join(RES, "amd-mech-20261130", "andoria-b1a3", "l2"), "H", "Y", 65000
        refs, name = [65931, 65932, 65933, 65934], "test 2b, AMD side: scan of the offset of e_pages on andoria-b1a3 (AMD CPU), build Y, cell H"
    elif mode == "amd-stored":
        l2, cell, arm, first = os.path.join(RES, "amd-mech-20261130", "andoria-b1a3", "l2"), "G", "D", 30000
        refs, name = [30931, 30932, 30933, 30934], "stored scan ES on andoria-b1a3 (AMD CPU), build D, cell G"
    else:
        raise SystemExit(__doc__)
    print(name)
    print("read %s, run folder %s" % (os.popen("date -u +%FT%TZ").read().strip(), os.path.normpath(l2)))
    print()
    out = {"mode": mode}
    out["references"], noisy = T2.references(l2, cell, [("x", refs), ("y", refs)])
    out["noisy"] = noisy
    print()
    rows, missing = {}, []
    for k in range(32):
        try:
            rows[k * 128] = T2.one_run(l2, cell, arm, first + k)
        except SystemExit as e:
            missing.append(k * 128)
    if missing:
        print("NOT COMPLETE: no complete run for the offsets %s" % " ".join(str(o) for o in missing))
    if not rows:
        return
    hz = statistics.fmean(r["hz"] for r in rows.values())
    hist = [sum(r["hist"][i] for r in rows.values()) for i in range(32)]
    mc = T2.BT.median_class(hist)
    lc = min((3 * (mc + 1) + 1) // 2, 31)
    med = statistics.median(r["layer_us"] for r in rows.values())
    loads = [r["load"] for r in rows.values() if r["load"]]
    print("tick rate %.4f GHz. AMX share of the key tokens of the CPU: %.2f to %.2f %% of a run" % (
        hz / 1e9, min(r["amx_share"] for r in rows.values()), max(r["amx_share"] for r in rows.values())))
    if loads:
        print("CPU use sampled before each run: " + ", ".join(
            "%s %.2f to %.2f %%" % (k, min(v[k] for v in loads), max(v[k] for v in loads)) for k in sorted(loads[0])))
    print("middle class of the blocks of all runs: %d to %d ticks. Slow block: %d ticks or more" % (mc * 256, (mc + 1) * 256 - 1, lc * 256))
    print("median layer time of the %d runs: %.2f us" % (len(rows), med))
    print()
    print("%6s %10s %9s %12s %10s %12s" % ("offset", "layer us", "vs median", "block ticks", "slow %", "join ticks"))
    table = {}
    for off in sorted(rows):
        r = rows[off]
        slow = 100.0 * sum(r["hist"][lc:]) / max(sum(r["hist"]), 1)
        dev = 100.0 * (r["layer_us"] - med) / med
        table[off] = {"layer_us": r["layer_us"], "dev_percent": dev, "block": r["block"], "slow": slow, "join": r["join"]}
        print("%6d %10.2f %+8.2f%% %12.1f %10.2f %12.0f%s" % (off, r["layer_us"], dev, r["block"], slow, r["join"],
                                                              "   <- candidate" if dev > T_LAYER else ""))
    out["table"] = table
    lay = [t["layer_us"] for t in table.values()]
    slow = [t["slow"] for t in table.values()]
    blk = [t["block"] for t in table.values()]
    print()
    print("layer time: lowest %.2f us (offset %d), highest %.2f us (offset %d), span %.2f %% of the median" % (
        min(lay), min(table, key=lambda o: table[o]["layer_us"]), max(lay), max(table, key=lambda o: table[o]["layer_us"]),
        100.0 * (max(lay) - min(lay)) / med))
    print("share of slow blocks: lowest %.2f %%, highest %.2f %%. Mean block: lowest %.1f, highest %.1f ticks (span %.2f %% of the lowest)" % (
        min(slow), max(slow), min(blk), max(blk), 100.0 * (max(blk) - min(blk)) / min(blk)))
    if len(table) > 2:
        print("correlation over the offsets: layer time with share of slow blocks %.3f, layer time with mean block %.3f" % (
            statistics.correlation(lay, slow), statistics.correlation(lay, blk)))
    cand = [o for o in sorted(table) if table[o]["dev_percent"] > T_LAYER]
    out["candidates"] = cand
    print("candidates (layer time more than %.2f %% above the median): %s" % (T_LAYER, " ".join(str(o) for o in cand) if cand else "none"))
    if noisy:
        print("the reference runs span more than %.2f %% of their mean: the queue is noisy by the rule of test 2" % T_LAYER)
    if "--json" in argv:
        json.dump(out, open(argv[argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
