#!/usr/bin/env python3
"""Step 4 of the Q2 check: which compiled functions of a build hold code of the header amx_attn_transpose.hpp?

Method. The debug line table of a build says, for every code address, the source file and the line that the
instruction came from (also for code that the compiler inlined into another function). The script
  1. takes the symbols of the namespace tron::amx_attn_h128g4 from "nm --print-size --defined-only" (the AMX kernels),
  2. reads "readelf --debug-dump=decodedline" of the build (one pass over the whole table),
  3. for every code address in the build whose row names amx_attn_transpose.hpp: finds the function that holds it,
  4. for every AMX kernel function: counts the code bytes per source file (a row covers the bytes up to the next row
     of the same function) and prints the range of the source lines per file.
Read only. One build per call.

Usage: s4_line_rows.py <name> <rinzler build>
"""
import bisect, collections, re, subprocess, sys

name, path = sys.argv[1], sys.argv[2]
nm = subprocess.run(["nm", "--print-size", "--defined-only", path], capture_output=True, text=True).stdout
syms = []
for line in nm.splitlines():
    p = line.split()
    if len(p) == 4 and p[2] in "TtWw":
        syms.append((int(p[0], 16), int(p[1], 16), p[3]))
syms.sort()
starts = [s[0] for s in syms]

def short(sym):
    m = re.match(r"_ZN4tron15amx_attn_h128g4\d+([a-z_0-9]+?)ILm(\d+)EQ", sym)
    if m:
        return "%s<%s>" % (m.group(1), m.group(2))
    m = re.match(r"_ZN4tron15amx_attn_h128g4\d+([a-z_0-9]+?)E", sym)
    if m:
        return m.group(1)
    return sym if len(sym) < 90 else sym[:90] + "..."

def owner(addr):
    k = bisect.bisect_right(starts, addr) - 1
    if k >= 0 and syms[k][0] <= addr < syms[k][0] + max(syms[k][1], 1):
        return syms[k]
    return None

# functions only: a thread-local variable (symbol that starts with _ZZ, address below the code) is no function
amx = [s for s in syms if "amx_attn_h128g4" in s[2] and not s[2].startswith("_ZZ")]
lo, hi = min(s[0] for s in amx), max(s[0] + s[1] for s in amx)
rows = []          # (address, file, line) inside the AMX kernel range
header_rows = []   # every row of the build that names the header
proc = subprocess.Popen(["readelf", "--debug-dump=decodedline", path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
total = 0
for line in proc.stdout:
    p = line.split()
    if len(p) < 3 or not p[2].startswith("0x"):
        continue
    total += 1
    try:
        addr = int(p[2], 16)
    except ValueError:
        continue
    ln = int(p[1]) if p[1].isdigit() else -1
    if "amx_attn_transpose" in p[0]:
        header_rows.append((addr, p[0], ln))
    if lo <= addr < hi:
        rows.append((addr, p[0], ln))
proc.wait()
rows.sort()
print("build %s: %s" % (name, path))
print("rows of the debug line table: %d; rows inside the AMX kernel range 0x%x-0x%x: %d" % (total, lo, hi, len(rows)))
print("rows of the whole build that name amx_attn_transpose.hpp: %d" % len(header_rows))
per = collections.Counter()
for addr, f, ln in header_rows:
    o = owner(addr)
    per[short(o[2]) if o else "no function symbol"] += 1
for k, v in sorted(per.items()):
    print("    %-34s %d rows" % (k, v))
if header_rows:
    print("    address range of these rows: 0x%x to 0x%x; source lines %d to %d" % (
        min(r[0] for r in header_rows), max(r[0] for r in header_rows), min(r[2] for r in header_rows if r[2] > 0), max(r[2] for r in header_rows)))
print()
print("%-28s %-10s %6s  code bytes per source file (source lines)" % ("function", "address", "bytes"))
for a, size, sym in amx:
    if size < 16 and "available" in sym or sym.startswith("_ZZ") or "guard" in sym or "2ok" in sym:
        continue
    inside = [r for r in rows if a <= r[0] < a + size]
    # bytes per file: a row covers the bytes up to the next different address
    addrs = sorted(set(r[0] for r in inside))
    byfile, lines = collections.Counter(), collections.defaultdict(set)
    last = {}
    for r in inside:           # several rows at one address: the last one stands for the instruction
        last[r[0]] = r
        if r[2] > 0:
            lines[r[1]].add(r[2])
    for k, ad in enumerate(addrs):
        end = addrs[k + 1] if k + 1 < len(addrs) else a + size
        byfile[last[ad][1]] += end - ad
    if addrs and addrs[0] > a:
        byfile["(before the first row)"] += addrs[0] - a
    parts = []
    for f, n in byfile.most_common():
        ls = sorted(lines.get(f, []))
        parts.append("%s: %d bytes%s" % (f.rsplit("/", 1)[-1], n, " (lines %d-%d)" % (ls[0], ls[-1]) if ls else ""))
    print("%-28s 0x%-8x %6d  %s" % (short(sym), a, size, "; ".join(parts)))
