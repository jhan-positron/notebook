#!/usr/bin/env python3
"""amd-regress-20261127: compare ELF executables section by section.

Words: ELF = the file format of Linux executables. Section = one named part of the file: .text holds the machine
code, .rodata the constant data, .data the variables with a start value. sha256 = a checksum of the bytes.
The script reads the section table of each file and prints, per section, the size and the first 12 characters of the
sha256 of its bytes. Then it prints which sections differ between each pair of neighbouring files, with the count of
differing bytes when the sizes are equal. It reads only.

Usage: python3 -I -B elf-sections.py <label>=<file> <label>=<file> [...]
"""
import hashlib
import struct
import sys


def sections(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"\x7fELF" and data[4] == 2, "not a 64-bit ELF file"
    shoff, = struct.unpack_from("<Q", data, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 0x3A)
    heads = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize) for i in range(shnum)]
    stroff, strsize = heads[shstrndx][4], heads[shstrndx][5]
    names = data[stroff:stroff + strsize]
    out = {}
    for name_off, typ, flags, addr, off, size, link, info, align, entsize in heads:
        name = names[name_off:names.index(b"\0", name_off)].decode()
        if typ == 8 or not name:  # a section without bytes in the file (.bss), or the empty first entry
            continue
        out[name] = {"addr": addr, "size": size, "bytes": data[off:off + size]}
    return out, hashlib.sha256(data).hexdigest(), len(data)


def main():
    files = [a.split("=", 1) for a in sys.argv[1:]]
    secs = {}
    for label, path in files:
        secs[label], digest, size = sections(path)
        print("%s: %d bytes, sha256 %s, %d sections" % (label, size, digest[:16], len(secs[label])))
    names = sorted(set(n for s in secs.values() for n in s), key=lambda n: -max(s.get(n, {"size": 0})["size"] for s in secs.values()))
    print("\nsection: size and sha256 (first 12 characters) per file, largest first")
    for n in names[:24]:
        print("  %-22s %s" % (n, "  ".join("%s %11d %s" % (label, secs[label][n]["size"], hashlib.sha256(secs[label][n]["bytes"]).hexdigest()[:12])
                                             if n in secs[label] else "%s absent" % label for label, _ in files)))
    for (la, _), (lb, _) in zip(files, files[1:]):
        diff = []
        for n in names:
            a, b = secs[la].get(n), secs[lb].get(n)
            if a is None or b is None:
                diff.append("%s (only in one file)" % n)
            elif a["bytes"] != b["bytes"]:
                if a["size"] == b["size"]:
                    k = sum(1 for x, y in zip(a["bytes"], b["bytes"]) if x != y)
                    diff.append("%s (%d of %d bytes differ, address %s)" % (n, k, a["size"], "equal" if a["addr"] == b["addr"] else "moved"))
                else:
                    diff.append("%s (size %d and %d)" % (n, a["size"], b["size"]))
        print("\n%s against %s: %s" % (la, lb, "all sections equal" if not diff else "%d sections differ: %s" % (len(diff), "; ".join(diff))))


main()
