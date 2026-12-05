#!/usr/bin/env python3
# asm-check-20261203, question 1, step 4: compare two rinzler builds section by section.
# For every section of the section header table (the list that "readelf -SW" prints) the script reads the bytes
# of the section in both builds and prints: size in both, sha256 (first 12 hex digits) in both, the number of
# differing bytes, and "equal" or "DIFFERENT". A NOBITS section (.bss, .tbss) has no bytes in the file, so only
# its size and address are compared. It also compares the program headers and the bytes outside all sections.
# Usage: section-compare.py NAME=<rinzler> NAME=<rinzler>
import hashlib, struct, sys

def read(path):
    data = open(path, "rb").read()
    assert data[:4] == b"\x7fELF" and data[4] == 2
    e_phoff, e_shoff = struct.unpack_from("<QQ", data, 32)
    e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHHHH", data, 54)
    secs = [struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    stro = secs[e_shstrndx][4]
    def name(n):
        return data[stro + n:data.index(b"\0", stro + n)].decode()
    out = [(name(s[0]), s[1], s[3], s[4], s[5]) for s in secs]   # name, type, address, file offset, size
    ph = data[e_phoff:e_phoff + e_phnum * e_phentsize]
    return data, out, ph

(an, ap), (bn, bp) = [a.split("=", 1) for a in sys.argv[1:3]]
da, sa, pa = read(ap)
db, sb, pb = read(bp)
print("build %s: %s (%d bytes, sha256 %s)" % (an, ap, len(da), hashlib.sha256(da).hexdigest()))
print("build %s: %s (%d bytes, sha256 %s)" % (bn, bp, len(db), hashlib.sha256(db).hexdigest()))
print("sections: %d and %d; program header bytes %s" % (len(sa), len(sb), "equal" if pa == pb else "DIFFERENT"))
print("| nr | section | size %s (bytes) | size %s (bytes) | sha256/12 %s | sha256/12 %s | differing bytes | result |" % (an, bn, an, bn))
print("|---|---|---|---|---|---|---|---|")
n_equal = n_diff = 0
covered = bytearray(len(da))
for i in range(max(len(sa), len(sb))):
    x = sa[i] if i < len(sa) else None
    y = sb[i] if i < len(sb) else None
    if x is None or y is None or x[0] != y[0]:
        print("| %d | %s / %s | | | | | | DIFFERENT (section list) |" % (i, x and x[0], y and y[0])); n_diff += 1; continue
    nm, typ, addr, off, size = x
    if typ == 8 or typ == 0:      # SHT_NOBITS, SHT_NULL: no bytes in the file
        same = (x[2], x[4]) == (y[2], y[4])
        print("| %d | %s | %d | %d | (no file bytes) | (no file bytes) | - | %s |" % (i, nm or "(null)", x[4], y[4], "equal (size and address)" if same else "DIFFERENT"))
    else:
        ba, bb = da[x[3]:x[3] + x[4]], db[y[3]:y[3] + y[4]]
        if x[3] == y[3] and x[4] == y[4]:
            covered[x[3]:x[3] + x[4]] = b"\1" * x[4]
        nd = sum(1 for p, q in zip(ba, bb) if p != q) if ba != bb else 0
        same = ba == bb and x[2] == y[2] and x[3] == y[3]
        print("| %d | %s | %d | %d | %s | %s | %s | %s |" % (i, nm, x[4], y[4], hashlib.sha256(ba).hexdigest()[:12], hashlib.sha256(bb).hexdigest()[:12],
              nd if len(ba) == len(bb) else "sizes differ", "equal" if same else "DIFFERENT"))
    n_equal += same; n_diff += (not same)
print()
print("sections equal: %d; sections different: %d" % (n_equal, n_diff))
if len(da) == len(db):
    outside = sum(1 for i in range(len(da)) if not covered[i] and da[i] != db[i])
    print("bytes outside all sections (ELF header, program headers, section header table, padding): %d differ" % outside)
print("whole file: %s" % ("EVERY BYTE EQUAL" if da == db else "DIFFERENT"))
