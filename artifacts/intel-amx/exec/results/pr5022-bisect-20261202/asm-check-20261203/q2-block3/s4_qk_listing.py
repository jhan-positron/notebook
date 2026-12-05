#!/usr/bin/env python3
"""Step 4 of the Q2 check: the compiled QK kernel (qk_rowmajor_128x4) of the builds C, D and h, side by side.

Block 3 of the block search (the transpose of the scores in the header amx_attn_transpose.hpp) is inlined into
this kernel. The script uses the method of the record tool kernel-pair.py: nm finds the symbol, objdump prints the
instructions of its address range only (never the whole build). It writes one listing per function into the OUT
folder and prints:
  - address, size, count of instructions, frame size
  - counts: AMX tile instructions, stores of a whole 64-byte vector to memory (one per stored score row and block),
    512-bit shuffles, calls
  - for each pair: are the instruction lists equal after the jump targets are masked (level 0 of kernel-pair.py),
    and after every memory operand and general register is masked (level 2)
Read only. The objdump calls run one after the other.

Usage: s4_qk_listing.py C=<rinzler> D=<rinzler> h=<rinzler>
"""
import difflib, os, re, subprocess, sys
OUT = os.path.dirname(os.path.abspath(__file__))

def qk_symbols(path):
    out = subprocess.run(["nm", "--print-size", "--defined-only", path], capture_output=True, text=True).stdout
    res = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) == 4 and "15amx_attn_h128g417qk_rowmajor_128x4" in p[3] and not p[3].startswith("_ZZ"):
            m = re.search(r"qk_rowmajor_128x4ILm(\d+)E", p[3])
            res["qk<%s>" % m.group(1) if m else "qk"] = (int(p[0], 16), int(p[1], 16), p[2])
    return res

def listing(path, start, size):
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), path], capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if m:
            t = re.sub(r"\s+", " ", m.group(2).strip())
            t = re.sub(r"<[^>]*\+0x([0-9a-f]+)>", r"<fn+0x\1>", t)
            t = re.sub(r"<_Z[^>]*>", "<function>", t)
            res.append((int(m.group(1), 16) - start, t))
    return res

def mask(t, level):
    t = re.sub(r"^(j\w+|call) +[0-9a-f]+ <.*>$", r"\1 <target>", t)
    t = re.sub(r"\[rip\+0x[0-9a-f]+\].*", "[rip+D]", t)
    if level >= 2:
        if re.match(r"(data16 |cs )*nop\b|xchg ax,ax$", t):
            return "nop"
        t = re.sub(r"\[[^\]]*\]", "[M]", t)
        t = re.sub(r"\br(1[0-5]|[89]|[abcd]x|[sd]i|bp|sp)[dwb]?\b|\be[abcd]x\b|\b[abcd]l\b|\be[sd]i\b|\b[sd]il\b|\b[abcd]x\b", "R", t)
        t = re.sub(r"0x[0-9a-f]+", "N", t)
    return t

fns = {}
for arg in sys.argv[1:]:
    name, path = arg.split("=", 1)
    for fn, (addr, size, typ) in sorted(qk_symbols(path).items()):
        L = listing(path, addr, size)
        key = "%s %s" % (name, fn)
        fns[key] = L
        with open(os.path.join(OUT, "s4_listing_%s_%s.txt" % (name, fn.replace("<", "_").replace(">", ""))), "w") as f:
            f.write("# build %s, %s at 0x%x, %d bytes, symbol type %s: objdump -d --no-show-raw-insn -M intel --start-address=%d --stop-address=%d\n" % (
                name, fn, addr, size, typ, addr, addr + size))
            for off, t in L:
                f.write("+0x%03x  %s\n" % (off, t))
        frame = [int(m.group(1), 16) for _, t in L[:40] for m in [re.match(r"sub rsp,0x([0-9a-f]+)$", t)] if m]
        ops = [t.split()[0] for _, t in L]
        tile = sum(1 for o in ops if o.startswith("t") and o in ("tdpbf16ps", "tileloadd", "tilestored", "tilezero", "tilerelease", "ldtilecfg"))
        stores = sum(1 for _, t in L if re.match(r"vmov(aps|ups|apd|upd|dqa64|dqu64|dqa32|dqu32) ZMMWORD PTR \[[^\]]*\],zmm\d+", t))
        shuf = sum(1 for o in ops if o.startswith("vshuff32x4") or o.startswith("vshuff64x2") or o.startswith("vperm") or o.startswith("vinsertf"))
        unpack = sum(1 for o in ops if o.startswith("vunpck"))
        calls = sum(1 for o in ops if o == "call")
        back = sum(1 for off, t in L for m in [re.match(r"j\w+ [0-9a-f]+ <fn\+0x([0-9a-f]+)>$", t)] if m and int(m.group(1), 16) <= off)
        print("build %-2s %-7s at 0x%x (symbol type %s): %4d bytes, %3d instructions, frame %s bytes; tile instructions %d, 64-byte vector stores %d, "
              "512-bit shuffle or permute %d, unpack %d, calls %d, backward jumps (loops) %d" % (
            name, fn, addr, typ, size, len(L), frame[0] if frame else None, tile, stores, shuf, unpack, calls, back))
print()
keys = list(fns)
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        a, b = fns[keys[i]], fns[keys[j]]
        res = []
        for level in (0, 2):
            x, y = [mask(t, level) for _, t in a], [mask(t, level) for _, t in b]
            sm = difflib.SequenceMatcher(None, x, y, autojunk=False)
            eq = sum(blk.size for blk in sm.get_matching_blocks())
            res.append("level %d: %s (%d of %d and %d instructions equal)" % (level, "EQUAL" if x == y else "different", eq, len(x), len(y)))
        print("%-10s against %-10s  %s" % (keys[i], keys[j], "; ".join(res)))
