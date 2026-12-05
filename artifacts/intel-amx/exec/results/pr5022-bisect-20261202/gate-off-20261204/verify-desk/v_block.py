#!/usr/bin/env python3
"""The dot-product block of the Muse Glimmer attention function: which stack slots hold the score array and the
query copy. Own reading of the listing. Usage: v_block.py TAG"""
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis
tag = sys.argv[1]
sym = vdis.attention(tag, "G", "tp4"); ins = vdis.disasm(tag, sym["value"], sym["size"])
dots = [i for i, (_, t) in enumerate(ins) if t.startswith("vdpbf16ps") and "[" in t]
lo, hi = dots[0] - 8, dots[-1] + 8
print(f"build {tag}: instructions around the 4 dot products with a memory operand (+0x{ins[dots[0]][0]-sym['value']:x} .. +0x{ins[dots[-1]][0]-sym['value']:x})")
for a, t in ins[lo:hi + 1]:
    mark = "  <-- rsp" if "rsp" in t else ""
    print(f"   +0x{a - sym['value']:04x}: {t[:100]}{mark}")
c = collections.Counter()
for _, t in ins:
    for m in re.finditer(r"\[rsp(?:\+[a-z0-9]+\*?[0-9]*)?\+0x([0-9a-f]+)\]", t):
        c[int(m.group(1), 16)] += 1
print("   rsp-relative constants used in the whole function, 10 most frequent (constant: uses):", sorted(c.items(), key=lambda x: -x[1])[:10])
print(f"   uses of constant 576 (0x240): {c[576]}; of 5248 (0x1480): {c[5248]}")
