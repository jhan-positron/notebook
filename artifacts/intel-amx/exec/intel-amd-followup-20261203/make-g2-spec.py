#!/usr/bin/env python3
"""intel-amd-followup-20261203: run list of the queue "aq4" on delphi-3b35 (Intel CPU): the repeat of part G with 4 users.

Reason and rule: intel-queue.md, section "Repeat of part G with 4 users (queue aq4)", written before the first run.

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. Test build YB = probe
build Y plus one offset switch for each of the five work arrays of the AMX code. Offset = the start address of an
array modulo 4,096 bytes. Setting N = test build YB with the arrays T, S, P and O at the places of the nightly build y
(score array S at 512). Setting N2 = setting N with the three stack arrays T, S and O moved by 1,792 bytes (score
array at 2,304). Cell T = Muse Glimmer 30B on one engine with 4 users. Cell H = the reference cell.

The script takes every setting and every text of a run line from make-aq-spec.py. It changes nothing there.

Usage: make-g2-spec.py queue > i3b35/specs/aq4.spec      the run list
       make-g2-spec.py json                                the plan, for the read-out aq-g2.py
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE = "aq4"
CELL = "T"
ROUNDS = 12
PASS_G2 = {"N": 89500, "N2": 89600}     # free ranges: the queue aq2 used 89100 to 89400 for the settings N and N2
REFS_4 = (80926, 80927, 80928)          # before round 1, after round 6, after round 12


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


MK = module("make_aq_spec", os.path.join(HERE, "make-aq-spec.py"))


def n_first(k):
    """Setting N runs first in the rounds 1, 4, 5, 8, 9 and 12, and setting N2 first in the other six rounds."""
    return k % 4 in (1, 0)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    pl = MK.placements()
    pn, pn2 = MK.nightly_placements(pl)
    if mode == "json":
        json.dump({"queue": QUEUE, "cell": CELL, "rounds": ROUNDS, "pass": PASS_G2, "refs": REFS_4, "arm": MK.ARM,
                   "placement_n": pn, "placement_n2": pn2, "n_first_rounds": [k for k in range(1, ROUNDS + 1) if n_first(k)]}, sys.stdout, indent=1)
        print()
        return
    if mode != "queue":
        raise SystemExit(__doc__)
    env = MK.base_environment()
    out = ["# intel-amd-followup-20261203: run list of the queue %s on delphi-3b35 (Intel CPU). Written by make-g2-spec.py." % QUEUE,
           "# Test build YB (probe build Y plus one offset switch for each of the five work arrays of the AMX code), AMX on.",
           "# The repeat of part G with 4 users: %d new pairs of setting N against setting N2. Rule: intel-queue.md." % ROUNDS,
           "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    out.append(MK.ref(REFS_4[0], 10))
    for k in range(1, ROUNDS + 1):
        for s in (("N", "N2") if n_first(k) else ("N2", "N")):
            p = pn if s == "N" else pn2
            what = ("the places of the nightly build y" if s == "N" else
                    "setting N with the three stack arrays moved by %d bytes" % MK.STACK_MOVE)
            out.append(MK.line(PASS_G2[s] + k, CELL, MK.ARM, env + " " + MK.amx_env(p),
                               "repeat of part G, cell %s (users: %d), round %d, setting %s = test build YB at %s (%s)" % (
                                   CELL, MK.USERS[CELL], k, s, what, MK.text(p))))
        if k == ROUNDS // 2:
            out.append(MK.ref(REFS_4[1], 11))
    out.append(MK.ref(REFS_4[2], 12))
    print("\n".join(out))


if __name__ == "__main__":
    main()
