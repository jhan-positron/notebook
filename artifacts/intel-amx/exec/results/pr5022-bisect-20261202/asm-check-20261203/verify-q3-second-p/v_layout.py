#!/usr/bin/env python3
"""Verifier: where do the AMX functions and the P buffers sit in a linked build?
 - all function symbols with amx_attn_h128g4 in the name, sorted by address, with the gap to the next one
 - for a LOCAL TLS symbol P: the STT_FILE symbol that precedes it in .symtab (the source file of the object)
 - the TLS symbols just before and after the P buffers (neighbours in the block)
 - the attention function of Muse Glimmer (tp4_min512_tensor copy), found as kernel-pair.py of the record finds it
usage: v_layout.py TAG=path ..."""
import mmap, struct, sys
for arg in sys.argv[1:]:
    tag, path = arg.split("=", 1)
    fh = open(path, "rb"); mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    e_shoff, = struct.unpack_from("<Q", mm, 40)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", mm, 58)
    sh = [struct.unpack_from("<IIQQQQIIQQ", mm, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    def sname(i):
        b = sh[e_shstrndx][4] + sh[i][0]; return mm[b:mm.find(b"\0", b)].decode()
    names = [sname(i) for i in range(e_shnum)]
    st = sh[names.index(".symtab")]; strbase = sh[st[6]][4]
    def nm(off):
        b = strbase + off; return mm[b:mm.find(b"\0", b)].decode("utf-8", "replace")
    funcs, tls, cur_file, attn = [], [], None, []
    for i in range(st[5] // 24):
        n, info, other, shndx, value, size = struct.unpack_from("<IBBHQQ", mm, st[4] + i * 24)
        typ, bind = info & 15, info >> 4
        if typ == 4:
            cur_file = nm(n)
        elif typ == 2 and shndx:
            s = nm(n)
            if "amx_attn_h128g4" in s[:40]:
                funcs.append((value, size, bind, s, cur_file if bind == 0 else None))
            if "16apply_page_rangeI" in s and "Muse_Glimmer" in s and "tp4_min512_tensor" in s:
                tail = s[s.index("16apply_page_rangeI"):]
                if not ("for_each_range_run" in s or "perfetto" in s or "ENKUl" in tail or "clE" in tail):
                    attn.append((value, size))
        elif typ == 6:
            tls.append((value, size, bind, nm(n), cur_file if bind == 0 else None))
    print("=== build %s" % tag)
    funcs.sort()
    for k, (v, sz, b, s, f) in enumerate(funcs):
        gap = funcs[k + 1][0] - (v + sz) if k + 1 < len(funcs) else None
        print("  fn 0x%x  %5d bytes  %s  gap to next %s  %s%s" % (v, sz, ["LOCAL", "GLOBAL", "WEAK"][b], gap, s[:95],
              ("  [file symbol: %s]" % f) if f else ""))
    tls.sort()
    for k, t in enumerate(tls):
        s = t[3]
        if s.endswith("E1P") or "P_second" in s or "pv_weights_one_buffer" in s:
            for j in (k - 1, k, k + 1):
                if 0 <= j < len(tls):
                    v, sz, b, s2, f = tls[j]
                    print("  tls offset %5d size %5d %s %s%s" % (v, sz, ["LOCAL", "GLOBAL", "WEAK"][b], s2[:110],
                          ("  [file symbol: %s]" % f) if f else ""))
            print("  --")
    print("  attention function of Muse Glimmer (tp4_min512_tensor): %s" % ", ".join("0x%x, %d bytes" % a for a in attn))
