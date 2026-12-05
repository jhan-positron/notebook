#!/usr/bin/env python3
"""intel-amd-diff-20261202: the block time distribution of the runs of the user-count test (test 9 of the record
README.md of this folder), for each count of users and each array offset. Exploring: it describes the runs and
decides nothing. It runs after the one read of the test (users-readout.py).

Words: tron = the inference program under test. Block = 16 key tokens in a row inside the dot-product loop. Tick =
one count of the CPU clock. Class = 256 ticks of block time. Slow block = a block at or above 1.5 times the upper
edge of the middle class of the fast offset of its cell (the rule of test 2). Cells N, D, T, K, X = Muse Glimmer 30B
on one engine with 1, 2, 4, 8 and 16 users. Setting A0 = the slow array offset (512), B0 = the fast offset (2304).

The output has the format of k10-readout.py (cells -> settings -> hist_percent), so the result page draws both with
one function.

Usage: users-hist.py <amd|intel> <pairs> "<cells>" [--json FILE]
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = {"N": 61000, "D": 62000, "T": 63000, "K": 65000, "X": 66000}
USERS = {"N": 1, "D": 2, "T": 4, "K": 8, "X": 16}


def main():
    args = sys.argv[1:]
    if len(args) < 3 or args[0] not in ("amd", "intel"):
        raise SystemExit(__doc__)
    jpath = args[args.index("--json") + 1] if "--json" in args else None
    spec = importlib.util.spec_from_file_location("k10_readout", os.path.join(HERE, "k10-readout.py"))
    K = importlib.util.module_from_spec(spec)
    keep, sys.argv = sys.argv, ["k10-readout.py"]
    spec.loader.exec_module(K)
    sys.argv = keep
    machine, n, cells = args[0], int(args[1]), args[2].split()
    l2 = os.path.normpath(os.path.join(K.T2.RES, "amd-mech-20261130", "andoria-b1a3", "l2") if machine == "amd"
                          else os.path.join(K.T2.RES, "intel-amd-diff-20261202", "delphi-3b35", "l2"))
    print("block time distribution of the runs of test 9 on the %s CPU, %d pairs for each cell (exploring)" % (machine, n))
    out = {"machine": machine, "pairs": n, "cells": {}}
    for c in cells:
        passes = {"A0": [BASE[c] + 2 * k - 1 for k in range(1, n + 1)], "B0": [BASE[c] + 2 * k for k in range(1, n + 1)]}
        print("cell %s (%d user%s)" % (c, USERS[c], "" if USERS[c] == 1 else "s"))
        out["cells"][c] = K.summary(l2, c, K.read_settings(l2, c, passes), [("D0", "A0", "B0", "offset")])
        out["cells"][c]["users"] = USERS[c]
    if jpath:
        json.dump(out, open(jpath, "w"), indent=1)
        print("stored: %s" % jpath)


if __name__ == "__main__":
    main()
