#!/usr/bin/env python3
"""Q3 of the asm check of 2026-12-03: the thread-local buffer P of weights_times_v_128x4 in 11 builds.

Words: build = one compiled rinzler (the production server of tron). PT_TLS = the program header that describes the
thread-local block of a build. TLS symbol = a symbol of type TLS in the symbol table (a thread-local variable).
Thread pointer = the address that the fs segment register holds on x86-64; the thread-local block of the main
program ends there, so a variable at offset X of the block lies at thread pointer + X - round_up(memory size,
alignment).

For every build the script prints:
  1. the TLS line of "readelf -lW" (run once per build, one at a time)
  2. the sections .tdata and .tbss (from the section headers, read with struct, as tls_read.py of the record does)
  3. every TLS symbol whose mangled name ends in "E1P" (a local variable P), or holds "P_second" or
     "pv_weights_one_buffer": mangled name, c++filt output, offset in the block, size, thread-pointer offset
  4. every function symbol whose name holds "weights_times_v_128x4": address, size, name
The method of the symbol read is the one of tls_read.py of the record (no size limit here, a name filter instead).

Usage: tls_p_table.py LETTER=<rinzler path> ...
"""
import struct
import subprocess
import sys

NAMES = ("P_second", "pv_weights_one_buffer")
BIND = {0: "LOCAL", 1: "GLOBAL", 2: "WEAK", 10: "GNU_UNIQUE"}  # ELF symbol binding (st_info >> 4)


def demangle(names):
    if not names:
        return []
    out = subprocess.run(["c++filt"], input="\n".join(names) + "\n", capture_output=True, text=True).stdout
    return out.split("\n")[:len(names)]


def read(path):
    with open(path, "rb") as f:
        eh = f.read(64)
        assert eh[:4] == b"\x7fELF" and eh[4] == 2, path
        e_type, e_machine = struct.unpack_from("<HH", eh, 16)
        e_phoff, e_shoff = struct.unpack_from("<QQ", eh, 32)
        e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHHHH", eh, 54)
        tls = None
        for i in range(e_phnum):
            f.seek(e_phoff + i * e_phentsize)
            p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack("<IIQQQQQQ", f.read(56))
            if p_type == 7:
                tls = {"vaddr": p_vaddr, "filesz": p_filesz, "memsz": p_memsz, "align": p_align}
        secs = []
        for i in range(e_shnum):
            f.seek(e_shoff + i * e_shentsize)
            secs.append(struct.unpack("<IIQQQQIIQQ", f.read(64)))
        shstr = secs[e_shstrndx]
        f.seek(shstr[4])
        shstrtab = f.read(shstr[5])
        tsecs = []
        for s in secs:
            name = shstrtab[s[0]:shstrtab.index(b"\0", s[0])].decode()
            if name in (".tdata", ".tbss"):
                tsecs.append((name, s[3], s[5], s[8]))  # name, address, size, alignment
        tls_syms, funcs, n_tls = [], [], 0
        for s in secs:
            if s[1] == 2:  # SHT_SYMTAB
                strsec = secs[s[6]]
                f.seek(strsec[4])
                strtab = f.read(strsec[5])
                f.seek(s[4])
                data = f.read(s[5])
                for off in range(0, len(data), 24):
                    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", data, off)
                    typ = st_info & 0xf
                    if typ not in (2, 6):
                        continue
                    name = strtab[st_name:strtab.index(b"\0", st_name)].decode()
                    if typ == 6:
                        n_tls += 1
                        if name.endswith("E1P") or name == "P" or any(k in name for k in NAMES):
                            tls_syms.append((st_value, st_size, name, BIND.get(st_info >> 4, "binding %d" % (st_info >> 4))))
                    elif "weights_times_v_128x4" in name:
                        funcs.append((st_value, st_size, name, BIND.get(st_info >> 4, "binding %d" % (st_info >> 4))))
    return {"e_type": e_type, "tls": tls, "tsecs": tsecs, "tls_syms": sorted(tls_syms), "funcs": sorted(funcs), "n_tls": n_tls}


def main():
    rows = []
    for arg in sys.argv[1:]:
        letter, path = arg.split("=", 1)
        r = read(path)
        t = r["tls"]
        rounded = -(-t["memsz"] // t["align"]) * t["align"]
        line = [l for l in subprocess.run(["readelf", "-lW", path], capture_output=True, text=True).stdout.splitlines() if l.strip().startswith("TLS")]
        print("=== build %s: %s" % (letter, path))
        print("  ELF type %d (2 = EXEC, 3 = DYN)" % r["e_type"])
        print("  readelf -lW, TLS line: %s" % (line[0].strip() if line else "NONE"))
        print("  PT_TLS by struct: address 0x%x, file bytes %d, memory bytes %d (0x%x), alignment %d; memory bytes rounded up to the alignment: %d" % (
            t["vaddr"], t["filesz"], t["memsz"], t["memsz"], t["align"], rounded))
        for name, addr, size, align in r["tsecs"]:
            print("  section %-6s address 0x%x, size %d bytes, alignment %d" % (name, addr, size, align))
        print("  TLS symbols in the symbol table: %d in all; matching the filter: %d" % (r["n_tls"], len(r["tls_syms"])))
        dem = demangle([s[2] for s in r["tls_syms"]])
        for (v, sz, name, bind), d in zip(r["tls_syms"], dem):
            tp = v - rounded
            print("    TLS symbol: offset %d (0x%x), size %d bytes, binding %s, thread pointer %+d (-0x%x)" % (v, v, sz, bind, tp, -tp))
            print("       mangled:  %s" % name)
            print("       c++filt:  %s" % (d if d != name else "(c++filt 2.38 gives the name back unchanged: it cannot demangle it)"))
            rows.append((letter, t["memsz"], name, v, sz, tp))
        if not r["tls_syms"]:
            rows.append((letter, t["memsz"], "-", None, None, None))
        dem = demangle([s[2] for s in r["funcs"]])
        print("  function symbols with weights_times_v_128x4 in the name: %d" % len(r["funcs"]))
        for (v, sz, name, bind), d in zip(r["funcs"], dem):
            print("    function: address 0x%x, size %d bytes (0x%x), binding %s" % (v, sz, sz, bind))
            print("       mangled:  %s" % name)
            print("       c++filt:  %s" % (d if d != name else "(c++filt 2.38 gives the name back unchanged: it cannot demangle it)"))
        print()
    print("=== table: build | PT_TLS memory bytes | buffers | offset in the block | size | thread pointer offset | mangled name")
    last = None
    for letter, memsz, name, v, sz, tp in rows:
        count = sum(1 for r in rows if r[0] == letter and r[3] is not None)
        print("%s | %d | %d | %s | %s | %s | %s" % (letter, memsz, count, v, sz, tp, name))
    base = [r for r in rows if r[0] == "C"]
    if base:
        print()
        for letter in dict.fromkeys(r[0] for r in rows):
            memsz = [r[1] for r in rows if r[0] == letter][0]
            total = sum(r[4] for r in rows if r[0] == letter and r[4] is not None)
            print("CHECK build %s: PT_TLS memory bytes %d, minus build C %d = %+d bytes; bytes of the listed buffers %d, minus build C %d = %+d bytes" % (
                letter, memsz, base[0][1], memsz - base[0][1], total, sum(r[4] for r in base if r[4] is not None),
                total - sum(r[4] for r in base if r[4] is not None)))


if __name__ == "__main__":
    main()
