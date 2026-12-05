#!/usr/bin/env python3
"""amd-regress-20261127: look for one compiled function of our runtron build inside a packaged rinzler executable.

Words: tron = the inference program under test. runtron = its command-line tool (our builds keep the function
names). rinzler = its production server (the nightly package ships it without function names). ELF = the file
format of Linux executables, .text = its section with the machine code.

Method: objdump lists the instructions of the function in our build with their bytes. An instruction whose bytes
depend on where the code sits is left out: a call, a jump to a place outside the function, and an instruction that
addresses data relative to the instruction pointer. The bytes between such instructions form runs. Every run of
MINRUN bytes or more is searched in the .text section of the target file. Every occurrence of a run gives a
candidate start address of the function in the target (its place minus its offset inside the function).
A place is a copy of the function when every run votes for it.

Output per function: the number of runs that are absent from the target, and the places that hold every run, with
their address modulo 64 (64 bytes = one cache line). It reads only.

Usage: python3 -I -B find-function.py <our runtron> <address hex> <size hex> <target file> [label]
"""
import re
import struct
import subprocess
import sys
from collections import Counter

MINRUN = 24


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


def instructions(runtron, start, size):
    out = subprocess.run(["objdump", "-d", "-M", "intel", "--insn-width=16", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), runtron], capture_output=True, text=True).stdout
    ins = []
    for line in out.splitlines():
        m = re.match(r"^\s+([0-9a-f]+):\t((?:[0-9a-f]{2} )+)\s*\t?(.*)$", line)
        if m:
            ins.append((int(m.group(1), 16), bytes.fromhex(m.group(2).replace(" ", "")), m.group(3).strip()))
    return ins


def main():
    runtron, start, size, target = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16), sys.argv[4]
    label = sys.argv[5] if len(sys.argv) > 5 else ""
    ins = instructions(runtron, start, size)
    runs, cur, cur_off = [], b"", None
    for addr, raw, text in ins:
        dep = "rip" in text or text.startswith("call")
        m = re.match(r"^j[a-z]+\s+([0-9a-f]+)\b", text)
        if m and not (start <= int(m.group(1), 16) < start + size):
            dep = True
        if dep:
            if len(cur) >= MINRUN:
                runs.append((cur_off, cur))
            cur, cur_off = b"", None
        else:
            if cur_off is None:
                cur_off = addr - start
            cur += raw
    if len(cur) >= MINRUN:
        runs.append((cur_off, cur))
    base, text = text_section(target)
    # A packaged server holds the same code several times (one copy per model shape), so most runs occur more than
    # once. Every occurrence of every run votes for one start address. A copy of the whole function gets one vote
    # from every run.
    votes, absent = Counter(), 0
    for off, raw in runs:
        pos, hits = text.find(raw), 0
        while pos >= 0 and hits < 4096:
            votes[base + pos - off] += 1
            hits += 1
            pos = text.find(raw, pos + 1)
        absent += hits == 0
    print("%s: function of %d bytes and %d instructions; %d runs of %d bytes or more (%d bytes, %.0f %% of the function)" % (
        label, size, len(ins), len(runs), MINRUN, sum(len(r) for _, r in runs), 100.0 * sum(len(r) for _, r in runs) / size))
    print("   runs that are absent from the target: %d of %d (our build has the function at 0x%x, modulo 64 = %d)" % (
        absent, len(runs), start, start % 64))
    full = sorted(a for a, n in votes.items() if n == len(runs))
    most = votes.most_common(1)[0] if votes else (0, 0)
    if full:
        print("   %d places in the target hold every run in the right order: %s" % (
            len(full), ", ".join("0x%x (modulo 64 = %d)" % (a, a % 64) for a in full[:12])))
    else:
        print("   NOT FOUND as a whole: the best place holds %d of %d runs" % (most[1], len(runs)))


main()
