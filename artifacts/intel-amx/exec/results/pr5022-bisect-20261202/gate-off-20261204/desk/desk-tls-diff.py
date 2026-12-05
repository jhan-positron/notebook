#!/usr/bin/env python3
"""gate-off-20261204, desk read: are the functions that differ between two builds different only in the offset of a
thread-local variable?

Words: build = one compiled rinzler (the tron server). Thread-local block = the per-thread variables of a build.
An instruction reaches a thread-local variable with a constant offset from the end of the block (operand
"fs:0x..." or a negative constant on a register). When one build has a 2,048-byte buffer more in the block, every
variable that lies in front of the buffer is 2,048 bytes farther from the end of the block. So its constant differs
by 2,048 between the two builds. The variables behind the buffer keep their constant.

Input: the two result files of "desk-disasm.py read". The script takes every matched function whose "masked"
fingerprint differs and whose size and instruction count are equal. It reads the listing of these functions again
(one objdump run per build over the section .text) and compares them line by line. A function passes when every
differing line pair is equal apart from hexadecimal constants, and every differing constant pair differs by
exactly <shift> bytes (modulo 2^64).

Usage: python3 -B desk-tls-diff.py <first json> <second json> <shift in bytes> [--show 20]
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
HEX = re.compile(r"0x[0-9a-f]+")


def disasm_module():
    spec = importlib.util.spec_from_file_location("desk_disasm", os.path.join(HERE, "desk-disasm.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def listings(dd, path, ranges):
    """{start: [masked lines]} for the given {start: end}."""
    starts = sorted(ranges)
    res = {s: [] for s in starts}
    idx, n = 0, len(starts)
    proc = subprocess.Popen(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "-j", ".text", path],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1 << 20)
    for line in proc.stdout:
        if not line.startswith(" "):
            continue
        colon = line.find(":")
        try:
            addr = int(line[:colon], 16)
        except ValueError:
            continue
        while idx < n and addr >= ranges[starts[idx]]:
            idx += 1
        if idx >= n:
            continue
        if addr < starts[idx]:
            continue
        text = dd.SPACES.sub(" ", line[colon + 1:].strip())
        if not text:
            continue
        if text.endswith(">"):
            text = dd.TARGET.sub(r"\1 <T>", text)
        if "[rip" in text:
            text = dd.RIP.sub("[rip+D]", text)
        res[starts[idx]].append(text)
    proc.wait()
    return res


def main():
    a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
    shift = int(sys.argv[3])
    show = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 20
    dd = disasm_module()
    A, B = a["functions"], b["functions"]
    pairs, other = [], 0
    for k in A:
        if k in B and len(A[k]) == len(B[k]):
            for x, y in zip(A[k], B[k]):
                if x[4] != y[4]:
                    if x[1] == y[1] and x[2] == y[2]:
                        pairs.append((x, y, k))
                    else:
                        other += 1
    print("=== build %s against build %s: functions with another listing ===" % (a["letter"], b["letter"]))
    print("matched functions with another listing (targets cut): %d with the same size and instruction count, %d with another size or count" % (len(pairs), other))
    ra = {x[0]: x[0] + x[1] for x, y, k in pairs}
    rb = {y[0]: y[0] + y[1] for x, y, k in pairs}
    print("distinct start addresses: %d in build %s, %d in build %s (several names can share one address)" % (len(ra), a["letter"], len(rb), b["letter"]))
    la = listings(dd, a["path"], ra)
    lb = listings(dd, b["path"], rb)
    ok, bad, lines_diff, consts = 0, [], 0, {}
    seen = set()
    for x, y, k in pairs:
        if (x[0], y[0]) in seen:
            continue
        seen.add((x[0], y[0]))
        p, q = la[x[0]], lb[y[0]]
        good = len(p) == len(q)
        why = "" if good else "another line count (%d and %d)" % (len(p), len(q))
        if good:
            for s, t in zip(p, q):
                if s == t:
                    continue
                lines_diff += 1
                if HEX.sub("N", s) != HEX.sub("N", t):
                    good, why = False, "%s | %s" % (s, t)
                    break
                for u, v in zip(HEX.findall(s), HEX.findall(t)):
                    if u != v:
                        d = (int(v, 16) - int(u, 16)) % (1 << 64)
                        if d not in (shift, (1 << 64) - shift):
                            good, why = False, "%s | %s" % (s, t)
                            break
                        form = "fs:" if "fs:" in s else "register plus constant"
                        consts[form] = consts.get(form, 0) + 1
                if not good:
                    break
        if good:
            ok += 1
        else:
            bad.append((x, y, k, why))
    print("function pairs compared line by line (one per pair of addresses): %d" % len(seen))
    print("   every differing line differs only in a constant that is %d bytes apart: %d functions" % (shift, ok))
    print("   differing lines in these functions: %d; differing constants by form: %s" % (lines_diff, consts))
    print("   functions that do not fit this pattern: %d" % len(bad))
    for x, y, k, why in bad[:show]:
        print("      0x%x in %s, 0x%x in %s, %d bytes: %s ... %s" % (x[0], a["letter"], y[0], b["letter"], x[1], k[:100], k[-50:]))
        print("         first line pair that does not fit: %s" % why)


if __name__ == "__main__":
    main()
