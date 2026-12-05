#!/usr/bin/env python3
"""Verifier: read the small example programs of the first agent as data (no run, no compile):
PT_TLS memory size, TLS symbols, kernel function symbols."""
import struct, sys
for path in sys.argv[1:]:
    d = open(path, "rb").read()
    e_phoff, e_shoff = struct.unpack_from("<QQ", d, 32)
    e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHHHH", d, 54)
    tls = [struct.unpack_from("<IIQQQQQQ", d, e_phoff + i * e_phentsize) for i in range(e_phnum)]
    tls = [p for p in tls if p[0] == 7]
    sh = [struct.unpack_from("<IIQQQQIIQQ", d, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    def s(base, off): return d[base + off:d.index(b"\0", base + off)].decode()
    names = [s(sh[e_shstrndx][4], x[0]) for x in sh]
    out = []
    if ".symtab" in names:
        st = sh[names.index(".symtab")]; sb = sh[st[6]][4]
        for i in range(st[5] // 24):
            n, info, other, shndx, value, size = struct.unpack_from("<IBBHQQ", d, st[4] + i * 24)
            nm = s(sb, n)
            if info & 15 == 6 or (info & 15 == 2 and "kernel" in nm):
                out.append("%s %s offset/addr 0x%x size %d bind %s" % ("TLS " if info & 15 == 6 else "FUNC", nm, value, size, {0: "LOCAL", 1: "GLOBAL", 2: "WEAK", 10: "UNIQUE"}.get(info >> 4, info >> 4)))
    print("%s: PT_TLS %s" % (path.split("/")[-1], ("memory size %d bytes, align %d" % (tls[0][6], tls[0][7])) if tls else "none"))
    for o in sorted(set(out)): print("    " + o)
