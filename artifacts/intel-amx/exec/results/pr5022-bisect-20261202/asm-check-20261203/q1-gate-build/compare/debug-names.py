#!/usr/bin/env python3
# asm-check-20261203, question 1, step 4: search the debug sections of one rinzler build for names of the gate.
# The build compresses its debug sections (compiler flag -gz, section flag C), so a plain text search of the
# build does not see them. This script reads .debug_str (the names of the debug records) and .debug_line (the
# line tables, which hold the source file names in DWARF 4), expands them with zlib, and counts each name.
# Usage: debug-names.py <rinzler> <name> [<name> ...]
import struct, sys, zlib
path, names = sys.argv[1], sys.argv[2:]
data = open(path, "rb").read()
e_shoff, = struct.unpack_from("<Q", data, 40)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 58)
secs = [struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize) for i in range(e_shnum)]
stro = secs[e_shstrndx][4]
def sname(n): return data[stro + n:data.index(b"\0", stro + n)].decode()
content = {}
for s in secs:
    nm = sname(s[0])
    if nm in (".debug_str", ".debug_line", ".debug_line_str"):
        raw = data[s[4]:s[4] + s[5]]
        if s[2] & 0x800:                     # SHF_COMPRESSED: Elf64_Chdr = type (4), reserved (4), size (8), align (8)
            ch_type, _, ch_size, _ = struct.unpack_from("<IIQQ", raw, 0)
            assert ch_type == 1, "compression type %d is not zlib" % ch_type
            raw2 = zlib.decompress(raw[24:]); assert len(raw2) == ch_size
            print("%s: %d bytes in the build, %d bytes expanded (zlib)" % (nm, len(raw), len(raw2)))
            raw = raw2
        else:
            print("%s: %d bytes, not compressed" % (nm, len(raw)))
        content[nm] = raw
print("| name | hits in .debug_str | hits in .debug_line | hits in .debug_line_str |")
print("|---|---|---|---|")
for n in names:
    b = n.encode()
    print("| %s | %d | %d | %d |" % (n, content[".debug_str"].count(b), content[".debug_line"].count(b), content[".debug_line_str"].count(b)))
