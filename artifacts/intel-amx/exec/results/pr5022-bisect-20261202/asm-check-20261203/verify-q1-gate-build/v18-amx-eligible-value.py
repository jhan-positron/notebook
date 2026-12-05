#!/usr/bin/env python3
"""Verifier extra: the VALUE that the debug records give for the local variable 'amx_eligible' (the constexpr
variable in apply_page_range that holds the result of the gate eligible() = shape_ok() && query_scalar_ok).
Method (own reader, DWARF 4 records of the tron objects): find the name in the expanded .debug_str; find each
variable record that refers to it in the expanded .debug_info (4-byte string offset, followed by file byte, line
1537 as 2 bytes); the 4 bytes in front of the name are the offset of its location list in .debug_loc; decode that
list (pairs of addresses, 2-byte length, expression). An expression '3x 9f' means: constant x, known to the
compiler (DW_OP_lit<x>, DW_OP_stack_value). The address range is mapped to a function with my own function list."""
import bisect, struct, sys, zlib
def sections(path, want):
    d = open(path, "rb").read()
    e_shoff, = struct.unpack_from("<Q", d, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", d, 0x3A)
    secs = [struct.unpack_from("<IIQQQQIIQQ", d, e_shoff + i * e_shentsize) for i in range(e_shnum)]
    so = secs[e_shstrndx][4]; out = {}
    for s in secs:
        n = d[so + s[0]:d.index(b"\0", so + s[0])].decode()
        if n in want:
            raw = d[s[4]:s[4] + s[5]]
            out[n] = zlib.decompress(raw[24:]) if s[2] & 0x800 else raw
    return out
for arg in sys.argv[1:]:
    name, path, flist = arg.split("=")
    funcs = []
    for line in open(flist):
        a, sz, n = line.rstrip("\n").split(" ", 2); funcs.append((int(a, 16), int(sz), n))
    addrs = [f[0] for f in funcs]
    def owner(t):
        i = bisect.bisect_right(addrs, t) - 1
        return funcs[i] if i >= 0 and funcs[i][0] <= t < funcs[i][0] + max(funcs[i][1], 1) else None
    s = sections(path, (".debug_str", ".debug_info", ".debug_loc")); st, info, loc = s[".debug_str"], s[".debug_info"], s[".debug_loc"]
    k = st.find(b"\0amx_eligible\0") + 1
    pat = struct.pack("<I", k); pos = 0; hits = []
    while True:
        pos = info.find(pat, pos)
        if pos < 0: break
        hits.append(pos); pos += 1
    print("=== build %s: %d variable records named amx_eligible" % (name, len(hits)))
    for h in hits:
        line, = struct.unpack_from("<H", info, h + 5)
        lo, = struct.unpack_from("<I", info, h - 4)
        p = lo; base = 0; rows = []
        for _ in range(64):
            b, e = struct.unpack_from("<QQ", loc, p); p += 16
            if b == 0 and e == 0: break
            if b == 0xffffffffffffffff: base = e; continue
            ln, = struct.unpack_from("<H", loc, p); p += 2
            expr = loc[p:p + ln]; p += ln
            rows.append((base + b, base + e, expr.hex()))
        for b, e, x in rows:
            o = owner(b); fn = o[2] if o else "?"
            model = "Muse Glimmer" if "Muse_Glimmer" in fn else ("llama-3.1-8b" if "3llm" in fn or "llama" in fn else "other")
            layout = next((t for t in ("tp4_min512_tensor", "tp2_min1k_tensor", "7dtensorENS4_7btensor") if t in fn), "?")
            kind = "apply_page_range" if "16apply_page_rangeI" in fn and fn.startswith("_ZN4tron14self_attention") else "other function"
            val = {"309f": "0 (false)", "319f": "1 (true)"}.get(x, "expression " + x)
            print("   declared at line %d; code 0x%x to 0x%x (%s of %s, layout %s): value %s" % (line, b, e, kind, model, layout.replace("7dtensorENS4_7btensor", "dtensor"), val))
