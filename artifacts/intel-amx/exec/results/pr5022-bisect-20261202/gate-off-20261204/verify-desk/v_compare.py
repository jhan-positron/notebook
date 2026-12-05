#!/usr/bin/env python3
"""Instruction by instruction compare of one function between two builds, addresses masked at three levels
(see vdis.mask). Own tool of the verify step. Usage: v_compare.py MODEL:COPY:A-B ..."""
import sys, os, difflib, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis
cache = {}
def get(tag, model, ex):
    k = (tag, model, ex)
    if k not in cache:
        sym = vdis.attention(tag, model, ex)
        cache[k] = (sym, vdis.disasm(tag, sym["value"], sym["size"]))
    return cache[k]
for item in sys.argv[1:]:
    model, ex, pair = item.split(":"); a, b = pair.split("-")
    sa, ia = get(a, model, ex); sb, ib = get(b, model, ex)
    name = "Muse Glimmer" if model == "G" else "llama-3.1-8b"
    line = f"{name} copy {ex}, build {a} ({len(ia)} instructions, {sa['size']} bytes) against build {b} ({len(ib)} instructions, {sb['size']} bytes): "
    parts = []
    for level in (1, 2, 3):
        ma = vdis.mask(a, sa, ia, level); mb = vdis.mask(b, sb, ib, level)
        if len(ma) == len(mb):
            diff = [(i, x, y) for i, (x, y) in enumerate(zip(ma, mb)) if x != y]
            parts.append(f"level {level}: {len(ma) - len(diff)} of {len(ma)} equal, {len(diff)} differ")
            if diff and level > 1:
                for i, x, y in diff[:4]:
                    parts.append(f"\n      e.g. +0x{ia[i][0]-sa['value']:x}: {x[:150]}  |  {y[:150]}")
        else:
            sm = difflib.SequenceMatcher(None, ma, mb, autojunk=False)
            eq = sum(bl.size for bl in sm.get_matching_blocks())
            rem = len(ma) - eq; add = len(mb) - eq
            parts.append(f"level {level}: other length; {eq} instructions match in order, {rem} lines only in {a}, {add} lines only in {b} (sum {rem + add})")
    # offsets of the instructions inside the function (same layout?)
    if len(ia) == len(ib):
        same_off = sum(1 for x, y in zip(ia, ib) if x[0] - sa["value"] == y[0] - sb["value"])
        parts.append(f"same distance from the function start: {same_off} of {len(ia)}")
    print(line + "; ".join(parts))
