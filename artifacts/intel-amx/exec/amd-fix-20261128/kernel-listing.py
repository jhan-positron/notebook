#!/usr/bin/env python3
"""amd-fix-20261128: what the listings of the attention kernel say about its stack frame.

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape. Listing = the instructions of a compiled function, printed by objdump.
Stack frame = the stack memory of one call of the function. s_pages = the score array of one KV page (a 64-token
block of stored keys and values). dot_q = the copy of the query vectors that the dot products read.
Our builds X and Y = our rinzler builds of the tron commits 73ab189135 and d78690dbf6.

The script reads the kernels of Muse Glimmer (cell G) and llama-3.1-8b (cell L) in our builds X and Y. It prints:
  1. the size and the alignment of the stack frame (the "and rsp" and "sub rsp" instructions at the start)
  2. the frame byte at which s_pages starts (the target of the score stores after the dot products)
  3. the frame byte at which dot_q starts (the stack operands of the query loads in the dot-product loop), or the
     note that the loop reads the query vectors from CPU registers
  4. for llama-3.1-8b: how many instructions of builds X and Y are equal, and the size of the loop that runs once
     per key token (a token whose stored key vector is read)
The kernel addresses come from the table KERNELS of ../amd-regress-20261127/tls-test-summary.py.

Usage: kernel-listing.py            (no arguments; needs objdump; writes to stdout)
"""
import difflib
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "amd-regress-20261127")
U = "/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked"


def kernels():
    spec = importlib.util.spec_from_file_location("tls_test_summary", os.path.join(OLD, "tls-test-summary.py"))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["tls_test_summary"]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m.KERNELS


def listing(version, start, size):
    """List of (offset inside the function, instruction text)."""
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), "%s/%s/opt/positron/bin/rinzler" % (U, version)],
                         capture_output=True, text=True, check=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if m:
            res.append((int(m.group(1), 16) - start, re.sub(r"\s+", " ", m.group(2).strip())))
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


def arrays(L):
    """Frame byte of s_pages and of dot_q, from the dot-product block (vdpbf16ps with a memory operand)."""
    dots = [i for i, (_, t) in enumerate(L) if t.startswith("vdpbf16ps") and "ZMMWORD PTR [" in t]
    first, last = dots[0], dots[-1]
    s_pages = dot_q = None
    note = ""
    # the score stores: "vmovss DWORD PTR [rsp+reg*4+C],xmm" (llama), or "[rdx+rsi*1]" with rdx = rsp + reg*4 + C
    direct = [int(m.group(1), 16) for _, t in L[first:last + 24]
              for m in [re.match(r"vmovss DWORD PTR \[rsp\+r\w+\*4\+0x([0-9a-f]+)\],xmm\d+$", t)] if m]
    if direct:
        s_pages = min(direct)
    else:
        for i in range(first, max(first - 16, 0), -1):
            m = re.match(r"add rdx,0x([0-9a-f]+)$", L[i][1])
            if m and re.match(r"lea rdx,\[rsp\+r\w+\*4\]$", L[i - 1][1]):
                s_pages = int(m.group(1), 16)
                break
    q = [int(m.group(1), 16) for _, t in L[max(first - 6, 0):last + 1]
         for m in [re.match(r"vmovaps zmm\d+,ZMMWORD PTR \[rsp\+r\w+\*1\+0x([0-9a-f]+)\]$", t)] if m]
    if q:
        dot_q = min(q)
    else:
        regs = sorted(set(int(m.group(1)) for _, t in L[first:last + 1]
                          for m in [re.match(r"vdpbf16ps zmm\d+,zmm(\d+),ZMMWORD PTR \[", t)] if m))
        note = "the dot products read the query vectors from the registers zmm%d to zmm%d" % (regs[0], regs[-1])
    return s_pages, dot_q, len(dots), note


def normalized(L, shift, ignore_slots, ignore_regs):
    out = []
    for _, t in L:
        t = re.sub(r"^(j\w+|call) +[0-9a-f]+ <.*>$", r"\1 <target>", t)
        t = re.sub(r"\[rip\+0x[0-9a-f]+\].*", "[rip+D]", t)
        if ignore_slots:
            t = re.sub(r"\[rsp((?:\+r\w+(?:\*\d)?)?)[+-]0x[0-9a-f]+\]", r"[rsp\1+S]", t)
        else:
            def sh(k):
                return "[rsp%s%+d]" % (k.group(1) or "", int(k.group(2), 16) - shift)
            t = re.sub(r"\[rsp((?:\+r\w+(?:\*\d)?)?)\+0x([0-9a-f]+)\]", sh, t)
        if ignore_regs:
            t = re.sub(r"\br(1[0-5]|[89]|[abcd]x|[sd]i|bp)[dwb]?\b|\be[abcd]x\b|\b[abcd]l\b|\be[sd]i\b", "R", t)
        out.append(t)
    return out


def equal_count(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(blk.size for blk in sm.get_matching_blocks())


def token_loop(L, s_pages, rows):
    """The loop that ends with the store of the last score row and a jump back to its head."""
    last_row = "+0x%x],xmm" % (s_pages + 256 * (rows - 1))
    i = [k for k, (_, t) in enumerate(L) if t.startswith("vmovss DWORD PTR [rsp+") and last_row in t][0]
    j = [k for k in range(i, i + 4) if L[k][1].startswith("jmp")][0]
    head = int(re.search(r"<.*\+0x([0-9a-f]+)>", L[j][1]).group(1), 16)
    h = [k for k, (a, _) in enumerate(L) if a == head][0]
    body = [t for _, t in L[h:j + 1]]
    reads = [t for t in body if re.search(r"^(mov|movzx|cmp|add|sub|imul|test) [^,]+,[A-Z ]*PTR \[rsp[+-]0x", t)
             or re.search(r"^(cmp|test) [A-Z ]*PTR \[rsp[+-]0x[0-9a-f]+\],", t)]
    return head, L[j][0], len(body), len(reads)


def main():
    K = kernels()
    lst = {}
    print("%-14s %-6s %8s %10s %10s %10s  %s" % ("kernel", "build", "frame", "aligned to", "s_pages at", "dot_q at", "note"))
    for cell, name, rows in (("G", "Muse Glimmer", 16), ("L", "llama-3.1-8b", 4)):
        for arm in ("X", "Y"):
            version, start, size = K[cell][arm]
            L = lst[(cell, arm)] = listing(version, start, size)
            fsize, falign = frame(L)
            s_pages, dot_q, ndots, note = arrays(L)
            lst[(cell, arm, "s")] = s_pages
            print("%-14s %-6s %8d %10d %10d %10s  %s" % (name, arm, fsize, falign, s_pages, dot_q if dot_q is not None else "-",
                                                      note or "distance of the arrays %d bytes, modulo 4096: %d" % (
                                                          dot_q - s_pages, (dot_q - s_pages) % 4096)))
    X, Y = lst[("L", "X")], lst[("L", "Y")]
    print()
    print("llama-3.1-8b kernel, build X against build Y:")
    print("  instructions: %d in build X, %d in build Y" % (len(X), len(Y)))
    print("  equal after a shift of all stack references of build Y by 64 bytes: %d" % equal_count(
        normalized(X, 0, False, False), normalized(Y, 64, False, False)))
    print("  equal when stack slots are ignored: %d" % equal_count(normalized(X, 0, True, False), normalized(Y, 0, True, False)))
    print("  equal when stack slots and general registers are ignored: %d" % equal_count(
        normalized(X, 0, True, True), normalized(Y, 0, True, True)))
    for arm, L in (("X", X), ("Y", Y)):
        head, end, n, reads = token_loop(L, lst[("L", arm, "s")], 4)
        print("  build %s: the loop per key token spans +0x%x to +0x%x in the listing: %d instructions, %d of them read a stack slot" % (
            arm, head, end, n, reads))
    print("  (the listing of the loop covers several paths, so these are not the counts of one executed path)")


if __name__ == "__main__":
    main()
