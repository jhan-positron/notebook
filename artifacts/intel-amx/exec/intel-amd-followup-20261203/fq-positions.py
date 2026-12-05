#!/usr/bin/env python3
"""intel-amd-followup-20261203: positions of the two work arrays of a build whose dot-product loop the tool
exec/pr5666-intel-amd-20261201/p-positions.py does not find.

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of the Muse Glimmer shape. s_pages = the score array of the kernel. dot_q = the copy of
the query vectors. Offset = address modulo 4096. spsample = the sampler that reads the registers of every thread.

Why this script exists. p-positions.py finds the dot-product loop in the listing by the form
"vdpbf16ps zmm3, zmm0, [rax + rcx]". The fix build (tron main da12ea94c2 plus the prefetch request for the K rows)
computes the address of the K row before the loop, so its loop reads "vdpbf16ps zmm3, zmm0, [rcx]". The tool then
stops with "found 0 dot-product loops". This script runs the same tool with the loop given by hand. The rest of
the read-out (load address, stack pointer, array addresses, counts) is the unchanged code of p-positions.py.

The loop values are read by hand from the listing (objdump -d -M intel) of the kernel:
    lea rdx,[rsp+INDEX*4] ; add rdx,0x5c0     rdx = start of s_pages + 4 x token index
    vmovaps zmm0,[rsp+rsi*1+QADD]             first read of dot_q, the first instruction of the loop
    ... add rsi,0x100 ; cmp rsi,0x1000 ; jne  the last instruction of the loop
For the fix build (rinzler sha256 9491789a023603a1, kernel at 0x1403030, 13195 bytes):
    --loop 0x1404a20:0x1404ab4 --q-reg rsp --q-add 0x25c0 --index-reg r15
The register rax holds the start of the key block in this build as well (rcx = rax + 256 x token index).

Check of the script: with the loop values that p-positions.py finds itself for the base build
(--loop 0x14049e0:0x1404a78 --q-reg rsp --q-add 0x25c0 --index-reg r12) the output equals the output of the tool.

Usage: fq-positions.py --loop START:END --q-reg REG --q-add N --index-reg REG <the arguments of p-positions.py>
"""
import os
import sys

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pr5666-intel-amd-20261201", "p-positions.py")


def take(argv, name):
    if name not in argv:
        raise SystemExit(__doc__)
    i = argv.index(name)
    value = argv[i + 1]
    del argv[i:i + 2]
    return value


def main():
    argv = sys.argv[1:]
    l0, l1 = (int(x, 0) for x in take(argv, "--loop").split(":"))
    qreg, qadd, ireg = take(argv, "--q-reg"), int(take(argv, "--q-add"), 0), take(argv, "--index-reg")
    source = open(TOOL).read()
    # The tool ends with a bare call of main(). Take that line off, so that the loop finder can be replaced first.
    lines = source.rstrip("\n").split("\n")
    if lines[-1].strip() != "main()":
        raise SystemExit("the last line of %s is not the call of main()" % TOOL)
    space = {"__name__": "p_positions", "__file__": TOOL}
    exec(compile("\n".join(lines[:-1]) + "\n", TOOL, "exec"), space)
    space["find_loop"] = lambda binary, start, size: (l0, l1, qreg, qadd, ireg)
    sys.argv = [TOOL] + argv
    print("loop given by hand: %#x to %#x, dot_q = %s + %d, token index in %s" % (l0, l1, qreg, qadd, ireg))
    space["main"]()


main()
