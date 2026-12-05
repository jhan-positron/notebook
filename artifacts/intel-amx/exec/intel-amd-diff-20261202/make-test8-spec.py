#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run list of test 8 (the context length on the AMD CPU) of the record
exec/intel-amd-diff-20261202/README.md, section "Test 8".

Words: tron = the inference program under test. Engine = one server process of tron with its 4 FPGA cards. Context =
the count of tokens that a request holds at one decode step: its prompt plus the tokens generated so far. Cell H =
Muse Glimmer 30B, the first engine alone, 4 users, prompt 1024, 1536 generated tokens. The cells Q, S, T and U are
cell H with another prompt and with 1024 generated tokens: prompt 512 (Q), 1024 (S), 2048 (T) and 3072 (U). Arm E =
the probe build with array offsets that can be set. Arms x and y = the nightly files of 2026-11-25 and 2026-11-26.
Side A = both work arrays at offset 512. Side B = both at 2304.

The parts:
  part Q   cell Q, arm E   passes 53000 + 2k - 1 (side A), 53000 + 2k (side B)
  part S   cell S, arm E   passes 49000 + 2k - 1, 49000 + 2k
  part T   cell T, arm E   passes 50000 + 2k - 1, 50000 + 2k
  part U   cell U, arm E   passes 52000 + 2k - 1, 52000 + 2k
for pair k.

The order of the list:
  - reference runs of x and y in cell H before pair 1, after the middle pair and after the last pair
    (passes 49901, 49902 and 49903)
  - side A runs first in the odd pairs, side B in the even pairs
  - the order of the parts turns by one place with every pair (Q S T, then S T Q, then T Q S)
The output has the format of b1a3/queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment>|<hooks>|<label>

Usage: make-test8-spec.py <pairs> [parts] > specs/test8.spec     parts: letters of QSTU, "QST" when missing
       make-test8-spec.py smoke <parts> > specs/smoke-test8-<parts>.spec    one run per cell at side B, pass base + 992
"""
import sys

ENV = {"A": "TRON_ATTN_STATS=1 TRON_PROBE_S_OFFSET=512 TRON_PROBE_Q_OFFSET=512",
       "B": "TRON_ATTN_STATS=1 TRON_PROBE_S_OFFSET=2304 TRON_PROBE_Q_OFFSET=2304"}
PART = {"Q": ("Q", "E", 53000), "S": ("S", "E", 49000), "T": ("T", "E", 50000), "U": ("U", "E", 52000)}
REF = 49900
HEAD = ("# Written by make-test8-spec.py. Format of b1a3/queue-extra.sh:\n"
        "# <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>")


def reference(r):
    order = ["x", "y"] if r % 2 else ["y", "x"]
    for arm in order:
        print("%d|H|%s|1|TRON_ATTN_STATS=1||reference point %d: nightly file %s in cell H" % (REF + r, arm, r, arm))


def pair(k, parts):
    sides = "AB" if k % 2 else "BA"
    turn = (k - 1) % len(parts)
    for part in parts[turn:] + parts[:turn]:
        cell, arm, base = PART[part]
        for side in sides:
            p = base + 2 * k - (1 if side == "A" else 0)
            print("%d|%s|%s|1|%s||pair %d of part %s, side %s" % (p, cell, arm, ENV[side], k, part, side))


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    parts = sys.argv[2] if len(sys.argv) == 3 else "QST"
    if not parts or any(c not in PART for c in parts) or len(set(parts)) != len(parts):
        raise SystemExit("the parts must be different letters of QSTU")
    if sys.argv[1] == "smoke":
        print("# intel-amd-diff-20261202, smoke runs of cells of test 8: one run of each cell at side B. A check only.")
        print(HEAD)
        for part in parts:
            cell, arm, base = PART[part]
            print("%d|%s|%s|1|%s||smoke: cell %s, arm E, both arrays at 2304" % (base + 992, cell, arm, ENV["B"], cell))
        return
    n = int(sys.argv[1])
    if n < 2 or n % 2:
        raise SystemExit("the count of pairs must be even")
    print("# intel-amd-diff-20261202, test 8 (the context length on the AMD CPU), %d pairs, parts %s." % (n, " ".join(parts)))
    print(HEAD)
    reference(1)
    for k in range(1, n + 1):
        pair(k, parts)
        if k == n // 2:
            reference(2)
    reference(3)


if __name__ == "__main__":
    main()
