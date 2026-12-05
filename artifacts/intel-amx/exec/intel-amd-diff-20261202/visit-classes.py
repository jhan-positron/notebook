#!/usr/bin/env python3
"""intel-amd-diff-20261202: exploring read-out of the visit classes of the probe builds Y and Y2 (ready pass).

Words: visit = one call of the attention kernel for one KV page (64 key tokens) and one query token. Loop = the
part of the kernel that computes the dot products with the stored key vectors (K rows). Key token = one stored
token that the loop reads. Ready pass = the visits of the pages that were complete before the forward.
tron files every visit in three classes (statistics leaf decode_like_probe3, build K):
  quarter   bits 15 and 16 of the address of the K rows (4 classes)
  user      the place of the query token in the minibatch (8 classes)
  age       the count of KV pages between the key tokens and the query token: 0, 1, 2, 3, 4 to 7, 8 to 15, 16 to 31,
            32 and more (8 classes). A page of a low age was written a short time ago.
The script prints, per class, the ticks per key token of the whole visit and of the loop, as the mean over the
given runs. Every value is exploring. It decides nothing.

Usage: visit-classes.py <cell> <arm> "<passes>" [--intel]
"""
import json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
argv = [a for a in sys.argv[1:] if a != "--intel"]
intel = "--intel" in sys.argv
if len(argv) != 3:
    raise SystemExit(__doc__)
cell, arm, passes = argv[0], argv[1], [int(x) for x in argv[2].split()]
L2 = os.path.normpath(os.path.join(HERE, "..", "results", *(("intel-amd-diff-20261202", "delphi-3b35", "l2") if intel else
                                                             ("amd-mech-20261130", "andoria-b1a3", "l2"))))
ENGINE = "1-2" if intel else "0-2"
AGES = ("0", "1", "2", "3", "4 to 7", "8 to 15", "16 to 31", "32 and more")
NAMES = ["quarter %d" % i for i in range(4)] + ["user %d" % i for i in range(8)] + ["age " + a for a in AGES]


def run(p):
    name, probe, hz = None, None, None
    for line in open(os.path.join(L2, "logs", "%s__%s__p%d.%s.attnstats" % (cell, arm, p, ENGINE))):
        if line.startswith("== "):
            name = line.strip().rsplit("/attention/", 1)[-1]
        elif name and line.startswith("{"):
            if name == "decode_like_probe3":
                probe = json.loads(line)
            elif name == "summary":
                hz = float(json.loads(line)["tsc_hz"])
            name = None
    return probe, hz


R = [run(p) for p in passes]
hz = statistics.fmean(h for _, h in R)
print("exploring read-out of the visit classes of the ready pass, read %s" % os.popen("date -u +%FT%TZ").read().strip())
print("%s, engine %s, cell %s, arm %s, passes %s, tick rate %.4f GHz" % (
    "delphi-3b35 (Intel CPU)" if intel else "andoria-b1a3 (AMD CPU)", ENGINE, cell, arm, " ".join(map(str, passes)), hz / 1e9))
print("%-16s %12s %10s %14s %14s %12s %12s" % ("class", "visits", "share %", "tokens/visit", "visit ticks/tok", "loop t/tok", "loop ns/tok"))
tot = sum(sum(p["cls_visits"][:4]) for p, _ in R)
for c, name in enumerate(NAMES):
    v = sum(p["cls_visits"][c] for p, _ in R)
    if not v:
        continue
    kt = sum(p["cls_k_tokens"][c] for p, _ in R)
    cy = sum(p["cls_cycles"][c] for p, _ in R)
    lc = sum(p["cls_loop_cycles"][c] for p, _ in R)
    print("%-16s %12d %10.2f %14.1f %14.1f %12.1f %12.2f" % (name, v / len(R), 100.0 * v / tot, kt / v, cy / kt, lc / kt, lc / kt / hz * 1e9))
