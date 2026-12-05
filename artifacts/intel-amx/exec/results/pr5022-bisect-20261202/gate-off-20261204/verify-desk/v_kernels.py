#!/usr/bin/env python3
"""The AMX kernel functions and helpers of the namespace tron::amx_attn_h128g4: size per build, and an
instruction by instruction compare between builds (addresses masked, see vdis.mask). Own tool of the verify step."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis
NAMES = {"pack_q 4": ("18pack_q_group_128x4ILm4E",), "pack_q 16": ("18pack_q_group_128x4ILm16E",),
         "qk 4": ("17qk_rowmajor_128x4ILm4E",), "qk 16": ("17qk_rowmajor_128x4ILm16E",),
         "pv 4": ("21weights_times_v_128x4ILm4E",), "pv 16": ("21weights_times_v_128x4ILm16E",),
         "available": ("_ZN4tron15amx_attn_h128g49availableEv",), "begin_region": ("_ZN4tron15amx_attn_h128g412begin_regionEv",),
         "end_region": ("_ZN4tron15amx_attn_h128g410end_regionEv",), "detect_and_request": ("18detect_and_requestEv",)}
def get(tag, key):
    c = [s for s in vdis.find(tag, ("amx_attn_h128g4",) + NAMES[key])]
    return c[0] if len(c) == 1 else None
builds = sys.argv[1].split(",")
print("sizes in bytes (- = no such symbol):")
print("   %-20s" % "function" + "".join("%8s" % b for b in builds))
for key in NAMES:
    print("   %-20s" % key + "".join("%8s" % (get(b, key)["size"] if get(b, key) else "-") for b in builds))
for b in builds:
    six = [get(b, k) for k in list(NAMES)[:6]]
    print(f"   build {b}: sum of the kernel functions present: {sum(s['size'] for s in six if s)} bytes ({sum(1 for s in six if s)} functions)")
for pair in sys.argv[2:]:
    a, b = pair.split("-")
    for key in NAMES:
        sa, sb = get(a, key), get(b, key)
        if not sa or not sb:
            print(f"{key}: build {a} {'has' if sa else 'has not'} it, build {b} {'has' if sb else 'has not'} it"); continue
        ia = vdis.disasm(a, sa["value"], sa["size"]); ib = vdis.disasm(b, sb["value"], sb["size"])
        res = []
        for level in (1, 2):
            ma = vdis.mask(a, sa, ia, level); mb = vdis.mask(b, sb, ib, level)
            res.append(f"level {level}: " + (f"{sum(1 for x, y in zip(ma, mb) if x == y)} of {len(ma)} equal" if len(ma) == len(mb) else f"other length ({len(ma)} and {len(mb)})"))
        amx = sum(1 for _, t in ia if vdis.AMX.match(t))
        tls = [t for _, t in ia if "fs:" in t]
        print(f"{key}, build {a} ({sa['size']} bytes, {len(ia)} instructions, {amx} AMX instructions, {len(tls)} with fs:) against build {b} ({sb['size']} bytes, {len(ib)} instructions): " + "; ".join(res))
