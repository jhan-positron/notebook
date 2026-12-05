#!/usr/bin/env python3
"""Compare the complete TLS symbol lists (name, size) of each build against build C.
Reads the v2-elf-<tag>.json files of v_elf.py. Offsets are compared too."""
import json, sys
out = sys.argv[1]
tags = sys.argv[2:]
ref = json.load(open("%s/v2-elf-C.json" % out))
def key(s): return (s["name"], s["size"])
refset = {}
for s in ref["tls_symbols"]:
    refset.setdefault(key(s), []).append(s["offset"])
print("build C: %d TLS symbols, %d bytes; PT_TLS memsz %d" % (
    ref["tls_symbol_count"], ref["tls_symbol_bytes"], ref["pt_tls"]["memsz"]))
for t in tags:
    r = json.load(open("%s/v2-elf-%s.json" % (out, t)))
    cur = {}
    for s in r["tls_symbols"]:
        cur.setdefault(key(s), []).append(s["offset"])
    only_ref = sorted(k for k in refset if k not in cur)
    only_cur = sorted(k for k in cur if k not in refset)
    moved = sorted((k, refset[k], cur[k]) for k in refset if k in cur and refset[k] != cur[k])
    print("--- build %s against build C: PT_TLS memsz %d (%+d), TLS symbols %d (%+d), bytes %d (%+d)" % (
        t, r["pt_tls"]["memsz"], r["pt_tls"]["memsz"] - ref["pt_tls"]["memsz"],
        r["tls_symbol_count"], r["tls_symbol_count"] - ref["tls_symbol_count"],
        r["tls_symbol_bytes"], r["tls_symbol_bytes"] - ref["tls_symbol_bytes"]))
    print("    only in C (%d):" % len(only_ref))
    for k in only_ref: print("       size %5d at %s  %s" % (k[1], refset[k], k[0]))
    print("    only in %s (%d):" % (t, len(only_cur)))
    for k in only_cur: print("       size %5d at %s  %s" % (k[1], cur[k], k[0]))
    shifts = {}
    for k, a, b in moved:
        d = b[0] - a[0]
        shifts[d] = shifts.get(d, 0) + 1
    print("    same name and size, other offset: %d symbols; shift histogram (bytes: count): %s" % (
        len(moved), dict(sorted(shifts.items()))))
    lo = min((a[0] for k, a, b in moved), default=None)
    print("    lowest offset in C of a moved symbol: %s" % lo)
