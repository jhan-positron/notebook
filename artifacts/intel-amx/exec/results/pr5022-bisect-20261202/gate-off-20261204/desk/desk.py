#!/usr/bin/env python3
"""gate-off-20261204, desk read: the facts of the builds o and l, with the builds g, n, C and D as the comparison.

Words: tron = the inference program under test. rinzler = its production server. Build = one compiled rinzler.
PR 5022 = the tron merge commit 67a380d9c0. AMX = the tile-matrix instructions of the Intel CPU. Gate = the
compile-time function shape_ok() in h/tron/kernels/amx_attn_iface.hpp. Build o = PR 5022 with "return false" in
shape_ok. Build l = build o without the three explicit instantiations for 16 heads in src/tron/kernels/amx_attn.cpp.
Build g = PR 5022 without the gate line. Build n = build g with one shared buffer. Build C = the commit before the
PR. Build D = the PR. Attention function = the compiled function apply_page_range of one model shape, the copy that
the test runs (kernel-pair.py of the record finds it: cell G = Muse Glimmer, cell L = llama-3.1-8b).
Thread-local block = the per-thread variables of a build (program header PT_TLS).

The script reuses the functions of the record tools by import (asm-check.py, kernel-pair.py, tls_read.py). It does
not run asm-check.py, and it writes only into its own folder. One heavy command at a time.

Per build it reads:
  1. sha256, size, thread-local block (PT_TLS memory bytes, alignment)
  2. .symtab and .dynsym: symbols of the gate functions themselves, every symbol of the namespace
     tron::amx_attn_h128g4, the compiled functions of the three AMX kernels, every symbol with the 16-head argument
  3. every thread-local symbol (name, offset, size), and the buffers of the PV kernel (names that end in E1P)
  4. the attention function of cell G and of cell L: size, instructions, frame, frame bytes of s_pages and dot_q,
     loop per key token, direct and indirect calls, calls into the namespace
  5. all copies of apply_page_range of both models (three hardware layouts each): address and size
  6. references to every function of the namespace: 32-bit relative references in the executable sections
     (call, jump, other), 8-byte address values in the data sections, relocation entries with that addend
     (the method of asm-check-20261203/verify-q3-second-p/v_refs.py)

Usage: python3 -B desk.py <output json> LETTER=<rinzler> [LETTER=<rinzler> ...]
"""
import bisect
import importlib.util
import json
import mmap
import os
import re
import struct
import sys

import numpy as np

sys.dont_write_bytecode = True
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
NS = "_ZN4tron15amx_attn_h128g4"
NS_LOCAL = "_ZZN4tron15amx_attn_h128g4"
KERNELS = {"pack_q_group_128x4": NS + "18pack_q_group_128x4", "qk_rowmajor_128x4": NS + "17qk_rowmajor_128x4",
           "weights_times_v_128x4": NS + "21weights_times_v_128x4"}


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REC, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def sections(mm):
    e_shoff = struct.unpack_from("<Q", mm, 40)[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", mm, 58)
    sh = []
    for i in range(e_shnum):
        n, t, fl, addr, off, size, link, info, al, ent = struct.unpack_from("<IIQQQQIIQQ", mm, e_shoff + i * e_shentsize)
        sh.append(dict(n=n, type=t, flags=fl, addr=addr, off=off, size=size, link=link))
    base = sh[e_shstrndx]["off"]
    for s in sh:
        s["name"] = mm[base + s["n"]:mm.find(b"\0", base + s["n"])].decode()
    return sh


def references(path, targets, funcs):
    """{address: {"rel32": [(place, kind, holder name)], "data": n, "rela": n}} for every address of targets.
    funcs: sorted list of (address, size, name) of the function symbols."""
    fh = open(path, "rb")
    mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    sh = sections(mm)
    starts = [f[0] for f in funcs]
    execs = [s for s in sh if s["flags"] & 4 and s["type"] != 8]
    datas = [s for s in sh if not (s["flags"] & 4) and s["type"] != 8 and s["flags"] & 2 and s["size"] >= 8]
    relas = [s for s in sh if s["type"] == 4 and s["flags"] & 2]
    res = {t: {"rel32": [], "data": 0, "rela": 0} for t in targets}
    for s in execs:
        a = np.frombuffer(mm, dtype=np.uint8, count=s["size"], offset=s["off"])
        n = a.size - 3
        if n <= 0:
            continue
        v = (a[0:n].astype(np.uint32) | (a[1:n + 1].astype(np.uint32) << 8)
             | (a[2:n + 2].astype(np.uint32) << 16) | (a[3:n + 3].astype(np.uint32) << 24))
        # the address that a 32-bit relative value at byte p points to: value + address of p + 4 (modulo 2^32)
        v += (np.arange(n, dtype=np.uint64) + np.uint64(s["addr"] + 4)).astype(np.uint32)
        for t in targets:
            for i in np.nonzero(v == np.uint32(t))[0]:
                i = int(i)
                p = s["addr"] + i
                pre = bytes(mm[s["off"] + i - 2:s["off"] + i]).hex() if i >= 2 else ""
                kind = {"e8": "call", "e9": "jump"}.get(pre[2:4], "other (2 bytes before: %s)" % pre)
                k = bisect.bisect_right(starts, p) - 1
                holder = None
                if k >= 0 and funcs[k][0] <= p < funcs[k][0] + max(funcs[k][1], 1):
                    holder = funcs[k]
                res[t]["rel32"].append({"place": "0x%x" % (p - 1), "section": s["name"], "kind": kind,
                                        "holder_address": "0x%x" % holder[0] if holder else None,
                                        "holder_bytes": holder[1] if holder else None,
                                        "holder": holder[2] if holder else None})
        del v, a
    for t in targets:
        pat = struct.pack("<Q", t)
        for s in datas:
            start = s["off"]
            while True:
                j = mm.find(pat, start, s["off"] + s["size"])
                if j < 0:
                    break
                res[t]["data"] += 1
                start = j + 1
        for s in relas:
            a = np.frombuffer(mm, dtype=np.int64, count=s["size"] // 8, offset=s["off"])
            res[t]["rela"] += int((a[2::3] == t).sum())
            del a
    info = {"executable_sections": ["%s (%d bytes)" % (s["name"], s["size"]) for s in execs],
            "data_sections_searched": len(datas), "rela_sections": [s["name"] for s in relas]}
    return res, info


def marks(name):
    return [m for m in ("Muse_Glimmer", "3llmI", "tp4_min512_tensor", "tp2_min1k_tensor", "16apply_page_rangeI",
                        "for_each_range_run", "amx_attn_h128g4") if m in name]


def attention(kp, ac, path, cell, by_address):
    start, size, name = kp.kernel_symbol(path, cell)        # heavy: nm
    L = kp.listing(path, start, size)                        # heavy: objdump of one address range
    frame, align = kp.frame(L)
    lo, hi, ndots = kp.dot_loop(L)
    s_text, q_text, nstores, nloads = kp.array_access(L, lo, hi)
    tok = kp.token_loop(L, lo, hi)
    direct, indirect, into, other_calls = 0, 0, [], 0
    for _, t in L:
        if t.startswith("call"):
            m = re.match(r"call ([0-9a-f]+) <", t)
            if not m:
                indirect += 1
                continue
            direct += 1
            if int(m.group(1), 16) in by_address:
                into.append(ac.shown(*ac.short(by_address[int(m.group(1), 16)])))
    jumps_into = 0
    for _, t in L:
        m = re.match(r"j\w+ ([0-9a-f]+) <", t)
        if m and int(m.group(1), 16) in by_address:
            jumps_into += 1
    return {"symbol_length": len(name), "marks": marks(name), "address": start, "address_hex": "0x%x" % start,
            "address_mod_64": start % 64, "address_mod_4096": start % 4096, "bytes": size, "instructions": len(L),
            "frame_bytes": frame, "frame_alignment": align,
            "s_pages": s_text, "dot_q": q_text, "s_pages_frame_byte": ac.frame_byte(s_text), "dot_q_frame_byte": ac.frame_byte(q_text),
            "dot_block": {"from": L[lo][0], "to": L[hi][0], "dot_products": ndots, "score_stores": nstores, "query_loads": nloads},
            "fills": list(kp.fills(L)),
            "loop_per_key_token": tok,
            "loop_per_key_token_address": (start + tok["head"]) if tok else None,
            "direct_calls": direct, "indirect_calls": indirect,
            "calls_into_amx_namespace": {"count": len(into), "names": into}, "jumps_into_amx_namespace": jumps_into}


def read_build(kp, ac, tls_read, letter, path):
    print("build %s: sha256 ..." % letter, flush=True)
    digest, size = ac.sha256(path)
    (tls_file, tls_mem, tls_align), tls_syms = tls_read.read(path, 0)
    print("build %s: symbol tables ..." % letter, flush=True)
    tables = ac.symbol_tables(path)
    symtab = tables[".symtab"]
    gate = {key: {t: sum(1 for row in tables[t] if row[0].startswith(prefix)) for t in (".symtab", ".dynsym")}
            for key, prefix in ac.GATE.items()}
    gate_substring = {key: {t: sum(1 for row in tables[t] if key in row[0]) for t in (".symtab", ".dynsym")}
                      for key in ("group_heads_ok", "shape_ok", "eligible")}
    ns_syms = sorted(set(row for row in symtab if "amx_attn_h128g4" in row[0]), key=lambda r: (r[1], r[2]))
    ns_functions = sorted(set(row for row in symtab if row[1] == 2 and row[0].startswith(NS)), key=lambda r: r[2])
    by_address = {}
    for row in ns_functions:
        by_address.setdefault(row[2], row[0])
    kernels = {}
    for kname, prefix in KERNELS.items():
        kernels[kname] = [{"template_argument": ac.short(row[0])[1], "bytes": row[3], "address": "0x%x" % row[2], "symbol": row[0]}
                          for row in ns_functions if row[0].startswith(prefix)]
    sixteen = [{"type": row[1], "value": row[2], "bytes": row[3], "symbol": row[0]}
               for row in sorted(set(symtab)) if "amx_attn_h128g4" in row[0] and "ILm16E" in row[0]]
    buffers = []
    for value, sz, name in tls_syms:
        if name.startswith(ac.PV_LOCAL) and name.endswith("E1P"):
            buffers.append({"name": "P", "template_argument": ac.short("_" + name[2:])[1], "offset": value, "bytes": sz, "symbol": name})
        elif name.startswith(ac.PV_LOCAL) or name == ac.ONE_BUFFER or "amx_attn_h128g4" in name:
            buffers.append({"name": "other thread-local symbol of the namespace", "template_argument": None, "offset": value, "bytes": sz, "symbol": name})
    funcs = sorted(set((row[2], row[3], row[0]) for row in symtab if row[1] == 2 and row[2]))
    copies = {}
    for model, mark in (("Muse Glimmer", "Muse_Glimmer"), ("llama-3.1-8b", "3llmI")):
        rows = []
        for addr, sz, name in funcs:
            if "16apply_page_rangeI" in name and mark in name:
                tail = name[name.index("16apply_page_rangeI"):]
                if "for_each_range_run" in name or "perfetto" in name or "ENKUl" in tail or "clE" in tail:
                    continue
                layout = "tp4_min512_tensor" if "tp4_min512_tensor" in name else ("tp2_min1k_tensor" if "tp2_min1k_tensor" in name else "no layout mark")
                rows.append({"address": "0x%x" % addr, "bytes": sz, "layout": layout, "symbol_length": len(name)})
        copies[model] = rows
    att = {}
    for cell in ("G", "L"):
        print("build %s: attention function of cell %s ..." % (letter, cell), flush=True)
        att[cell] = attention(kp, ac, path, cell, by_address)
    print("build %s: references ..." % letter, flush=True)
    targets = [row[2] for row in ns_functions]
    refs, info = references(path, targets, funcs)
    ref_rows = []
    for row in ns_functions:
        r = refs[row[2]]
        own = [x for x in r["rel32"] if x["holder_address"] == "0x%x" % row[2]]
        outside = [x for x in r["rel32"] if x["holder_address"] != "0x%x" % row[2]]
        ref_rows.append({"function": ac.shown(*ac.short(row[0])), "address": "0x%x" % row[2], "bytes": row[3], "symbol": row[0],
                         "rel32_from_other_code": len(outside), "rel32_from_itself": len(own),
                         "calls": sum(1 for x in outside if x["kind"] == "call"), "jumps": sum(1 for x in outside if x["kind"] == "jump"),
                         "other_rel32": sum(1 for x in outside if x["kind"] not in ("call", "jump")),
                         "address_values_in_data": r["data"], "relocation_entries": r["rela"],
                         "holders": [{"place": x["place"], "kind": x["kind"], "holder_address": x["holder_address"], "holder_bytes": x["holder_bytes"],
                                      "holder_marks": marks(x["holder"] or ""), "holder_head": (x["holder"] or "no function symbol")[:90],
                                      "holder_tail": (x["holder"] or "")[-60:]} for x in outside]})
    return {"letter": letter, "path": path, "sha256": digest, "bytes": size,
            "pt_tls": {"file_bytes": tls_file, "memory_bytes": tls_mem, "alignment": tls_align,
                       "rounded_up": -(-tls_mem // tls_align) * tls_align},
            "symtab_entries": len(symtab), "dynsym_entries": len(tables[".dynsym"]),
            "function_symbols": len(funcs),
            "gate_symbols_by_prefix": gate, "symbols_with_the_gate_name_anywhere": gate_substring,
            "namespace_symbols": [{"type": r[1], "value": r[2], "bytes": r[3], "symbol": r[0]} for r in ns_syms],
            "namespace_functions": [{"function": ac.shown(*ac.short(r[0])), "address": "0x%x" % r[2], "bytes": r[3]} for r in ns_functions],
            "kernels": kernels, "symbols_with_16_head_argument": sixteen, "pv_buffers": buffers,
            "tls_symbols": [{"offset": v, "bytes": sz, "symbol": name} for v, sz, name in tls_syms],
            "apply_page_range_copies": copies, "attention": att,
            "references": ref_rows, "reference_search": info}


def main():
    out = sys.argv[1]
    kp = module("kernel_pair", "kernel-pair.py")
    ac = module("asm_check", "asm-check.py")
    tls_read = module("tls_read", "tls_read.py")
    doc = {}
    if os.path.exists(out):
        doc = json.load(open(out))
    for item in sys.argv[2:]:
        letter, path = item.split("=", 1)
        doc[letter] = read_build(kp, ac, tls_read, letter, path)
        with open(out, "w") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
    print("written: %s (%d builds)" % (out, len(doc)))


if __name__ == "__main__":
    main()
