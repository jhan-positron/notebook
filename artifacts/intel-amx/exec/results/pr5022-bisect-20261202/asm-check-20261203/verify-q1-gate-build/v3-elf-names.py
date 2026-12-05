#!/usr/bin/env python3
"""Verifier check 3: own ELF reader (struct only, no nm, no readelf).
Part A: the section table: count, names, sizes, flags (C = compressed).
Part B: for a list of names, count the occurrences in the bytes of EVERY section, with compressed sections
        expanded (zlib). A function kept as a function has its mangled name in .strtab (and in .debug_str when the
        build has debug records).
Part C: the symbol table .symtab and .dynsym read by struct: symbols whose name holds one of the names.
Usage: v3-elf-names.py <build> name [name ...]"""
import struct, sys, zlib
path = sys.argv[1]; needles = [n.encode() for n in sys.argv[2:]]
f = open(path, "rb"); data = f.read(); f.close()
assert data[:4] == b"\x7fELF" and data[4] == 2 and data[5] == 1
e_shoff, = struct.unpack_from("<Q", data, 0x28)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 0x3A)
secs = []
for i in range(e_shnum):
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize)
    secs.append(dict(i=i, name_off=name, type=typ, flags=flags, addr=addr, off=off, size=size, link=link, entsize=entsize))
shstr = secs[e_shstrndx]
def cstr(base, o):
    e = data.index(b"\0", base + o); return data[base + o:e].decode("latin1")
for s in secs: s["name"] = cstr(shstr["off"], s["name_off"])
def body(s):
    if s["type"] == 8: return b""                       # SHT_NOBITS
    raw = data[s["off"]:s["off"] + s["size"]]
    if s["flags"] & 0x800:                               # SHF_COMPRESSED
        ch_type, _, ch_size, _ = struct.unpack_from("<IIQQ", raw, 0)
        if ch_type != 1: raise SystemExit("section %s: compression type %d, not zlib" % (s["name"], ch_type))
        out = zlib.decompress(raw[24:]); assert len(out) == ch_size
        return out
    return raw
print("build: %s (%d bytes)" % (path, len(data)))
print("section headers: %d (the first one is the empty header of the ELF format, so %d real sections)" % (e_shnum, e_shnum - 1))
print("PART A/B. section | size in the file | size expanded | flags | hits per name %s" % [n.decode() for n in needles])
total = {n: 0 for n in needles}
for s in secs[1:]:
    b = body(s)
    hits = [b.count(n) for n in needles]
    for n, h in zip(needles, hits): total[n] += h
    fl = "".join(c for bit, c in ((0x2, "A"), (0x4, "X"), (0x1, "W"), (0x400, "T"), (0x800, "C")) if s["flags"] & bit)
    print("  %-22s %10d %10d %-4s %s" % (s["name"], s["size"], len(b), fl, hits))
print("TOTAL hits over all sections: %s" % {n.decode(): h for n, h in total.items()})
print("PART C. symbols whose name holds one of the names")
for tab in (".symtab", ".dynsym"):
    s = next((x for x in secs if x["name"] == tab), None)
    if s is None: print("  no %s" % tab); continue
    strs = secs[s["link"]]
    n = s["size"] // 24; found = 0; nfunc = 0
    for k in range(n):
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, s["off"] + k * 24)
        if st_info & 0xf == 2: nfunc += 1
        e = data.index(b"\0", strs["off"] + st_name); nm = data[strs["off"] + st_name:e]
        if any(x in nm for x in needles):
            found += 1
            if found <= 40:
                print("  %s: value 0x%x size %d type %d bind %d shndx %d %s" % (tab, st_value, st_size, st_info & 0xf, st_info >> 4, st_shndx, nm.decode("latin1")[:300]))
    print("  %s: %d symbols (%d of type function), %d hold one of the names" % (tab, n, nfunc, found))
