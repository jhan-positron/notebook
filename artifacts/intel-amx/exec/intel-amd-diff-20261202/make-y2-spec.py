#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run lists of the tests 3 and 7 of the plan
muse-glimmer/status/PR5666-intel-amd-difference.md. Both use probe build Y2 (arm Y2 of the run scripts).

Words: tron = the inference program under test. Build Y2 = probe build Y plus three switches (record README.md of
this folder, section "Build Y2"). Cell H = Muse Glimmer 30B on one engine with 4 users. Pilot run = a run with
tron's timers on and one request per user. Key token = one earlier token whose K row the dot-product loop reads.
Page visit = one call of the kernel for one KV page (64 key tokens). Tick = one count of the CPU clock.
Comparison = two offsets of the array that the softmax step writes, with the settings of test 2:
  A   tron as it is (one array for the scores and the softmax step): 512 (side A) against 2304 (side B)
  U   the softmax step writes an array of its own, in one piece: 512 (side A) against 1280 (side B)
Each test runs the comparison under three settings of the new switches:
  test 3   base (no switch), XA (4 extra cache line reads per key token over 4 memory pages: 16 KiB per visit),
           XB (4 extra reads per key token inside 1 memory page: every line 4 times per visit)
  test 7   base (no switch), T (a wait of --token-wait ticks at every key token),
           V (the control: once per visit a wait of --visit-wait ticks times the key tokens of the visit)
AMX off = the variable TRON_AMX_DISABLE=1. The Intel lists add it to every run of build Y2. The reference runs
(nightly files x and y) keep their default setting.

Order: one round holds one pair of each setting. The order of the three settings turns by one place from round to
round. Side A runs first in the rounds 1, 2, 5, 6, ... and side B in the rounds 3, 4, 7, 8, ... Reference runs of
the files x and y stand at the start, in the middle and at the end.
Pass numbers: <base> is 53000 (Intel, test 3), 56000 (AMD, test 7), 60000 (AMD, test 3), 63000 (Intel, test 7).
Setting j (0 = base, 1, 2), pair k: <base> + 1000 j + 2k - 1 (side A) and + 2k (side B). Reference point r:
<base> + 900 + r. Smoke run of setting j: <base> + 1000 j + 991 (side B of the comparison).
Calibration runs (exploring, side B of the comparison): <base> + 3000 + n for the n-th value.

Usage: make-y2-spec.py intel 3 [--comparison A] [--pairs 8]                       > i3b35/specs/test3-intel.spec
       make-y2-spec.py amd 7 --token-wait N --visit-wait M [--comparison A] [--pairs 8] > specs/test7-amd.spec
       make-y2-spec.py <machine> <test> --smoke [--token-wait N --visit-wait M]    one run per setting
       make-y2-spec.py amd 7 --calibrate-token "20 40 60"                          one run per value of the wait
       make-y2-spec.py amd 7 --calibrate-visit "55 61"                             the same for the control wait
       --first N with a calibration list: the first run gets the number N (default 1), for a second round
Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASES = {("intel", "3"): 53000, ("amd", "7"): 56000, ("amd", "3"): 60000, ("intel", "7"): 63000}
SIDES = {"U": ("U512", "U1280"), "A": ("A512", "A2304")}
OFF = "TRON_PROBE_TOKEN_WAIT=0 TRON_PROBE_VISIT_WAIT=0 TRON_PROBE_X_LINES=0 TRON_PROBE_X_PAGES=4"


def switches(token=0, visit=0, lines=0, pages=4):
    return "TRON_PROBE_TOKEN_WAIT=%d TRON_PROBE_VISIT_WAIT=%d TRON_PROBE_X_LINES=%d TRON_PROBE_X_PAGES=%d" % (
        token, visit, lines, pages)


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    machine, test = (argv + ["", ""])[:2]
    if (machine, test) not in BASES:
        raise SystemExit(__doc__)
    spec = importlib.util.spec_from_file_location("make_test2_spec", os.path.join(HERE, "make-test2-spec.py"))
    t2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t2)
    stored = t2.stored_environments()
    cmp_key = opt("--comparison", "A")
    n = int(opt("--pairs", "8"))
    base = BASES[(machine, test)]
    amx = " TRON_AMX_DISABLE=1" if machine == "intel" else ""
    side_a, side_b = SIDES[cmp_key]
    if test == "3":
        settings = [("base", "no new switch", switches()),
                    ("XA", "4 extra reads per key token over 4 memory pages", switches(lines=4, pages=4)),
                    ("XB", "4 extra reads per key token inside 1 memory page", switches(lines=4, pages=1))]
    else:
        tw, vw = int(opt("--token-wait", "0")), int(opt("--visit-wait", "0"))
        if not (tw and vw) and "--calibrate-token" not in argv and "--calibrate-visit" not in argv:
            raise SystemExit("test 7 needs --token-wait and --visit-wait (ticks per key token)")
        settings = [("base", "no new switch", switches()),
                    ("T", "a wait of %d ticks at every key token" % tw, switches(token=tw)),
                    ("V", "once per visit a wait of %d ticks times its key tokens" % vw, switches(visit=vw))]
    where = "delphi-3b35 (Intel CPU), AMX off" if machine == "intel" else "andoria-b1a3 (AMD CPU)"
    out = ["# intel-amd-diff-20261202: test %s of muse-glimmer/status/PR5666-intel-amd-difference.md on %s." % (test, where),
           "# Written by make-y2-spec.py. Build Y2 (arm Y2), cell H, pilot runs. Comparison %s of test 2: %s against %s." % (
               cmp_key, t2.LABEL[side_a], t2.LABEL[side_b]),
           "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]

    def line(p, setting_env, side_name, label):
        out.append("%d|H|Y2|1|%s %s%s||%s" % (p, stored[side_name], setting_env, amx, label))
    for flag, key in (("--calibrate-token", "token"), ("--calibrate-visit", "visit")):
        if flag in argv:
            for i, v in enumerate(opt(flag).split(), int(opt("--first", "1"))):
                env = switches(token=int(v)) if key == "token" else switches(visit=int(v))
                what = "a wait of %s ticks at every key token" % v if key == "token" else "once per visit a wait of %s ticks times its key tokens" % v
                line(base + 3000 + (0 if key == "token" else 100) + i, env, side_b, "calibration run %d: %s, %s" % (i, what, t2.LABEL[side_b]))
            print("\n".join(out))
            return
    if "--smoke" in argv:
        for j, (name, text, env) in enumerate(settings):
            line(base + 1000 * j + 991, env, side_b, "smoke run of build Y2, setting %s (%s): %s" % (name, text, t2.LABEL[side_b]))
        print("\n".join(out))
        return

    def refs(r):
        for arm in ("x", "y"):
            out.append("%d|H|%s|1|TRON_ATTN_STATS=1||reference point %d, nightly file %s" % (base + 900 + r, arm, r, arm))
    refs(1)
    for k in range(1, n + 1):
        order = [(k - 1 + j) % 3 for j in range(3)]
        a_first = (k - 1) % 4 < 2
        for j in order:
            name, text, env = settings[j]
            runs = [(base + 1000 * j + 2 * k - 1, side_a, "A"), (base + 1000 * j + 2 * k, side_b, "B")]
            for p, s, side in (runs if a_first else runs[::-1]):
                line(p, env, s, "test %s pair %d setting %s side %s: %s, %s" % (test, k, name, side, text, t2.LABEL[s]))
        if k == n // 2:
            refs(2)
    refs(3)
    print("\n".join(out))


if __name__ == "__main__":
    main()
