#!/usr/bin/env python3
"""gate-off-20261204/source: which code sections of an object file refer to a symbol?

Usage: reloc_holders.py <object file> <text inside the wanted symbol names>
Reads the ELF64 object file with struct (no library). For every relocation section of a code section (.rela.text*),
it counts the entries whose symbol name holds the given text. It prints the full name of the code section, the symbol
and the count. With -ffunction-sections one code section holds one function, so the section name is the function name.
Read only. It runs in one process.
"""
import mmap, struct, sys, collections

def main():
    path, want = sys.argv[1], sys.argv[2].encode()
    f = open(path, 'rb'); mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    assert mm[:4] == b'\x7fELF' and mm[4] == 2, 'not an ELF64 file'
    e_shoff, = struct.unpack_from('<Q', mm, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', mm, 0x3A)
    if e_shnum == 0 or e_shstrndx == 0xffff:      # more than 65,279 sections: the real values are in section 0
        sh0 = struct.unpack_from('<IIQQQQIIQQ', mm, e_shoff)
        if e_shnum == 0: e_shnum = sh0[5]
        if e_shstrndx == 0xffff: e_shstrndx = sh0[6]
    def sh(i): return struct.unpack_from('<IIQQQQIIQQ', mm, e_shoff + i * e_shentsize)
    stro = sh(e_shstrndx)[4]
    def cstr(base, off):
        end = mm.find(b'\0', base + off); return mm[base + off:end]
    symtab = [i for i in range(e_shnum) if sh(i)[1] == 2]
    assert len(symtab) == 1, 'expected one .symtab'
    st = sh(symtab[0]); sym_off, sym_size, sym_stro = st[4], st[5], sh(st[6])[4]
    wanted = {}
    for k in range(sym_size // 24):
        name_off, = struct.unpack_from('<I', mm, sym_off + k * 24)
        if name_off:
            n = cstr(sym_stro, name_off)
            if want in n: wanted[k] = n.decode()
    print('sections: %d; symbols: %d; symbols with the text %r: %d' % (e_shnum, sym_size // 24, want.decode(), len(wanted)))
    for k, n in sorted(wanted.items()):
        info, other, shndx = struct.unpack_from('<BBH', mm, sym_off + k * 24 + 4)
        print('  symbol %d: %s (%s)' % (k, n, 'undefined: defined in another file' if shndx == 0 else 'defined here, section %d' % shndx))
    hits = collections.Counter(); n_rela = 0
    for i in range(e_shnum):
        s = sh(i)
        if s[1] != 4: continue                     # SHT_RELA
        name = cstr(stro, s[0])
        if not name.startswith(b'.rela.text'): continue
        n_rela += 1
        target = cstr(stro, sh(s[7])[0]).decode()
        for k in range(s[5] // 24):
            r_info, = struct.unpack_from('<Q', mm, s[4] + k * 24 + 8)
            if (r_info >> 32) in wanted:
                hits[(target, wanted[r_info >> 32], r_info & 0xffffffff)] += 1
    print('relocation sections of code sections read: %d' % n_rela)
    print('code sections that refer to a wanted symbol: %d' % len({h[0] for h in hits}))
    for (target, symname, rtype), c in sorted(hits.items()):
        print('COUNT %d TYPE %d SYMBOL %s' % (c, rtype, symname))
        print('  IN %s' % target)
main()
