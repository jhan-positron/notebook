#!/usr/bin/env python3
"""Verifier, extra: which function symbols differ between two builds (by name: other size, or in one build only).
Shows what else the gate line changes outside the attention function. Usage: v12_symdiff.py A=<build> B=<build>"""
import collections, struct, sys, re
def sections(f):
    f.seek(0); eh = f.read(64)
    shoff, = struct.unpack_from("<Q", eh, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", eh, 0x3A)
    f.seek(shoff); raw = f.read(shentsize * shnum)
    secs = []
    for i in range(shnum):
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", raw, i * shentsize)
        secs.append(dict(name_off=name, type=typ, flags=flags, addr=addr, off=off, size=size, link=link))
    f.seek(secs[shstrndx]["off"]); strs = f.read(secs[shstrndx]["size"])
    for s in secs:
        s["name"] = strs[s["name_off"]:strs.index(b"\0", s["name_off"])].decode()
    return secs
def funcs(path):
    with open(path, "rb") as f:
        secs = sections(f)
        s = [x for x in secs if x["name"] == ".symtab"][0]; st = secs[s["link"]]
        f.seek(s["off"]); raw = f.read(s["size"]); f.seek(st["off"]); strtab = f.read(st["size"])
    out = collections.defaultdict(list); tls = {}
    for i in range(len(raw) // 24):
        name, info, other, shndx, value, size = struct.unpack_from("<IBBHQQ", raw, i * 24)
        nm = strtab[name:strtab.index(b"\0", name)].decode("utf-8", "replace")
        nm = re.sub(r"\.llvm\.\d+", ".llvm.N", nm)   # the number changes with every link
        if info & 15 == 2: out[nm].append(size)
        if info & 15 == 6: tls[nm] = size
    return out, tls
def short(n):
    tag = []
    if "Muse_Glimmer" in n: tag.append("Muse Glimmer")
    if "3llmI" in n: tag.append("llama")
    for k in ("apply_page_range", "apply_page_tok", "join_page_ranges", "amx_attn_h128g4", "self_attention", "attn_accum", "vector"):
        if k in n: tag.append(k)
    return "[%s] %s...%s" % (", ".join(tag), n[:50], n[-70:])
(an, ap), (bn, bp) = [a.split("=", 1) for a in sys.argv[1:3]]
A, ta = funcs(ap); B, tb = funcs(bp)
print("function symbol names: %s %d, %s %d" % (an, len(A), bn, len(B)))
onlyA = sorted(set(A) - set(B)); onlyB = sorted(set(B) - set(A))
diff = sorted(n for n in set(A) & set(B) if sorted(A[n]) != sorted(B[n]))
print("names only in %s: %d; only in %s: %d; in both with another size: %d" % (an, len(onlyA), bn, len(onlyB), len(diff)))
for n in onlyA: print("   only %s: %s size %s" % (an, short(n), A[n]))
for n in onlyB: print("   only %s: %s size %s" % (bn, short(n), B[n]))
for n in diff: print("   size %s -> %s: %s" % (A[n], B[n], short(n)))
print("thread-local symbols with another size or in one build only: %s" % sorted((n, ta.get(n), tb.get(n)) for n in set(ta) | set(tb) if ta.get(n) != tb.get(n)))
for k in ("apply_page_tok", "apply_dense_amx_page", "is_dense_amx_page"):
    print("function symbol names of %s that contain %s: %d" % (bn, k, sum(1 for n in B if k in n)))
