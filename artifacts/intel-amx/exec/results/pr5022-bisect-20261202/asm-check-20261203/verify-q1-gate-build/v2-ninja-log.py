#!/usr/bin/env python3
"""Verifier check 2: read gen/.ninja_log of tree s directly. Group the entries into runs (a run starts when the
start time goes back to a small value), and print for the last run and for earlier runs the duration of the two
model objects and of amx_attn.cpp.o. A cached compile (ccache hit) would take seconds, a real compile minutes."""
import sys
rows = []
for line in open(sys.argv[1]):
    if line.startswith("#"): continue
    p = line.rstrip("\n").split("\t")
    if len(p) != 5: continue
    rows.append((int(p[0]), int(p[1]), int(p[2]), p[3], p[4]))
print("entries in the log: %d" % len(rows))
# runs: ninja appends entries in the order of completion; a new run has start times that restart near zero
runs = [[]]
prev_end = -1
for r in rows:
    if runs[-1] and r[1] < prev_end - 1000 and r[0] < 60000 and r[1] < max(x[1] for x in runs[-1]) * 0.5:
        runs.append([])
    runs[-1].append(r); prev_end = r[1]
print("runs found: %d (sizes %s)" % (len(runs), [len(x) for x in runs]))
keys = ("model_ingested_meta_models_Muse_Glimmer_30B.cpp.o", "model_llama_3p1_8b.cpp.o", "kernels/amx_attn.cpp.o", "\trinzler", "runtron")
for i, run in enumerate(runs):
    print("run %d: %d outputs, last end %.1f s" % (i, len(run), max(x[1] for x in run) / 1000))
    for s, e, m, out, h in run:
        if out.endswith("Muse_Glimmer_30B.cpp.o") or out.endswith("model_llama_3p1_8b.cpp.o") or out.endswith("kernels/amx_attn.cpp.o") or out in ("rinzler", "runtron"):
            print("   %8.1f %8.1f %7.1f s  mtime_ns %d  %s" % (s / 1000, e / 1000, (e - s) / 1000, m, out[-90:]))
