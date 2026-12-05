#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run list of test 1 of the plan muse-glimmer/status/PR5666-intel-amd-difference.md.

Words: tron = the inference program under test. Cell G = Muse Glimmer 30B, 2 engines, 8 users. Cell H = the first
engine of cell G alone, 4 users. Arm E = the probe build with array offsets that can be set. Arms x and y = the
nightly files of 2026-11-25 and 2026-11-26. Side A = both work arrays at offset 512. Side B = both at 2304. Part C =
the control in cell G. Part O = one engine in cell H. Set = 4 pairs of each part with their reference runs.

The order inside a set (section 5.2 of the plan):
  - reference runs of x and y in both cells at the start, after pair 2 and at the end
  - side A runs first in the pairs 1 and 3, side B in the pairs 2 and 4
  - part C runs first in the pairs 1 and 2, part O in the pairs 3 and 4
Pass numbers: pair k of part C = G__E__p<41000 + 2k - 1> (side A) and p<41000 + 2k> (side B). Pair k of part O =
H__E__p<42000 + 2k - 1> and p<42000 + 2k>. Reference point r of set s = the passes 41900 + 10s + r (cell G) and
42900 + 10s + r (cell H). Set s holds the pairs 4s - 3 to 4s.
The output has the format of b1a3/queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment>|<hooks>|<label>

Usage: make-test1-spec.py "1 2 3 4" > specs/test1-sets-1234.spec
"""
import sys

ENV = {"A": "TRON_ATTN_STATS=1 TRON_PROBE_S_OFFSET=512 TRON_PROBE_Q_OFFSET=512",
       "B": "TRON_ATTN_STATS=1 TRON_PROBE_S_OFFSET=2304 TRON_PROBE_Q_OFFSET=2304"}
PART = {"C": ("G", 41000), "O": ("H", 42000)}
REF = {"G": 41900, "H": 42900}


def reference(s, r):
    order = [("G", "x"), ("G", "y"), ("H", "x"), ("H", "y")]
    if (s + r) % 2:
        order.reverse()
    for cell, arm in order:
        print("%d|%s|%s|1|TRON_ATTN_STATS=1||set %d, reference point %d: nightly file %s in cell %s"
              % (REF[cell] + 10 * s + r, cell, arm, s, r, arm, cell))


def pair(s, j):
    k = 4 * (s - 1) + j
    sides = "AB" if j in (1, 3) else "BA"
    parts = "CO" if j in (1, 2) else "OC"
    for part in parts:
        cell, base = PART[part]
        for side in sides:
            p = base + 2 * k - (1 if side == "A" else 0)
            print("%d|%s|E|1|%s||set %d, pair %d of part %s, side %s" % (p, cell, ENV[side], s, k, part, side))


def main():
    sets = [int(x) for x in sys.argv[1].split()]
    print("# intel-amd-diff-20261202, test 1 of muse-glimmer/status/PR5666-intel-amd-difference.md, sets %s." % " ".join(map(str, sets)))
    print("# Written by make-test1-spec.py. Format of b1a3/queue-extra.sh:")
    print("# <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>")
    for s in sets:
        reference(s, 1)
        pair(s, 1)
        pair(s, 2)
        reference(s, 2)
        pair(s, 3)
        pair(s, 4)
        reference(s, 3)


if __name__ == "__main__":
    main()
