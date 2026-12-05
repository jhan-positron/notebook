#!/usr/bin/env python3
"""Verifier's own ELF reader (no nm, no readelf): section headers, symbol table, bytes of an address range,
zlib-compressed debug sections. Used by the other v*.py scripts of this folder."""
import struct, zlib, mmap

class Elf:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        self.m = mmap.mmap(self.f.fileno(), 0, access=mmap.ACCESS_READ)
        m = self.m
        assert m[:4] == b'\x7fELF' and m[4] == 2 and m[5] == 1
        (self.e_shoff,) = struct.unpack_from('<Q', m, 0x28)
        self.e_shentsize, self.e_shnum, self.e_shstrndx = struct.unpack_from('<HHH', m, 0x3A)
        self.sh = []
        for i in range(self.e_shnum):
            name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', m, self.e_shoff + i * self.e_shentsize)
            self.sh.append(dict(name_off=name, type=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, align=align, entsize=entsize))
        st = self.sh[self.e_shstrndx]
        for s in self.sh:
            e = m.find(b'\0', st['off'] + s['name_off'])
            s['name'] = m[st['off'] + s['name_off']:e].decode()
        self.by = {s['name']: s for s in self.sh}

    def raw(self, name):
        s = self.by[name]
        data = self.m[s['off']:s['off'] + s['size']]
        if s['flags'] & 0x800:          # SHF_COMPRESSED: Elf64_Chdr (type 4, reserved 4, size 8, align 8)
            ctype, _, usize, _ = struct.unpack_from('<IIQQ', data, 0)
            assert ctype == 1, 'not zlib'
            data = zlib.decompress(data[24:])
            assert len(data) == usize
        return data

    def symbols(self):
        """every entry of .symtab: (value, size, type, bind, shndx, name)"""
        s = self.by['.symtab']; strs = self.by['.strtab']
        base = strs['off']; m = self.m; out = []
        for i in range(s['size'] // 24):
            name, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', m, s['off'] + i * 24)
            e = m.find(b'\0', base + name)
            out.append((value, size, info & 15, info >> 4, shndx, m[base + name:e].decode('latin-1')))
        return out

    def code(self, addr, size):
        for s in self.sh:
            if s['type'] == 1 and s['addr'] <= addr and addr + size <= s['addr'] + s['size'] and s['flags'] & 2:
                o = s['off'] + addr - s['addr']
                return self.m[o:o + size]
        raise SystemExit('address 0x%x not in a loaded section' % addr)
