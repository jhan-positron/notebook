#!/usr/bin/env python3
"""gate-off-20261204, desk read: compare the whole code of two builds, function by function, as instructions.

Words: build = one compiled rinzler (the tron server). Section .text = the code of a build. Function symbol = a
name of the symbol table with the type "function", with its start address and its size. Listing = the instructions
of the code, printed by objdump.

Why: text-compare.py of the record compares the bytes of .text. It gives no answer when the two sections have
another size. This script compares the instructions of every function, so moved code does not count as changed.

Step "read" (one build, one objdump run over the whole section .text, about 9 million instructions):
  For every function symbol the script keeps the count of its instructions and two fingerprints of its listing:
  - "named": the address of a call or jump target is cut, the name of the target stays (objdump prints it as
    <function+offset>). The distance of a rip-relative operand is cut, with the comment that objdump adds.
    (rip-relative = an address given as a distance from the instruction.)
  - "masked": the call or jump target is cut too (level 0 of kernel-pair.py).
  A number ".llvm.<digits>" at the end of a Rust name is cut in both forms: it differs from build tree to build tree.
  A function symbol without a size (hand-written assembly) runs to the next function symbol. Instructions that
  lie in no function symbol are counted. Those of them that are not padding (nop, int3, ud2, hlt) get one common
  fingerprint, in the order of the addresses, with the targets cut.
Step "compare" (two result files): functions are matched by name (a name that occurs more than once: by the order
  of the addresses). The script prints how many matched functions have another size, another instruction count,
  another "masked" fingerprint, or only another "named" fingerprint, and it lists them.

Usage: python3 -B desk-disasm.py read LETTER <rinzler> <out json>
       python3 -B desk-disasm.py compare <first json> <second json> [--show 40]
"""
import collections
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
LLVM = re.compile(r"\.llvm\.\d+")
TARGET = re.compile(r"^((?:[a-z0-9.]+ )*?(?:j\w+|call|loop\w*|xbegin))\s+[0-9a-f]+ <(.*)>$")   # with prefixes, for example "gs jb"
RIP = re.compile(r"\[rip[+-]0x[0-9a-f]+\].*$")
SPACES = re.compile(r"\s+")
PADDING = re.compile(r"((data16|cs|ds|es) )*(nop\b.*|int3|xchg ax,ax|ud2|hlt)$")


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REC, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def cut(name):
    return LLVM.sub(".llvm.N", name)


def read(letter, path, out):
    ac = module("asm_check", "asm-check.py")
    t0 = time.time()
    rows = sorted(set((r[2], r[3], r[0]) for r in ac.symbol_tables(path)[".symtab"] if r[1] == 2 and r[2]))
    ends = {}
    for addr, size, _ in rows:
        ends[addr] = max(ends.get(addr, 0), addr + size)
    starts = sorted(ends)
    n = len(starts)
    sizeless = 0
    for i, addr in enumerate(starts):       # a function symbol without a size (hand-written assembly) runs to the next symbol
        if ends[addr] == addr:
            ends[addr] = starts[i + 1] if i + 1 < n else addr + (1 << 30)
            sizeless += 1
    result = {}                 # start address: [instructions, named fingerprint, masked fingerprint]
    idx, cur, cur_end = -1, None, 0
    hn = hm = None
    count = total = outside = outside_code = 0
    ho = hashlib.blake2b(digest_size=8)
    proc = subprocess.Popen(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "-j", ".text", path],
                            stdout=subprocess.PIPE, text=True, bufsize=1 << 20)
    for line in proc.stdout:
        if not line.startswith(" "):
            continue
        colon = line.find(":")
        if colon < 0:
            continue
        try:
            addr = int(line[:colon], 16)
        except ValueError:
            continue
        text = line[colon + 1:].strip()
        if not text:
            continue
        total += 1
        while idx + 1 < n and addr >= starts[idx + 1]:
            if cur is not None:
                result[cur] = [count, hn.hexdigest(), hm.hexdigest()]
            idx += 1
            cur, cur_end = starts[idx], ends[starts[idx]]
            hn, hm, count = hashlib.blake2b(digest_size=8), hashlib.blake2b(digest_size=8), 0
        text = SPACES.sub(" ", text)
        if cur is None or addr >= cur_end:
            outside += 1
            if not PADDING.match(text):
                outside_code += 1
                ho.update(RIP.sub("[rip+D]", TARGET.sub(r"\1 <T>", text)).encode())
                ho.update(b"\n")
            continue
        named = masked = text
        if text.endswith(">"):
            m = TARGET.match(text)
            if m:
                named = "%s <%s>" % (m.group(1), cut(m.group(2)))
                masked = "%s <T>" % m.group(1)
        if "[rip" in text:
            named = RIP.sub("[rip+D]", named)
            masked = RIP.sub("[rip+D]", masked)
        hn.update(named.encode())
        hn.update(b"\n")
        hm.update(masked.encode())
        hm.update(b"\n")
        count += 1
    if cur is not None:
        result[cur] = [count, hn.hexdigest(), hm.hexdigest()]
    rc = proc.wait()
    by = collections.defaultdict(list)
    for addr, size, name in rows:
        r = result.get(addr)
        by[cut(name)].append([addr, size] + (r if r else [0, "", ""]))
    for v in by.values():
        v.sort()
    doc = {"letter": letter, "path": path, "objdump_status": rc, "instructions_in_text": total,
           "instructions_outside_a_function_symbol": outside, "outside_not_padding": outside_code, "outside_fingerprint": ho.hexdigest(),
           "function_symbols_without_a_size": sizeless, "function_symbols": len(rows), "function_addresses": n,
           "seconds": round(time.time() - t0, 1), "functions": by}
    with open(out, "w") as f:
        json.dump(doc, f)
    print("build %s: objdump status %d, %d instructions in .text, %d outside a function symbol (%d of them are not padding, fingerprint %s), "
          "%d function symbols at %d addresses (%d addresses without a size), %.0f s -> %s" % (
              letter, rc, total, outside, outside_code, ho.hexdigest(), len(rows), n, sizeless, time.time() - t0, out))


def compare(fa, fb, show):
    a, b = json.load(open(fa)), json.load(open(fb))
    an, bn = a["letter"], b["letter"]
    A, B = a["functions"], b["functions"]
    print("=== the whole code, function by function: build %s against build %s ===" % (an, bn))
    for d in (a, b):
        print("build %s: %s; %d instructions in .text, %d function symbols; %d instructions outside a function symbol, %d of them not padding (fingerprint %s)" % (
            d["letter"], d["path"], d["instructions_in_text"], d["function_symbols"], d["instructions_outside_a_function_symbol"],
            d["outside_not_padding"], d["outside_fingerprint"]))
    print("instructions outside a function symbol that are not padding: %s" % (
        "equal in both builds (same count, same fingerprint with the targets cut)" if (a["outside_not_padding"], a["outside_fingerprint"]) == (b["outside_not_padding"], b["outside_fingerprint"]) else "DIFFERENT"))
    only_a = sorted(k for k in A if k not in B)
    only_b = sorted(k for k in B if k not in A)
    other_count = sorted(k for k in A if k in B and len(A[k]) != len(B[k]))
    pairs = [(x, y, k) for k in A if k in B and len(A[k]) == len(B[k]) for x, y in zip(A[k], B[k])]
    size = [(x, y, k) for x, y, k in pairs if x[1] != y[1]]
    ins = [(x, y, k) for x, y, k in pairs if x[2] != y[2]]
    masked = [(x, y, k) for x, y, k in pairs if x[4] != y[4]]
    named_only = [(x, y, k) for x, y, k in pairs if x[4] == y[4] and x[3] != y[3]]
    equal = sum(1 for x, y, k in pairs if x[3] == y[3] and x[1] == y[1])
    print("function names only in build %s: %d; only in build %s: %d; names with another count of copies: %d" % (an, len(only_a), bn, len(only_b), len(other_count)))
    for k in only_a[:show]:
        print("   only in %s: 0x%x, %d bytes, %d instructions: %s" % (an, A[k][0][0], A[k][0][1], A[k][0][2], k[:200]))
    for k in only_b[:show]:
        print("   only in %s: 0x%x, %d bytes, %d instructions: %s" % (bn, B[k][0][0], B[k][0][1], B[k][0][2], k[:200]))
    print("matched function symbols: %d" % len(pairs))
    print("   equal in size and in every instruction (call and jump targets by name, rip-relative distances cut): %d" % equal)
    print("   another size: %d; another instruction count: %d" % (len(size), len(ins)))
    print("   another listing with the call and jump targets cut (the instructions themselves differ): %d" % len(masked))
    print("   the same instructions, and only the name or the offset of a call or jump target differs: %d" % len(named_only))
    for title, rows in (("another listing with the targets cut", masked), ("only a target differs", named_only)):
        for x, y, k in sorted(rows)[:show]:
            print("      %s: 0x%x %d bytes %d instructions in %s; 0x%x %d bytes %d instructions in %s: %s ... %s" % (
                title, x[0], x[1], x[2], an, y[0], y[1], y[2], bn, k[:120], k[-60:]))
        if len(rows) > show:
            print("      ... %d more" % (len(rows) - show))
    return {"only_first": len(only_a), "only_second": len(only_b), "matched": len(pairs), "equal": equal, "other_size": len(size),
            "other_instruction_count": len(ins), "other_instructions": len(masked), "only_target_differs": len(named_only)}


def main():
    if sys.argv[1] == "read":
        read(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == "compare":
        show = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 40
        res = compare(sys.argv[2], sys.argv[3], show)
        if "--json" in sys.argv:
            with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
                json.dump(res, f, indent=1)
                f.write("\n")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
