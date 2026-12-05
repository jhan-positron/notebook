#!/usr/bin/env python3
"""Verifier check 7. (a) Thread-local segment (PT_TLS) and .tbss/.tdata sizes read from the program headers and
section headers with struct. (b) The two arrays of the attention function in my own AT&T listing
(v6-listing-<build>-tp4_min512.txt): score stores 'vmovss %xmmN,CONST(%rsp,%reg,4)' and query loads
'vmov* CONST(%rsp,%reg,1),%zmmN' that lie between the first and the last vdpbf16ps with a memory operand
(plus 30 instructions on each side)."""
import os, re, struct, sys
OUT = os.path.dirname(os.path.abspath(__file__))
for arg in sys.argv[1:]:
    name, path = arg.split("=")
    with open(path, "rb") as f:
        hdr = f.read(64)
        e_phoff, e_shoff = struct.unpack_from("<QQ", hdr, 0x20)
        e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHHHH", hdr, 0x36)
        f.seek(e_phoff); ph = f.read(e_phentsize * e_phnum)
        f.seek(e_shoff); sh = f.read(e_shentsize * e_shnum)
        secs = [struct.unpack_from("<IIQQQQIIQQ", sh, i * e_shentsize) for i in range(e_shnum)]
        f.seek(secs[e_shstrndx][4]); strs = f.read(secs[e_shstrndx][5])
    print("=== build %s" % name)
    for i in range(e_phnum):
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<IIQQQQQQ", ph, i * e_phentsize)
        if p_type == 7:
            print("  thread-local segment: file size %d, memory size %d bytes (0x%x), alignment %d; rounded up to the alignment: %d" % (
                p_filesz, p_memsz, p_memsz, p_align, (p_memsz + p_align - 1) // p_align * p_align))
    for s in secs:
        n = strs[s[0]:strs.index(b"\0", s[0])].decode()
        if n in (".tdata", ".tbss"): print("  section %s: address 0x%x, size %d bytes" % (n, s[3], s[5]))
    lst = os.path.join(OUT, "v6-listing-%s-tp4_min512.txt" % name)
    if not os.path.exists(lst): print("  no listing"); continue
    ins = []
    for line in open(lst):
        m = re.match(r"\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(.*)", line)
        if m: ins.append(re.sub(r"\s+", " ", m.group(3).strip()))
    dots = [i for i, t in enumerate(ins) if t.startswith("vdpbf16ps") and "(" in t]
    lo, hi = max(dots[0] - 30, 0), min(dots[-1] + 30, len(ins) - 1)
    stores = sorted(set(int(m.group(1), 16) for t in ins[lo:hi + 1] for m in [re.match(r"vmovss %xmm\d+,0x([0-9a-f]+)\(%rsp,%r\w+,4\)", t)] if m))
    loads = sorted(set(int(m.group(1), 16) for t in ins[lo:hi + 1] for m in [re.match(r"vmov\w+ 0x([0-9a-f]+)\(%rsp,%r\w+,1\),%zmm\d+", t)] if m))
    dotmem = sorted(set(m.group(1) for i in dots for m in [re.search(r"vdpbf16ps ([^,]*\([^)]*\))", ins[i])] if m))
    print("  attention function, copy tp4_min512: %d instructions, %d vdpbf16ps with a memory operand (instruction %d to %d)" % (len(ins), len(dots), dots[0], dots[-1]))
    print("  score stores (vmovss to const(%%rsp,reg,4)): constants %s" % stores)
    print("  query loads (zmm from const(%%rsp,reg,1)): constants %s" % loads)
    print("  memory operands of the dot products: %s" % dotmem[:8])
