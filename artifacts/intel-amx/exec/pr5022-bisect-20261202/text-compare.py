#!/usr/bin/env python3
"""pr5022-bisect-20261202: compare the code bytes and the constant data bytes of two rinzler builds.

Words: rinzler = the production server of tron (the inference program under test). Section .text = the code of a
program. Section .rodata = its constant data. Section .tbss = the zero-filled part of the thread-local block (the
per-thread variables). A reference = bytes inside an instruction that hold the distance to a datum or the offset of
a thread-local variable. Two builds with the same instructions still differ in these bytes when a datum has moved.

The script prints, per pair of builds: the start address and the size of the three sections, and for .text and
.rodata the count of differing bytes and the count of places (differing bytes less than 9 bytes apart are one
place). Equal sizes with few, small places mean: the same instructions with moved references. It is no proof that
every instruction is equal. kernel-pair.py compares the attention kernel instruction by instruction.

Usage: text-compare.py <name>=<rinzler> <name>=<rinzler> [...]   (every pair of the list is compared)
"""
import itertools
import subprocess
import sys
import tempfile

import numpy as np


def sections(path):
    out = subprocess.run(["size", "-A", path], capture_output=True, text=True, check=True).stdout
    res = {}
    for line in out.splitlines():
        f = line.split()
        if len(f) == 3 and f[0] in (".text", ".rodata", ".tbss"):
            res[f[0]] = (int(f[2]), int(f[1]))  # start address, size
    return res


def content(path, section):
    with tempfile.NamedTemporaryFile() as t:
        subprocess.run(["objcopy", "-O", "binary", "--only-section=" + section, path, t.name], check=True)
        return np.fromfile(t.name, dtype=np.uint8)


def main():
    builds = [a.split("=", 1) for a in sys.argv[1:]]
    if len(builds) < 2:
        raise SystemExit(__doc__)
    sec = {n: sections(p) for n, p in builds}
    for n, _ in builds:
        print("%-3s %s" % (n, "; ".join("%s at %d, %d bytes" % (k, v[0], v[1]) for k, v in sorted(sec[n].items()))))
    data = {(n, s): content(p, s) for n, p in builds for s in (".text", ".rodata")}
    for (a, _), (b, _) in itertools.combinations(builds, 2):
        for s in (".text", ".rodata"):
            x, y = data[(a, s)], data[(b, s)]
            if len(x) != len(y):
                print("%s against %s, %s: sizes differ (%d and %d bytes)" % (a, b, s, len(x), len(y)))
                continue
            d = np.flatnonzero(x != y)
            places = 0 if not len(d) else 1 + int((np.diff(d) > 8).sum())
            print("%s against %s, %s: %d bytes, %d differ (%.4f %%) in %d places" % (a, b, s, len(x), len(d), 100.0 * len(d) / len(x), places))


if __name__ == "__main__":
    main()
