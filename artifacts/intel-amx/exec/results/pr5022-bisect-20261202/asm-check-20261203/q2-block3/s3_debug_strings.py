#!/usr/bin/env python3
"""Step 3 of the Q2 check: do the debug sections of a build name the header amx_attn_transpose.hpp or its functions?

The debug sections of our rinzler builds are compressed (section flag C, zlib). So a plain "grep -a" on the build
cannot see their strings. This script reads the section table of the ELF file, decompresses each named debug
section in memory, and counts the byte strings given on the command line. For each hit it prints the whole
zero-terminated string around it (cut to 200 characters), at most 12 different strings per pattern and section.

Usage: s3_debug_strings.py <rinzler build> <pattern> [<pattern> ...]
Read only. One build per call (a build has 155 MB).
"""
import struct, sys, zlib

SECTIONS = [".debug_line", ".debug_line_str", ".debug_str", ".symtab_names(.strtab)", ".rodata", ".text"]

def sections(f):
    f.seek(0)
    eh = f.read(64)
    assert eh[:4] == b"\x7fELF" and eh[4] == 2 and eh[5] == 1
    shoff, = struct.unpack_from("<Q", eh, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", eh, 0x3A)
    f.seek(shoff)
    raw = f.read(shentsize * shnum)
    hdr = [struct.unpack_from("<IIQQQQIIQQ", raw, k * shentsize) for k in range(shnum)]
    f.seek(hdr[shstrndx][4]); names = f.read(hdr[shstrndx][5])
    out = {}
    for name, typ, flags, addr, off, size, link, info, align, entsize in hdr:
        n = names[name:names.index(b"\0", name)].decode()
        out[n] = (typ, flags, off, size)
    return out

def data(f, sec):
    typ, flags, off, size = sec
    if typ == 8:      # NOBITS
        return b""
    f.seek(off); raw = f.read(size)
    if flags & 0x800:  # SHF_COMPRESSED: Elf64_Chdr = type (4), reserved (4), size (8), align (8)
        ctype, _, usize, _ = struct.unpack_from("<IIQQ", raw, 0)
        if ctype != 1:
            raise SystemExit("compression type %d is not zlib" % ctype)
        out = zlib.decompress(raw[24:])
        assert len(out) == usize
        return out
    return raw

def main():
    path, pats = sys.argv[1], [p.encode() for p in sys.argv[2:]]
    with open(path, "rb") as f:
        secs = sections(f)
        print("build: %s" % path)
        for name in (".debug_line", ".debug_line_str", ".debug_str", ".debug_info", ".strtab", ".rodata", ".text"):
            if name not in secs:
                print("section %-16s: not in the build" % name)
                continue
            d = data(f, secs[name])
            comp = "compressed %d bytes" % secs[name][3] if secs[name][1] & 0x800 else "not compressed"
            print("section %-16s: %d bytes (%s)" % (name, len(d), comp))
            for p in pats:
                n = d.count(p)
                print("    %-28s count %d" % (p.decode(), n))
                if n and name != ".debug_info":
                    seen, pos = [], 0
                    while len(seen) < 12:
                        k = d.find(p, pos)
                        if k < 0:
                            break
                        a = d.rfind(b"\0", 0, k) + 1
                        b = d.find(b"\0", k)
                        s = d[a:b].decode("latin-1")
                        if s not in seen:
                            seen.append(s)
                        pos = b + 1
                    for s in seen:
                        print("        | " + (s if len(s) <= 200 else s[:200] + " ...[%d characters]" % len(s)))
            del d

if __name__ == "__main__":
    main()
