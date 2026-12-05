#!/usr/bin/env python3
"""Q3 of the asm check of 2026-12-03: who calls weights_times_v_128x4 in a build, without a disassembly.

Words: build = one compiled rinzler. Kernel = one compiled function weights_times_v_128x4 (for 4 heads, for 16
heads, or the one function of the commit before PR 5022). Attention function = the compiled function
apply_page_range of one model shape.

Method. The script reads the section .text as bytes. A direct call on x86-64 is the byte e8 plus a 32-bit
distance, and a direct jump is e9 plus a 32-bit distance. The target is: address of the next instruction +
distance. The script lists every place in .text where e8 or e9 plus the 4 bytes after it give the start address
of a kernel. Each place is then named by the function symbol that holds it.

Limits. This is a byte search, not a disassembly. (1) A place can match by chance inside another instruction:
the chance is about 2 in 2^32 per byte, about 0.02 for 36 MB, so a hit is near certain to be a real call. (2) A
call through a pointer (an indirect call) is not found. (3) A kernel that the compiler copied into its caller
(inlined) has no call. The script therefore also prints whether the build holds the kernel as a symbol.

Usage: call_sites.py LETTER=<rinzler path> ...
"""
import bisect
import struct
import subprocess
import sys

import numpy as np


def read(path):
    with open(path, "rb") as f:
        eh = f.read(64)
        e_shoff = struct.unpack_from("<Q", eh, 40)[0]
        e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", eh, 58)
        secs = []
        for i in range(e_shnum):
            f.seek(e_shoff + i * e_shentsize)
            secs.append(struct.unpack("<IIQQQQIIQQ", f.read(64)))
        f.seek(secs[e_shstrndx][4])
        shstrtab = f.read(secs[e_shstrndx][5])
        text = None
        funcs = []
        for s in secs:
            name = shstrtab[s[0]:shstrtab.index(b"\0", s[0])].decode()
            if name == ".text":
                f.seek(s[4])
                text = (s[3], f.read(s[5]))
            if s[1] == 2:  # SHT_SYMTAB
                strsec = secs[s[6]]
                f.seek(strsec[4])
                strtab = f.read(strsec[5])
                f.seek(s[4])
                data = f.read(s[5])
                for off in range(0, len(data), 24):
                    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, off)
                    if (st_info & 0xf) == 2 and st_size > 0:
                        funcs.append((st_value, st_size, strtab[st_name:strtab.index(b"\0", st_name)].decode()))
    return text, sorted(funcs)


def short(name):
    marks = [m for m in ("Muse_Glimmer", "3llm", "tp4_min512_tensor", "tp2_min1k_tensor", "16apply_page_rangeI",
                         "20apply_dense_amx_page", "for_each_range_run") if m in name]
    return "%s...%s (%d characters; holds: %s)" % (name[:60], name[-40:], len(name), ", ".join(marks) or "none of the marks")


for arg in sys.argv[1:]:
    letter, path = arg.split("=", 1)
    (base, blob), funcs = read(path)
    starts = [f[0] for f in funcs]
    kernels = [f for f in funcs if "weights_times_v_128x4" in f[2]]
    b = np.frombuffer(blob, dtype=np.uint8)
    pos = np.flatnonzero((b[:-4] == 0xe8) | (b[:-4] == 0xe9))
    pos = pos[pos + 5 <= len(blob)]
    rel = (b[pos + 1].astype(np.int64) | (b[pos + 2].astype(np.int64) << 8) | (b[pos + 3].astype(np.int64) << 16) |
           (b[pos + 4].astype(np.int64) << 24))
    rel = np.where(rel >= 1 << 31, rel - (1 << 32), rel)
    target = base + pos + 5 + rel
    print("=== build %s: %s" % (letter, path))
    print("  .text: address 0x%x, %d bytes; places with the byte e8 or e9: %d; function symbols: %d" % (base, len(blob), len(pos), len(funcs)))
    print("  kernel symbols (weights_times_v_128x4): %d" % len(kernels))
    for addr, size, name in kernels:
        heads = "16 heads" if "ILm16E" in name else ("4 heads" if "ILm4E" in name else "not a template instance")
        hits = pos[target == addr]
        print("  kernel at 0x%x, %d bytes, %s: direct calls or jumps to its start address: %d" % (addr, size, heads, len(hits)))
        for p in hits:
            site = base + int(p)
            k = bisect.bisect_right(starts, site) - 1
            fa, fs, fn = funcs[k]
            inside = fa <= site < fa + fs
            print("     %s at 0x%x, inside the function at 0x%x (+0x%x of %d bytes)%s: %s" % (
                "call" if blob[int(p)] == 0xe8 else "jump", site, fa, site - fa, fs, "" if inside else " [NOT inside a symbol]", short(fn)))
    print()
