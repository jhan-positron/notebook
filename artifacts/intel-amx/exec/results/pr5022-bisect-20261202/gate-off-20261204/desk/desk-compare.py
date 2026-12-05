#!/usr/bin/env python3
"""gate-off-20261204, desk read: compare two builds by their symbol tables.

Words: build = one compiled rinzler (the tron server). Thread-local symbol = a per-thread variable of a build
(ELF symbol type TLS). Its value is its offset in the thread-local block. Function symbol = ELF symbol type FUNC.
Attention function = the compiled function apply_page_range of one model shape (cell G = Muse Glimmer, cell L =
llama-3.1-8b). Loop per key token = the loop of the attention function that kernel-pair.py of the record finds.

Per pair the script prints:
  1. the thread-local symbols: which exist in one build only, which have another size, which have another offset
     (a name that occurs more than once is matched by its order of offset)
  2. the function symbols: which exist in one build only, which have another size, and the distribution of the
     address difference (address in the second build minus address in the first one)
  3. from desk-facts.json: by how many bytes the attention functions and their loops per key token move

The Rust compiler ends some names with ".llvm.<number>". The number can differ from build to build. With
--strip-llvm (the default) the script cuts this ending before it matches names, and it reports how many names
had another number.

Usage: python3 -B desk-compare.py <desk-facts.json> FIRST=<rinzler> SECOND=<rinzler>
"""
import collections
import importlib.util
import json
import os
import re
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


def cut(name):
    return re.sub(r"\.llvm\.\d+$", ".llvm.N", name)


def table(rows, kind):
    """{name without the .llvm number: sorted [(value, size, full name)]} of the symbols of one ELF type."""
    by = collections.defaultdict(list)
    for name, typ, value, size in rows:
        if typ == kind and (kind == 6 or value):
            by[cut(name)].append((value, size, name))
    for v in by.values():
        v.sort()
    return by


def compare(an, bn, a, b, what, unit, show=40):
    only_a = sorted(k for k in a if k not in b)
    only_b = sorted(k for k in b if k not in a)
    other_count = sorted(k for k in a if k in b and len(a[k]) != len(b[k]))
    pairs = []
    for k in a:
        if k in b and len(a[k]) == len(b[k]):
            for x, y in zip(a[k], b[k]):
                pairs.append((x, y, k))
    renamed = sum(1 for x, y, k in pairs if x[2] != y[2])
    print("%s: build %s %d symbols under %d names, build %s %d symbols under %d names" % (
        what, an, sum(len(v) for v in a.values()), len(a), bn, sum(len(v) for v in b.values()), len(b)))
    print("   only in build %s: %d names; only in build %s: %d names; names with another count of copies: %d" % (
        an, len(only_a), bn, len(only_b), len(other_count)))
    for k in only_a[:show]:
        print("      only in %s: %s %s, %d bytes: %s" % (an, unit, ", ".join("%d" % x[0] if unit == "offset" else "0x%x" % x[0] for x in a[k]), a[k][0][1], k[:230]))
    for k in only_b[:show]:
        print("      only in %s: %s %s, %d bytes: %s" % (bn, unit, ", ".join("%d" % x[0] if unit == "offset" else "0x%x" % x[0] for x in b[k]), b[k][0][1], k[:230]))
    for k in other_count[:show]:
        print("      another count of copies (%d in %s, %d in %s): %s" % (len(a[k]), an, len(b[k]), bn, k[:200]))
    print("   matched symbols: %d (%d of them with another .llvm number in the name)" % (len(pairs), renamed))
    size_diff = sorted((x, y, k) for x, y, k in pairs if x[1] != y[1])
    print("   matched symbols with another size: %d" % len(size_diff))
    for x, y, k in size_diff[:show]:
        print("      %s %s, %d bytes in %s; %s, %d bytes in %s (%+d): %s ... %s" % (
            unit, ("%d" if unit == "offset" else "0x%x") % x[0], x[1], an, ("%d" if unit == "offset" else "0x%x") % y[0], y[1], bn, y[1] - x[1], k[:110], k[-70:]))
    delta = collections.Counter(y[0] - x[0] for x, y, k in pairs)
    print("   %s in build %s minus %s in build %s, count of symbols per value (%d different values):" % (unit, bn, unit, an, len(delta)))
    for dlt, c in sorted(delta.items(), key=lambda kv: -kv[1])[:16]:
        grp = [x[0] for x, y, k in pairs if y[0] - x[0] == dlt]
        if unit == "offset":
            print("      %+7d bytes: %6d symbols, offsets in %s from %d to %d" % (dlt, c, an, min(grp), max(grp)))
        else:
            print("      %+7d bytes (modulo 64: %2d, modulo 4096: %4d): %6d symbols, addresses in %s from 0x%x to 0x%x" % (
                dlt, dlt % 64, dlt % 4096, c, an, min(grp), max(grp)))
    return {"only_first": len(only_a), "only_second": len(only_b), "other_count": len(other_count), "matched": len(pairs),
            "renamed": renamed, "other_size": len(size_diff),
            "other_size_rows": [{"first": x[0], "first_bytes": x[1], "second": y[0], "second_bytes": y[1], "name": k} for x, y, k in size_diff],
            "only_first_names": only_a, "only_second_names": only_b,
            "shifts": {str(k): v for k, v in sorted(delta.items(), key=lambda kv: -kv[1])}}


def main():
    facts = json.load(open(sys.argv[1]))
    (an, ap), (bn, bp) = [x.split("=", 1) for x in sys.argv[2:4]]
    ac = module("asm_check", "asm-check.py")
    ta, tb = ac.symbol_tables(ap)[".symtab"], ac.symbol_tables(bp)[".symtab"]
    print("=== build %s against build %s ===" % (an, bn))
    print("build %s: %s" % (an, ap))
    print("build %s: %s" % (bn, bp))
    print("PT_TLS memory bytes: build %s %d, build %s %d (%+d)" % (an, facts[an]["pt_tls"]["memory_bytes"], bn, facts[bn]["pt_tls"]["memory_bytes"],
                                                                 facts[bn]["pt_tls"]["memory_bytes"] - facts[an]["pt_tls"]["memory_bytes"]))
    print()
    res = {"tls": compare(an, bn, table(ta, 6), table(tb, 6), "1. thread-local symbols", "offset")}
    print()
    res["functions"] = compare(an, bn, table(ta, 2), table(tb, 2), "2. function symbols", "address")
    print()
    print("3. the attention functions and their loops per key token (from desk-facts.json)")
    res["moves"] = {}
    for cell, title in (("G", "Muse Glimmer"), ("L", "llama-3.1-8b")):
        x, y = facts[an]["attention"][cell], facts[bn]["attention"][cell]
        d = y["address"] - x["address"]
        dl = y["loop_per_key_token_address"] - x["loop_per_key_token_address"]
        print("   cell %s (%s): function at 0x%x in %s and 0x%x in %s: %+d bytes (modulo 64: %d, modulo 4096: %d); address modulo 64: %d and %d" % (
            cell, title, x["address"], an, y["address"], bn, d, d % 64, d % 4096, x["address"] % 64, y["address"] % 64))
        print("      loop per key token at 0x%x (+0x%x) in %s and 0x%x (+0x%x) in %s: %+d bytes (modulo 64: %d, modulo 4096: %d); address modulo 64: %d and %d" % (
            x["loop_per_key_token_address"], x["loop_per_key_token"]["head"], an, y["loop_per_key_token_address"], y["loop_per_key_token"]["head"], bn,
            dl, dl % 64, dl % 4096, x["loop_per_key_token_address"] % 64, y["loop_per_key_token_address"] % 64))
        res["moves"][cell] = {"function_bytes": d, "function_mod_64": d % 64, "function_mod_4096": d % 4096,
                              "loop_bytes": dl, "loop_mod_64": dl % 64, "loop_mod_4096": dl % 4096,
                              "loop_address_mod_64": [x["loop_per_key_token_address"] % 64, y["loop_per_key_token_address"] % 64]}
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
            json.dump(res, f, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
