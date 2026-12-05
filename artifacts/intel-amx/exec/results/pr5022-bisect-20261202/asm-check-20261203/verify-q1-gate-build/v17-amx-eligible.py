#!/usr/bin/env python3
"""Verifier extra: the debug record of the local variable 'amx_eligible' (self_attention.hpp, the constexpr
variable that holds the result of the gate). EXPLORATORY: it finds the name in the expanded .debug_str, then every
4-byte reference to that string offset in the expanded .debug_info (form DW_FORM_strp of DWARF 4), and prints the
bytes around each reference. No full DWARF parse is made."""
import struct, sys, zlib, collections
def sections(path):
    d = open(path, "rb").read()
    e_shoff, = struct.unpack_from("<Q", d, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", d, 0x3A)
    secs = [struct.unpack_from("<IIQQQQIIQQ", d, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    so = secs[e_shstrndx][4]; out = {}
    for s in secs:
        n = d[so + s[0]:d.index(b"\0", so + s[0])].decode()
        if n in (".debug_str", ".debug_info"):
            raw = d[s[4]:s[4] + s[5]]
            out[n] = zlib.decompress(raw[24:]) if s[2] & 0x800 else raw
    return out
for arg in sys.argv[1:]:
    name, path = arg.split("=")
    s = sections(path); st = s[".debug_str"]; info = s[".debug_info"]
    k = st.find(b"\0amx_eligible\0") + 1
    print("=== build %s: 'amx_eligible' at offset 0x%x of .debug_str (%d occurrences of the name)" % (name, k, st.count(b"\0amx_eligible\0")))
    pat = struct.pack("<I", k); pos = 0; hits = []
    while True:
        pos = info.find(pat, pos)
        if pos < 0: break
        hits.append(pos); pos += 1
    print("   references to that offset in .debug_info: %d" % len(hits))
    shapes = collections.Counter()
    for h in hits:
        before = info[h - 4:h]; after = info[h + 4:h + 12]
        shapes[(before.hex(), after.hex())] += 1
    for (b, a), c in shapes.most_common(12):
        print("   %3d x  bytes before: %s | strp | bytes after: %s" % (c, b, a))
