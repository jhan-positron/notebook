#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run list of the user-count test (test 9 of the record README.md of this folder),
for the AMD machine or for the Intel machine.

Words: tron = the inference program under test. Build Y = the newest probe build of tron with block timers (arm Y of
the run scripts). Cell = one model with one load setting. The cells of this test are Muse Glimmer 30B on one engine
with prompt 2048 and 1024 generated tokens:
  N = 1 user, D = 2 users, T = 4 users, K = 8 users, X = 16 users.
Pilot run = a run with tron's timers on and one request per user. Comparison A of test 2 = tron as it is, the array
that the softmax step writes at offset 512 (side A) against offset 2304 (side B). This script copies the two
environments from the stored run list of block XG of the root-cause work, as make-test2-spec.py does.
AMX off = the variable TRON_AMX_DISABLE=1. With it the Intel CPU runs the same loop as the AMD CPU. The Intel list
adds it to every run of build Y. The reference runs (nightly files x and y, cell H) keep their default setting.

Order: one round holds one pair of each cell. The order of the cells turns by one place from round to round. Side A
runs first in the rounds 1, 2, 5, 6, ... and side B in the rounds 3, 4, 7, 8, ... Reference runs of the files x and y
in cell H stand at the start, after the middle round and at the end.
Pass numbers: cell c, pair k: <base of c> + 2k - 1 (side A) and <base of c> + 2k (side B). Bases: N 61000, D 62000,
T 63000, K 65000, X 66000. Reference point r: 60900 + r, for both files. Smoke run of a cell: <base> + 991, side B.

Usage: make-users-spec.py amd <pairs> "<cells>" > specs/users-amd.spec
       make-users-spec.py intel <pairs> "<cells>" > i3b35/specs/users-intel.spec     (with AMX off)
       make-users-spec.py amd smoke "<cells>"                                        one smoke run per cell
Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = {"N": 61000, "D": 62000, "T": 63000, "K": 65000, "X": 66000}
USERS = {"N": 1, "D": 2, "T": 4, "K": 8, "X": 16}
REF = 60900


def environments(machine):
    spec = importlib.util.spec_from_file_location("make_test2_spec", os.path.join(HERE, "make-test2-spec.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    env = m.stored_environments()
    extra = " TRON_AMX_DISABLE=1" if machine == "intel" else ""
    return {"A": env["A512"] + extra, "B": env["A2304"] + extra}


def main():
    argv = sys.argv[1:]
    if len(argv) != 3 or argv[0] not in ("amd", "intel"):
        raise SystemExit(__doc__)
    machine, cells = argv[0], argv[2].split()
    bad = [c for c in cells if c not in BASE]
    if bad or not cells or len(set(cells)) != len(cells):
        raise SystemExit("cells must be different letters of N D T K X, got: %s" % argv[2])
    env = environments(machine)
    where = "delphi-3b35 (Intel CPU), AMX off" if machine == "intel" else "andoria-b1a3 (AMD CPU)"
    out = ["# intel-amd-diff-20261202: the user-count test (test 9 of the record) on %s." % where,
           "# Written by make-users-spec.py. Build Y (arm Y), comparison A of test 2, pilot runs. Cells: %s." % ", ".join(
               "%s = %d user%s" % (c, USERS[c], "" if USERS[c] == 1 else "s") for c in cells),
           "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    if argv[1] == "smoke":
        for c in cells:
            out.append("%d|%s|Y|1|%s||smoke run of cell %s (users: %d), side B" % (BASE[c] + 991, c, env["B"], c, USERS[c]))
        print("\n".join(out))
        return
    n = int(argv[1])

    def refs(r):
        for arm in ("x", "y"):
            out.append("%d|H|%s|1|TRON_ATTN_STATS=1||reference point %d, nightly file %s" % (REF + r, arm, r, arm))
    refs(1)
    for k in range(1, n + 1):
        turn = (k - 1) % len(cells)
        a_first = (k - 1) % 4 < 2
        for c in cells[turn:] + cells[:turn]:
            runs = [(BASE[c] + 2 * k - 1, "A"), (BASE[c] + 2 * k, "B")]
            for p, side in (runs if a_first else runs[::-1]):
                out.append("%d|%s|Y|1|%s||cell %s (users: %d) pair %d side %s" % (p, c, env[side], c, USERS[c], k, side))
        if k == (n + 1) // 2:
            refs(2)
    refs(3)
    print("\n".join(out))


if __name__ == "__main__":
    main()
