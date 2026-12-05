#!/usr/bin/env python3
"""Byte compare of the constant data section .rodata of two builds. Own tool. Usage: v_rodata.py A-B ..."""
import sys, os, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis, vsyms
def sec(tag, name):
    for line in open(f"{vsyms.SC}/sec-{tag}.txt"):
        m = re.match(r"^\s*\[\s*\d+\]\s+(\S+)\s+\S+\s+([0-9a-f]{16})\s+([0-9a-f]+)\s+([0-9a-f]+)", line)
        if m and m.group(1) == name:
            return int(m.group(2), 16), int(m.group(3), 16), int(m.group(4), 16)
for pair in sys.argv[1:]:
    a, b = pair.split("-")
    aa, ao, asz = sec(a, ".rodata"); ba, bo, bsz = sec(b, ".rodata")
    x = np.fromfile(vdis.path(a), dtype=np.uint8, count=asz, offset=ao); y = np.fromfile(vdis.path(b), dtype=np.uint8, count=bsz, offset=bo)
    if asz != bsz:
        print(f".rodata of {a}: {asz} bytes, of {b}: {bsz} bytes: other size, no byte compare"); continue
    d = x != y
    n = int(d.sum())
    runs = int(np.count_nonzero(d[1:] & ~d[:-1]) + int(d[0]))
    first = int(np.argmax(d)) if n else -1
    print(f".rodata of {a} and {b}: {asz} bytes each (address 0x{aa:x} and 0x{ba:x}); differing bytes {n} ({100.0*n/asz:.1f} %); runs of differing bytes {runs}; first differing byte at offset {first}; last at {int(len(d)-1-np.argmax(d[::-1])) if n else -1}")
