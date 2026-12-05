#!/usr/bin/env python3
"""Step 1 of the Q2 check: which block of the block search holds each changed code line of
h/tron/kernels/amx_attn_transpose.hpp (tron PR 5022, commit 67a380d9c0)?

It imports the tables PARTS and the function changed_lines of the record tool block-map.py (it does not call main,
so nothing is written into the record). It then lists, for the header file and for src/tron/kernels/amx_attn.cpp,
every changed line with: side, line number, code or not, block.
Read only on ~/workspace/tron (git show).
"""
import importlib.util, json, os, sys
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
spec = importlib.util.spec_from_file_location("blockmap", os.path.join(REC, "block-map.py"))
bm = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(bm)

def block_of(path, side, number):
    hits = [(k, p) for k, p in enumerate(bm.PARTS) if p[0] == path and number in bm.span(p[1] if side == "old" else p[2])]
    return hits

for path in (bm.TRANSPOSE, bm.KERNELS):
    lines = bm.changed_lines(path)
    print("== %s: %d changed lines (added %d, removed %d)" % (path, len(lines),
          sum(1 for s, _, _ in lines if s == "new"), sum(1 for s, _, _ in lines if s == "old")))
    per = {}
    outside3 = []
    for side, number, code in lines:
        hits = block_of(path, side, number)
        blocks = sorted(set(p[3] for _, p in hits))
        if code:
            key = tuple(blocks)
            per[key] = per.get(key, 0) + 1
            if path == bm.TRANSPOSE and blocks != [3]:
                outside3.append((side, number))
        if path == bm.KERNELS and code:
            print("   %s line %4d  code  block %s" % (side, number, blocks))
    print("   code lines per block set:", {str(k): v for k, v in per.items()})
    n_code = sum(1 for _, _, c in lines if c)
    n_other = sum(1 for _, _, c in lines if not c)
    print("   code lines: %d, comment or blank lines: %d" % (n_code, n_other))
    if path == bm.TRANSPOSE:
        print("   code lines of the header outside block 3:", outside3 if outside3 else "none")

print("== entries of PARTS for the header and for block 3")
for p in bm.PARTS:
    if p[0] == bm.TRANSPOSE or p[3] == 3:
        print("  ", p)

js = json.load(open(os.path.join(REC, "code", "blocks.json")))
print("== code/blocks.json: files[] entry and per_file entry of the header, and block 3")
print(json.dumps([f for f in js["files"] if f["path"] == bm.TRANSPOSE], indent=1))
print(json.dumps({bm.TRANSPOSE: js["per_file"][bm.TRANSPOSE]}, indent=1))
print(json.dumps([b for b in js["blocks"] if b["id"] == 3], indent=1))
print("== blocks of code/blocks.json that name the header file:", [b["id"] for b in js["blocks"] if any(p["file"] == bm.TRANSPOSE for p in b["parts"])])
