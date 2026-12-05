#!/usr/bin/env python3
"""Verifier of q1-gate-asm, step 2: read .symtab and .dynsym of each build straight from the ELF file
(no nm, no tool of the record). Count the symbols of the three gate functions themselves, the symbols
that only mention group_heads_ok, and find the attention function of Muse Glimmer.

Usage: v2_elf_symbols.py <builds.txt> <out.json>
"""
import json
import struct
import sys

STT = {0: "NOTYPE", 1: "OBJECT", 2: "FUNC", 3: "SECTION", 4: "FILE", 5: "COMMON", 6: "TLS", 10: "IFUNC"}
OWN = {"group_heads_ok": "_ZN4tron15amx_attn_h128g414group_heads_okE",
       "shape_ok": "_ZN4tron15amx_attn_h128g48shape_okE",
       "eligible": "_ZN4tron15amx_attn_h128g48eligibleI"}


def sections(f):
    f.seek(0)
    eh = f.read(64)
    assert eh[:4] == b"\x7fELF" and eh[4] == 2 and eh[5] == 1
    shoff, = struct.unpack_from("<Q", eh, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", eh, 0x3A)
    f.seek(shoff)
    raw = f.read(shentsize * shnum)
    secs = []
    for i in range(shnum):
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", raw, i * shentsize)
        secs.append(dict(name_off=name, type=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, entsize=entsize))
    f.seek(secs[shstrndx]["off"])
    strs = f.read(secs[shstrndx]["size"])
    for s in secs:
        s["name"] = strs[s["name_off"]:strs.index(b"\0", s["name_off"])].decode()
    return secs


def symbols(f, secs, secname):
    hits = [s for s in secs if s["name"] == secname]
    if not hits:
        return None
    s = hits[0]
    st = secs[s["link"]]
    f.seek(s["off"])
    raw = f.read(s["size"])
    f.seek(st["off"])
    strtab = f.read(st["size"])
    out = []
    for i in range(len(raw) // 24):
        name, info, other, shndx, value, size = struct.unpack_from("<IBBHQQ", raw, i * 24)
        nm = strtab[name:strtab.index(b"\0", name)].decode("utf-8", "replace")
        out.append((nm, info & 15, info >> 4, shndx, value, size))
    return out


def main():
    res = {}
    for line in open(sys.argv[1]):
        tag, path = line.split()
        with open(path, "rb") as f:
            secs = sections(f)
            row = {"path": path}
            for secname in (".symtab", ".dynsym"):
                syms = symbols(f, secs, secname)
                r = {"present": syms is not None}
                if syms is not None:
                    r["count"] = len(syms)
                    r["func_symbols"] = sum(1 for s in syms if s[1] == 2)
                    r["local_symbols"] = sum(1 for s in syms if s[2] == 0)
                    for k, pre in OWN.items():
                        r["own_" + k] = [s[0] for s in syms if s[0].startswith(pre)]
                    # any spelling of the names anywhere in a symbol name
                    r["any_group_heads_ok"] = [(s[0], STT.get(s[1], s[1]), s[4], s[5]) for s in syms if "group_heads_ok" in s[0]]
                    r["any_shape_ok"] = [s[0] for s in syms if "shape_ok" in s[0]]
                    r["any_eligible"] = [s[0] for s in syms if "eligible" in s[0]]
                    r["any_amx_eligible_like"] = [s[0] for s in syms if "8eligibleI" in s[0]]
                    # helper functions that could hold the AMX branch as a function of its own
                    for k in ("apply_dense_amx_page", "is_dense_amx_page", "packed_amx_query"):
                        r["n_" + k] = sum(1 for s in syms if k in s[0])
                    # symbols of the namespace
                    r["ns_funcs"] = sorted((s[0], s[4], s[5]) for s in syms if s[0].startswith("_ZN4tron15amx_attn_h128g4") and s[1] == 2)
                    # attention function of Muse Glimmer, all copies (function symbols whose name holds
                    # 16apply_page_rangeI and Muse_Glimmer and is not a lambda / helper)
                    att = []
                    for s in syms:
                        n = s[0]
                        if s[1] == 2 and "16apply_page_rangeI" in n and "Muse_Glimmer" in n:
                            tail = n[n.index("16apply_page_rangeI"):]
                            helper = ("for_each_range_run" in n or "perfetto" in n or "ENKUl" in tail or "clE" in tail)
                            att.append({"name": n, "addr": s[4], "size": s[5], "helper": helper})
                    r["attn"] = att
                row[secname] = r
            row["debug_sections"] = [(s["name"], s["size"], bool(s["flags"] & 0x800)) for s in secs if s["name"].startswith(".debug") or s["name"].startswith(".zdebug")]
            res[tag] = row
    json.dump(res, open(sys.argv[2], "w"), indent=1)
    print("| build | .symtab symbols | .dynsym symbols | own group_heads_ok | own shape_ok | own eligible<> | names with 'group_heads_ok' (FUNC / TLS / other) | names with 'shape_ok' | names with 'eligible' | apply_dense_amx_page | is_dense_amx_page | packed_amx_query |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for tag, row in res.items():
        a, d = row[".symtab"], row[".dynsym"]
        gh = a["any_group_heads_ok"] + (d["any_group_heads_ok"] if d["present"] else [])
        nf = sum(1 for x in a["any_group_heads_ok"] if x[1] == "FUNC")
        nt = sum(1 for x in a["any_group_heads_ok"] if x[1] == "TLS")
        no = len(a["any_group_heads_ok"]) - nf - nt
        own = lambda k: len(a["own_" + k]) + (len(d["own_" + k]) if d["present"] else 0)
        print("| %s | %d | %s | %d | %d | %d | %d (%d / %d / %d), dynsym %d | %d | %d | %d | %d | %d |" % (
            tag, a["count"], d.get("count", "none"), own("group_heads_ok"), own("shape_ok"), own("eligible"),
            len(a["any_group_heads_ok"]), nf, nt, no, len(d.get("any_group_heads_ok", [])),
            len(a["any_shape_ok"]) + len(d.get("any_shape_ok", [])),
            len(a["any_eligible"]) + len(d.get("any_eligible", [])),
            a["n_apply_dense_amx_page"], a["n_is_dense_amx_page"], a["n_packed_amx_query"]))


main()
