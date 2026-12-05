#!/usr/bin/env python3
"""Read the PT_TLS program header and the TLS symbols of ELF64 files (no readelf, no debug info parsing)."""
import struct, sys, subprocess, os

def read(path, min_sym=256):
    with open(path, 'rb') as f:
        eh = f.read(64)
        assert eh[:4] == b'\x7fELF' and eh[4] == 2, path
        e_phoff, e_shoff = struct.unpack_from('<QQ', eh, 32)
        e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHHHH', eh, 54)
        tls = None
        for i in range(e_phnum):
            f.seek(e_phoff + i * e_phentsize)
            p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack('<IIQQQQQQ', f.read(56))
            if p_type == 7:
                tls = (p_filesz, p_memsz, p_align)
        secs = []
        for i in range(e_shnum):
            f.seek(e_shoff + i * e_shentsize)
            secs.append(struct.unpack('<IIQQQQIIQQ', f.read(64)))
        syms = []
        for s in secs:
            if s[1] == 2:  # SHT_SYMTAB
                strsec = secs[s[6]]
                f.seek(strsec[4]); strtab = f.read(strsec[5])
                f.seek(s[4]); data = f.read(s[5])
                for off in range(0, len(data), 24):
                    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', data, off)
                    if (st_info & 0xf) == 6 and st_size >= min_sym:  # STT_TLS
                        end = strtab.index(b'\0', st_name)
                        syms.append((st_value, st_size, strtab[st_name:end].decode()))
    return tls, sorted(syms)

for path in sys.argv[1:]:
    tls, syms = read(path)
    print("%s\n  PT_TLS: file bytes %d, memory bytes %d, alignment %d; TLS symbols of 256 bytes or more: %d" % (
        path, tls[0], tls[1], tls[2], len(syms)))
    if syms:
        names = subprocess.run(['c++filt'], input='\n'.join(s[2] for s in syms), capture_output=True, text=True).stdout.split('\n')
        for (v, sz, _), n in zip(syms, names):
            print("    offset %6d  size %6d  %s" % (v, sz, n[:150]))
