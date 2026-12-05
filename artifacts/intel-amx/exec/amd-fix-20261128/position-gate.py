#!/usr/bin/env python3
"""amd-fix-20261128: the position check of an arm before runs that rely on its predicted position (step S0 item 8
of muse-glimmer/status/fix-amd-regression.md).

Words: arm = one rinzler file under test with its environment (rinzler = the production server of tron, the
inference program under test). Position = the stack pointer inside the attention kernel (the compiled function
that computes attention on the CPU), modulo 4096. Engine = one rinzler process with its own FPGA cards.

Input: the JSON file that tls-test-summary.py writes for one run with the stack pointer sampler.
The check passes when the run is complete, the given number of engines have samples, and in each engine the most
frequent position inside the attention kernel equals the expected position and holds at least 90 % of the samples.
Output: one line, "pass" or "fail: <what was seen>". Exit code 0 in both cases, so that a queue reads the line.
Usage: position-gate.py <positions.json> <arm> <expected position> <number of engines>
"""
import json
import sys

MIN_SHARE = 0.9


def main():
    rows, arm, want, engines = json.load(open(sys.argv[1])), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    sp = [s for r in rows if r["arm"] == arm and r["ok"] for s in r["sp"]]
    good = len(sp) == engines and all(s["in_kernel"] and s["mod4096"] == want and s["share"] >= MIN_SHARE for s in sp)
    seen = ", ".join("%d (%.0f %%%s)" % (s["mod4096"], 100 * s["share"], "" if s["in_kernel"] else ", no sample inside the kernel") for s in sp)
    print("pass" if good else "fail: %d of %d engines with samples: %s" % (len(sp), engines, seen or "none"))


if __name__ == "__main__":
    main()
