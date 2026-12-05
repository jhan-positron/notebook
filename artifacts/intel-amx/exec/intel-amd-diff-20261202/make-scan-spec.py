#!/usr/bin/env python3
"""intel-amd-diff-20261202: write the run list of test 2b of the plan
muse-glimmer/status/PR5666-intel-amd-difference.md: one pilot run per offset of the array that the softmax step
writes, on the Intel machine. It is the scan ES of the root-cause work (AMD CPU, cell G, build D) repeated on the
Intel CPU with build Y, cell H and AMX off.

Words: tron = the inference program under test. Build Y = the probe build of test 2 (arm Y of the run scripts).
Cell H = Muse Glimmer 30B on one engine with 4 users. Pilot run = a run with tron's timers on and one request per
user. e_pages = the array that the softmax step writes when it has an array of its own (setting U of test 2).
Offset = the distance in bytes from the start of a 4096-byte memory page to the start of the array.
AMX off = the variable TRON_AMX_DISABLE=1. With it the Intel CPU runs the same loop as the AMD CPU.

The list keeps the order of the 32 offsets of the stored scan (exec/amd-mech-20261130/b1a3/specs/es-G.spec: 0 to
3968 in steps of 128, one fixed random order) and the places of its reference runs (nightly files x and y at the
start, after the 11th and the 22nd offset, and at the end). The environment of a run is the stored environment of
setting U of test 2 with the offset of e_pages replaced. The score array and the query copies stay at 2304.
Pass numbers: 64000 + offset / 128 for the scan, 64931 to 64934 for the reference points.

AMD side (added 2026-12-02): the same list for andoria-b1a3 (AMD CPU) with build Y and cell H. The AMD CPU has no
AMX, so the list does not set TRON_AMX_DISABLE. Pass numbers: 65000 + offset / 128, and 65931 to 65934.

Usage: make-scan-spec.py > i3b35/specs/test2b-scan-intel.spec
       make-scan-spec.py amd > specs/test2b-scan-amd.spec
Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
"""
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ES = os.path.join(HERE, "..", "amd-mech-20261130", "b1a3", "specs", "es-G.spec")
BASE = 64000


def main():
    if sys.argv[1:] not in ([], ["amd"]):
        raise SystemExit(__doc__)
    amd = sys.argv[1:] == ["amd"]
    base = 65000 if amd else BASE
    spec = importlib.util.spec_from_file_location("make_test2_spec", os.path.join(HERE, "make-test2-spec.py"))
    t2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t2)
    env_u = t2.stored_environments()["U512"]
    if env_u.count("TRON_PROBE_E_OFFSET=512") != 1:
        raise SystemExit("the stored environment of setting U512 does not hold TRON_PROBE_E_OFFSET=512 once")
    out = ["# intel-amd-diff-20261202: test 2b, scan of the offset of e_pages on %s." % (
               "andoria-b1a3 (AMD CPU)" if amd else "delphi-3b35 (Intel CPU), AMX off"),
           "# Written by make-scan-spec.py. Build Y (arm Y), cell H, one pilot run per offset, in the order of the stored",
           "# AMD scan ES. Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    offsets, ref = [], 0
    for line in open(ES):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("|")
        if f[2] in ("x", "y"):
            if f[2] == "x":
                ref += 1
            out.append("%d|H|%s|1|TRON_ATTN_STATS=1||reference point %d, nightly file %s" % (base + 930 + ref, f[2], ref, f[2]))
            continue
        m = re.search(r"offset (\d+)$", f[6])
        if not m:
            raise SystemExit("no offset in the label: %s" % f[6])
        off = int(m.group(1))
        offsets.append(off)
        env = env_u.replace("TRON_PROBE_E_OFFSET=512", "TRON_PROBE_E_OFFSET=%d" % off) + ("" if amd else " TRON_AMX_DISABLE=1")
        out.append("%d|H|Y|1|%s||scan of the offset of e_pages (the array that the softmax step writes): offset %d" % (base + off // 128, env, off))
    if sorted(offsets) != list(range(0, 4096, 128)):
        raise SystemExit("the stored scan does not hold the 32 offsets 0 to 3968 once each")
    if ref != 4:
        raise SystemExit("the stored scan has %d reference points, not 4" % ref)
    print("\n".join(out))


if __name__ == "__main__":
    main()
