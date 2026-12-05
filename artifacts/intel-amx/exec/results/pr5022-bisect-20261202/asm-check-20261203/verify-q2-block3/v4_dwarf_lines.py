#!/usr/bin/env python3
"""Verifier's own reader of the DWARF line table (.debug_line, versions 2 to 5), no readelf and no objdump.
For every line table unit it reads the file table. For the units whose file table holds the name given, it runs the
line program and prints which functions (from .symtab) hold the rows of that file, with the code bytes they cover.
Usage: v4_dwarf_lines.py NAME=<rinzler> <file name part> [<second file name part to count units only> ...]"""
import sys, os, struct, bisect, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from velf import Elf

def uleb(b, p):
    r = 0; s = 0
    while True:
        c = b[p]; p += 1
        r |= (c & 0x7f) << s; s += 7
        if c < 0x80: return r, p
def sleb(b, p):
    r = 0; s = 0
    while True:
        c = b[p]; p += 1
        r |= (c & 0x7f) << s; s += 7
        if c < 0x80:
            if c & 0x40: r -= 1 << s
            return r, p
def cstr(b, p):
    e = b.index(b'\0', p)
    return b[p:e].decode('latin-1'), e + 1

def units(dl, lstr, dstr):
    """yield (unit offset, version, file names list (index -> (dir, name)), header fields, program start, unit end)"""
    p = 0
    while p < len(dl):
        start = p
        (ul,) = struct.unpack_from('<I', dl, p); p += 4
        off = 4
        if ul == 0xffffffff:
            (ul,) = struct.unpack_from('<Q', dl, p); p += 8; off = 8
        end = p + ul
        (ver,) = struct.unpack_from('<H', dl, p); p += 2
        asz = 8
        if ver >= 5:
            asz = dl[p]; p += 2
        hl = struct.unpack_from('<I' if off == 4 else '<Q', dl, p)[0]; p += off
        prog = p + hl
        min_inst = dl[p]; p += 1
        if ver >= 4: p += 1
        default_is_stmt = dl[p]; p += 1
        line_base = struct.unpack_from('<b', dl, p)[0]; p += 1
        line_range = dl[p]; p += 1
        opcode_base = dl[p]; p += 1
        std = list(dl[p:p + opcode_base - 1]); p += opcode_base - 1
        dirs = []; files = []
        def form(f, p):
            if f == 0x08: return cstr(dl, p)
            if f == 0x1f:
                o = struct.unpack_from('<I' if off == 4 else '<Q', dl, p)[0]; return cstr(lstr, o)[0], p + off
            if f == 0x0e:
                o = struct.unpack_from('<I' if off == 4 else '<Q', dl, p)[0]; return cstr(dstr, o)[0], p + off
            if f == 0x0f: return uleb(dl, p)
            if f == 0x0b: return dl[p], p + 1
            if f == 0x05: return struct.unpack_from('<H', dl, p)[0], p + 2
            if f == 0x06: return struct.unpack_from('<I', dl, p)[0], p + 4
            if f == 0x07: return struct.unpack_from('<Q', dl, p)[0], p + 8
            if f == 0x1e: return dl[p:p + 16], p + 16
            if f == 0x09:
                n, p = uleb(dl, p); return dl[p:p + n], p + n
            raise SystemExit('unit 0x%x: form 0x%x not handled' % (start, f))
        if ver >= 5:
            for table in (dirs, files):
                nfmt = dl[p]; p += 1
                fmt = []
                for _ in range(nfmt):
                    ct, p = uleb(dl, p); fm, p = uleb(dl, p); fmt.append((ct, fm))
                n, p = uleb(dl, p)
                for _ in range(n):
                    ent = {}
                    for ct, fm in fmt:
                        v, p = form(fm, p); ent[ct] = v
                    table.append(ent)
            names = [(dirs[e.get(2, 0)].get(1, '') if e.get(2, 0) < len(dirs) else '', e.get(1, '')) for e in files]
            first_index = 0
        else:
            d = ['']
            while dl[p] != 0:
                s, p = cstr(dl, p); d.append(s)
            p += 1
            names = [('', '')]
            while dl[p] != 0:
                s, p = cstr(dl, p); di, p = uleb(dl, p); _, p = uleb(dl, p); _, p = uleb(dl, p)
                names.append((d[di] if di < len(d) else '', s))
            p += 1
            first_index = 1
        yield dict(start=start, ver=ver, names=names, prog=prog, end=end, min_inst=min_inst, default_is_stmt=default_is_stmt,
                   line_base=line_base, line_range=line_range, opcode_base=opcode_base, std=std, asz=asz)
        p = end

def run(dl, u):
    """rows of one unit: list of sequences, each a list of (address, file, line, end_sequence)"""
    p = u['prog']; end = u['end']; ob = u['opcode_base']; lr = u['line_range']; lb = u['line_base']; mi = u['min_inst']
    seqs = []; cur = []
    addr = 0; file = 1; line = 1
    while p < end:
        op = dl[p]; p += 1
        if op >= ob:
            adj = op - ob
            addr += (adj // lr) * mi; line += lb + adj % lr
            cur.append((addr, file, line, False))
        elif op == 0:
            n, p = uleb(dl, p); sub = dl[p]
            if sub == 1:
                cur.append((addr, file, line, True)); seqs.append(cur); cur = []
                addr = 0; file = 1; line = 1
            elif sub == 2:
                addr = struct.unpack_from('<Q', dl, p + 1)[0]
            p += n
        elif op == 1: cur.append((addr, file, line, False))
        elif op == 2:
            v, p = uleb(dl, p); addr += v * mi
        elif op == 3:
            v, p = sleb(dl, p); line += v
        elif op == 4:
            file, p = uleb(dl, p)
        elif op == 5:
            _, p = uleb(dl, p)
        elif op in (6, 7, 10, 11): pass
        elif op == 8: addr += ((255 - ob) // lr) * mi
        elif op == 9:
            addr += struct.unpack_from('<H', dl, p)[0]; p += 2
        elif op == 12:
            _, p = uleb(dl, p)
        else:
            for _ in range(u['std'][op - 1]): _, p = uleb(dl, p)
    return seqs

def main():
    name, path = sys.argv[1].split('=', 1)
    want = sys.argv[2]; others = sys.argv[3:]
    e = Elf(path)
    dl = e.raw('.debug_line'); lstr = e.raw('.debug_line_str'); dstr = e.raw('.debug_str')
    print('== build %s: %s' % (name, path))
    print('.debug_line %d bytes, .debug_line_str %d bytes, .debug_str %d bytes (after zlib)' % (len(dl), len(lstr), len(dstr)))
    for pat in [want] + others + ['transpose_scores', 'store_transposed_rows']:
        b = pat.encode()
        print('   raw byte count of %-26r: .debug_line %d, .debug_line_str %d, .debug_str %d' % (pat, dl.count(b), lstr.count(b), dstr.count(b)))
    # strings of .debug_str that hold the function names
    for pat in (b'transpose_scores', b'store_transposed_rows'):
        seen = set(); p = 0
        while True:
            i = dstr.find(pat, p)
            if i < 0: break
            s = dstr.rfind(b'\0', 0, i) + 1; t = dstr.index(b'\0', i)
            seen.add(dstr[s:t].decode('latin-1')); p = t
        for s in sorted(seen): print('      .debug_str string: %s' % s[:200])
    syms = sorted((v, s, n) for v, s, t, b, sh, n in e.symbols() if t == 2 and s > 0 and sh != 0)
    starts = [s[0] for s in syms]
    def sym(a):
        i = bisect.bisect_right(starts, a) - 1
        if i >= 0 and syms[i][0] <= a < syms[i][0] + syms[i][1]: return syms[i]
        return (0, 0, '(no function symbol)')
    nunits = 0; vers = collections.Counter(); hit_units = []; other_counts = collections.Counter()
    for u in units(dl, lstr, dstr):
        nunits += 1; vers[u['ver']] += 1
        idx = [i for i, (d, n) in enumerate(u['names']) if want in n or want in d]
        for o in others:
            if any(o in n for d, n in u['names']): other_counts[o] += 1
        if idx: hit_units.append((u, idx))
    print('line table units: %d (DWARF versions: %s)' % (nunits, dict(vers)))
    for o in others: print('units whose file table holds %r: %d' % (o, other_counts[o]))
    print('units whose file table holds %r: %d' % (want, len(hit_units)))
    total_rows = 0
    for u, idx in hit_units:
        print('   unit at 0x%x, DWARF %d, %d file entries; primary file: %s' % (u['start'], u['ver'], len(u['names']), '/'.join(u['names'][0 if u['ver'] >= 5 else 1])))
        for i in idx: print('      file index %d: %s / %s' % (i, u['names'][i][0], u['names'][i][1]))
        seqs = run(dl, u)
        nrows = sum(len(s) for s in seqs)
        per = collections.defaultdict(lambda: [0, 0, set()])     # function -> rows, bytes, lines
        allper = collections.defaultdict(lambda: collections.Counter())
        for s in seqs:
            for k, (addr, f, line, es) in enumerate(s):
                if es: continue
                nxt = s[k + 1][0] if k + 1 < len(s) else addr
                fn = sym(addr)
                allper[fn][u['names'][f][1] if f < len(u['names']) else '?'] += nxt - addr
                if f in idx:
                    per[fn][0] += 1; per[fn][1] += nxt - addr; per[fn][2].add(line)
        rows = sum(v[0] for v in per.values()); total_rows += rows
        print('      rows of the unit: %d in %d sequences; rows that name the file: %d, covering %d code bytes' % (nrows, len(seqs), rows, sum(v[1] for v in per.values())))
        for fn in sorted(per):
            v = per[fn]
            print('      0x%x (%d bytes) %s' % (fn[0], fn[1], fn[2][:110]))
            print('          rows %d, bytes %d, lines of the header %d to %d (%d distinct)' % (v[0], v[1], min(v[2]), max(v[2]), len(v[2])))
            print('          all files of this function by code bytes: %s' % dict(allper[fn]))
        # functions of the unit that have no row of the file
        print('      functions with rows in this unit: %d' % len(allper))
        for fn in sorted(allper):
            if 'amx_attn_h128g4' in fn[2] and fn not in per:
                print('      (no row of the file) 0x%x (%d bytes) %s: %s' % (fn[0], fn[1], fn[2][:90], dict(allper[fn])))
    print('rows of the whole build that name %r: %d' % (want, total_rows))

main()
