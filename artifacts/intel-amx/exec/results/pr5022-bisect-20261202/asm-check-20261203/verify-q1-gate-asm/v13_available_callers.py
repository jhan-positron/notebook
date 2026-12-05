#!/usr/bin/env python3
"""Verifier, extra: count the direct calls of tron::amx_attn_h128g4::available() in a whole build WITHOUT a symbol
table and without a disassembly of the build. Works on the stripped nightly builds.

Method:
  1. find the CPUID test of detect_and_request in .text by its bytes
     (mov $7,%eax; xor %ecx,%ecx; cpuid; not %edx; test $0x1400000,%edx)
  2. the function start is 0x24 bytes before it (checked: push %rbp; mov %rsp,%rbp; push %rbx; push %rax; lea ..(%rip),%rdi)
  3. scan .text for every byte 0xE8 whose rel32 target is that start: the one caller is available()
     (start = call site - 0x27, checked: it begins with movzbl ..(%rip),%eax; test %al,%al)
  4. scan .text for every byte 0xE8 whose rel32 target is the start of available(): the call sites
A byte 0xE8 inside another instruction can match by chance; with a 32-bit target the chance is about
(count of E8 bytes) / 2^32 per target. The script prints the count of E8 bytes.
With a symbol table (our builds) the script also prints the address of available() from .symtab as a check.

Usage: v13_available_callers.py NAME=<rinzler> ..."""
import struct, sys
import numpy as np
PAT = bytes.fromhex("b80700000031c90fa2f7d2f7c200004001")
def sections(f):
    f.seek(0); eh = f.read(64)
    shoff, = struct.unpack_from("<Q", eh, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", eh, 0x3A)
    f.seek(shoff); raw = f.read(shentsize * shnum)
    secs = []
    for i in range(shnum):
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", raw, i * shentsize)
        secs.append(dict(name_off=name, type=typ, flags=flags, addr=addr, off=off, size=size, link=link))
    f.seek(secs[shstrndx]["off"]); strs = f.read(secs[shstrndx]["size"])
    for s in secs:
        s["name"] = strs[s["name_off"]:strs.index(b"\0", s["name_off"])].decode()
    return secs
def callers(text, base, target, e8, rel):
    tgt = e8.astype(np.int64) + 5 + rel.astype(np.int64) + base
    return [int(x) + base for x in e8[tgt == target]]
for arg in sys.argv[1:]:
    name, path = arg.split("=", 1)
    with open(path, "rb") as f:
        secs = sections(f)
        t = [s for s in secs if s["name"] == ".text"][0]
        f.seek(t["off"]); text = f.read(t["size"])
        sym_avail = None
        st = [s for s in secs if s["name"] == ".symtab"]
        if st:
            s = st[0]; strsec = secs[s["link"]]
            f.seek(s["off"]); raw = f.read(s["size"]); f.seek(strsec["off"]); strtab = f.read(strsec["size"])
            i = strtab.find(b"\0_ZN4tron15amx_attn_h128g49availableEv\0") + 1
            for k in range(len(raw) // 24):
                nm, info, other, shndx, value, size = struct.unpack_from("<IBBHQQ", raw, k * 24)
                if nm == i and info & 15 == 2:
                    sym_avail = value
    base = t["addr"]
    pos = []
    i = text.find(PAT)
    while i >= 0:
        pos.append(i); i = text.find(PAT, i + 1)
    print("== %s: .text %d bytes at %#x; CPUID test pattern found %d time(s)" % (name, len(text), base, len(pos)))
    a = np.frombuffer(text, dtype=np.uint8)
    e8 = np.flatnonzero(a[:-4] == 0xE8)
    rel = (a[e8 + 1].astype(np.uint32) | (a[e8 + 2].astype(np.uint32) << 8) | (a[e8 + 3].astype(np.uint32) << 16) | (a[e8 + 4].astype(np.uint32) << 24)).astype(np.int32)
    print("   bytes 0xE8 in .text: %d" % len(e8))
    for p in pos:
        start = p - 0x24
        head_ok = text[start:start + 9] == bytes.fromhex("554889e55350488d3d")
        d_addr = base + start
        c1 = callers(text, base, d_addr, e8, rel)
        print("   detect_and_request at %#x (head bytes as expected: %s); direct calls of it: %d %s" % (d_addr, head_ok, len(c1), [hex(x) for x in c1]))
        for c in c1:
            av = c - 0x27
            off = av - base
            av_ok = text[off:off + 3] == bytes.fromhex("0fb605") and text[off + 7:off + 9] == bytes.fromhex("84c0")
            c2 = callers(text, base, av, e8, rel)
            print("   available() at %#x (head bytes as expected: %s; address in .symtab: %s); direct calls of it in the whole .text: %d" % (
                av, av_ok, hex(sym_avail) if sym_avail else "no symbol table", len(c2)))
            print("      call sites: %s" % [hex(x) for x in c2])
