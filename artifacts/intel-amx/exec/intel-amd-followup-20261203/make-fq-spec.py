#!/usr/bin/env python3
"""intel-amd-followup-20261203: write the run list of the queue "fq" on delphi-3b35 (the Intel test machine).
Design and rules: intel-queue.md in this folder.

Words: tron = the inference program under test. rinzler = its production server. Arm = one build under test in the
run scripts. Cell T = Muse Glimmer 30B on one engine with 4 users, prompt 2048 and 1024 generated tokens. Cell X = the
same with 16 users. Cell H = the same engine with 4 users, prompt 1024 and 1536 generated tokens. AMX = an
instruction set of the Intel CPU. AMX off = the variable TRON_AMX_DISABLE=1. Pilot run = a run with tron's own
attention timers (TRON_ATTN_STATS=1).

The queue has two parts and reference runs:
  part 1  the fix build against its base build. Arm F = build A (tron main da12ea94c2 plus the prefetch request for
          the K rows, commit d75c66968e). Arm B = build b (tron main da12ea94c2). Per cell (T, X) and per AMX mode
          (on, off) 8 pairs. Both runs of a pair have the same pass number: T on 81000+k, T off 82000+k, X on
          83000+k, X off 84000+k. Arm F runs first in the rounds 1, 2, 5, 6.
  part 2  probe build Y (arm Y) with AMX on, the four settings of the prefetch test: A0 and B0 = the array that the
          softmax step writes at offset 512 and at offset 2304, A8 and B8 = the same with TRON_PROBE_K_PREFETCH=8.
          Per cell 6 rounds of the four settings. Passes of round k: cell T A0 85000+k, B0 86000+k, A8 87000+k,
          B8 88000+k, cell X A0 91000+k, B0 92000+k, A8 93000+k, B8 94000+k. The order of the settings turns from
          round to round as in the AMD list of exec/intel-amd-diff-20261202/make-k10-spec.py.
  refs    nightly build y (arm y) in cell H at its default setting (AMX on): 80901 at the start, 80902 after round
          4, 80903 at the end.
One round holds the blocks [T AMX on pair, T probe settings, X AMX on pair, X probe settings, T AMX off pair, X AMX
off pair]. The block order turns by one place from round to round, so that a drift of the machine hits both parts.

Usage: make-fq-spec.py queue > i3b35/specs/fq.spec
       make-fq-spec.py smoke > i3b35/specs/smoke-fq.spec
       make-fq-spec.py passes          (prints the pass table for the read-out)
Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "intel-amd-diff-20261202")
USERS = {"T": 4, "X": 16}
PAIRS, ROUNDS = 8, 6
PASS1 = {("T", "on"): 81000, ("T", "off"): 82000, ("X", "on"): 83000, ("X", "off"): 84000}
PASS2 = {"T": {"A0": 85000, "B0": 86000, "A8": 87000, "B8": 88000},
         "X": {"A0": 91000, "B0": 92000, "A8": 93000, "B8": 94000}}
REFS = (80901, 80902, 80903)
ORDER = (("A0", "B0", "A8", "B8"), ("B8", "A8", "B0", "A0"), ("B0", "A0", "B8", "A8"), ("A8", "B8", "A0", "B0"))
STATS = "TRON_ATTN_STATS=1"
AMX_OFF = " TRON_AMX_DISABLE=1"
ARM_NAME = {"F": "fix build", "B": "base build"}
# The wrap program of a position run, in the local copy of the script folder on delphi-3b35.
WRAP = "/var/tmp/jhan/intel-amd-followup-20261203/scripts-01/spwrap.sh"


def probe_environments():
    """The four environments of probe build Y, without the AMX-off variable (the AMD form of the stored list)."""
    spec = importlib.util.spec_from_file_location("make_k10_spec", os.path.join(OLD, "make-k10-spec.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    env = m.environments("amd")
    assert all("TRON_AMX_DISABLE" not in v for v in env.values())
    assert "K_PREFETCH" not in env["A0"] + env["B0"] and "K_PREFETCH=8" in env["A8"] and "K_PREFETCH=8" in env["B8"]
    assert "S_OFFSET=512" in env["A0"] and "S_OFFSET=2304" in env["B0"]
    return env


def line(p, cell, arm, env, label):
    return "%d|%s|%s|1|%s||%s" % (p, cell, arm, env, label)


def ref(i):
    return line(REFS[i - 1], "H", "y", STATS, "reference point %d, nightly build y (AMX on)" % i)


def pair_block(cell, mode, k):
    env = STATS + (AMX_OFF if mode == "off" else "")
    arms = ("F", "B") if (k - 1) % 4 < 2 else ("B", "F")
    p = PASS1[(cell, mode)] + k
    return [line(p, cell, a, env, "part 1, cell %s (users: %d), AMX %s, pair %d, %s" % (cell, USERS[cell], mode, k, ARM_NAME[a]))
            for a in arms]


def probe_block(cell, k, env):
    return [line(PASS2[cell][s] + k, cell, "Y", env[s], "part 2, cell %s (users: %d), AMX on, round %d, setting %s" % (
        cell, USERS[cell], k, s)) for s in ORDER[(k - 1) % len(ORDER)]]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    env = probe_environments()
    head = ["# intel-amd-followup-20261203: run list of the queue %s on delphi-3b35 (Intel CPU). Written by make-fq-spec.py.",
            "# Part 1: arm F (fix build, tron main da12ea94c2 plus the K prefetch request) against arm B (base build), AMX on",
            "# and AMX off. Part 2: probe build Y with AMX on, settings A0 B0 A8 B8. References: nightly build y in cell H.",
            "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    if mode == "smoke":
        out = [head[0] % "fqsmoke"] + head[1:]
        out.append(line(80991, "T", "B", STATS, "smoke run, base build, AMX on"))
        out.append(line(80991, "T", "F", STATS, "smoke run, fix build, AMX on"))
        out.append(line(80992, "T", "F", STATS + AMX_OFF, "smoke run, fix build, AMX off"))
        out.append(line(80993, "T", "Y", env["B8"], "smoke run, probe build Y, AMX on, setting B8"))
        # Two position runs: the stack pointer sampler starts rinzler (hook WRAP of l2-run.sh). They give the measured
        # offsets of the two work arrays of both builds. AMX off, so that the dot-product loop runs all the time.
        for arm in ("B", "F"):
            out.append("80994|T|%s|1|%s|WRAP=%s|position run, %s, AMX off" % (arm, STATS + AMX_OFF, WRAP, ARM_NAME[arm]))
        print("\n".join(out))
        return
    if mode == "passes":
        for (cell, m), base in sorted(PASS1.items()):
            print("part 1 cell %s AMX %-3s: arms F and B, passes %d to %d" % (cell, m, base + 1, base + PAIRS))
        for cell in ("T", "X"):
            for s in ("A0", "B0", "A8", "B8"):
                print("part 2 cell %s setting %s: arm Y, passes %d to %d" % (cell, s, PASS2[cell][s] + 1, PASS2[cell][s] + ROUNDS))
        print("references: arm y, cell H, passes %s" % " ".join(map(str, REFS)))
        return
    if mode != "queue":
        raise SystemExit(__doc__)
    out = [head[0] % "fq"] + head[1:]
    out.append(ref(1))
    for k in range(1, PAIRS + 1):
        blocks = [pair_block("T", "on", k)]
        if k <= ROUNDS:
            blocks.append(probe_block("T", k, env))
        blocks.append(pair_block("X", "on", k))
        if k <= ROUNDS:
            blocks.append(probe_block("X", k, env))
        blocks += [pair_block("T", "off", k), pair_block("X", "off", k)]
        turn = (k - 1) % len(blocks)
        for b in blocks[turn:] + blocks[:turn]:
            out += b
        if k == PAIRS // 2:
            out.append(ref(2))
    out.append(ref(3))
    print("\n".join(out))


if __name__ == "__main__":
    main()
