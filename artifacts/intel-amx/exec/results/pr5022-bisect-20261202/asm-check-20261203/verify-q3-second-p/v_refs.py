#!/usr/bin/env python3
"""Verifier: who refers to the PV kernel functions (weights_times_v_128x4) of a build?

Method (own, with numpy, no objdump over the whole build):
 1. .text: every byte position p where the signed 32-bit value at p, plus the address of p + 4,
    equals the function address. This finds call (e8), jmp (e9), jcc (0f 8x), and also
    rip-relative lea/mov (a function pointer taken in code). The 3 bytes before p are printed.
    The same search runs on every other executable section.
 2. Data: every 8-byte little-endian value equal to the function address in every section
    that is not executable and has file content (a function pointer in a table; with packed
    relative relocations the value sits in the data itself).
 3. .rela.dyn / .rela.plt: every entry whose addend equals the function address.
 4. For the Muse Glimmer / llama attention functions (symbols with apply_page_range): which of
    them hold such a reference.
Also counts, for EVERY function symbol with "amx_attn_h128g4" in its name, the rel32 references
that sit inside a function whose name holds "Muse_Glimmer".

usage: v_refs.py TAG=path [TAG=path ...]
"""
import bisect
import mmap
import struct
import sys

import numpy as np

SHF_EXECINSTR = 4
SHT_NOBITS = 8
SHT_RELA = 4
STT_FUNC = 2


def load(path):
    fh = open(path, "rb")
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    (e_phoff, e_shoff) = struct.unpack_from("<QQ", mm, 32)
    (e_shentsize, e_shnum, e_shstrndx) = struct.unpack_from("<HHH", mm, 58)
    sh = []
    for i in range(e_shnum):
        (n, t, fl, addr, off, size, link, info, al, ent) = struct.unpack_from(
            "<IIQQQQIIQQ", mm, e_shoff + i * e_shentsize)
        sh.append(dict(n=n, type=t, flags=fl, addr=addr, off=off, size=size, link=link, ent=ent))
    sbase = sh[e_shstrndx]["off"]
    for s in sh:
        e = mm.find(b"\0", sbase + s["n"])
        s["name"] = mm[sbase + s["n"]:e].decode()
    return mm, sh


def func_symbols(mm, sh):
    st = [s for s in sh if s["name"] == ".symtab"][0]
    strbase = sh[st["link"]]["off"]
    out = []
    for i in range(st["size"] // 24):
        n, info, other, shndx, value, size = struct.unpack_from("<IBBHQQ", mm, st["off"] + i * 24)
        if info & 0xF == STT_FUNC and shndx != 0:
            e = mm.find(b"\0", strbase + n)
            out.append((value, size, mm[strbase + n:e].decode("utf-8", "replace")))
    out.sort()
    return out


def owner(funcs, starts, addr):
    i = bisect.bisect_right(starts, addr) - 1
    while i >= 0:
        v, sz, nm = funcs[i]
        if v <= addr < v + max(sz, 1):
            return funcs[i]
        if addr - v > 0x200000:
            break
        i -= 1
    return None


def short(nm):
    marks = [m for m in ("Muse_Glimmer", "3llmI", "tp4_min512_tensor", "tp2_min1k_tensor",
                         "16apply_page_rangeI", "amx_attn_h128g4", "t_amx", "self_attention")
             if m in nm]
    return "%s... [%d chars] marks: %s" % (nm[:70], len(nm), ", ".join(marks) or "-")


def rel32_hits(mm, s, target):
    a = np.frombuffer(mm, dtype=np.uint8, count=s["size"], offset=s["off"])
    n = a.size - 3
    v = (a[0:n].astype(np.uint32) | (a[1:n + 1].astype(np.uint32) << 8)
         | (a[2:n + 2].astype(np.uint32) << 16) | (a[3:n + 3].astype(np.uint32) << 24))
    pos = np.arange(n, dtype=np.uint64)
    want = ((np.uint64(target) - (np.uint64(s["addr"]) + pos + np.uint64(4)))
            & np.uint64(0xFFFFFFFF)).astype(np.uint32)
    idx = np.nonzero(v == want)[0]
    return [int(i) for i in idx]


def main():
    for arg in sys.argv[1:]:
        tag, path = arg.split("=", 1)
        mm, sh = load(path)
        funcs = func_symbols(mm, sh)
        starts = [f[0] for f in funcs]
        pv = [f for f in funcs if "weights_times_v_128x4" in f[2]]
        amx = [f for f in funcs if "amx_attn_h128g4" in f[2]]
        execs = [s for s in sh if s["flags"] & SHF_EXECINSTR and s["type"] != SHT_NOBITS]
        datas = [s for s in sh if not (s["flags"] & SHF_EXECINSTR) and s["type"] != SHT_NOBITS
                 and s["flags"] & 2 and s["size"] >= 8]  # SHF_ALLOC
        relas = [s for s in sh if s["type"] == SHT_RELA and s["flags"] & 2]
        print("=== build %s: %d function symbols; executable sections: %s" % (
            tag, len(funcs), ", ".join("%s (%d bytes)" % (s["name"], s["size"]) for s in execs)))
        print("    functions with amx_attn_h128g4 in the name: %d" % len(amx))
        for (addr, size, nm) in pv:
            heads = "16 heads" if "ILm16E" in nm else "4 heads" if "ILm4E" in nm else "not a template"
            print("  PV kernel 0x%x, %d bytes, %s" % (addr, size, heads))
            total = 0
            for s in execs:
                for i in rel32_hits(mm, s, addr):
                    total += 1
                    p = s["addr"] + i
                    pre = bytes(mm[s["off"] + i - 3:s["off"] + i]).hex()
                    kind = {"e8": "call", "e9": "jmp"}.get(pre[4:6], "other (bytes before: %s)" % pre)
                    o = owner(funcs, starts, p)
                    print("    rel32 reference at 0x%x in %s: %s; inside %s" % (
                        p - 1, s["name"], kind,
                        ("0x%x (+0x%x of %d bytes) %s" % (o[0], p - 1 - o[0], o[1], short(o[2])))
                        if o else "no function symbol"))
            print("    rel32 references in all executable sections: %d" % total)
            pat = struct.pack("<Q", addr)
            dtotal = 0
            for s in datas:
                start = s["off"]
                while True:
                    j = mm.find(pat, start, s["off"] + s["size"])
                    if j < 0:
                        break
                    dtotal += 1
                    print("    8-byte address value in %s at file offset 0x%x (address 0x%x)" % (
                        s["name"], j, s["addr"] + j - s["off"]))
                    start = j + 1
            print("    8-byte address values in %d allocated data sections: %d" % (len(datas), dtotal))
            rtotal = 0
            for s in relas:
                a = np.frombuffer(mm, dtype=np.int64, count=s["size"] // 8, offset=s["off"])
                add = a[2::3]
                hit = np.nonzero(add == addr)[0]
                rtotal += len(hit)
                for h in hit:
                    print("    relocation in %s: offset 0x%x info 0x%x addend 0x%x" % (
                        s["name"], int(a[3 * h]), int(a[3 * h + 1]), int(a[3 * h + 2])))
            print("    relocation entries with this addend (%s): %d" % (
                ", ".join(s["name"] for s in relas) or "no RELA section", rtotal))
        # every AMX kernel function: references from inside functions named Muse_Glimmer / 3llmI
        text = [s for s in execs if s["name"] == ".text"][0]
        per_model = {"Muse_Glimmer": 0, "3llmI": 0, "other": 0}
        detail = []
        for (addr, size, nm) in amx:
            for i in rel32_hits(mm, text, addr):
                p = text["addr"] + i
                o = owner(funcs, starts, p)
                if o and o[0] == addr:
                    continue
                k = "other"
                if o and "Muse_Glimmer" in o[2]:
                    k = "Muse_Glimmer"
                elif o and "3llmI" in o[2]:
                    k = "3llmI"
                per_model[k] += 1
                detail.append((k, nm[:90], ("0x%x (%d bytes) ...%s" % (o[0], o[1], o[2][-110:])) if o else "?"))
        print("  rel32 references to ANY of the %d amx_attn_h128g4 functions, by the name of the "
              "function that holds the reference: %s" % (len(amx), per_model))
        mg = sorted(set((d[1], d[2]) for d in detail if d[0] == "Muse_Glimmer"))
        for d in mg:
            print("      Muse_Glimmer holder %s -> %s" % (d[1], d[0]))


main()
