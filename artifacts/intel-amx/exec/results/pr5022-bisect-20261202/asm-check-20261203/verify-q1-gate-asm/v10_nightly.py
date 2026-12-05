#!/usr/bin/env python3
"""Verifier, extra: the nightly builds (all models, from the tron .deb packages). Which symbol and debug sections
do they have, and do the gate names stand anywhere in them? Every section is searched (compressed ones expanded).
Usage: v10_nightly.py NAME=<rinzler> ..."""
import struct, sys, zlib
NEEDLES = [b"group_heads_ok", b"shape_ok", b"8eligibleI", b"amx_attn_h128g4", b"TRON_AMX_DISABLE", b"apply_dense_amx_page", b"is_dense_amx_page", b"detect_and_request"]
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
        if ch_type != 1: return None
        return zlib.decompress(raw[24:])
    return raw
def count(data, n):
    c = 0; i = data.find(n)
    while i >= 0:
        c += 1; i = data.find(n, i + 1)
    return c
for arg in sys.argv[1:]:
    name, path = arg.split("=", 1)
    with open(path, "rb") as f:
        import os
        secs = sections(f)
        names = [s["name"] for s in secs]
        print("== nightly build %s: %d bytes, %d sections; .symtab %s, .dynsym %s, .debug_info %s, .gnu_debuglink %s" % (
            name, os.path.getsize(path), len(secs), ".symtab" in names, ".dynsym" in names, ".debug_info" in names, ".gnu_debuglink" in names))
        for s in secs:
            if s["name"] in (".symtab", ".dynsym"):
                print("   %s: %d entries" % (s["name"], s["size"] // 24))
        skipped = []
        for s in secs:
            data = content(f, s)
            if data is None:
                skipped.append(s["name"]); continue
            hits = {n.decode(): count(data, n) for n in NEEDLES}
            hits = {k: v for k, v in hits.items() if v}
            if hits:
                print("   section %-14s (%d bytes): %s" % (s["name"], len(data), hits))
            if s["name"] in (".strtab", ".dynstr"):
                ents = data.split(b"\0")
                own = [e.decode() for e in ents if e.startswith((b"_ZN4tron15amx_attn_h128g414group_heads_okE", b"_ZN4tron15amx_attn_h128g48shape_okE", b"_ZN4tron15amx_attn_h128g48eligibleI"))]
                print("   %s: names of the three gate functions themselves: %d %s" % (s["name"], len(own), own))
                ns = sorted(set(e.decode()[:110] for e in ents if e.startswith(b"_ZN4tron15amx_attn_h128g4")))
                print("   %s: names that start with the namespace tron::amx_attn_h128g4: %d" % (s["name"], len(ns)))
                for e in ns: print("        " + e)
        print("   sections not searched: %s" % (skipped or "none"))
