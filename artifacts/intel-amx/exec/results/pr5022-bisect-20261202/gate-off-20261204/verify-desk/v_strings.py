#!/usr/bin/env python3
"""Byte search of whole build files for the names of the three 16-head kernel instantiations, and the same search
in the debug string sections after they are unpacked (they are stored compressed). Own tool of the verify step."""
import sys, os, re, zlib, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis, vsyms
PATS = [b"18pack_q_group_128x4ILm16E", b"17qk_rowmajor_128x4ILm16E", b"21weights_times_v_128x4ILm16E",
        b"18pack_q_group_128x4ILm4E", b"17qk_rowmajor_128x4ILm4E", b"21weights_times_v_128x4ILm4E",
        b"pack_q_group_128x4<16", b"weights_times_v_128x4<16", b"shape_ok", b"group_heads_ok", b"amx_attn_h128g48eligible"]
for tag in sys.argv[1:]:
    data = open(vdis.path(tag), "rb").read()
    print(f"build {tag}: file of {len(data)} bytes")
    print("   whole file, bytes as stored: " + ", ".join(f"{p.decode()}: {data.count(p)}" for p in PATS))
    for line in open(f"{vsyms.SC}/sec-{tag}.txt"):
        m = re.match(r"^\s*\[\s*\d+\]\s+(\.debug_str|\.debug_line_str|\.strtab|\.dynstr)\s+\S+\s+[0-9a-f]{16}\s+([0-9a-f]+)\s+([0-9a-f]+)\s+\S+\s+(\S*)", line)
        if not m: continue
        name, off, size, flags = m.group(1), int(m.group(2), 16), int(m.group(3), 16), m.group(4)
        raw = data[off:off + size]
        how = "stored plain"
        if "C" in flags:
            ch_type, _, ch_size, _ = struct.unpack("<IIQQ", raw[:24])
            if ch_type == 1:
                raw = zlib.decompress(raw[24:]); how = f"unpacked with zlib to {len(raw)} bytes (header says {ch_size})"
            else:
                how = f"compression type {ch_type}: NOT unpacked"; raw = b""
        print(f"   section {name} ({size} bytes in the file, {how}): " + ", ".join(f"{p.decode()}: {raw.count(p)}" for p in PATS))
