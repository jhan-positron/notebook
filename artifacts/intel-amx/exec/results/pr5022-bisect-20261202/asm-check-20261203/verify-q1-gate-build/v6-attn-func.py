#!/usr/bin/env python3
"""Verifier check 6: the attention function (apply_page_range) of Muse Glimmer, own method.
Symbols come from my own .symtab reader (v5-funcs-<build>.txt). The code comes from objdump of the address range
only, in AT&T syntax with raw bytes (the record tools use Intel syntax without raw bytes). Call targets are
resolved against my own function list, not against the labels that objdump prints.
For each of the three copies of the function (one per hardware layout) it prints: address, size, instructions,
frame (sub $N,%rsp and the and-mask of the stack pointer), all call instructions with their target functions,
and the direct jumps that leave the function (tail calls).
Usage: v6-attn-func.py NAME=<build>=<function list> ...   (writes the listing of the tp4_min512 copy beside it)"""
import bisect, hashlib, os, re, subprocess, sys
OUT = os.path.dirname(os.path.abspath(__file__))
def demangle(n):
    r = subprocess.run(["c++filt", n], capture_output=True, text=True).stdout.strip()
    return r
for arg in sys.argv[1:]:
    name, path, flist = arg.split("=")
    funcs = []
    for line in open(flist):
        a, s, n = line.rstrip("\n").split(" ", 2); funcs.append((int(a, 16), int(s), n))
    addrs = [f[0] for f in funcs]
    def owner(t):
        i = bisect.bisect_right(addrs, t) - 1
        if i >= 0 and funcs[i][0] <= t < funcs[i][0] + max(funcs[i][1], 1): return funcs[i]
        return None
    kern = [f for f in funcs if f[2].startswith("_ZN4tron14self_attention") and "16apply_page_rangeI" in f[2] and "Muse_Glimmer" in f[2]]
    print("=== build %s: %s" % (name, path))
    print("    Muse Glimmer apply_page_range function symbols (names that START with tron::self_attention, so no lambda and no helper): %d" % len(kern))
    for addr, size, sym in kern:
        layout = re.search(r"8hardware\d*([a-z0-9_]*tensor)ENS4_7btensor", sym)
        layout = layout.group(1) if layout else "?"
        out = subprocess.run(["objdump", "-d", "--start-address=%d" % addr, "--stop-address=%d" % (addr + size), path],
                             capture_output=True, text=True).stdout
        ins = []
        for line in out.splitlines():
            m = re.match(r"\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*\t(.*)", line)
            if m: ins.append((int(m.group(1), 16), m.group(2).strip(), re.sub(r"\s+", " ", m.group(3).strip())))
            # a line with raw bytes only continues the instruction above it; it is not counted
        nbytes = sum(len(b.split()) for _, b, _ in ins)
        cont = sum(len(l.split("\t")[1].split()) for l in out.splitlines() if re.match(r"\s*[0-9a-f]+:\t[0-9a-f ]+\s*$", l))
        sub = next((int(m.group(1), 16) for _, _, t in ins[:40] for m in [re.match(r"sub \$0x([0-9a-f]+),%rsp$", t)] if m), None)
        andm = next((m.group(1) for _, _, t in ins[:40] for m in [re.match(r"and \$(0x[0-9a-f]+|-?\d+),%rsp$", t)] if m), None)
        pushes = sum(1 for _, _, t in ins[:12] if t.startswith("push"))
        calls = [(a, t) for a, _, t in ins if t.startswith("call")]
        direct = {}; indirect = 0
        for a, t in calls:
            m = re.match(r"call\w* ([0-9a-f]+)", t)
            if not m: indirect += 1; continue
            tg = int(m.group(1), 16); o = owner(tg)
            key = (o[2] if o and o[0] == tg else ("inside %s" % o[2] if o else "no function symbol at 0x%x (for example a PLT entry)" % tg))
            direct[key] = direct.get(key, 0) + 1
        jumps_out = {}
        for a, _, t in ins:
            m = re.match(r"j\w+ ([0-9a-f]+)", t)
            if m:
                tg = int(m.group(1), 16)
                if not (addr <= tg < addr + size):
                    o = owner(tg); key = o[2] if o else "0x%x" % tg; jumps_out[key] = jumps_out.get(key, 0) + 1
        gate = sum(c for k, c in direct.items() if "group_heads_ok" in k.split("apply_page_range")[0][:0] or re.search(r"14group_heads_okEm$|8shape_okEmm$|8eligibleI", k))
        amx = {k: c for k, c in direct.items() if k.startswith("_ZN4tron15amx_attn_h128g4")}
        sha = hashlib.sha256("\n".join(b for _, b, _ in ins).encode()).hexdigest()[:16]
        print("  copy %-18s at 0x%x, %d bytes (address modulo 64: %d)" % (layout, addr, size, addr % 64))
        print("     instructions %d (raw bytes on instruction lines %d + continuation lines %d = %d); sha256 of the raw byte text %s" % (len(ins), nbytes, cont, nbytes + cont, sha))
        print("     frame: sub $%s,%%rsp; and-mask of rsp %s; pushes in the first 12 instructions %d" % (sub, andm, pushes))
        print("     call instructions %d: direct %d to %d different targets, indirect %d; jumps that leave the function %d" % (
            len(calls), sum(direct.values()), len(direct), indirect, sum(jumps_out.values())))
        print("     calls of a gate function (group_heads_ok, shape_ok, eligible as a function of its own): %d" % gate)
        print("     calls of functions of the namespace tron::amx_attn_h128g4: %d" % sum(amx.values()))
        for k, c in sorted(amx.items()): print("        %d x %s" % (c, (demangle(k) or k)[:150]))
        if "tp4_min512" in layout:
            with open(os.path.join(OUT, "v6-listing-%s-tp4_min512.txt" % name), "w") as f: f.write(out)
            with open(os.path.join(OUT, "v6-calls-%s-tp4_min512.txt" % name), "w") as f:
                for k, c in sorted(direct.items(), key=lambda x: -x[1]): f.write("%d x %s\n" % (c, (demangle(k) or k)[:300]))
                for k, c in sorted(jumps_out.items()): f.write("jump out: %d x %s\n" % (c, k[:300]))
