#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run list of test 2 of the plan muse-glimmer/status/PR5666-intel-amd-difference.md
(probe build Y, two comparisons of a slow offset against a fast offset), for the Intel machine or for the AMD machine.

Words: tron = the inference program under test. Build Y = the newest probe build of tron (arm Y of the run scripts).
Cell H = Muse Glimmer 30B on one engine with 4 users. Pilot run = a run with tron's timers on and one request per
user. Setting = one set of environment variables of the probe build. The four settings are those of block XG of the
root-cause work, and this script copies their environment from the stored run list of that block:
  U512   the softmax step writes an array of its own, in one piece, at offset 512     (side A of comparison U)
  U1280  the same at offset 1280                                                      (side B of comparison U)
  A512   tron as it is (one array for the scores and the softmax step) at offset 512  (side A of comparison A)
  A2304  the same at offset 2304                                                      (side B of comparison A)
AMX off = the variable TRON_AMX_DISABLE=1. With it the Intel CPU runs the same loop as the AMD CPU. The Intel list
adds it to every run of build Y. The reference runs (nightly files x and y) keep their default setting.

Order: one round holds one pair of each comparison. Comparison U runs first in the odd rounds, comparison A in the
even rounds. Side A runs first in the rounds 1, 2, 5, 6, ... and side B in the rounds 3, 4, 7, 8, ... Reference runs
of the files x and y stand at the start, in the middle and at the end.
Pass numbers: comparison U, pair k: <base U> + 2k - 1 (side A) and <base U> + 2k (side B). Comparison A the same with
<base A>. Reference point r: <base U> + 900 + r, for both files.

Usage: make-test2-spec.py intel [--pairs 8] > specs/test2-intel.spec     (bases 51000 and 52000, with AMX off)
       make-test2-spec.py amd [--pairs 4] > specs/test2-amd.spec         (bases 46000 and 47000)
       make-test2-spec.py intel --smoke                                  one run of setting A2304 (pass <base U> + 991)
Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XG = os.path.join(HERE, "..", "results", "amd-mech-20261130", "andoria-b1a3", "queue-extra-xg.spec")
LABEL = {"U512": "the softmax array alone at 512", "U1280": "the softmax array alone at 1280",
         "A512": "tron as it is, the array at 512", "A2304": "tron as it is, the array at 2304"}
SIDES = {"U": ("U512", "U1280"), "A": ("A512", "A2304")}


def stored_environments():
    """The environment of each setting in the stored run list of block XG. Both stored runs of a setting must agree."""
    env = {}
    for line in open(XG):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("|")
        for s in LABEL:
            if f[6].startswith("block XG setting %s run " % s):
                if env.setdefault(s, f[4]) != f[4]:
                    raise SystemExit("the stored runs of setting %s have two environments" % s)
    missing = [s for s in LABEL if s not in env]
    if missing:
        raise SystemExit("no stored run for the settings %s" % " ".join(missing))
    return env


def main():
    argv = sys.argv[1:]
    machine = argv[0] if argv else ""
    if machine not in ("intel", "amd"):
        raise SystemExit(__doc__)
    default = "8" if machine == "intel" else "4"
    n = int(argv[argv.index("--pairs") + 1]) if "--pairs" in argv else int(default)
    base = {"U": 51000, "A": 52000} if machine == "intel" else {"U": 46000, "A": 47000}
    extra = " TRON_AMX_DISABLE=1" if machine == "intel" else ""
    env = {s: e + extra for s, e in stored_environments().items()}
    where = "delphi-3b35 (Intel CPU), AMX off" if machine == "intel" else "andoria-b1a3 (AMD CPU)"
    out = ["# intel-amd-diff-20261202: test 2 of muse-glimmer/status/PR5666-intel-amd-difference.md on %s." % where,
           "# Written by make-test2-spec.py. Build Y (arm Y), cell H, pilot runs. Settings: block XG of the root-cause work.",
           "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    if "--smoke" in argv:
        out.append("%d|H|Y|1|%s||smoke run of build Y: %s" % (base["U"] + 991, env["A2304"], LABEL["A2304"]))
        print("\n".join(out))
        return

    def refs(r):
        for arm in ("x", "y"):
            out.append("%d|H|%s|1|TRON_ATTN_STATS=1||reference point %d, nightly file %s" % (base["U"] + 900 + r, arm, r, arm))
    refs(1)
    for k in range(1, n + 1):
        order = ("U", "A") if k % 2 == 1 else ("A", "U")
        a_first = (k - 1) % 4 < 2
        for c in order:
            runs = [(base[c] + 2 * k - 1, SIDES[c][0], "A"), (base[c] + 2 * k, SIDES[c][1], "B")]
            for p, s, side in (runs if a_first else runs[::-1]):
                out.append("%d|H|Y|1|%s||comparison %s pair %d side %s: %s" % (p, env[s], c, k, side, LABEL[s]))
        if k == n // 2:
            refs(2)
    refs(3)
    print("\n".join(out))


if __name__ == "__main__":
    main()
