#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: write the spec files of the queues for the Intel test machine delphi-3b35.

Words: tron = the inference program under test. runtron = its command-line tool. Build E = a test build (never
merged) that reads the offsets of the two work arrays of the attention kernel at start (TRON_PROBE_S_OFFSET for
the score array s_pages, TRON_PROBE_Q_OFFSET for the query copies dot_q; bytes after a 4096-byte memory page
boundary). Build M = tron main d78690dbf6. AMX off = TRON_AMX_DISABLE=1 (the Intel CPU then runs the code path
that the AMD CPU runs). Pair = one run of side A and one run of side B, in a random order that the seed fixes.

One spec line: run name | build tag | users | generated tokens | environment | wrap program.
Usage: python3 make-specs.py <output folder> <sampler path on the test machine>
"""
import os
import random
import sys

OUT, SAMPLER = sys.argv[1], sys.argv[2]
RESULTS = "/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35"
STATS = "TRON_ATTN_STATS=1"
OFF = "TRON_AMX_DISABLE=1"
TUN = "GLIBC_TUNABLES=glibc.rtld.optional_static_tls="
LEN = 1536
SLOW, FAST = 512, 2304          # the offsets of gate V1 on the AMD machine andoria-b1a3 (2026-12-01)


def probe(s, q):
    return "TRON_PROBE_S_OFFSET=%d TRON_PROBE_Q_OFFSET=%d" % (s, q)


def write(name, lines, header):
    path = os.path.join(OUT, name + ".spec")
    with open(path, "w") as f:
        f.write("# %s\n" % header)
        for line in lines:
            f.write("|".join(str(x) for x in line) + "\n")
    print("%-14s %2d runs  %s" % (name, len(lines), path))


def pairs(block, amx, users, first, count):
    """Side A = both arrays at SLOW, side B = both at FAST. Pass numbers first .. first+count-1."""
    lines = []
    env_amx = OFF + " " if amx == "off" else ""
    for p in range(first, first + count):
        order = ["a", "b"]
        random.Random("%s-%d" % (block, p)).shuffle(order)
        for side in order:
            off = SLOW if side == "a" else FAST
            lines.append(("%s__p%d__%s" % (block, p, side), "e", users, LEN,
                          "%s %s%s" % (STATS, env_amx, probe(off, off)), ""))
    return lines


def pairs2(block, amx, users, first, count, side_a, side_b):
    """Side A and side B are (offset of s_pages, offset of dot_q). Pass numbers first .. first+count-1."""
    lines = []
    env_amx = OFF + " " if amx == "off" else ""
    for p in range(first, first + count):
        order = ["a", "b"]
        random.Random("%s-%d" % (block, p)).shuffle(order)
        for side in order:
            s_off, q_off = side_a if side == "a" else side_b
            lines.append(("%s__p%d__%s" % (block, p, side), "e", users, LEN,
                          "%s %s%s" % (STATS, env_amx, probe(s_off, q_off)), ""))
    return lines


def main():
    os.makedirs(OUT, exist_ok=True)
    # Blocks B (added 2026-12-01 20:41 UTC, after the first 9 points of the scan S1 showed one slow point at
    # s_pages 2,560 with dot_q at 2,304): s_pages one row of 256 bytes behind dot_q, against both at the same offset.
    write("B1", pairs2("B1-off-u4", "off", 4, 1, 4, (2560, 2304), (2304, 2304)),
          "AMX off, 4 users: s_pages at 2,560 and dot_q at 2,304 (side A) against both at 2,304 (side B), pairs 1 to 4")
    write("B3b", pairs2("B3-on-u4", "on", 4, 5, 4, (2560, 2304), (2304, 2304)),
          "AMX on, 4 users: s_pages at 2,560 and dot_q at 2,304 (side A) against both at 2,304 (side B), pairs 5 to 8 (B3 is open)")
    write("B1b", pairs2("B1-off-u4", "off", 4, 5, 4, (2560, 2304), (2304, 2304)),
          "AMX off, 4 users: s_pages at 2,560 and dot_q at 2,304 (side A) against both at 2,304 (side B), pairs 5 to 8 (B1 is open)")
    write("B2", pairs2("B2-off-u4", "off", 4, 1, 4, (768, 512), (512, 512)),
          "AMX off, 4 users: s_pages at 768 and dot_q at 512 (side A) against both at 512 (side B), pairs 1 to 4")
    write("B3", pairs2("B3-on-u4", "on", 4, 1, 4, (2560, 2304), (2304, 2304)),
          "AMX on, 4 users: s_pages at 2,560 and dot_q at 2,304 (side A) against both at 2,304 (side B), pairs 1 to 4")
    # Block P: positions (not timed). The sampler reads the registers of every running thread (-r) 160 times,
    # 250 ms apart, from second 8 of the run on. Shorter generation: the place of the frames does not depend on
    # the run length.
    def wrap(run):
        return "%s -r -o %s/sp/%s.tsv -d 8 -i 250 -n 160 -m --" % (SAMPLER, RESULTS, run)
    plines = []
    for run, tag, env in (
            ("P__m__amxoff__default", "m", OFF),
            ("P__m__amxoff__tls2048", "m", OFF + " " + TUN + "2048"),
            ("P__e__amxoff__s512", "e", OFF + " " + probe(SLOW, SLOW)),
            ("P__e__amxoff__s2304", "e", OFF + " " + probe(FAST, FAST)),
            ("P__m__amxon__default", "m", ""),
            ("P__s__amxoff__default", "s", OFF)):
        plines.append((run, tag, 4, 768, env, wrap(run)))
    write("P", plines, "positions: the stack pointer sampler starts runtron; not timed")
    # Blocks A: counted pairs of build E, both arrays at 512 (side A) against both at 2,304 (side B).
    write("A1", pairs("A1-off-u4", "off", 4, 1, 4), "AMX off, 4 users, pairs 1 to 4")
    write("A1b", pairs("A1-off-u4", "off", 4, 5, 4), "AMX off, 4 users, pairs 5 to 8 (only when A1 is open)")
    write("A1x", pairs("A1-off-u4", "off", 4, 9, 1), "AMX off, 4 users, pair 9: the repeat of pair 4 (a side command ran during run p4__b)")
    write("A2", pairs("A2-on-u4", "on", 4, 1, 4), "AMX on, 4 users, pairs 1 to 4")
    write("A2b", pairs("A2-on-u4", "on", 4, 5, 4), "AMX on, 4 users, pairs 5 to 8 (only when A2 is open)")
    write("A3", pairs("A3-off-u8", "off", 8, 1, 4), "AMX off, 8 users, pairs 1 to 4")
    write("A3b", pairs("A3-off-u8", "off", 8, 5, 4), "AMX off, 8 users, pairs 5 to 8 (only when A3 is open)")
    # Block S1: exploring scan of the offset of s_pages, build E, AMX off, 4 users, dot_q at 2,304 in every run.
    offsets = list(range(0, 4096, 256))
    random.Random("S1-off-u4").shuffle(offsets)
    def scan_line(name, off):
        return ("S1-off-u4__%s" % name, "e", 4, LEN, "%s %s %s" % (STATS, OFF, probe(off, FAST)), "")
    slines = [scan_line("ref1", FAST)]
    for i, off in enumerate(offsets):
        slines.append(scan_line("s%d" % off, off))
        if i == 7:
            slines.append(scan_line("ref2", FAST))
    slines.append(scan_line("ref3", FAST))
    write("S1", slines, "exploring scan: s_pages at 16 offsets, dot_q at 2,304, AMX off, 4 users, 3 reference runs")


main()
