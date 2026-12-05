#!/usr/bin/env python3
"""intel-amd-followup-20261203: run lists of the queues "aq5" and "aq6" on delphi-3b35 (Intel CPU): the confirmation
runs of placement 14 of the scan.

Reason and rule: intel-queue.md, section "Confirmation runs of placement 14 (queues aq5 and aq6)", written before the
first run.

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. Test build YB = probe
build Y plus one offset switch for each of the five work arrays of the AMX code (Q, T, S, P, O). Offset = the start
address of an array modulo 4,096 bytes. Placement = one set of five offsets. Placement 0 = the base placement of the
scan. Placement 14 = the placement of the scan with the highest mean difference over the two passes with 4 users.
Cell T = Muse Glimmer 30B on one engine with 4 users. Cell X = the same with 16 users. Cell H = the reference cell.

Queue aq5 = stage 1: 12 pairs of placement 14 against placement 0 in cell T, and 3 reference runs.
Queue aq6 = stage 2: the same in cell X. It runs only when the rule of stage 1 asks for it.

The script takes every setting and every text of a run line from make-aq-spec.py. It changes nothing there.

Usage: make-p14-spec.py queue aq5 > i3b35/specs/aq5.spec      the run list of a stage
       make-p14-spec.py json aq5                                the plan of a stage, for the read-out aq-p14.py
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLACEMENT = 14
ROUNDS = 12
# Free pass ranges: the queues aq2 and aq4 used 89100 to 89600, and the reference runs before used 80911 to 80928.
STAGES = {"aq5": {"cell": "T", "pass": {"P14": 89700, "P0": 89800}, "refs": (80929, 80930, 80931), "points": (13, 14, 15)},
          "aq6": {"cell": "X", "pass": {"P14": 88700, "P0": 88800}, "refs": (80932, 80933, 80934), "points": (16, 17, 18)}}


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


MK = module("make_aq_spec", os.path.join(HERE, "make-aq-spec.py"))


def p14_first(k):
    """Placement 14 runs first in the rounds 1, 4, 5, 8, 9 and 12, and placement 0 first in the other six rounds."""
    return k % 4 in (1, 0)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    queue = sys.argv[2] if len(sys.argv) > 2 else ""
    if mode not in ("queue", "json") or queue not in STAGES:
        raise SystemExit(__doc__)
    st = STAGES[queue]
    cell = st["cell"]
    pl = MK.placements()
    p14, p0 = pl[PLACEMENT], pl[0]
    if mode == "json":
        json.dump({"queue": queue, "cell": cell, "users": MK.USERS[cell], "rounds": ROUNDS, "pass": st["pass"], "refs": st["refs"], "arm": MK.ARM,
                   "placement": PLACEMENT, "placement_14": p14, "placement_0": p0,
                   "p14_first_rounds": [k for k in range(1, ROUNDS + 1) if p14_first(k)]}, sys.stdout, indent=1)
        print()
        return
    env = MK.base_environment()
    out = ["# intel-amd-followup-20261203: run list of the queue %s on delphi-3b35 (Intel CPU). Written by make-p14-spec.py." % queue,
           "# Test build YB (probe build Y plus one offset switch for each of the five work arrays of the AMX code), AMX on.",
           "# Confirmation runs of placement %d of the scan with %d users: %d pairs against placement 0. Rule: intel-queue.md." % (
               PLACEMENT, MK.USERS[cell], ROUNDS),
           "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    out.append(MK.ref(st["refs"][0], st["points"][0]))
    for k in range(1, ROUNDS + 1):
        for s in (("P14", "P0") if p14_first(k) else ("P0", "P14")):
            p = p14 if s == "P14" else p0
            out.append(MK.line(st["pass"][s] + k, cell, MK.ARM, env + " " + MK.amx_env(p),
                               "confirmation of placement %d, cell %s (users: %d), round %d, test build YB at placement %d (%s)" % (
                                   PLACEMENT, cell, MK.USERS[cell], k, PLACEMENT if s == "P14" else 0, MK.text(p))))
        if k == ROUNDS // 2:
            out.append(MK.ref(st["refs"][1], st["points"][1]))
    out.append(MK.ref(st["refs"][2], st["points"][2]))
    print("\n".join(out))


if __name__ == "__main__":
    main()
