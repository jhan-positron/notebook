#!/usr/bin/env python3
"""Computed against measured: the place of the kernel stack pointer and of the two work arrays on the AMD machines.
Measured values are parsed from the stored result files. Computed values use
  - the static TLS used at start (static_tls.py on the exact rinzler file, library files of the agent machine,
    libjemalloc.so.2 from the Ubuntu 22.04 package libjemalloc2 5.2.1-4ubuntu1),
  - sizeof(struct pthread) 2496 and the frames 152 + 24 + 3 return addresses (agent machine, glibc 2.35-0ubuntu3.14,
    libstdc++6 12.3.0-1ubuntu1~22.04.3),
  - the fixed call chain of our builds (chain.py): 1248 bytes from the entry of _M_run to the entry of the Muse
    Glimmer kernel, 1072 bytes to the llama-3.1-8b kernel. The nightly files have no symbols: the same chain is
    ASSUMED for them,
  - the kernel listing: frame size, frame bytes of s_pages and dot_q (results/amd-fix-20261128/kernel-listing.txt)."""
import json, re
R = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/"
def roundup(x, a): return (x + a - 1) // a * a
USED = {"x": 24328, "y": 26440, "X": 20968, "Y": 23016, "M": 23016, "t": 26440}       # static_tls.py
KERNEL = {("G", "x"): (9408, 576, 5248), ("G", "X"): (9408, 576, 5248), ("G", "y"): (13824, 1472, 9664),
          ("G", "Y"): (13824, 1472, 9664), ("G", "M"): (13824, 1472, 9664),
          ("L", "x"): (10688, 2432, None), ("L", "y"): (10752, 2496, None), ("L", "M"): (10752, 2496, None),
          ("L", "t"): (10752, 2496, None)}
CHAIN = {"G": 1248, "L": 1072}
def compute(cell, arm, opt):
    frame, s, q = KERNEL[(cell, arm)]
    area = roundup(USED[arm] + 1152 + opt, 64)
    stacktop = (-2496 - area) % 4096
    rsp = ((stacktop - 200 - CHAIN[cell] - 48) // 64 * 64 - frame) % 4096
    return rsp, (rsp + s) % 4096, ((rsp + q) % 4096 if q is not None else None)
rows = []
# 1. array addresses from memory-access samples (andoria-07 and andoria-11)
SET = {"G__y__p82": 1152, "G__Y__p83": 3968, "G__M__p6900": 3968}
for f, host in (("array-address-check.txt", "andoria-07"), ("andoria-11/l2/logs/s5-pos-G-address-check.txt", "andoria-11")):
    run = None
    for line in open(R + f):
        m = re.match(r"(G__\w__p\d+):", line)
        if m: run = m.group(1); got = {}
        m = re.search(r"(s_pages|dot_q) \((?:score stores|query loads)\)\s+(?:expected )?offset\s+(\d+)", line)
        if m and run:
            got[m.group(1)] = int(m.group(2))
            if len(got) == 2:
                arm = run.split("__")[1]
                opt = SET.get(run, 512)
                rsp, s, q = compute("G", arm, opt)
                rows.append((host, run, opt, "s_pages %d, dot_q %d" % (got["s_pages"], got["dot_q"]), "s_pages %d, dot_q %d" % (s, q),
                             got["s_pages"] == s and got["dot_q"] == q, f))
# note: s5-pos-G-address-check.txt prints the expected offset and "pass"; the pass means the samples lie there
# 2. stack pointer samples
for f in ("andoria-11/l2/logs/s1a-positions.json", "andoria-11/l2/logs/s1c-position.json"):
    for r in json.load(open(R + f)):
        arm = r["arm"]; opt = r["spare"]
        meas = sorted(set(s["mod4096"] for s in r["sp"]))
        rsp, s, q = compute("L", arm, opt)
        rows.append(("andoria-11", r["run"], opt, "stack pointer %s" % meas, "stack pointer %d" % rsp, meas == [rsp], f))
run = None
for line in open(R + "andoria-11/l2/logs/s5S-A8-sp-check.txt"):
    m = re.match(r"(L__M__p\d+): binary", line)
    if m: run = m.group(1); vals = set(); opt = 512; continue
    if re.match(r"\w__\w__p\d+: binary", line): run = None
    if run:
        m = re.search(r"optional_static_tls=(\d+)", line)
        if m: opt = int(m.group(1))
        m = re.search(r"stack pointer modulo 4096 inside the kernel: (\d+) \(", line)
        if m: vals.add(int(m.group(1)))
        if line.startswith("RESULT"):
            rsp, s, q = compute("L", "M", opt)
            rows.append(("andoria-11", run, opt, "stack pointer %s" % sorted(vals), "stack pointer %d" % rsp, sorted(vals) == [rsp], "andoria-11/l2/logs/s5S-A8-sp-check.txt"))
            run = None
print("%-10s %-13s %-7s %-32s %-32s %-6s %s" % ("machine", "run", "setting", "measured (modulo 4096)", "computed (modulo 4096)", "equal", "file of the measurement"))
for r in rows:
    print("%-10s %-13s %-7d %-32s %-32s %-6s %s" % (r[0], r[1], r[2], r[3], r[4], "yes" if r[5] else "NO", r[6]))
print("rows: %d, equal: %d" % (len(rows), sum(1 for r in rows if r[5])))
