#!/usr/bin/env python3
"""Verifier check 12: libversion.so of the staged folders S and j, section by section (own ELF reader).
Prints sizes, differing bytes per section, the program headers of type TLS, and the strings of .rodata."""
import struct, sys
def load(p):
    d = open(p, "rb").read()
    e_phoff, e_shoff = struct.unpack_from("<QQ", d, 0x20)
    e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHHHH", d, 0x36)
    secs = [struct.unpack_from("<IIQQQQIIQQ", d, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    so = secs[e_shstrndx][4]
    named = [(d[so + s[0]:d.index(b"\0", so + s[0])].decode(), s) for s in secs]
    ph = [struct.unpack_from("<IIQQQQQQ", d, e_phoff + i * e_phentsize) for i in range(e_phnum)]
    return d, named, ph
a, na, pa = load(sys.argv[1]); b, nb, pb = load(sys.argv[2])
print("sizes: %d and %d bytes; differing bytes in the whole file: %d" % (len(a), len(b), sum(x != y for x, y in zip(a, b))))
print("program headers of type TLS: %d and %d" % (sum(p[0] == 7 for p in pa), sum(p[0] == 7 for p in pb)))
print("program headers equal: %s" % (pa == pb))
for (n1, s1), (n2, s2) in zip(na, nb):
    if s1[1] == 8: continue
    x = a[s1[4]:s1[4] + s1[5]]; y = b[s2[4]:s2[4] + s2[5]]
    nd = sum(p != q for p, q in zip(x, y)) + abs(len(x) - len(y))
    if nd or s1[5] != s2[5] or s1[3] != s2[3]:
        print("  section %-20s size %d / %d, address 0x%x / 0x%x, differing bytes %d" % (n1, s1[5], s2[5], s1[3], s2[3], nd))
for tag, d, n in (("S", a, na), ("j", b, nb)):
    for name, s in n:
        if name in (".rodata", ".comment"):
            print("  %s %s: %r" % (tag, name, d[s[4]:s[4] + s[5]][:200]))
