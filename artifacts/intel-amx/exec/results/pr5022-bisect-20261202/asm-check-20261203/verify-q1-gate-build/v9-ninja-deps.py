#!/usr/bin/env python3
"""Verifier check 9: which compiled objects of tree s depend on h/tron/kernels/amx_attn_iface.hpp, and was each of
them compiled again in the last ninja run (the run of build j)?
Reads gen/.ninja_deps (the binary dependency log of ninja, version 3 or 4) and gen/.ninja_log directly.
An object that includes the header but was NOT compiled again would still hold the code of the earlier header, and
the compare of build j with build S would say nothing about it."""
import os, struct, sys
gen = sys.argv[1]; header = sys.argv[2]
d = open(os.path.join(gen, ".ninja_deps"), "rb").read()
assert d.startswith(b"# ninjadeps\n")
ver, = struct.unpack_from("<i", d, 12); pos = 16
paths = []; deps = {}
while pos < len(d):
    size, = struct.unpack_from("<I", d, pos); pos += 4
    is_deps = bool(size & 0x80000000); size &= 0x7fffffff
    rec = d[pos:pos + size]; pos += size
    if is_deps:
        out_id, = struct.unpack_from("<i", rec, 0)
        if ver >= 4: mtime, = struct.unpack_from("<q", rec, 4); off = 12
        else: mtime, = struct.unpack_from("<i", rec, 4); off = 8
        ins = struct.unpack_from("<%di" % ((size - off) // 4), rec, off)
        deps[out_id] = (mtime, ins)          # a later record replaces an earlier one
    else:
        paths.append(rec[:-4].rstrip(b"\0").decode())
print(".ninja_deps version %d: %d paths, %d outputs with a dependency list" % (ver, len(paths), len(deps)))
users = sorted((paths[o], mt) for o, (mt, ins) in deps.items() if any(paths[i].endswith(header) for i in ins))
print("outputs that depend on %s: %d" % (header, len(users)))
# the last run of the ninja log
rows = []
for line in open(os.path.join(gen, ".ninja_log")):
    if line.startswith("#"): continue
    p = line.rstrip("\n").split("\t")
    if len(p) == 5: rows.append((int(p[0]), int(p[1]), int(p[2]), p[3]))
last = {}
for s, e, m, out in rows: last[out] = (s, e, m)       # last entry per output
hdr_mtime = os.stat(os.path.join(os.path.dirname(gen.rstrip("/")), header)).st_mtime_ns
print("mtime of the header in the tree: %d ns" % hdr_mtime)
n_new = 0
for out, mt in users:
    le = last.get(out)
    st = os.stat(os.path.join(gen, out)).st_mtime_ns if os.path.exists(os.path.join(gen, out)) else None
    newer = st is not None and st > hdr_mtime
    n_new += newer
    print("  %-7s object mtime %s  ninja log: %s  %s" % ("NEWER" if newer else "OLDER", st,
          ("%.1f s to %.1f s (%.1f s)" % (le[0] / 1000, le[1] / 1000, (le[1] - le[0]) / 1000)) if le else "no entry", out[-110:]))
print("objects that depend on the header: %d; compiled after the header was written: %d; not compiled again: %d" % (len(users), n_new, len(users) - n_new))
