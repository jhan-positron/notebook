#!/usr/bin/env python3
"""Verifier: compare two builds section by section (content read from the ELF file, compressed sections expanded),
and the bytes of every copy of the Muse Glimmer attention function. Usage: v9_sections_S_j.py A=<build> B=<build>"""
import hashlib, json, struct, sys, zlib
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
def content(f, s):
    if s["type"] == 8: return b""
    f.seek(s["off"]); raw = f.read(s["size"])
    if s["flags"] & 0x800:
        ch_type, _, ch_size, _ = struct.unpack_from("<IIQQ", raw, 0)
        assert ch_type == 1
        return zlib.decompress(raw[24:])
    return raw
(an, ap), (bn, bp) = [a.split("=", 1) for a in sys.argv[1:3]]
fa, fb = open(ap, "rb"), open(bp, "rb")
sa, sb = sections(fa), sections(fb)
print("sections: %s has %d, %s has %d; names in the same order: %s" % (an, len(sa), bn, len(sb), [s["name"] for s in sa] == [s["name"] for s in sb]))
print("| section | addr %s | addr %s | bytes %s | bytes %s | content |" % (an, bn, an, bn))
print("|---|---|---|---|---|---|")
for x, y in zip(sa, sb):
    cx, cy = content(fa, x), content(fb, y)
    if cx == cy:
        verdict = "equal"
    elif len(cx) == len(cy):
        nd = sum(1 for i in range(len(cx)) if cx[i] != cy[i]) if len(cx) < 50_000_000 else -1
        verdict = "DIFFERENT, same length, %s bytes differ" % (nd if nd >= 0 else "?")
    else:
        verdict = "DIFFERENT length"
    alloc = "A" if x["flags"] & 2 else "-"
    print("| %s (%s) | %#x | %#x | %d | %d | %s |" % (x["name"] or "(null)", alloc, x["addr"], y["addr"], len(cx), len(cy), verdict))
# attention function bytes
def text_bytes(f, secs, addr, size):
    t = [s for s in secs if s["name"] == ".text"][0]
    f.seek(t["off"] + addr - t["addr"]); return f.read(size)
O = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203/verify-q1-gate-asm"
ja = json.load(open(O + "/v2-elf-symbols.json"))["S"][".symtab"]["attn"]
jb = json.load(open(O + "/v2-elf-symbols-j.json"))["j"][".symtab"]["attn"]
for x, y in zip([k for k in ja if not k["helper"]], [k for k in jb if not k["helper"]]):
    bx, by = text_bytes(fa, sa, x["addr"], x["size"]), text_bytes(fb, sb, y["addr"], y["size"])
    print("attention function copy at %#x (%s, %d bytes) and %#x (%s, %d bytes): same name %s, bytes %s, sha256 %s / %s" % (
        x["addr"], an, x["size"], y["addr"], bn, y["size"], x["name"] == y["name"], "equal" if bx == by else "DIFFERENT",
        hashlib.sha256(bx).hexdigest()[:16], hashlib.sha256(by).hexdigest()[:16]))
