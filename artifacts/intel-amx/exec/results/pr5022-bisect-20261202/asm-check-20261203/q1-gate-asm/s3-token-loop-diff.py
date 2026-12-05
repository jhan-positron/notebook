#!/usr/bin/env python3
"""q1-gate-asm step 3, extra: the loop per key token of the AVX path (it runs on the AMD CPU) in two builds, compared.
Uses kernel_symbol(), listing(), dot_loop(), token_loop() and mask() of the record's kernel-pair.py.
Usage: s3-token-loop-diff.py A=<build> B=<build>"""
import difflib, importlib.util, os, re, sys
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
spec = importlib.util.spec_from_file_location("kernel_pair", os.path.join(REC, "kernel-pair.py"))
kp = importlib.util.module_from_spec(spec); argv, sys.argv = sys.argv, ["kernel_pair"]; spec.loader.exec_module(kp); sys.argv = argv
body = {}
names = []
for item in sys.argv[1:3]:
    name, _, path = item.partition("=")
    names.append(name)
    addr, size, _ = kp.kernel_symbol(path, "G")
    L = kp.listing(path, addr, size)
    lo, hi, _ = kp.dot_loop(L)
    t = kp.token_loop(L, lo, hi)
    h = [k for k, (a, _) in enumerate(L) if a == t["head"]][0]
    e = [k for k, (a, _) in enumerate(L) if a == t["end"]][0]
    body[name] = [x for _, x in L[h:e + 1]]
    print("build %s: loop per key token +0x%x to +0x%x, %d instructions, %d read or write a stack slot" % (
        name, t["head"], t["end"], t["instructions"], t["stack_slot_accesses"]))
a, b = names
for level, what in ((2, "every memory operand and general register masked"), (1, "constants of stack slots masked")):
    x = [kp.mask(t, level) for t in body[a]]
    y = [kp.mask(t, level) for t in body[b]]
    d = [l for l in difflib.unified_diff(x, y, a, b, lineterm="", n=1)]
    print("--- difference of the loop, %s: %d lines removed, %d lines added" % (
        what, sum(1 for l in d if l.startswith("-") and not l.startswith("---")), sum(1 for l in d if l.startswith("+") and not l.startswith("+++"))))
    for l in d[:80]:
        print("   " + l)
