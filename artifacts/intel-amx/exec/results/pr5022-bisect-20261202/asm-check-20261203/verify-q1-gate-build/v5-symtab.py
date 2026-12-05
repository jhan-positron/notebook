#!/usr/bin/env python3
"""Verifier helper: read .symtab of a build with struct (no nm) and write every function symbol as
'address size name' to a text file. Also print the symbols that hold all of the given marks."""
import struct, sys
path, out = sys.argv[1], sys.argv[2]; marks = sys.argv[3:]
data = open(path, "rb").read()
e_shoff, = struct.unpack_from("<Q", data, 0x28)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", data, 0x3A)
secs = [struct.unpack_from("<IIQQQQIIQQ", data, e_shoff + i * e_shentsize) for i in range(e_shnum)]
def sname(s):
    b = secs[e_shstrndx][4] + s[0]; return data[b:data.index(b"\0", b)].decode()
sym = next(s for s in secs if sname(s) == ".symtab"); strs = secs[sym[6]]
n = sym[5] // 24; rows = []
for k in range(n):
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, sym[4] + k * 24)
    if st_info & 0xf != 2 or st_shndx == 0: continue
    b = strs[4] + st_name; nm = data[b:data.index(b"\0", b)].decode("latin1")
    rows.append((st_value, st_size, nm))
rows.sort()
with open(out, "w") as f:
    for a, s, nm in rows: f.write("%x %d %s\n" % (a, s, nm))
print("%s: %d defined function symbols written to %s" % (path, len(rows), out))
for a, s, nm in rows:
    if marks and all(m in nm for m in marks):
        print("  0x%x %6d bytes  %s" % (a, s, nm[:400]))
