#!/usr/bin/env python3
"""gate-off-20261204, desk read: where do the rip-relative operands of the attention function of Muse Glimmer point?

Words: build = one compiled rinzler (the tron server). Attention function = the compiled function apply_page_range
of the Muse Glimmer shape (cell G of kernel-pair.py). rip-relative operand = an address that an instruction gives
as a distance from itself. Such an operand reaches a constant or a global variable of the build.

For two builds with the same instructions in the attention function, the script pairs the instructions line by
line. For every instruction with a rip-relative operand it takes the target address that objdump prints behind
"#". It prints the section of each target, and how far the targets moved between the two builds (count per
distance, with the distance modulo 64 bytes and modulo 4,096 bytes).

Usage: python3 -B desk-rip-targets.py FIRST=<rinzler> SECOND=<rinzler>
"""
import collections
import importlib.util
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REC, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def sections(path):
    out = subprocess.run(["size", "-A", path], capture_output=True, text=True, check=True).stdout
    res = []
    for line in out.splitlines():
        f = line.split()
        if len(f) == 3 and f[0].startswith(".") and f[1].isdigit() and int(f[2]):
            res.append((int(f[2]), int(f[2]) + int(f[1]), f[0]))
    return res


def targets(kp, path):
    start, size, _ = kp.kernel_symbol(path, "G")
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), path], capture_output=True, text=True).stdout
    secs = sections(path)
    res = []
    n = 0
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if not m:
            continue
        n += 1
        t = m.group(2)
        r = re.search(r"\[rip[+-]0x[0-9a-f]+\]\s+# ([0-9a-f]+)", t)
        if r:
            addr = int(r.group(1), 16)
            sec = next((s[2] for s in secs if s[0] <= addr < s[1]), "no section")
            op = re.sub(r"\s+", " ", t.split("#")[0].strip())
            res.append((n, re.sub(r"0x[0-9a-f]+\]", "D]", op), addr, sec))
    return start, n, res


def main():
    (an, ap), (bn, bp) = [x.split("=", 1) for x in sys.argv[1:3]]
    kp = module("kernel_pair", "kernel-pair.py")
    sa, na, ta = targets(kp, ap)
    sb, nb, tb = targets(kp, bp)
    print("=== rip-relative operands of the attention function of Muse Glimmer: build %s against build %s ===" % (an, bn))
    print("build %s: function at 0x%x, %d instructions, %d of them with a rip-relative operand" % (an, sa, na, len(ta)))
    print("build %s: function at 0x%x, %d instructions, %d of them with a rip-relative operand" % (bn, sb, nb, len(tb)))
    if na != nb or [(x[0], x[1]) for x in ta] != [(x[0], x[1]) for x in tb]:
        print("the two lists do not pair line by line: no comparison")
        return
    by = collections.Counter()
    width = collections.Counter()
    for x, y in zip(ta, tb):
        by[(x[3], y[3], y[2] - x[2])] += 1
        w = "64-byte vector (zmm)" if "ZMMWORD" in x[1] else ("32-byte vector" if "YMMWORD" in x[1] else ("16-byte vector" if "XMMWORD" in x[1] else
            ("address only (lea)" if x[1].startswith("lea ") else "8 bytes or fewer, or a broadcast")))
        width[(w, x[3], x[2] % 64 if "ZMMWORD" in x[1] else None, y[2] % 64 if "ZMMWORD" in x[1] else None)] += 1
    print("targets by section and by the distance that the target moved (address in %s minus address in %s):" % (bn, an))
    for (s1, s2, d), c in sorted(by.items(), key=lambda kv: -kv[1]):
        print("   %3d operands: section %s in %s, %s in %s, moved by %+d bytes (modulo 64: %d, modulo 4096: %d)" % (c, s1, an, s2, bn, d, d % 64, d % 4096))
    print("operands by the size of the access (for a 64-byte vector: the target address modulo 64 in both builds):")
    for (w, s, m1, m2), c in sorted(width.items(), key=lambda kv: -kv[1]):
        print("   %3d operands: %s, section %s%s" % (c, w, s, "" if m1 is None else ", address modulo 64: %d in %s and %d in %s" % (m1, an, m2, bn)))


if __name__ == "__main__":
    main()
