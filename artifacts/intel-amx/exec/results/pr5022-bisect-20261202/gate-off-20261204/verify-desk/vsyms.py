#!/usr/bin/env python3
"""Own symbol reader of the verify step. Input: the text output of `readelf -sW <build>` (one file per build).
It does not use any tool of the record."""
import re, sys, collections
SC = "/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/0b1efc8d-4b5f-49cb-ac06-39a7c9f817cc/scratchpad/verify-desk"
ROW = re.compile(r"^\s*(\d+):\s+([0-9a-f]+)\s+(\d+|0x[0-9a-f]+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s?(.*)$")
def load(tag):
    """Return {'dynsym': [...], 'symtab': [...]}; each row a dict."""
    out = {}; cur = None
    for line in open(f"{SC}/sym-{tag}.txt", encoding="utf-8", errors="replace"):
        m = re.match(r"^Symbol table '\.(\w+)' contains (\d+) entries", line)
        if m:
            cur = m.group(1); out[cur] = []; continue
        m = ROW.match(line.rstrip("\n"))
        if m and cur:
            size = int(m.group(3), 0)
            out[cur].append(dict(num=int(m.group(1)), value=int(m.group(2), 16), size=size, type=m.group(4),
                                 bind=m.group(5), vis=m.group(6), ndx=m.group(7), name=m.group(8).strip()))
    return out
def cut_llvm(name):
    return re.sub(r"\.llvm\.\d+", ".llvm.N", name)
def tls(tag):
    return sorted([s for s in load(tag)["symtab"] if s["type"] == "TLS"], key=lambda s: (s["value"], s["name"]))
if __name__ == "__main__":
    for tag in sys.argv[1:]:
        t = load(tag)
        st = t["symtab"]
        funcs = [s for s in st if s["type"] == "FUNC"]
        funcs_def = [s for s in funcs if s["ndx"] != "UND"]
        tl = [s for s in st if s["type"] == "TLS"]
        print(f"== build {tag}: .symtab rows {len(st)}, .dynsym rows {len(t['dynsym'])}")
        print(f"   FUNC symbols in .symtab: {len(funcs)}; defined (section index not UND): {len(funcs_def)}; "
              f"defined with size > 0: {sum(1 for s in funcs_def if s['size'] > 0)}; "
              f"distinct names of defined FUNC: {len(set(s['name'] for s in funcs_def))}; "
              f"distinct names after the .llvm number is cut: {len(set(cut_llvm(s['name']) for s in funcs_def))}; "
              f"distinct addresses: {len(set(s['value'] for s in funcs_def))}")
        print(f"   FUNC symbols in .dynsym: {sum(1 for s in t['dynsym'] if s['type']=='FUNC')}, of them defined: {sum(1 for s in t['dynsym'] if s['type']=='FUNC' and s['ndx']!='UND')}")
        print(f"   FUNC with Muse_Glimmer in the name: {sum(1 for s in funcs_def if 'Muse_Glimmer' in s['name'])}")
        tl_def = [s for s in tl if s["ndx"] != "UND"]
        print(f"   TLS symbols in .symtab: {len(tl)} (defined {len(tl_def)}), sum of sizes {sum(s['size'] for s in tl)} bytes, "
              f"lowest offset {min(s['value'] for s in tl_def)}, highest end {max(s['value']+s['size'] for s in tl_def)}")
        print(f"   TLS symbols in .dynsym: {[ (s['name'], s['ndx']) for s in t['dynsym'] if s['type']=='TLS']}")
        for pat in ("ILm16EQclL_ZNS0_14group_heads_okEmET_E", "ILm4EQclL_ZNS0_14group_heads_okEmET_E", "group_heads_ok", "shape_ok", "eligible", "amx_attn_h128g4", "is_dense_amx_page", "apply_dense_amx_page"):
            for tab in ("symtab", "dynsym"):
                hit = [s for s in t[tab] if pat in s["name"]]
                c = collections.Counter(s["type"] for s in hit)
                print(f"   names holding '{pat}' in .{tab}: {len(hit)} {dict(c)}")
        # the gate functions themselves: a symbol whose own function name is group_heads_ok / shape_ok / eligible
        for own in ("_ZN4tron15amx_attn_h128g414group_heads_okEm", "_ZN4tron15amx_attn_h128g48shape_okEmm", "_ZN4tron15amx_attn_h128g48eligible"):
            hit = [s for s in st if s["name"].startswith(own)]
            print(f"   symbols that start with '{own}' (the function itself): {len(hit)}")
