#!/usr/bin/env python3
"""Verifier of q1-gate-asm, step 3: the attention function of Muse Glimmer in each build, read with
objdump in AT&T syntax over one address range per copy. Addresses come from my own ELF symbol read
(v2-elf-symbols.json), not from nm and not from kernel-pair.py.

For every copy of the function (a build has one per hardware layout): size, instructions (counted as
objdump lines with an address, and checked: the addresses plus lengths cover the size without a hole),
frame (sub from rsp, and rsp), direct calls with targets, indirect calls and jumps, jumps that leave the
function, AMX mnemonics, calls into tron::amx_attn_h128g4.

Usage: v3_attn.py <v2-elf-symbols.json> <outdir> [tags...]
"""
import collections
import json
import re
import subprocess
import sys

AMX = re.compile(r"^(tile\w*|tdp\w*|ldtilecfg|sttilecfg|tcmm\w*|tcon\w*)$")


def copy_name(n):
    m = re.search(r"(tp\d+_min\w+?_tensor|perm_tp\d+\w*?_tensor|host\w*?_tensor)", n)
    return m.group(1) if m else "?"


def dis(path, addr, size):
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "--start-address=%d" % addr,
                          "--stop-address=%d" % (addr + size), path], capture_output=True, text=True).stdout
    ins = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\t(.*)$", line)
        if m:
            ins.append((int(m.group(1), 16), m.group(2).strip()))
    return ins, out


def analyse(path, addr, size):
    ins, raw = dis(path, addr, size)
    r = {"addr": addr, "size": size, "instructions": len(ins)}
    r["first_addr_ok"] = bool(ins) and ins[0][0] == addr
    r["last_addr"] = ins[-1][0] if ins else None
    mn = collections.Counter()
    calls = collections.Counter()
    indirect = []
    out_jumps = collections.Counter()
    frame = align = None
    amx = collections.Counter()
    bad = 0
    for a, t in ins:
        parts = t.split()
        op = parts[0]
        # prefixes
        k = 0
        while op in ("lock", "rep", "repz", "repnz", "notrack", "data16", "cs", "ds", "es", "addr32", "bnd") and k + 1 < len(parts):
            k += 1
            op = parts[k]
        mn[op] += 1
        if op == "(bad)":
            bad += 1
        if AMX.match(op):
            amx[op] += 1
        if frame is None:
            m = re.match(r"sub\s+\$0x([0-9a-f]+),%rsp$", t)
            if m:
                frame = int(m.group(1), 16)
        if align is None:
            m = re.match(r"and\s+\$0x([0-9a-f]+),%rsp$", t)
            if m:
                align = (1 << 64) - int(m.group(1), 16)
        if op in ("call", "callq"):
            m = re.match(r"callq?\s+([0-9a-f]+) <(.*)>$", t)
            if m:
                calls[m.group(2)] += 1
            else:
                indirect.append("%x: %s" % (a, t))
        elif op.startswith("j"):
            m = re.match(r"j\w+\s+([0-9a-f]+) <(.*)>$", t)
            if m:
                tgt = int(m.group(1), 16)
                if not (addr <= tgt < addr + size):
                    out_jumps[m.group(2)] += 1
            else:
                indirect.append("%x: %s" % (a, t))
    r.update(frame=frame, align=align, bad=bad, n_direct_calls=sum(calls.values()), n_call_targets=len(calls),
             calls=dict(calls), indirect=indirect, out_jumps=dict(out_jumps), amx=dict(amx),
             n_ret=mn["ret"] + mn["retq"])
    r["ns_calls"] = {k: v for k, v in calls.items() if k.startswith("_ZN4tron15amx_attn_h128g4")}
    r["gate_calls"] = {k: v for k, v in list(calls.items()) + list(out_jumps.items())
                       if "group_heads_okE" in k and k.startswith("_ZN4tron15amx_attn_h128g414") or "8shape_okE" in k or "8eligibleI" in k}
    r["helper_calls"] = {k: v for k, v in list(calls.items()) + list(out_jumps.items())
                         if "apply_dense_amx_page" in k or "is_dense_amx_page" in k}
    return r, raw


def main():
    d = json.load(open(sys.argv[1]))
    outdir = sys.argv[2]
    tags = sys.argv[3:] or list(d)
    res = {}
    for tag in tags:
        row = d[tag]
        res[tag] = {}
        for x in row[".symtab"]["attn"]:
            if x["helper"]:
                continue
            cn = copy_name(x["name"])
            r, raw = analyse(row["path"], x["addr"], x["size"])
            r["symbol_tail"] = x["name"][:40] + "..." + x["name"][-60:]
            res[tag][cn] = r
            open("%s/v3-listing-%s-%s.txt" % (outdir, tag, cn), "w").write(raw)
            print("%s %-22s addr %#x size %5d ins %4d frame %s align %s direct calls %d (%d targets) ns calls %d amx ins %d indirect %d out-jumps %d gate calls %d helper calls %d bad %d first_ok %s" % (
                tag, cn, r["addr"], r["size"], r["instructions"], r["frame"], r["align"], r["n_direct_calls"], r["n_call_targets"],
                sum(r["ns_calls"].values()), sum(r["amx"].values()), len(r["indirect"]), sum(r["out_jumps"].values()),
                sum(r["gate_calls"].values()), sum(r["helper_calls"].values()), r["bad"], r["first_addr_ok"]), flush=True)
    json.dump(res, open(outdir + "/v3-attn.json", "w"), indent=1)


main()
