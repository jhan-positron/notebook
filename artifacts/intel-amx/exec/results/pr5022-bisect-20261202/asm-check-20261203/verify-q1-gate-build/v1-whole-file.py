#!/usr/bin/env python3
"""Verifier check 1: are two builds equal in every byte? Own method: python hashlib (sha256 and blake2b) over the
whole file, a chunk-by-chunk byte compare that counts differing bytes, and os.stat (inode, link count, symlink)."""
import hashlib, os, sys
def info(p):
    st = os.lstat(p)
    h1, h2 = hashlib.sha256(), hashlib.blake2b()
    with open(p, "rb") as f:
        while True:
            b = f.read(1 << 22)
            if not b: break
            h1.update(b); h2.update(b)
    return st, h1.hexdigest(), h2.hexdigest()
a, b = sys.argv[1], sys.argv[2]
for p in (a, b):
    st, s, bl = info(p)
    print("%s\n  realpath %s\n  symlink %s, inode %d, device %d, links %d, size %d bytes, mtime %s\n  sha256  %s\n  blake2b %s" % (
        p, os.path.realpath(p), os.path.islink(p), st.st_ino, st.st_dev, st.st_nlink, st.st_size,
        __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime(st.st_mtime)), s, bl))
ndiff = 0; total = 0; first = None
with open(a, "rb") as fa, open(b, "rb") as fb:
    while True:
        x = fa.read(1 << 22); y = fb.read(1 << 22)
        if not x and not y: break
        if x != y:
            n = min(len(x), len(y))
            for i in range(n):
                if x[i] != y[i]:
                    ndiff += 1
                    if first is None: first = total + i
            ndiff += abs(len(x) - len(y))
        total += max(len(x), len(y))
print("byte compare: %d bytes read, %d differ, first differing offset: %s" % (total, ndiff, first))
