#!/usr/bin/env python3
"""amd-fix-20261128: the attention kernels of two of our builds, side by side (the listing check of section 3.2 of
the plan muse-glimmer/status/fix-amd-regression.md, used for S0 item 6, S2 check 1 and check A9).

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape. Listing = the instructions of a compiled function, printed by objdump.
Stack frame = the stack memory of one call. s_pages = the score array of one KV page (a 64-token block of stored
keys and values). dot_q = the copy of the query vectors that the dot products read. Key token = a token whose
stored key vector is read. Cell G = Muse Glimmer on 4 cards. Cell L = llama-3.1-8b on 2 cards.

Every model has three copies of the kernel, one per hardware layout of the model. The script takes the copy that
the cell runs: the symbol with "Muse_Glimmer" and "tp4_min512_tensor" for cell G, and the symbol with "3llm" and
"tp2_min1k_tensor" for cell L. So each binary needs its symbol table (our builds have it, a nightly file has not).

For every cell and both builds it prints:
  1. the kernel: address, size, number of instructions, frame size and frame alignment
  2. how the dot-product block reaches the two arrays: from the stack pointer with a constant (then the frame byte
     is printed), through another register (a pointer), or, for dot_q, from CPU registers
  3. the dot-product loop of both builds, compared after address operands and general registers are masked
  4. fills: instructions that store a whole 64-byte vector to memory, "rep stos" and calls of memset
  5. the loop per key token: its instructions, and how many of them read or write a stack slot ("lea" computes an
     address and reads no memory, so it is counted apart)
  6. the whole kernel: how many instructions are equal at three levels of masking, and the differing parts at the
     loosest level (operation and vector registers kept; memory operands and general registers masked)
The verdict lines start with "CHECK". The script decides nothing about speed.

Usage: kernel-pair.py --a NAME=<rinzler file> --b NAME=<rinzler file> [--cells "G L"] [--show 60]
"""
import difflib
import re
import subprocess
import sys

CELLS = {"G": ("Muse Glimmer", ("Muse_Glimmer", "tp4_min512_tensor"), 16),
         "L": ("llama-3.1-8b", ("3llmI", "tp2_min1k_tensor"), 4)}


def kernel_symbol(path, cell):
    marks = CELLS[cell][1]
    out = subprocess.run(["nm", "--print-size", "--defined-only", path], capture_output=True, text=True).stdout
    hits = []
    for line in out.splitlines():
        p = line.split()
        if len(p) == 4 and "16apply_page_rangeI" in p[3] and all(m in p[3] for m in marks):
            tail = p[3][p[3].index("16apply_page_rangeI"):]
            if "for_each_range_run" in p[3] or "perfetto" in p[3] or "ENKUl" in tail or "clE" in tail:
                continue
            hits.append((int(p[0], 16), int(p[1], 16), p[3]))
    if len(hits) != 1:
        raise SystemExit("%s: %d kernel symbols for cell %s (need 1)" % (path, len(hits), cell))
    return hits[0]


def listing(path, start, size):
    """List of (offset inside the function, instruction text)."""
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), path], capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if m:
            t = re.sub(r"\s+", " ", m.group(2).strip())
            t = re.sub(r"<[^>]*\+0x([0-9a-f]+)>", r"<kernel+0x\1>", t)      # jump targets inside the kernel
            t = re.sub(r"<_Z[^>]*>", "<function>", t)
            res.append((int(m.group(1), 16) - start, t))
    return res


def frame(L):
    size = align = None
    for _, t in L[:40]:
        m = re.match(r"and rsp,0x([0-9a-f]+)$", t)
        if m and align is None:
            align = (1 << 64) - int(m.group(1), 16)
        m = re.match(r"sub rsp,0x([0-9a-f]+)$", t)
        if m and size is None:
            size = int(m.group(1), 16)
    return size, align


def dot_loop(L):
    """The dot-product block: from the first to the last vdpbf16ps with a memory operand, widened to the loop that
    holds it when a backward jump closes it (Muse Glimmer), or to the last score store after it (llama-3.1-8b)."""
    dots = [i for i, (_, t) in enumerate(L) if t.startswith("vdpbf16ps") and "ZMMWORD PTR [" in t]
    first, last = dots[0], dots[-1]
    for j in range(last, min(last + 30, len(L))):
        m = re.match(r"j\w+ [0-9a-f]+ <kernel\+0x([0-9a-f]+)>$", L[j][1])
        if m:
            head = int(m.group(1), 16)
            if head <= L[first][0] and L[first][0] - head < 0x60:
                h = [k for k, (a, _) in enumerate(L) if a == head][0]
                return h, j, len(dots)
            break
    stores = [j for j in range(last, min(last + 24, len(L))) if L[j][1].startswith("vmovss DWORD PTR [")]
    return first - 1, (stores[-1] if stores else last), len(dots)


def array_access(L, lo, hi):
    """How the block reaches s_pages (score stores) and dot_q (query loads)."""
    stores = [t for _, t in L[lo:hi + 1] if re.match(r"vmovss DWORD PTR \[", t)]
    loads = [t for _, t in L[max(lo - 2, 0):hi + 1] if re.match(r"vmov(aps|ups|dqa64|dqu64) zmm\d+,ZMMWORD PTR \[", t)]
    def describe(ts, direct_re, scale):
        if not ts:
            return None
        consts = [int(m.group(1), 16) for t in ts for m in [re.search(direct_re, t)] if m]
        if len(consts) == len(ts):
            return "stack pointer + %d" % min(consts)
        bases = sorted(set(re.search(r"\[(\w+)", t).group(1) for t in ts))
        return "through a pointer (base register %s)" % ", ".join(bases)
    s = describe(stores, r"\[rsp\+r\w+\*4\+0x([0-9a-f]+)\]", 4)
    if s and s.startswith("through a pointer") and all(re.search(r"\[rdx\+rsi\*1\]", t) for t in stores):
        # Muse Glimmer of builds X and Y: rdx = rsp + token * 4 + constant, set just before the loop
        for i in range(lo, max(lo - 16, 0), -1):
            m = re.match(r"add rdx,0x([0-9a-f]+)$", L[i][1])
            if m and re.match(r"lea rdx,\[rsp\+r\w+\*4\]$", L[i - 1][1]):
                s = "stack pointer + %d" % int(m.group(1), 16)
                break
    q = describe(loads, r"\[rsp\+r\w+\*1\+0x([0-9a-f]+)\]", 1)
    if q is None:
        regs = sorted(set(int(m.group(1)) for _, t in L[lo:hi + 1] for m in [re.match(r"vdpbf16ps zmm\d+,zmm(\d+),ZMMWORD PTR \[", t)] if m))
        q = "CPU registers zmm%d to zmm%d" % (regs[0], regs[-1])
    return s, q, len(stores), len(loads)


def mask(t, level):
    """level 0: jump targets and rip-relative addresses masked. level 1: also the constants of stack slots.
    level 2: every memory operand and every general register masked (operation and vector registers stay)."""
    t = re.sub(r"^(j\w+|call) +[0-9a-f]+ <.*>$", r"\1 <target>", t)
    t = re.sub(r"\[rip\+0x[0-9a-f]+\].*", "[rip+D]", t)
    if level >= 1:
        t = re.sub(r"\[rsp((?:\+r\w+(?:\*\d)?)?)[+-]0x[0-9a-f]+\]", r"[rsp\1+S]", t)
    if level >= 2:
        if re.match(r"(data16 |cs )*nop\b|xchg ax,ax$", t):
            return "nop"      # padding in front of a jump target: its length depends on the place of the code
        t = re.sub(r"\[[^\]]*\]", "[M]", t)
        t = re.sub(r"\br(1[0-5]|[89]|[abcd]x|[sd]i|bp|sp)[dwb]?\b|\be[abcd]x\b|\b[abcd]l\b|\be[sd]i\b|\b[sd]il\b|\b[abcd]x\b", "R", t)
        t = re.sub(r"0x[0-9a-f]+", "N", t)
    return t


def fills(L):
    zmm = sum(1 for _, t in L if re.match(r"vmov(aps|ups|dqa64|dqu64|dqa32|dqu32|ntps|ntdq) ZMMWORD PTR \[[^\]]*\],zmm\d+", t))
    rep = sum(1 for _, t in L if t.startswith("rep stos"))
    ms = sum(1 for _, t in L if t.startswith("call") and "memset" in t)
    return zmm, rep, ms


def token_loop(L, lo, hi):
    """The loop per key token: the nearest backward jump after the dot-product block whose target lies before it."""
    for j in range(hi, min(hi + 12, len(L))):
        m = re.match(r"jmp [0-9a-f]+ <kernel\+0x([0-9a-f]+)>$", L[j][1])
        if m and int(m.group(1), 16) < L[lo][0]:
            head = int(m.group(1), 16)
            h = [k for k, (a, _) in enumerate(L) if a == head][0]
            body = [t for _, t in L[h:j + 1]]
            # "lea" computes an address and reads no memory, so it is counted apart (corrected 2026-11-29: the
            # first version counted "lea rdx,[rsp+0x1900]" of build F as an access).
            slots = [t for t in body if re.search(r"\[rsp[+-]0x[0-9a-f]+\]", t) and not t.startswith("lea ")]
            writes = [t for t in slots if re.match(r"\w+ [A-Z ]*PTR \[rsp[+-]0x[0-9a-f]+\],", t)]
            return {"head": head, "end": L[j][0], "instructions": len(body), "stack_slot_accesses": len(slots),
                    "stack_slot_writes": len(writes), "lea": sum(1 for t in body if t.startswith("lea ") and "[rsp" in t),
                    "nops": sum(1 for t in body if mask(t, 2) == "nop")}
    return None


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    (an, ap), (bn, bp) = [opt(k).split("=", 1) for k in ("--a", "--b")]
    cells = opt("--cells", "G L").split()
    show = int(opt("--show", "60"))
    print("build %s: %s" % (an, ap))
    print("build %s: %s" % (bn, bp))
    for cell in cells:
        title, _, rows = CELLS[cell]
        print()
        print("=== cell %s, the %s kernel (%d query heads per key head) ===" % (cell, title, rows))
        info = {}
        for name, path in ((an, ap), (bn, bp)):
            addr, size, _ = kernel_symbol(path, cell)
            L = listing(path, addr, size)
            fsize, falign = frame(L)
            lo, hi, ndots = dot_loop(L)
            s, q, nstores, nloads = array_access(L, lo, hi)
            info[name] = {"L": L, "lo": lo, "hi": hi, "fill": fills(L), "tok": token_loop(L, lo, hi)}
            print("build %s: kernel at 0x%x (address modulo 64: %d), %d bytes, %d instructions, frame %s bytes, aligned to %s bytes" % (
                name, addr, addr % 64, size, len(L), fsize, falign))
            print("   dot-product block +0x%x to +0x%x: %d dot products with a memory operand, %d score stores, %d query loads" % (
                L[lo][0], L[hi][0], ndots, nstores, nloads))
            print("   s_pages is reached by: %s.   dot_q is reached by: %s" % (s, q))
        A, B = info[an], info[bn]
        # 3. the dot-product loop
        a2 = [mask(t, 2) for _, t in A["L"][A["lo"]:A["hi"] + 1]]
        b2 = [mask(t, 2) for _, t in B["L"][B["lo"]:B["hi"] + 1]]
        same = a2 == b2
        print("CHECK dot-product block, address operands and general registers masked: %s (%d and %d instructions)" % (
            "equal" if same else "DIFFERENT", len(a2), len(b2)))
        if not same:
            for line in list(difflib.unified_diff(a2, b2, an, bn, lineterm="", n=1))[:show]:
                print("      " + line)
        # 4. fills
        print("CHECK fills (64-byte vector stores, rep stos, memset calls): build %s %s, build %s %s -> %s" % (
            an, A["fill"], bn, B["fill"], "equal" if A["fill"] == B["fill"] else "DIFFERENT"))
        # 5. the loop per key token
        for name in (an, bn):
            t = info[name]["tok"]
            print("   build %s, loop per key token: %s" % (name, "+0x%x to +0x%x, %d instructions (%d of them padding), %d read or write a stack slot "
                                                               "(%d of them write one), %d compute a stack address with lea" % (
                t["head"], t["end"], t["instructions"], t["nops"], t["stack_slot_accesses"], t["stack_slot_writes"], t["lea"]) if t else "not found"))
        if A["tok"] and B["tok"]:
            more = B["tok"]["stack_slot_accesses"] - A["tok"]["stack_slot_accesses"]
            print("CHECK loop per key token, stack slot accesses: build %s has %+d against build %s (%s)" % (
                bn, more, an, "not more" if more <= 0 else "MORE"))
        # 6. the whole kernel
        for name in (an, bn):
            body = [t for _, t in info[name]["L"]]
            acc = [t for t in body if re.search(r"\[rsp[^\]]*\]", t) and not t.startswith("lea ")]
            wr = [t for t in acc if re.match(r"\w+ [A-Za-z ]*PTR \[rsp[^\]]*\],", t)]
            print("   build %s, whole kernel: %d instructions read or write memory at a stack address (%d writes, %d reads), %d compute a stack address with lea" % (
                name, len(acc), len(wr), len(acc) - len(wr), sum(1 for t in body if t.startswith("lea ") and "[rsp" in t)))
        for level, what in ((0, "jump targets and rip-relative addresses masked"), (1, "also the constants of stack slots masked"),
                            (2, "every memory operand and general register masked")):
            x = [mask(t, level) for _, t in A["L"]]
            y = [mask(t, level) for _, t in B["L"]]
            sm = difflib.SequenceMatcher(None, x, y, autojunk=False)
            eq = sum(blk.size for blk in sm.get_matching_blocks())
            print("   whole kernel, %s: %d of %d (build %s) and %d (build %s) instructions equal" % (what, eq, len(x), an, len(y), bn))
        x = [mask(t, 2) for _, t in A["L"]]
        y = [mask(t, 2) for _, t in B["L"]]
        diff = [l for l in difflib.unified_diff(x, y, an, bn, lineterm="", n=0) if not l.startswith(("---", "+++"))]
        changed = sum(1 for l in diff if l[:1] in "+-")
        print("CHECK whole kernel at the loosest level: %s (%d differing lines)" % ("equal" if changed == 0 else "DIFFERENT", changed))
        for line in diff[:show]:
            print("      " + line)
        if len(diff) > show:
            print("      ... %d more lines" % (len(diff) - show))


if __name__ == "__main__":
    main()
