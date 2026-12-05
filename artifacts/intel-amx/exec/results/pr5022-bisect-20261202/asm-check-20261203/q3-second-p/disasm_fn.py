#!/usr/bin/env python3
"""Q3 of the asm check of 2026-12-03: disassemble one address range of a build and show the thread-local accesses.

Words: build = one compiled rinzler. Thread pointer = the address in the fs segment register (x86-64). A
thread-local variable of the main program lies at a constant negative offset from the thread pointer.

The script runs objdump on ONE address range (never on a whole build), as kernel-pair.py of the record does
(objdump -d --no-show-raw-insn -M intel --start-address --stop-address). It writes the whole listing to
<out>/<label>.asm and prints:
  1. every instruction that reads the fs segment register, with the 3 instructions after it
  2. every instruction with a constant displacement of -0x1000 or lower on a register that holds the thread
     pointer (the address of a thread-local variable), and the same displacement as a decimal number
  3. every call and every jump that leaves the range
  4. counts: instructions, fs reads

Usage: disasm_fn.py <label> <rinzler path> <start address hex> <size hex> <out folder>
"""
import re
import subprocess
import sys

label, path, start, size, out = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16), sys.argv[5]
cmd = ["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=0x%x" % start,
       "--stop-address=0x%x" % (start + size), path]
text = subprocess.run(cmd, capture_output=True, text=True).stdout
with open("%s/%s.asm" % (out, label), "w") as f:
    f.write("# command: %s\n" % " ".join(cmd))
    f.write(text)
rows = []
for line in text.splitlines():
    m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
    if m:
        rows.append((int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2).strip())))
print("=== %s: range 0x%x to 0x%x (%d bytes), %d instructions" % (label, start, start + size, size, len(rows)))
print("command: %s" % " ".join(cmd))
fs = [i for i, (_, t) in enumerate(rows) if "fs:" in t]
print("instructions that read the fs segment register: %d" % len(fs))
shown = set()
for i in fs:
    for j in range(i, min(i + 4, len(rows))):
        if j not in shown:
            shown.add(j)
            print("   +0x%03x  %x:  %s" % (rows[j][0] - start, rows[j][0], rows[j][1]))
    print("   ...")
print("instructions with a displacement of -0x1000 or lower (candidates for a thread-pointer offset):")
seen = {}
for a, t in rows:
    for m in re.finditer(r"\[(\w+)((?:\+\w+\*\d)?)-0x([0-9a-f]+)\]", t):
        d = int(m.group(3), 16)
        if d >= 0x1000:
            seen.setdefault((m.group(1), d), []).append((a, t))
for (reg, d), hits in sorted(seen.items(), key=lambda kv: kv[1][0][0]):
    print("   base %s, displacement -0x%x = -%d bytes: %d instructions, first: +0x%03x  %s" % (
        reg, d, d, len(hits), hits[0][0] - start, hits[0][1]))
print("calls, and jumps that leave the range:")
n = 0
for a, t in rows:
    m = re.match(r"(call|j\w+) +([0-9a-f]+)", t)
    if m and (m.group(1) == "call" or not (start <= int(m.group(2), 16) < start + size)):
        n += 1
        print("   +0x%03x  %s" % (a - start, t[:220]))
if n == 0:
    print("   none")
