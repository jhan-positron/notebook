#!/usr/bin/env python3
"""Are two compiled functions the same instructions? Jump/call targets and rip-relative displacements are masked
(they depend on where the function lies in the file). Everything else, stack offsets included, must be equal.
Usage: samecode.py <elfA> <startA-hex> <size-hex> <elfB> <startB-hex>"""
import re, subprocess, sys, hashlib
def lst(elf, start, size):
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), elf], capture_output=True, text=True).stdout
    r = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if m:
            t = re.sub(r"\s+", " ", m.group(2).strip())
            t = re.sub(r"^(j\w+|call) +[0-9a-f]+ <.*>$", r"\1 <target>", t)
            t = re.sub(r"\[rip\+0x[0-9a-f]+\].*", "[rip+D]", t)
            t = re.sub(r"(nop|cs nop|data16 .*nop)\b.*", "nop", t)
            r.append((int(m.group(1), 16) - start, t))
    return r
a = lst(sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16))
b = lst(sys.argv[4], int(sys.argv[5], 16), int(sys.argv[3], 16))
same = a == b
h = lambda L: hashlib.sha256("\n".join("%x %s" % x for x in L).encode()).hexdigest()[:16]
print("A: %d instructions (hash %s); B: %d instructions (hash %s); equal at every offset: %s" % (len(a), h(a), len(b), h(b), same))
if not same:
    for x, y in zip(a, b):
        if x != y:
            print("first difference: A +0x%x %s | B +0x%x %s" % (x[0], x[1], y[0], y[1])); break
