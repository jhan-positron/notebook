#!/usr/bin/env python3
"""amd-regress-20261127: give function names to code addresses of a nightly rinzler file, which has no names.

Words: rinzler = the production server of tron (the inference program under test). The nightly package ships it
without function names. Our own build of the same commit keeps the names and holds the same machine code for the
functions of the models that it was built with.

Method: for an address of the nightly file, take the machine code bytes around it and search these bytes in the
.text section (the machine code) of our own build. A match that occurs exactly once gives the address in our build,
and the symbol table of our build gives the function name. Several windows around the address are tried, because
bytes that depend on the position of the code (calls, addresses of data) differ between the two files.

Usage: symbolize-by-bytes.py NIGHTLY_FILE OWN_FILE ADDRESS_HEX...
   or: symbolize-by-bytes.py NIGHTLY_FILE OWN_FILE --json PERF_LINES.json   (the "top_lines" of perf-lines.py)
Output per address: the function name with the offset in the function, or "not found".
"""
import bisect
import json
import struct
import subprocess
import sys


def text_section(path):
    with open(path, "rb") as f:
        data = f.read()
    shoff, = struct.unpack_from("<Q", data, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 0x3A)
    heads = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize) for i in range(shnum)]
    names = data[heads[shstrndx][4]:heads[shstrndx][4] + heads[shstrndx][5]]
    for h in heads:
        if names[h[0]:names.index(b"\0", h[0])] == b".text":
            return h[3], data[h[4]:h[4] + h[5]]
    raise SystemExit("no .text section in " + path)


def symbols(path):
    out = subprocess.run(["nm", "-n", "-S", "-C", "--defined-only", path], capture_output=True, text=True).stdout
    syms = []
    for line in out.splitlines():
        parts = line.split(" ", 3)
        if len(parts) == 4 and parts[2] in "tTwW":
            try:
                syms.append((int(parts[0], 16), int(parts[1], 16), parts[3]))
            except ValueError:
                pass
    syms.sort()
    return syms


def lookup(syms, starts, addr):
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0 and syms[i][0] <= addr < syms[i][0] + max(syms[i][1], 1):
        return syms[i]
    return None


def find(nb, nt, ob, ot, addr):
    """Address in our build that holds the same code as addr of the nightly file, or None."""
    off = addr - nb
    several = None
    for before, after in ((16, 32), (0, 40), (40, 0), (8, 24), (24, 8), (0, 24), (24, 0), (64, 0), (0, 64), (96, -32), (-32, 96)):
        lo, hi = off - before, off + after
        if lo < 0 or hi > len(nt) or hi - lo < 20:
            continue
        window = nt[lo:hi]
        pos = ot.find(window)
        if pos >= 0 and ot.find(window, pos + 1) < 0:
            return ob + pos + before
        if pos >= 0 and hi - lo >= 40 and several is None:
            # The code exists more than once in our build (one copy per model shape). Keep the places.
            several = []
            while pos >= 0 and len(several) < 6:
                several.append(ob + pos + before)
                pos = ot.find(window, pos + 1)
    return several


def short(name, n=110):
    return name if len(name) <= n else name[:n - 30] + " ... " + name[-25:]


def main():
    nightly, own = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    if rest and rest[0] == "--json":
        d = json.load(open(rest[1]))
        addrs = [(t["line"] + 32, t) for t in d["top_lines"]]   # the middle of the cache line
        total = d["cycles"]
    else:
        addrs = [(int(a, 16), None) for a in rest]
        total = None
    nb, nt = text_section(nightly)
    ob, ot = text_section(own)
    syms = symbols(own)
    starts = [s[0] for s in syms]
    for addr, t in addrs:
        hit, copies = None, None
        for delta in (0, -16, 16, -32, 31):   # several places inside the cache line
            got = find(nb, nt, ob, ot, addr + delta)
            if isinstance(got, int):
                hit = got - delta
                break
            if got and copies is None:
                copies = [g - delta for g in got]
        share = " %5.2f %% of the cycles" % (100.0 * t["cycles"] / total) if t and total else ""
        if hit is None and copies:
            names = []
            for c in copies:
                s = lookup(syms, starts, c)
                names.append(short("%s + 0x%x (function of %d bytes)" % (s[2], c - s[0], s[1]), 150) if s else "no symbol")
            print("0x%x%s: the code occurs %d times or more in our build; first copies:" % (addr, share, len(copies)))
            for n in sorted(set(names))[:3]:
                print("      " + n)
            continue
        if hit is None:
            print("0x%x%s: not found in our build" % (addr, share))
            continue
        s = lookup(syms, starts, hit)
        print("0x%x%s: our build 0x%x = %s" % (addr, share, hit, short("%s + 0x%x (function of %d bytes)" % (s[2], hit - s[0], s[1])) if s else "no symbol"))


if __name__ == "__main__":
    main()
