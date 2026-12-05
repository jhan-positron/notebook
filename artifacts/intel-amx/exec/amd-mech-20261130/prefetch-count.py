#!/usr/bin/env python3
"""amd-mech-20261130: the prefetch instructions inside the attention kernels of our rinzler builds.

Words: tron = the inference program under test. rinzler = its production server. Attention kernel = the compiled
function apply_page_range of one model shape (the source function apply_page_tok with the dot-product loop is
compiled into it). Prefetch instruction = an instruction that asks the CPU to load a cache line before the program
reads it (prefetcht0, prefetchw and the like). Cell G = the Muse Glimmer kernel. Cell L = the llama-3.1-8b kernel.

For each build and each of the two kernels it prints the size of the kernel, its stack frame, and every prefetch
instruction with its offset inside the kernel. It finds the kernel with the functions of
exec/amd-fix-20261128/kernel-pair.py (symbol table, objdump). It reads the staged program files only.

Usage: prefetch-count.py <staged build name> [<staged build name> ...]
       (a name of ~/workspace/ai-runs/amd-fix-20261128-stage/unpacked, for example swdbuild.a-d75c6696)
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.expanduser("~/workspace/ai-runs/amd-fix-20261128-stage/unpacked")


def load_kernel_pair():
    spec = importlib.util.spec_from_file_location("kernel_pair", os.path.join(HERE, "..", "amd-fix-20261128", "kernel-pair.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)      # the file runs main() only under __name__ == "__main__"
    return mod


def main():
    kp = load_kernel_pair()
    for name in sys.argv[1:]:
        path = os.path.join(STAGE, name, "opt/positron/bin/rinzler")
        for cell in ("G", "L"):
            addr, size, _ = kp.kernel_symbol(path, cell)
            lines = kp.listing(path, addr, size)
            pf = [(o, t) for o, t in lines if t.startswith("prefetch")]
            frame, align = kp.frame(lines)
            print("%s, cell %s (%s kernel): %d bytes, %d instructions, frame %d bytes, %d prefetch instruction(s)"
                  % (name, cell, kp.CELLS[cell][0], size, len(lines), frame, len(pf)))
            for o, t in pf:
                print("    +0x%x  %s" % (o, t))


if __name__ == "__main__":
    main()
