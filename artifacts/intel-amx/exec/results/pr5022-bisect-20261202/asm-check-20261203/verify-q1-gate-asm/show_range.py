#!/usr/bin/env python3
"""Print the instructions of a stored listing between two addresses. Usage: show_range.py <listing> <from> <to>"""
import re, sys
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
for line in open(sys.argv[1]):
    m = re.match(r"\s*([0-9a-f]+):\t(.*)$", line)
    if m and lo <= int(m.group(1), 16) <= hi:
        t = re.sub(r"<_ZN4tron14self_attention[^>]*>", "<attn>", line.rstrip())
        t = re.sub(r"<_ZN4tron15amx_attn_h128g4(\d+)([a-z_0-9]*?)(I[^>]*|Ev)>", lambda k: "<NS::%s>" % k.group(2), t)
        print(t[:118])
