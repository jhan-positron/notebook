#!/usr/bin/env python3
"""Verifier: the loop per key token of the AVX path, from my own AT&T listings (not kernel-pair.py).
Loop = from the target of the first unconditional backward jmp after the last dot product (vdpbf16ps with a
memory operand) to that jmp, when the target lies before the first dot product.
Usage: v3_token_loop.py <outdir> TAG [TAG ...]"""
import re, sys, difflib, collections
O = sys.argv[1]
res = {}
def load(tag):
    ins = []
    for line in open("%s/v3-listing-%s-tp4_min512_tensor.txt" % (O, tag)):
        m = re.match(r"\s*([0-9a-f]+):\t(.*)$", line)
        if m:
            ins.append((int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2).strip())))
    return ins
def norm(t):
    t = re.sub(r"^(j\w+|call) [0-9a-f]+ <.*>$", r"\1 <target>", t)
    t = re.sub(r"-?0x[0-9a-f]+\(%rip\).*", "D(%rip)", t)
    if re.match(r"(data16 |cs )*nop\w*\b|xchg %ax,%ax$", t):
        return "nop"
    t = re.sub(r"(-?0x[0-9a-f]+)?\([^)]*\)", "(M)", t)
    t = re.sub(r"%(r(1[0-5]|[89])[dwb]?|[re]?[abcd]x|[re]?[sd]i|[re]?[sb]p|[abcd]l|[sd]il)\b", "%R", t)
    t = re.sub(r"\$0x[0-9a-f]+", "$N", t)
    return t
for tag in sys.argv[2:]:
    L = load(tag)
    base = L[0][0]
    dots = [i for i, (_, t) in enumerate(L) if t.startswith("vdpbf16ps") and "(" in t]
    first, last = dots[0], dots[-1]
    found = None
    for j in range(last, len(L)):
        m = re.match(r"jmp ([0-9a-f]+) <", L[j][1])
        if m and int(m.group(1), 16) < L[first][0]:
            head = int(m.group(1), 16)
            h = [k for k, (a, _) in enumerate(L) if a == head][0]
            found = (h, j)
            break
    h, j = found
    body = L[h:j + 1]
    nops = sum(1 for _, t in body if norm(t) == "nop")
    slot = [t for _, t in body if re.search(r"(-?0x[0-9a-f]+)?\(%rsp(,[^)]*)?\)", t) and not t.startswith("lea ")]
    slot_fixed = [t for _, t in body if re.search(r"0x[0-9a-f]+\(%rsp\)", t) and not t.startswith("lea ")]
    print("build %s: %d dot products with a memory operand at +0x%x..+0x%x; loop per key token +0x%x to +0x%x (jmp is %d instructions after the last dot product): %d instructions, %d of them padding, %d read or write a fixed stack slot, %d with any rsp operand" % (
        tag, len(dots), L[first][0] - base, L[last][0] - base, L[h][0] - base, L[j][0] - base, j - last, len(body), nops, len(slot_fixed), len(slot)))
    res[tag] = [norm(t) for _, t in body]
    res[tag + "_raw"] = body
    # the conditional jumps that leave the loop or go back
    back = sum(1 for a, t in body for m in [re.match(r"j\w+ ([0-9a-f]+) <", t)] if m and int(m.group(1), 16) <= a)
    print("   backward jumps inside the loop body: %d" % back)
tags = sys.argv[2:]
if len(tags) == 2:
    a, b = tags
    d = [l for l in difflib.unified_diff(res[a], res[b], a, b, lineterm="", n=0) if not l.startswith(("---", "+++"))]
    print("diff of the loop bodies after masking (memory operands, general registers, constants): %d lines removed, %d lines added" % (
        sum(1 for l in d if l.startswith("-")), sum(1 for l in d if l.startswith("+"))))
    sm = difflib.SequenceMatcher(None, res[a], res[b], autojunk=False)
    print("equal instructions in order: %d of %d and %d" % (sum(x.size for x in sm.get_matching_blocks()), len(res[a]), len(res[b])))
    ca, cb = collections.Counter(t.split()[0] for t in res[a]), collections.Counter(t.split()[0] for t in res[b])
    print("mnemonic counts that differ (%s -> %s): %s" % (a, b, {k: (ca[k], cb[k]) for k in sorted(set(ca) | set(cb)) if ca[k] != cb[k]}))
    for l in d: print("   " + l)
