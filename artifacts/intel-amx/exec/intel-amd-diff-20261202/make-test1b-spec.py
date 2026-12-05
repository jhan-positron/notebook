#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run list of test 1b of the plan muse-glimmer/status/PR5666-intel-amd-difference.md.

Words: tron = the inference program under test. Engine = one server process of tron with its 4 FPGA cards. Worker =
a CPU thread of an engine that computes attention. Huge page = a memory page of 1 GiB. Cell H = Muse Glimmer 30B,
the first engine alone, 4 users, 44 huge pages. Cell I = cell H with 16 huge pages. Arm E = the probe build with
array offsets that can be set, with the resource map of the package (70 workers for this engine). Arm B = the same
program file with a resource map of 56 CPUs (55 workers). Arms x and y = the nightly files of 2026-11-25 and
2026-11-26. Side A = both work arrays at offset 512. Side B = both at 2304.

The three parts:
  part O   the control: cell H, arm E (70 workers, 44 huge pages)     passes 45000 + 2k - 1 (side A), 45000 + 2k (side B)
  part W   cell H, arm B (55 workers, 44 huge pages)                  passes 43000 + 2k - 1, 43000 + 2k
  part I   cell I, arm B (55 workers, 16 huge pages: the Intel runs)  passes 44000 + 2k - 1, 44000 + 2k
for pair k. Set s holds the pairs 4s - 3 to 4s.
Added 2026-12-02 for the follow-up of test 1b (which of the two items changes the size of the loss):
  part P   cell I, arm E (70 workers, 16 huge pages)                  passes 48000 + 2k - 1, 48000 + 2k

The order inside a set:
  - reference runs of x and y in cell H at the start, after pair 2 and at the end (passes 45900 + 10s + r)
  - side A runs first in the pairs 1 and 3, side B in the pairs 2 and 4
  - the order of the three parts turns by one place with every pair (O W I, then W I O, then I O W)
The output has the format of b1a3/queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment>|<hooks>|<label>

Usage: make-test1b-spec.py "1 2 3 4" > specs/test1b-sets-1234.spec          all three parts
       make-test1b-spec.py "1 2 3 4" I > specs/test1b-I-sets-1234.spec      part I alone (the first queue of test 1b)
       make-test1b-spec.py "5 6" WP > specs/test1b-followup-WP-sets-56.spec  the follow-up: the parts W and P
The second argument names the parts of the list, in the order of the first pair ("OWI" when it is missing).
"""
import sys

ENV = {"A": "TRON_ATTN_STATS=1 TRON_PROBE_S_OFFSET=512 TRON_PROBE_Q_OFFSET=512",
       "B": "TRON_ATTN_STATS=1 TRON_PROBE_S_OFFSET=2304 TRON_PROBE_Q_OFFSET=2304"}
PART = {"O": ("H", "E", 45000), "W": ("H", "B", 43000), "I": ("I", "B", 44000), "P": ("I", "E", 48000)}
REF = 45900
PARTS = sys.argv[2] if len(sys.argv) > 2 else "OWI"


def reference(s, r):
    order = ["x", "y"]
    if (s + r) % 2:
        order.reverse()
    for arm in order:
        print("%d|H|%s|1|TRON_ATTN_STATS=1||set %d, reference point %d: nightly file %s in cell H" % (REF + 10 * s + r, arm, s, r, arm))


def pair(s, j):
    k = 4 * (s - 1) + j
    sides = "AB" if j in (1, 3) else "BA"
    turn = (k - 1) % len(PARTS)
    parts = PARTS[turn:] + PARTS[:turn]
    for part in parts:
        cell, arm, base = PART[part]
        for side in sides:
            p = base + 2 * k - (1 if side == "A" else 0)
            print("%d|%s|%s|1|%s||set %d, pair %d of part %s, side %s" % (p, cell, arm, ENV[side], s, k, part, side))


def main():
    sets = [int(x) for x in sys.argv[1].split()]
    if not PARTS or any(c not in PART for c in PARTS):
        raise SystemExit("the parts must be letters of OWIP")
    print("# intel-amd-diff-20261202, test 1b of muse-glimmer/status/PR5666-intel-amd-difference.md, sets %s, parts %s." % (" ".join(map(str, sets)), " ".join(PARTS)))
    print("# Written by make-test1b-spec.py. Format of b1a3/queue-extra.sh:")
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
