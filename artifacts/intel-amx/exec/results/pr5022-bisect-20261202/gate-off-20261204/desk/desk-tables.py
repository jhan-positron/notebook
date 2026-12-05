#!/usr/bin/env python3
"""gate-off-20261204, desk read: print the facts of desk-facts.json (written by desk.py) as tables, and check the
sha256 and the size of the builds o and l against their build records build-<letter>.txt.

Words: build = one compiled rinzler (the tron server). Thread-local block = the per-thread variables of a build
(program header PT_TLS). Attention function = the compiled function apply_page_range of one model shape. Cell G =
Muse Glimmer, cell L = llama-3.1-8b. PV kernel = weights_times_v_128x4. P = its thread-local buffer.

Usage: python3 -B desk-tables.py <desk-facts.json>
"""
import json
import re
import sys

REC = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/build"
ORDER = ["C", "D", "g", "n", "o", "l"]
WHAT = {"C": "commit before PR 5022", "D": "PR 5022", "g": "PR without the gate line",
        "n": "PR without the gate line, one shared buffer", "o": "PR with return false in shape_ok",
        "l": "build o without the three 16-head instantiations"}


def n(x):
    return "none" if x is None else format(x, ",")


def main():
    d = json.load(open(sys.argv[1]))
    print("## 1. Identity")
    print("| Build | What | sha256 | Size (bytes) | PT_TLS memory (bytes) | Alignment | Rounded up | .symtab entries | Function symbols |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k in ORDER:
        b = d[k]
        print("| %s | %s | `%s` | %s | %s | %d | %s | %s | %s |" % (k, WHAT[k], b["sha256"], n(b["bytes"]), n(b["pt_tls"]["memory_bytes"]),
              b["pt_tls"]["alignment"], n(b["pt_tls"]["rounded_up"]), n(b["symtab_entries"]), n(b["function_symbols"])))
    print()
    print("Check against the build records:")
    for k in ("o", "l"):
        txt = open("%s/build-%s.txt" % (REC, k)).read()
        sha = re.search(r"^([0-9a-f]{64})  bin/rinzler$", txt, re.M).group(1)
        m = re.search(r"size of rinzler: (\d+) bytes; TLS segment: file size 0x([0-9a-f]+), memory size 0x([0-9a-f]+), alignment 0x([0-9a-f]+)", txt)
        b = d[k]
        ok = (sha == b["sha256"], int(m.group(1)) == b["bytes"], int(m.group(3), 16) == b["pt_tls"]["memory_bytes"])
        print("- build %s: record sha256 %s, size %s bytes, TLS memory size 0x%s = %d bytes. Measured equal: sha256 %s, size %s, TLS %s" % (
            k, sha, n(int(m.group(1))), m.group(3), int(m.group(3), 16), *("yes" if x else "NO" for x in ok)))
    print()
    print("## 2. Thread-local buffers of the PV kernel")
    print("| Build | Buffers: name, template argument, offset in the block, size (bytes) |")
    print("|---|---|")
    for k in ORDER:
        rows = ["`%s`, %s, offset %s, %s bytes" % (
            x["name"] if x["name"] == "P" else x["symbol"].replace("_ZN4tron15amx_attn_h128g4L21", "").rstrip("E"),
            "no template argument" if x["template_argument"] is None else "%d heads" % x["template_argument"], n(x["offset"]), n(x["bytes"]))
            for x in d[k]["pv_buffers"]]
        print("| %s | %s |" % (k, "; ".join(rows) or "none"))
    print()
    print("## 3. Compiled functions of the three AMX kernels (template argument: bytes)")
    print("| Build | pack_q_group_128x4 | qk_rowmajor_128x4 | weights_times_v_128x4 | Symbols with the 16-head argument | All functions of the namespace |")
    print("|---|---|---|---|---|---|")
    for k in ORDER:
        b = d[k]
        cells = []
        for name in ("pack_q_group_128x4", "qk_rowmajor_128x4", "weights_times_v_128x4"):
            cells.append("%d: %s" % (len(b["kernels"][name]), ", ".join(
                "%s %s" % ("no template" if f["template_argument"] is None else "%d heads" % f["template_argument"], n(f["bytes"])) for f in b["kernels"][name])))
        six = b["symbols_with_16_head_argument"]
        print("| %s | %s | %s | %s | %d (%d functions, %d thread-local objects) | %d |" % (
            k, *cells, len(six), sum(1 for s in six if s["type"] == 2), sum(1 for s in six if s["type"] == 6), len(b["namespace_functions"])))
    print()
    print("## 4. Symbols of the gate functions")
    print("| Build | group_heads_ok itself (.symtab + .dynsym) | shape_ok itself | eligible itself | Symbols with group_heads_ok anywhere in the name | with shape_ok anywhere | with eligible anywhere |")
    print("|---|---|---|---|---|---|---|")
    for k in ORDER:
        g, a = d[k]["gate_symbols_by_prefix"], d[k]["symbols_with_the_gate_name_anywhere"]
        print("| %s | %s | %s | %s | %s | %s | %s |" % (
            k, *("%d + %d" % (g[x][".symtab"], g[x][".dynsym"]) for x in ("group_heads_ok", "shape_ok", "eligible")),
            *("%d + %d" % (a[x][".symtab"], a[x][".dynsym"]) for x in ("group_heads_ok", "shape_ok", "eligible"))))
    print()
    for cell, title in (("G", "Muse Glimmer"), ("L", "llama-3.1-8b")):
        print("## 5%s. The attention function of %s (cell %s)" % ("a" if cell == "G" else "b", title, cell))
        print("| Build | Address | Address modulo 64 / 4,096 | Size (bytes) | Instructions | Frame (bytes) | s_pages | dot_q | Loop per key token: instructions (padding), start offset | Direct calls | Indirect calls | Calls into tron::amx_attn_h128g4 | Names |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for k in ORDER:
            a = d[k]["attention"][cell]
            t = a["loop_per_key_token"]
            print("| %s | %s | %d / %d | %s | %s | %s | %s | %s | %s | %d | %d | %d | %s |" % (
                k, a["address_hex"], a["address_mod_64"], a["address_mod_4096"], n(a["bytes"]), n(a["instructions"]), n(a["frame_bytes"]),
                a["s_pages"], a["dot_q"], ("%d (%d), +0x%x" % (t["instructions"], t["nops"], t["head"])) if t else "not found",
                a["direct_calls"], a["indirect_calls"], a["calls_into_amx_namespace"]["count"],
                ", ".join(a["calls_into_amx_namespace"]["names"]) or "none"))
        print()
    print("## 5c. All copies of apply_page_range (one per hardware layout): size in bytes")
    print("| Build | Muse Glimmer | llama-3.1-8b |")
    print("|---|---|---|")
    for k in ORDER:
        c = d[k]["apply_page_range_copies"]
        print("| %s | %s | %s |" % (k, ", ".join("%s at %s (%s)" % (n(x["bytes"]), x["address"], x["layout"]) for x in c["Muse Glimmer"]),
                                   ", ".join("%s at %s (%s)" % (n(x["bytes"]), x["address"], x["layout"]) for x in c["llama-3.1-8b"])))
    print()
    print("## 6. References to the functions of the namespace tron::amx_attn_h128g4 from other code")
    print("Per function: calls + jumps + other 32-bit relative references from other code / 8-byte address values in the data")
    print("sections / relocation entries with that addend. Search: %s; %d data sections; %s." % (
        ", ".join(d["o"]["reference_search"]["executable_sections"]), d["o"]["reference_search"]["data_sections_searched"],
        ", ".join(d["o"]["reference_search"]["rela_sections"])))
    names = []
    for k in ORDER:
        for r in d[k]["references"]:
            if r["function"] not in names:
                names.append(r["function"])
    print("| Function | " + " | ".join(ORDER) + " |")
    print("|---|" + "---|" * len(ORDER))
    for name in names:
        row = []
        for k in ORDER:
            r = [x for x in d[k]["references"] if x["function"] == name]
            if not r:
                row.append("no such function")
            else:
                r = r[0]
                row.append("%d + %d + %d / %d / %d" % (r["calls"], r["jumps"], r["other_rel32"], r["address_values_in_data"], r["relocation_entries"]))
        print("| %s | %s |" % (name, " | ".join(row)))
    print()
    print("Holders of the references (the function that holds the call), per build:")
    for k in ORDER:
        print("- build %s:" % k)
        for r in d[k]["references"]:
            by = {}
            for h in r["holders"]:
                kind = "apply_page_range" if "16apply_page_rangeI" in h["holder_marks"] else ("constructor of self_attention::state" if "5stateE" in h["holder_tail"] and "C2E" in h["holder_tail"] else h["holder_head"][:50])
                model = "Muse Glimmer" if "Muse_Glimmer" in h["holder_marks"] else ("llama-3.1-8b" if "3llmI" in h["holder_marks"] else "no model mark")
                by[(model, kind, h["kind"])] = by.get((model, kind, h["kind"]), 0) + 1
            if by:
                print("    - %s: %s" % (r["function"], "; ".join("%d %s from %s of %s" % (c, kk[2], kk[1], kk[0]) for kk, c in sorted(by.items()))))
    print()


if __name__ == "__main__":
    main()
