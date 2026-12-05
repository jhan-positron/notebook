#!/usr/bin/env python3
"""intel-amd-followup-20261203: run list of the queue "aq7" on delphi-3b35 (Intel CPU): the count of slow starts at
setting N2 against setting N.

Reason and rule: intel-queue.md, section "Count of slow starts (queues aq5 and aq7)", written before the first run.

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. Test build YB = probe
build Y plus one offset switch for each of the five work arrays of the AMX code (Q, T, S, P, O). Offset = the start
address of an array modulo 4,096 bytes. Setting N = test build YB at the places that the nightly build y has.
Setting N2 = setting N with the three stack arrays T, S and O moved by 1,792 bytes. Cell T = Muse Glimmer 30B on one
engine with 4 users. Cell H = the reference cell. A start = one start of the engine with one run of the load.

Queue aq7: 20 rounds, each with one run of setting N and one run of setting N2 in cell T, and 3 reference runs
(before round 1, after round 10, after round 20).

The script takes every setting and every text of a run line from make-aq-spec.py. It changes nothing there.

Usage: make-slow-spec.py queue > i3b35/specs/aq7.spec      the run list
       make-slow-spec.py json                                the plan, for the read-out aq-slow.py
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE = "aq7"
CELL = "T"
ROUNDS = 20
# Free pass ranges: the queues aq2 and aq4 used 89100 to 89600, the queue aq5 uses 89700 and 89800.
PASS = {"N": 89900, "N2": 88900}
REFS = (80935, 80936, 80937)            # before round 1, after round 10, after round 20
POINTS = (19, 20, 21)


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


MK = module("make_aq_spec", os.path.join(HERE, "make-aq-spec.py"))


def n_first(k):
    """Setting N runs first in the rounds 1, 4, 5, 8, 9, 12, 13, 16, 17 and 20, and setting N2 first in the other ten rounds."""
    return k % 4 in (1, 0)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    pl = MK.placements()
    pn, pn2 = MK.nightly_placements(pl)
    if mode == "json":
        json.dump({"queue": QUEUE, "cell": CELL, "users": MK.USERS[CELL], "rounds": ROUNDS, "pass": PASS, "refs": REFS, "arm": MK.ARM,
                   "placement_n": pn, "placement_n2": pn2, "n2_first_rounds": [k for k in range(1, ROUNDS + 1) if not n_first(k)]}, sys.stdout, indent=1)
        print()
        return
    if mode != "queue":
        raise SystemExit(__doc__)
    env = MK.base_environment()
    out = ["# intel-amd-followup-20261203: run list of the queue %s on delphi-3b35 (Intel CPU). Written by make-slow-spec.py." % QUEUE,
           "# Test build YB (probe build Y plus one offset switch for each of the five work arrays of the AMX code), AMX on.",
           "# Count of slow starts: %d rounds of setting N and setting N2 with %d users. Rule: intel-queue.md." % (ROUNDS, MK.USERS[CELL]),
           "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    out.append(MK.ref(REFS[0], POINTS[0]))
    for k in range(1, ROUNDS + 1):
        for s in (("N", "N2") if n_first(k) else ("N2", "N")):
            p = pn if s == "N" else pn2
            what = ("the places of the nightly build y" if s == "N" else
                    "setting N with the three stack arrays moved by %d bytes" % MK.STACK_MOVE)
            out.append(MK.line(PASS[s] + k, CELL, MK.ARM, env + " " + MK.amx_env(p),
                               "count of slow starts, cell %s (users: %d), round %d, setting %s = test build YB at %s (%s)" % (
                                   CELL, MK.USERS[CELL], k, s, what, MK.text(p))))
        if k == ROUNDS // 2:
            out.append(MK.ref(REFS[1], POINTS[1]))
    out.append(MK.ref(REFS[2], POINTS[2]))
    print("\n".join(out))


if __name__ == "__main__":
    main()
