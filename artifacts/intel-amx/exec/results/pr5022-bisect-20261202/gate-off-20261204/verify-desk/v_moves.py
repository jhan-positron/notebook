#!/usr/bin/env python3
"""Function symbols of two builds matched by name (the .llvm number cut; equal names matched in address order):
which exist in one build only, which have another size, and by how much each moved (modulo 64 bytes).
Symbol tables only (readelf -sW). Own tool of the verify step. Usage: v_moves.py A-B ..."""
import sys, os, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vsyms
def funcs(tag):
    d = collections.defaultdict(list)
    for s in sorted([s for s in vsyms.load(tag)["symtab"] if s["type"] == "FUNC" and s["ndx"] != "UND"], key=lambda s: s["value"]):
        d[vsyms.cut_llvm(s["name"])].append(s)
    return d
def kind(n):
    if "Muse_Glimmer" in n: return "Muse_Glimmer in the name"
    if "3llmI" in n or "llama" in n: return "llama"
    if n.startswith("_ZN4tron") or n.startswith("_ZNK4tron") or "4tron" in n[:30]: return "other tron"
    if re.search(r"17h[0-9a-f]{16}E", n) or n.startswith("_R"): return "Rust"
    return "library or other"
cache = {}
for pair in sys.argv[1:]:
    a, b = pair.split("-")
    for t in (a, b):
        if t not in cache: cache[t] = funcs(t)
    A, B = cache[a], cache[b]
    matched = 0; only_a = []; only_b = []; size_diff = []; mv = collections.Counter(); mv_kind = collections.defaultdict(collections.Counter); raw = collections.Counter()
    llvm_diff = 0
    for n in set(A) | set(B):
        la, lb = A.get(n, []), B.get(n, [])
        k = min(len(la), len(lb))
        only_a += la[k:]; only_b += lb[k:]
        for x, y in zip(la, lb):
            matched += 1
            if x["name"] != y["name"]: llvm_diff += 1
            if x["size"] != y["size"]: size_diff.append((n, x["size"], y["size"]))
            d = (x["value"] - y["value"]) % 64
            mv[d] += 1; mv_kind[d][kind(n)] += 1
            raw[x["value"] - y["value"]] += 1
    print(f"== build {a} against build {b}: matched function symbols {matched}; only in {a}: {len(only_a)}; only in {b}: {len(only_b)}; another size: {len(size_diff)}; names that differ only in the .llvm number: {llvm_diff}")
    for s in only_a: print(f"   only in {a}: {s['size']} bytes  {s['name'][:150]}")
    for s in only_b: print(f"   only in {b}: {s['size']} bytes  {s['name'][:150]}")
    for n, x, y in size_diff: print(f"   another size: {x} bytes in {a}, {y} bytes in {b}  {n[:60]} ... {n[-50:] if len(n) > 110 else ''}")
    print(f"   address in {a} minus address in {b}, modulo 64 -> number of function symbols: {dict(sorted(mv.items()))}")
    for d in sorted(mv_kind):
        if d: print(f"      {d} bytes off modulo 64: {dict(mv_kind[d])}")
    print(f"   most frequent raw distances (bytes: symbols): {raw.most_common(6)}")
    mg = sum(c['Muse_Glimmer in the name'] for d, c in mv_kind.items() if d)
    print(f"   function symbols with Muse_Glimmer in the name that are off modulo 64: {mg}")
