#!/usr/bin/env python3
"""kernel-range.py: the arguments of spsample-summary.py for the attention kernel of a tron program file.

Words: tron = the inference program under test. rinzler = its production server, runtron = its command-line tool.
Attention kernel = the compiled function apply_page_range of one model shape. Cell G = Muse Glimmer on 4 cards,
cell L = llama-3.1-8b on 2 cards. s_pages = the score array of one KV page (a 64-token block of stored keys and
values). dot_q = the copy of the query vectors that the dot products read. Frame byte of an array = its address
minus the stack pointer (rsp) inside the kernel. PIE = position-independent program: the kernel loads it at a
random base address, and the file addresses are offsets from that base.

The script only reads the file (nm, readelf, objdump). It uses the functions of the earlier tool
../../amd-fix-20261128/kernel-pair.py, so the kernel is found by the same rule as in the AMD work:
  - kernel_symbol: the one symbol with "16apply_page_rangeI" and the marks of the cell in its name
  - frame: the "and rsp" and "sub rsp" instructions at the start of the listing
  - array_access: how the dot-product block reaches the two arrays

Output per cell: --func LABEL=START:END (file addresses in hex, END = START + size), the frame size and its
alignment, and --array NAME=BYTES for each array that the kernel reaches from the stack pointer with a constant.
"through a pointer" means that the listing gives no constant: the build places the array at run time (the
experimental build E does this, see README.md).

Usage: kernel-range.py PROGRAM_FILE [G] [L]        (default: both cells)
"""
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KERNEL_PAIR = os.path.join(HERE, "..", "..", "amd-fix-20261128", "kernel-pair.py")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path, cells = sys.argv[1], sys.argv[2:] or ["G", "L"]
    spec = importlib.util.spec_from_file_location("kernel_pair", KERNEL_PAIR)
    kp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kp)

    head = subprocess.run(["readelf", "-h", path], capture_output=True, text=True).stdout
    kind = re.search(r"Type:\s+(\S+)", head)
    nsym = len(subprocess.run(["nm", "--defined-only", path], capture_output=True, text=True).stdout.splitlines())
    print("file %s" % path)
    print("   ELF type %s (%s), %d defined symbols in the symbol table" % (
        kind.group(1) if kind else "?", "PIE: file addresses need the load base" if kind and kind.group(1) == "DYN"
        else "not PIE: file addresses are run-time addresses", nsym))
    for cell in cells:
        title = kp.CELLS[cell][0]
        start, size, _ = kp.kernel_symbol(path, cell)        # stops when the file has not exactly one such symbol
        listing = kp.listing(path, start, size)
        frame_size, frame_align = kp.frame(listing)
        lo, hi, _ = kp.dot_loop(listing)
        s_pages, dot_q, _, _ = kp.array_access(listing, lo, hi)
        print("cell %s, %s kernel: --func %s=0x%x:0x%x   (%d bytes; frame %s bytes, aligned to %s bytes)" % (
            cell, title, cell, start, start + size, size, frame_size, frame_align))
        for name, how in (("s_pages", s_pages), ("dot_q", dot_q)):
            m = re.match(r"stack pointer \+ (\d+)$", how or "")
            print("   %-8s %s" % (name, ("--array %s=%s" % (name, m.group(1))) if m else "no constant frame byte: " + str(how)))


if __name__ == "__main__":
    main()
