#!/usr/bin/env python3
"""gate-off-20261204, desk read: are the functions of the namespace tron::amx_attn_h128g4 (the AMX kernels and
their helpers) equal between two builds, instruction by instruction?

Words: build = one compiled rinzler (the tron server). AMX kernels = pack_q_group_128x4, qk_rowmajor_128x4,
weights_times_v_128x4. Input: the result files of "desk-disasm.py read" (one per build). The script matches the
functions by name and compares the two fingerprints of each listing ("named": call and jump targets by name;
"masked": targets cut).

Usage: python3 -B desk-kernel-functions.py <folder with disasm-<letter>.json> FIRST:SECOND [FIRST:SECOND ...]
"""
import json
import sys

S = sys.argv[1]
cache = {}


def load(k):
    if k not in cache:
        cache[k] = json.load(open("%s/disasm-%s.json" % (S, k)))["functions"]
    return cache[k]


def kern(f):
    return {k: v for k, v in f.items() if k.startswith("_ZN4tron15amx_attn_h128g4")}


for pair in sys.argv[2:]:
    a, b = pair.split(":")
    ka, kb = kern(load(a)), kern(load(b))
    print("--- functions of the namespace tron::amx_attn_h128g4: build %s (%d names) against build %s (%d names)" % (a, len(ka), b, len(kb)))
    for k in sorted(ka):
        x = ka[k][0]
        if k not in kb:
            print("   %-90s %5d bytes %4d instructions in %s; no such name in %s" % (k[:90], x[1], x[2], a, b))
            continue
        y = kb[k][0]
        print("   %-90s %5d bytes %4d instructions in %s; %5d bytes %4d instructions in %s; every instruction equal (targets by name): %s; equal with targets cut: %s" % (
            k[:90], x[1], x[2], a, y[1], y[2], b, "yes" if x[3] == y[3] else "NO", "yes" if x[4] == y[4] else "NO"))
