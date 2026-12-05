#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run list of the prefetch test (test 10 of the record README.md of this folder),
for the AMD machine or for the Intel machine.

Words: tron = the inference program under test. Build Y = the newest probe build of tron with block timers (arm Y of
the run scripts). Cell T = Muse Glimmer 30B on one engine with 4 users, prompt 2048 and 1024 generated tokens. Cell X
= the same with 16 users. Comparison A of test 2 = tron as it is, the array that the softmax step writes at offset
512 (side A) against offset 2304 (side B). This script copies the two environments from the stored run list of block
XG of the root-cause work, as make-test2-spec.py does.
The request = TRON_PROBE_K_PREFETCH=8: the dot-product loop asks for the K row (the stored key vector of one token)
that it reads 8 key tokens later. Settings: A0 and B0 = side A and side B without the request, A8 and B8 = with it.
AMX off = the variable TRON_AMX_DISABLE=1. With it the Intel CPU runs the same loop as the AMD CPU.

AMD list: one round holds the four settings in cell T. Order: round 1 A0 B0 A8 B8, round 2 B8 A8 B0 A0, round 3
B0 A0 B8 A8, round 4 A8 B8 A0 B0. Passes of round k: A0 67000+2k-1, B0 67000+2k, A8 68000+2k-1, B8 68000+2k.
One reference point at the end: nightly files x and y in cell H, pass 67901.
Intel list: pairs of B8 and B0 in the named cells, with AMX off. Passes of pair k: B8 base+2k-1, B0 base+2k, base
69000 for cell T and 70000 for cell X. With the word "slowx" the list also holds pairs of A8 and A0 in cell X (base
71000). B8 (or A8) runs first in the rounds 1, 2, 5, 6. The order of the items turns by one place from round to
round. Reference runs of the files x and y in cell H at the passes 69901 to 69903. Smoke run: 69991, cell T, B8.

Usage: make-k10-spec.py amd <rounds, 3 or 4>            > specs/k10-amd.spec
       make-k10-spec.py intel <pairs> "<cells>" [slowx] > i3b35/specs/k10-intel.spec
       make-k10-spec.py intel smoke                     > i3b35/specs/smoke-k10-intel.spec
Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REQUEST = " TRON_PROBE_K_PREFETCH=8"
AMD_ORDER = (("A0", "B0", "A8", "B8"), ("B8", "A8", "B0", "A0"), ("B0", "A0", "B8", "A8"), ("A8", "B8", "A0", "B0"))
AMD_PASS = {"A0": (67000, -1), "B0": (67000, 0), "A8": (68000, -1), "B8": (68000, 0)}
INTEL_BASE = {"T": 69000, "X": 70000, "slowx": 71000}
USERS = {"T": 4, "X": 16}


def environments(machine):
    spec = importlib.util.spec_from_file_location("make_test2_spec", os.path.join(HERE, "make-test2-spec.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    env = m.stored_environments()
    extra = " TRON_AMX_DISABLE=1" if machine == "intel" else ""
    a, b = env["A512"], env["A2304"]
    assert "K_PREFETCH" not in a + b
    return {"A0": a + extra, "B0": b + extra, "A8": a + REQUEST + extra, "B8": b + REQUEST + extra}


def line(p, cell, env, label):
    return "%d|%s|Y|1|%s||%s" % (p, cell, env, label)


def main():
    argv = sys.argv[1:]
    if len(argv) < 2 or argv[0] not in ("amd", "intel"):
        raise SystemExit(__doc__)
    machine = argv[0]
    env = environments(machine)
    where = "delphi-3b35 (Intel CPU), AMX off" if machine == "intel" else "andoria-b1a3 (AMD CPU)"
    out = ["# intel-amd-diff-20261202: the prefetch test (test 10 of the record) on %s." % where,
           "# Written by make-k10-spec.py. Build Y (arm Y), comparison A of test 2, pilot runs. Settings: A0 and B0 = the slow and",
           "# the fast offset without the request, A8 and B8 = with TRON_PROBE_K_PREFETCH=8.",
           "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    if machine == "amd":
        n = int(argv[1])
        if n not in (3, 4):
            raise SystemExit("the AMD list has 3 or 4 rounds")
        for k in range(1, n + 1):
            for s in AMD_ORDER[k - 1]:
                base, d = AMD_PASS[s]
                out.append(line(base + 2 * k + d, "T", env[s], "cell T (users: 4) round %d setting %s" % (k, s)))
        for arm in ("x", "y"):
            out.append("67901|H|%s|1|TRON_ATTN_STATS=1||reference point at the end, nightly file %s" % (arm, arm))
        print("\n".join(out))
        return
    if argv[1] == "smoke":
        out.append(line(69991, "T", env["B8"], "smoke run of cell T (users: 4), setting B8"))
        print("\n".join(out))
        return
    n, cells = int(argv[1]), argv[2].split()
    items = [(c, c, "B8", "B0") for c in cells]
    if len(argv) > 3 and argv[3] == "slowx":
        items.append(("slowx", "X", "A8", "A0"))
    if not cells or any(c not in USERS for c in cells) or len(set(cells)) != len(cells):
        raise SystemExit("cells must be different letters of T X, got: %s" % argv[2])

    def refs(r):
        for arm in ("x", "y"):
            # The reference runs keep their default setting (AMX on), as in the other Intel lists of this folder.
            out.append("%d|H|%s|1|TRON_ATTN_STATS=1||reference point %d, nightly file %s" % (69900 + r, arm, r, arm))
    refs(1)
    for k in range(1, n + 1):
        turn = (k - 1) % len(items)
        on_first = (k - 1) % 4 < 2
        for key, cell, on, off in items[turn:] + items[:turn]:
            runs = [(INTEL_BASE[key] + 2 * k - 1, on), (INTEL_BASE[key] + 2 * k, off)]
            for p, s in (runs if on_first else runs[::-1]):
                out.append(line(p, cell, env[s], "cell %s (users: %d) pair %d setting %s" % (cell, USERS[cell], k, s)))
        if k == (n + 1) // 2:
            refs(2)
    refs(3)
    print("\n".join(out))


if __name__ == "__main__":
    main()
