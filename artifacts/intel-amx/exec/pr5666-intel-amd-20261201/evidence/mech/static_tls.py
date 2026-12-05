#!/usr/bin/env python3
"""Static TLS layout of a program at start, as glibc 2.35 computes it (elf/dl-tls.c, _dl_determine_tlsoffset,
TLS_TCB_AT_TP branch), from the PT_TLS headers of the program and of its DT_NEEDED closure (breadth first, the
order of the link map). Library files are looked up in the given directories, then in the system directories of
THIS machine. So the result holds for another machine only when its libraries have the same PT_TLS headers.
Usage: static_tls.py <program> [--lib-dir DIR]... [--opt BYTES] [--pthread BYTES]"""
import os, struct, sys

SYS = ["/lib/x86_64-linux-gnu", "/usr/lib/x86_64-linux-gnu", "/lib64", "/usr/local/lib"]

def elf_info(path):
    d = open(path, "rb").read()
    phoff = struct.unpack_from("<Q", d, 32)[0]
    phentsize, phnum = struct.unpack_from("<HH", d, 54)
    tls = None; dyn = None; loads = []
    for i in range(phnum):
        t, fl, o, v, pa, fs, ms, al = struct.unpack_from("<IIQQQQQQ", d, phoff + i * phentsize)
        if t == 7: tls = (ms, al, v & (al - 1) if al else 0)
        if t == 2: dyn = (o, fs)
        if t == 1: loads.append((o, v, fs))
    needed = []
    if dyn:
        ents = [struct.unpack_from("<qQ", d, dyn[0] + k * 16) for k in range(dyn[1] // 16)]
        strtab = next((val for tag, val in ents if tag == 5), None)
        def off(va):
            for o, v, fs in loads:
                if v <= va < v + fs: return va - v + o
        so = off(strtab)
        for tag, val in ents:
            if tag == 1:
                e = d.index(b"\0", so + val)
                needed.append(d[so + val:e].decode())
    return tls, needed

def find(name, dirs):
    for dd in dirs + SYS:
        p = os.path.join(dd, name)
        if os.path.exists(p):
            return os.path.realpath(p)
    return None

def roundup(x, a): return (x + a - 1) // a * a

def main():
    argv = sys.argv[1:]
    prog = argv[0]
    dirs = [argv[i + 1] for i, a in enumerate(argv) if a == "--lib-dir"]
    opt = int(argv[argv.index("--opt") + 1]) if "--opt" in argv else 512
    spd = int(argv[argv.index("--pthread") + 1]) if "--pthread" in argv else 2496
    order = [("(program)", prog)]
    seen = {os.path.basename(prog)}
    i = 0
    missing = []
    while i < len(order):
        _, path = order[i]; i += 1
        tls, needed = elf_info(path)
        for n in needed:
            if n in seen: continue
            seen.add(n)
            p = find(n, dirs)
            if p is None: missing.append(n); continue
            order.append((n, p))
    offset = 0; freetop = 0; freebottom = 0; max_align = 64
    if "--closure" in argv:
        print("  objects at start, in breadth-first order (TLS = has a PT_TLS segment): " + ", ".join(
            "%s%s" % (n, " [TLS]" if elf_info(pth)[0] else "") for n, pth in order))
    print("program: %s" % prog)
    for name, path in order:
        tls, _ = elf_info(path)
        if not tls: continue
        size, align, fbo = tls
        firstbyte = (-fbo) & (align - 1)
        max_align = max(max_align, align)
        placed = False
        if freebottom - freetop >= size:
            off = roundup(freetop + size - firstbyte, align) + firstbyte
            if off <= freebottom:
                freetop = off; placed = True
        if not placed:
            off = roundup(offset + size - firstbyte, align) + firstbyte
            if off > offset + size + (freebottom - freetop):
                freetop = offset; freebottom = off - size
            offset = off
        print("  TLS module %-22s size %6d align %3d first-byte offset %d -> offset %6d%s   (%s)" % (
            name, size, align, fbo, off, " (in a gap)" if placed else "", path))
    if missing: print("  NOT FOUND on this machine (their TLS is not counted): %s" % " ".join(missing))
    surplus = 1152 + opt
    area = roundup(offset + surplus, max_align)
    print("  static TLS used %d; surplus %d (optional_static_tls %d); rounded area %d; dl_tls_static_size %d; max_align %d" % (
        offset, surplus, opt, area, area + spd, max_align))
    tp = (-spd) % 4096
    stacktop = (tp - roundup(area + spd, max_align) + spd) % 4096
    print("  modulo 4096: thread pointer %d, first stack byte below the TLS area (stack top) %d" % (tp, stacktop))
    print("RESULT used=%d area=%d stacktop_mod4096=%d" % (offset, area, stacktop))

main()
