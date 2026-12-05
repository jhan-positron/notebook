#!/usr/bin/env python3
"""Whole code, function by function, between two builds. Own tool of the verify step; no tool of the record.
One objdump run per build over .text (-d -M intel --no-show-raw-insn -j .text), read as a stream. Every
instruction goes to the function symbol range that holds its address (ranges from readelf -sW; they do not
overlap). The listing of a function is normalised: a jump or call target inside the function becomes its distance
from the function start, a target outside becomes the symbol name that objdump prints (the .llvm number cut), a
rip-relative operand becomes [rip+D] and its note is dropped. Every other constant stays.
Functions are matched by name (.llvm number cut; equal names in address order).
Usage: v_whole.py A-B [A-B ...]"""
import sys, os, re, subprocess, collections, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis, vsyms
# a jump can carry a prefix word (objdump prints for example "ds jne ..."): the prefix stays part of the operation
BR = re.compile(r"^((?:(?:ds|cs|es|ss|fs|gs|bnd|notrack|data16|addr32|repz|repnz|rep|lock) )*(?:call|j\w+|loop\w*|xbegin))\s+([0-9a-f]+) <(.*)>$")
NOTE = re.compile(r"\s*# [0-9a-f]+ <.*>$")
RIP = re.compile(r"\[rip[+-]0x[0-9a-f]+\]")
LLVM = re.compile(r"\.llvm\.\d+")
def read(tag):
    cachef = f"{vsyms.SC}/whole-{tag}.pickle"
    if os.path.exists(cachef):
        return pickle.load(open(cachef, "rb"))
    t0 = time.time()
    st = vdis.symtab(tag)
    rng = sorted(set((s["value"], s["size"]) for s in st if s["type"] == "FUNC" and s["ndx"] == "15" and s["size"] > 0))
    starts = [r[0] for r in rng]; ends = [r[0] + r[1] for r in rng]
    lists = [[] for _ in rng]
    p = subprocess.Popen(["objdump", "-d", "-M", "intel", "--no-show-raw-insn", "-j", ".text", vdis.path(tag)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1 << 20)
    idx = 0; n = len(rng); total = 0; outside = 0
    for line in p.stdout:
        c = line.find(":\t")
        if c < 0 or line[0] != " ":
            continue
        try:
            a = int(line[:c], 16)
        except ValueError:
            continue
        t = line[c + 2:].rstrip()
        total += 1
        while idx + 1 < n and starts[idx + 1] <= a:
            idx += 1
        if not (starts[idx] <= a < ends[idx]):
            outside += 1; continue
        if "<" in t:
            m = BR.match(t)
            if m:
                tgt = int(m.group(2), 16)
                if starts[idx] <= tgt < ends[idx]:
                    t = f"{m.group(1)} F+0x{tgt - starts[idx]:x}"
                else:
                    t = f"{m.group(1)} <{LLVM.sub('.llvm.N', m.group(3))}>"
            else:
                t = NOTE.sub("", t)
        if "[rip" in t:
            t = RIP.sub("[rip+D]", t)
        lists[idx].append(t)
    p.wait()
    res = {"ranges": {rng[i]: "\n".join(lists[i]) for i in range(n)}, "instructions": total, "outside": outside, "seconds": time.time() - t0}
    pickle.dump(res, open(cachef, "wb"), protocol=4)
    return res
def by_name(tag):
    d = collections.defaultdict(list)
    for s in sorted([s for s in vdis.symtab(tag) if s["type"] == "FUNC" and s["ndx"] != "UND"], key=lambda s: s["value"]):
        d[vsyms.cut_llvm(s["name"])].append(s)
    return d
HEX = re.compile(r"0x[0-9a-f]+")
if __name__ == "__main__":
    for pair in sys.argv[1:]:
        a, b = pair.split("-")
        RA, RB = read(a), read(b)
        print(f"== whole code, build {a} against build {b}: instructions read {RA['instructions']} and {RB['instructions']} (outside every function symbol: {RA['outside']} and {RB['outside']}); objdump and reading took {RA['seconds']:.0f} s and {RB['seconds']:.0f} s (0 = taken from the cache of this step)")
        A, B = by_name(a), by_name(b)
        matched = equal = size_diff = 0; differ = []; nolist = 0
        for nme in set(A) & set(B):
            for x, y in zip(A[nme], B[nme]):
                matched += 1
                la = RA["ranges"].get((x["value"], x["size"])); lb = RB["ranges"].get((y["value"], y["size"]))
                if la is None or lb is None:
                    nolist += 1
                    if x["size"] == y["size"]: equal += 1
                    continue
                if x["size"] != y["size"]: size_diff += 1
                if la == lb and x["size"] == y["size"]: equal += 1
                else: differ.append((nme, x, y, la, lb))
        print(f"   matched function symbols: {matched}; equal in size and in every instruction: {equal} (of them without a listing, size 0 or outside .text: {nolist}); differ: {len(differ)}, of them with another size: {size_diff}")
        # what differs
        cls = collections.Counter(); lines_2048 = 0; pairs_2048 = 0; other = []; delta = collections.Counter()
        for nme, x, y, la, lb in differ:
            xa, xb = la.split("\n"), lb.split("\n")
            if len(xa) != len(xb):
                cls["another instruction count"] += 1; other.append(nme); continue
            ok = True; nl = 0
            for p, q in zip(xa, xb):
                if p == q: continue
                nl += 1
                if HEX.sub("K", p) != HEX.sub("K", q):
                    ok = False; break
                ds = [int(u, 16) - int(v, 16) for u, v in zip(HEX.findall(p), HEX.findall(q)) if u != v]
                for dd in ds: delta[dd] += 1
                if not ds or any(abs(dd) != 2048 for dd in ds): ok = False
            if ok:
                cls["same instructions, the differing lines differ only in a constant 2048 apart"] += 1; pairs_2048 += 1; lines_2048 += nl
            else:
                cls["same instruction count, another kind of difference"] += 1; other.append(nme)
        print(f"   the differing functions by kind: {dict(cls)}; lines with a constant 2048 apart: {lines_2048} in {pairs_2048} function pairs")
        print(f"   constant differences seen in lines that differ only in constants (difference: lines), 6 most frequent: {delta.most_common(6)}")
        for nme in other[:12]:
            print(f"      other difference: {nme[:70]} ... {nme[-60:] if len(nme) > 130 else ''}")
        if len(other) > 12: print(f"      ... and {len(other) - 12} more")
