#!/usr/bin/env python3
"""Verifier check (label verify-run-list-and-hooks-2): can a run name of a run list meet an existing marker file or
an existing file of the results folder of delphi-3b35? It reads only, on the agent machine, through the shared
folder. Run name = <cell>__<arm>__p<pass>, as l2-chain.sh line 76 builds it from one run line
<pass>|<cell>|<arm>|... of queue-extra.sh. l2-run.sh line 58 skips a run with exit code 0 when <run name>.ok exists.

Usage: mynames.py <run list> [<more run lists to compare with the first one>]
The check is on the FIRST list. Last line: "NAME CHECK: OK" (exit code 0) or "NAME CHECK: COLLISION" (exit code 1).
"""
import datetime
import glob
import os
import sys

RES = "/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35"
L2 = os.path.join(RES, "l2")
SPECS = "/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/i3b35/specs"


def names(path):
    out = []
    for line in open(path):
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("|")
        assert len(f) == 7, (path, len(f), line[:60])
        out.append("%s__%s__p%s" % (f[1], f[2], f[0]))
    return out


if len(sys.argv) < 2:
    raise SystemExit(__doc__)
print("read at", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
ref = None
for path in sys.argv[1:]:
    n = names(path)
    print("%s: %d run lines, %d distinct names" % (path, len(n), len(set(n))))
    if ref is None:
        ref = n
    else:
        print("   same names in the same order as the first list: %s" % (n == ref))
mine = set(ref)
bad = len(mine) != len(ref)

# every other run list of this work: the staged ones and the copies that queue-extra.sh stored (for information)
first = os.path.realpath(sys.argv[1])
for path in sorted(glob.glob(os.path.join(SPECS, "*")) + glob.glob(os.path.join(RES, "queue-extra-*.spec"))):
    if os.path.realpath(path) == first:
        continue
    n = names(path)
    p_other = {x.split("__p")[1] for x in n}
    p_mine = {x.split("__p")[1] for x in mine}
    print("other list %-66s %3d names, shared with the first list: %d names, %d pass numbers" % (
        path.replace(RES, "<results>").replace(SPECS, "<specs>"), len(n), len(mine & set(n)), len(p_other & p_mine)))

for sub in ("", "logs", "sp"):
    ent = os.listdir(os.path.join(L2, sub))
    hit = [e for e in ent if e in mine or any(e.startswith(n + ".") for n in mine)]
    loose = [e for e in ent if any(("__p" + n.split("__p")[1]) in e for n in mine)]
    bad = bad or bool(hit)
    print("folder l2/%-4s: %4d entries; entries that carry a run name of the first list: %d; entries that hold one of its pass numbers: %d" % (
        sub, len(ent), len(hit), len(loose)))
ok = [e[:-3] for e in os.listdir(L2) if e.endswith(".ok")]
done = sorted(mine & set(ok))
bad = bad or bool(done)
print("marker files .ok in l2: %d; of run names of the first list: %d %s" % (len(ok), len(done), " ".join(done[:6]) + (" ..." if len(done) > 6 else "")))
print("entries of the results folder with 'aq2' in the name: %s" % sorted(e for e in os.listdir(RES) if "aq2" in e))
print("NAME CHECK: %s" % ("COLLISION (a run of this list would be skipped as 'already done', or would overwrite files)" if bad else
                          "OK (no name of this list has a marker or a file in l2, l2/logs or l2/sp)"))
sys.exit(1 if bad else 0)
