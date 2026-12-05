#!/usr/bin/env python3
"""q1-gate-asm step 2: one table per build from the cached full symbol lists (nm --print-size, nm -D --print-size).
Own symbol = the mangled name starts with the Itanium name of the function itself.
Constraint mention = another symbol whose name holds group_heads_ok inside a requires clause (...QclL_ZNS0_14group_heads_okEmET_E...)."""
import re, sys, os
scr, order = sys.argv[1], sys.argv[2].split()
OWN = {"group_heads_ok": "_ZN4tron15amx_attn_h128g414group_heads_okE",
       "shape_ok": "_ZN4tron15amx_attn_h128g48shape_okE",
       "eligible": "_ZN4tron15amx_attn_h128g48eligibleI"}
print("| build | table | symbols in the table | own: group_heads_ok | own: shape_ok | own: eligible<> | any name with 'shape_ok' | any name with '8eligibleI' | names with 'group_heads_ok' | of them inside a constraint (QclL_ZNS0_14group_heads_okEmET_E) | of them functions (type T/t/W/w in .text) | of them data (TLS or other) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in order:
    for table in ("symtab", "dynsym"):
        path = os.path.join(scr, "nm-%s-%s.txt" % (table, k))
        names = []
        for line in open(path):
            p = line.split()
            if not p:
                continue
            name = p[-1]
            typ = p[-2] if len(p) >= 2 else "?"
            names.append((typ, name))
        own = {f: sum(1 for t, n in names if n.startswith(pre)) for f, pre in OWN.items()}
        gho = [(t, n) for t, n in names if "group_heads_ok" in n]
        cons = [(t, n) for t, n in gho if "QclL_ZNS0_14group_heads_okEmET_E" in n]
        func = [(t, n) for t, n in cons if n.startswith("_ZN") and t in "TtWw"]
        data = [(t, n) for t, n in cons if n.startswith("_ZZ") or t not in "TtWw"]
        print("| %s | .%s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d |" % (
            k, table, len(names), own["group_heads_ok"], own["shape_ok"], own["eligible"],
            sum(1 for t, n in names if "shape_ok" in n), sum(1 for t, n in names if "8eligibleI" in n),
            len(gho), len(cons), len(func), len(data)))
