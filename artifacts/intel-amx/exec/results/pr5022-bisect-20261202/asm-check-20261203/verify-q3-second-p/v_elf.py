#!/usr/bin/env python3
"""Verifier's own ELF reader (no readelf, no nm, no tool of the record).

For each build: PT_TLS program header (file size, memory size, alignment),
the sections .tdata and .tbss, and EVERY symbol of type STT_TLS (6) of .symtab.
Writes one JSON per build with all TLS symbols, and prints the ones that
belong to the PV kernel buffer (name ends in E1P or ::P, or holds P_second or
pv_weights_one_buffer), plus the function symbols of weights_times_v_128x4.

usage: v_elf.py OUTDIR TAG=path [TAG=path ...]
"""
import json
import mmap
import struct
import sys

PT_TLS = 7
STT_FUNC = 2
STT_TLS = 6
BIND = {0: "LOCAL", 1: "GLOBAL", 2: "WEAK"}


def read_elf(path):
    with open(path, "rb") as fh:
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    assert mm[:4] == b"\x7fELF" and mm[4] == 2 and mm[5] == 1, "ELF64 LE only"
    (e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags, e_ehsize,
     e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx) = struct.unpack_from(
        "<HHIQQQIHHHHHH", mm, 16)
    phdrs = []
    for i in range(e_phnum):
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = \
            struct.unpack_from("<IIQQQQQQ", mm, e_phoff + i * e_phentsize)
        phdrs.append(dict(type=p_type, flags=p_flags, offset=p_offset, vaddr=p_vaddr,
                          filesz=p_filesz, memsz=p_memsz, align=p_align))
    shdrs = []
    for i in range(e_shnum):
        (sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info,
         sh_addralign, sh_entsize) = struct.unpack_from(
            "<IIQQQQIIQQ", mm, e_shoff + i * e_shentsize)
        shdrs.append(dict(name_off=sh_name, type=sh_type, flags=sh_flags, addr=sh_addr,
                          offset=sh_offset, size=sh_size, link=sh_link, info=sh_info,
                          align=sh_addralign, entsize=sh_entsize))
    strsec = shdrs[e_shstrndx]

    def cstr(base, off):
        end = mm.find(b"\0", base + off)
        return mm[base + off:end].decode("utf-8", "replace")

    for s in shdrs:
        s["name"] = cstr(strsec["offset"], s["name_off"])
    return mm, phdrs, shdrs, cstr


def symbols(mm, shdrs, cstr):
    symtab = [s for s in shdrs if s["name"] == ".symtab"]
    assert len(symtab) == 1, "need exactly one .symtab"
    symtab = symtab[0]
    strtab = shdrs[symtab["link"]]
    n = symtab["size"] // 24
    for i in range(n):
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from(
            "<IBBHQQ", mm, symtab["offset"] + i * 24)
        yield dict(idx=i, name_off=st_name, type=st_info & 0xF, bind=st_info >> 4,
                   shndx=st_shndx, value=st_value, size=st_size,
                   strbase=strtab["offset"])


def is_p_buffer(name):
    return (name.endswith("E1P") or name.endswith("::P") or "P_second" in name
            or "pv_weights_one_buffer" in name)


def main():
    outdir = sys.argv[1]
    rows = []
    for arg in sys.argv[2:]:
        tag, path = arg.split("=", 1)
        mm, phdrs, shdrs, cstr = read_elf(path)
        tls_ph = [p for p in phdrs if p["type"] == PT_TLS]
        assert len(tls_ph) == 1, "need exactly one PT_TLS"
        tls = tls_ph[0]
        secs = {s["name"]: s for s in shdrs if s["name"] in (".tdata", ".tbss", ".text")}
        tls_syms = []
        funcs = []
        n_all = 0
        for sy in symbols(mm, shdrs, cstr):
            n_all += 1
            if sy["type"] == STT_TLS:
                name = cstr(sy["strbase"], sy["name_off"])
                tls_syms.append(dict(name=name, offset=sy["value"], size=sy["size"],
                                     bind=BIND.get(sy["bind"], sy["bind"]),
                                     shndx=sy["shndx"],
                                     section=shdrs[sy["shndx"]]["name"]
                                     if sy["shndx"] < len(shdrs) else "?"))
            elif sy["type"] == STT_FUNC:
                # cheap pre-filter on the raw bytes before decoding
                base = sy["strbase"] + sy["name_off"]
                end = mm.find(b"\0", base)
                raw = mm[base:end]
                if b"weights_times_v_128x4" in raw:
                    funcs.append(dict(name=raw.decode(), addr=sy["value"], size=sy["size"],
                                      bind=BIND.get(sy["bind"], sy["bind"])))
        tls_syms.sort(key=lambda s: (s["offset"], s["name"]))
        aligned = (tls["memsz"] + tls["align"] - 1) // tls["align"] * tls["align"]
        pbuf = [s for s in tls_syms if is_p_buffer(s["name"])]
        rec = dict(tag=tag, path=path, symtab_entries=n_all,
                   pt_tls=dict(filesz=tls["filesz"], memsz=tls["memsz"], align=tls["align"],
                               vaddr=tls["vaddr"], memsz_rounded=aligned),
                   tdata=dict(addr=secs[".tdata"]["addr"], size=secs[".tdata"]["size"])
                   if ".tdata" in secs else None,
                   tbss=dict(addr=secs[".tbss"]["addr"], size=secs[".tbss"]["size"],
                             align=secs[".tbss"]["align"]) if ".tbss" in secs else None,
                   text=dict(addr=secs[".text"]["addr"], size=secs[".text"]["size"],
                             offset=secs[".text"]["offset"]),
                   tls_symbol_count=len(tls_syms),
                   tls_symbol_bytes=sum(s["size"] for s in tls_syms),
                   p_buffers=pbuf, pv_functions=sorted(funcs, key=lambda f: f["addr"]),
                   tls_symbols=tls_syms)
        with open("%s/v2-elf-%s.json" % (outdir, tag), "w") as fh:
            json.dump(rec, fh, indent=1)
        rows.append(rec)
        print("=== build %s  %s" % (tag, path))
        print("  PT_TLS: file size %d bytes, memory size %d bytes (0x%x), align %d, "
              "rounded up %d" % (tls["filesz"], tls["memsz"], tls["memsz"], tls["align"],
                                 aligned))
        if rec["tdata"]:
            print("  .tdata %d bytes   .tbss %d bytes (align %d)" % (
                rec["tdata"]["size"], rec["tbss"]["size"], rec["tbss"]["align"]))
        print("  symbols in .symtab: %d   TLS symbols: %d, sum of their sizes %d bytes" % (
            n_all, len(tls_syms), rec["tls_symbol_bytes"]))
        for s in pbuf:
            print("  P-buffer TLS symbol: offset %d (0x%x), size %d, %s, tp offset %d (-0x%x)"
                  % (s["offset"], s["offset"], s["size"], s["bind"],
                     s["offset"] - aligned, aligned - s["offset"]))
            print("      %s" % s["name"])
        for f in rec["pv_functions"]:
            print("  PV function: 0x%x, %d bytes (0x%x), %s" % (
                f["addr"], f["size"], f["size"], f["bind"]))
            print("      %s" % f["name"])
    print()
    print("| build | PT_TLS memsz | .tbss | TLS syms | P buffers (offset:size) | PV functions (bytes) |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print("| %s | %d | %d | %d | %s | %s |" % (
            r["tag"], r["pt_tls"]["memsz"], r["tbss"]["size"], r["tls_symbol_count"],
            "; ".join("%d:%d" % (s["offset"], s["size"]) for s in r["p_buffers"]),
            ", ".join(str(f["size"]) for f in r["pv_functions"])))


main()
