#!/usr/bin/env python3
"""q1-gate-asm step 7: does the debug information of a build name the gate functions?

Reads the section .debug_str (the table of all names that the debug entries use) straight from the ELF file,
decompresses it (SHF_COMPRESSED, zlib), and looks for
  - gate functions: entries that are exactly group_heads_ok / shape_ok / eligible, start with "eligible<", or are the
    Itanium linkage names of the three functions
  - controls: helpers of the same source that ARE inlined into run-time code (is_dense_amx_page, apply_dense_amx_page,
    apply_page_tok, packed_amx_query) and functions with a symbol (available, detect_and_request, begin_region)
A function that the compiler inlined into run-time code has a debug entry (abstract DW_TAG_subprogram, the origin of
its DW_TAG_inlined_subroutine entries), so its name is in .debug_str. A function that no run-time code uses has none.
Only counts and the matching entries are printed (the table has tens of MB).

Usage: s7-debug-str.py NAME=<build> [...]
"""
import struct, sys, zlib, re

def section(path, want):
    f = open(path, "rb")
    eh = f.read(64)
    shoff, = struct.unpack_from("<Q", eh, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", eh, 0x3A)
    f.seek(shoff); sh = f.read(shentsize * shnum)
    def hdr(i):
        return struct.unpack_from("<IIQQQQIIQQ", sh, i * shentsize)
    _, _, _, _, stroff, strsize, _, _, _, _ = hdr(shstrndx)
    f.seek(stroff); names = f.read(strsize)
    for i in range(shnum):
        name, typ, flags, addr, off, size, link, info, align, entsize = hdr(i)
        n = names[name:names.index(b"\0", name)].decode()
        if n == want:
            f.seek(off); data = f.read(size)
            if flags & 0x800:          # SHF_COMPRESSED: Elf64_Chdr = type (4), reserved (4), size (8), alignment (8)
                ctype, _, usize, _ = struct.unpack_from("<IIQQ", data, 0)
                if ctype != 1:
                    raise SystemExit("%s: compression type %d, not zlib" % (want, ctype))
                data = zlib.decompress(data[24:])
                assert len(data) == usize
            return data, flags
    raise SystemExit("no section " + want)

EXACT = [b"group_heads_ok", b"shape_ok", b"eligible",
         b"_ZN4tron15amx_attn_h128g414group_heads_okEm", b"_ZN4tron15amx_attn_h128g48shape_okEmm"]
PREFIX = [b"eligible<", b"_ZN4tron15amx_attn_h128g48eligibleI", b"_ZN4tron15amx_attn_h128g414group_heads_okE",
          b"_ZN4tron15amx_attn_h128g48shape_okE"]
CONTROL_EXACT = [b"is_dense_amx_page", b"available", b"detect_and_request", b"begin_region", b"end_region",
                 b"amx_attn_h128g4", b"query_scalar_ok", b"amx_eligible", b"amx_on", b"amx_q_packed", b"amx_o",
                 b"GROUP_HEADS_4", b"GROUP_HEADS_16", b"HEAD_SIZE_128"]
CONTROL_PREFIX = [b"apply_dense_amx_page<", b"apply_page_tok<", b"packed_amx_query<", b"apply_page_range<",
                  b"pack_q_group_128x4", b"qk_rowmajor_128x4", b"weights_times_v_128x4", b"query_scalar_ok<"]

for item in sys.argv[1:]:
    name, _, path = item.partition("=")
    data, flags = section(path, ".debug_str")
    entries = data.split(b"\0")
    print("=== build %s: .debug_str has %d bytes after decompression, %d entries (section flags 0x%x)" % (name, len(data), len(entries), flags))
    count = {}
    for e in entries:
        count[e] = count.get(e, 0) + 1
    print("gate functions:")
    for x in EXACT:
        print("   entry exactly %-50s : %d" % (x.decode(), count.get(x, 0)))
    for x in PREFIX:
        hits = [e for e in count if e.startswith(x)]
        print("   entries that start with %-41s : %d %s" % (x.decode(), len(hits), [h.decode()[:120] for h in hits[:4]]))
    sub = [e for e in count if b"group_heads_ok" in e]
    print("   entries that hold 'group_heads_ok' anywhere: %d" % len(sub))
    for e in sorted(sub):
        print("      %s" % e.decode()[:230])
    sub = [e for e in count if b"shape_ok" in e]
    print("   entries that hold 'shape_ok' anywhere: %d %s" % (len(sub), [e.decode()[:120] for e in sub[:6]]))
    print("controls (names that must be present):")
    for x in CONTROL_EXACT:
        print("   entry exactly %-50s : %d" % (x.decode(), count.get(x, 0)))
    for x in CONTROL_PREFIX:
        hits = [e for e in count if e.startswith(x)]
        print("   entries that start with %-41s : %d %s" % (x.decode(), len(hits), [h.decode()[:100] for h in hits[:2]]))
    # a tail-merged table could hide a short name inside a longer entry: count raw byte matches with a NUL in front
    for x in (b"group_heads_ok", b"shape_ok", b"eligible"):
        print("   raw matches of '%s' followed by NUL (any position of an entry): %d" % (x.decode(), len(re.findall(re.escape(x) + b"\0", data))))
