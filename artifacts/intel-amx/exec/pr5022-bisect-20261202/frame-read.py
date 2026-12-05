#!/usr/bin/env python3
"""pr5022-bisect-20261202: the desk read of one or more rinzler builds, before any run.

Words: tron = the inference program under test. rinzler = its production server. Build = one compiled rinzler.
TLS block = thread-local storage, a memory block that every thread gets at the top of its stack (program header
PT_TLS). Attention kernel = the compiled function apply_page_range of the Muse Glimmer shape (cell G). Frame = the
stack memory of one call of the kernel. s_pages = the score array of one KV page (a 64-token block of stored keys
and values). dot_q = the copy of the query vectors that the dot products read. Offset = an address modulo 4,096
bytes (one memory page). glibc setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default).

For every build the script prints:
  1. the sha256 of the file, the TLS block (bytes), and every TLS symbol of 2,048 bytes or more
  2. the kernel of cell G: address, size, number of instructions, frame size, frame alignment
  3. the frame byte of s_pages and of dot_q (from the dot-product block of the listing)
  4. the predicted offsets at the given glibc setting, by the rule that the earlier work measured for rinzler and
     Muse Glimmer on glibc 2.35:
       stack pointer offset = (64 - TLS rounded up to 64 - (setting - 512) - frame) modulo 4096
       array offset         = (stack pointer offset + frame byte) modulo 4096
The build needs its symbol table (our builds have it, a nightly build has not).

Usage: frame-read.py [--setting 3968] NAME=<rinzler file> [NAME=<rinzler file> ...]
"""
import hashlib
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 4096
RULE_CONSTANT = 64      # rinzler, Muse Glimmer (measured in exec/amd-regress-20261127 and exec/amd-fix-20261128)
DEFAULT_SETTING = 512


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def tls(path):
    """(memory bytes of PT_TLS, alignment, list of (size, demangled name) of the TLS symbols >= 2048 bytes)."""
    out = subprocess.run(["python3", "-B", os.path.join(HERE, "tls_read.py"), path], capture_output=True, text=True).stdout
    m = re.search(r"memory bytes (\d+), alignment (\d+)", out)
    syms = [(int(s.group(1)), s.group(2).strip()) for s in re.finditer(r"offset +\d+ +size +(\d+) +(.*)", out)]
    return int(m.group(1)), int(m.group(2)), [s for s in syms if s[0] >= 2048]


def frame_byte(text):
    m = re.match(r"stack pointer \+ (\d+)$", text or "")
    return int(m.group(1)) if m else None


def main():
    argv = sys.argv[1:]
    setting = DEFAULT_SETTING
    if "--setting" in argv:
        i = argv.index("--setting")
        setting = int(argv[i + 1])
        del argv[i:i + 2]
    kp = module("kernel_pair", "kernel-pair.py")
    print("glibc setting for the predicted offsets: %d bytes (the stacks lie %d bytes lower than at the default)" % (
        setting, setting - DEFAULT_SETTING))
    for item in argv:
        name, _, path = item.partition("=")
        sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]
        mem, align, big = tls(path)
        rounded = -(-mem // align) * align
        start, size, _ = kp.kernel_symbol(path, "G")
        L = kp.listing(path, start, size)
        fsize, falign = kp.frame(L)
        lo, hi, _ = kp.dot_loop(L)
        s_text, q_text, _, _ = kp.array_access(L, lo, hi)
        s_byte, q_byte = frame_byte(s_text), frame_byte(q_text)
        zmm, rep, ms = kp.fills(L)
        sp = (RULE_CONSTANT - rounded - (setting - DEFAULT_SETTING) - fsize) % PAGE
        print("%s: %s" % (name, path))
        print("   sha256 %s; TLS block %d bytes (rounded up to %d: %d)" % (sha, mem, align, rounded))
        for sz, sym in big:
            print("   TLS symbol of %d bytes: %s" % (sz, sym[:140]))
        print("   kernel of cell G at 0x%x: %d bytes, %d instructions, frame %d bytes, aligned to %d" % (
            start, size, len(L), fsize, falign))
        print("   s_pages: %s; dot_q: %s; stores of a whole 64-byte vector: %d, rep stos: %d, memset calls: %d" % (
            s_text, q_text, zmm, rep, ms))
        if s_byte is None or q_byte is None:
            print("   PREDICTED at setting %d: stack pointer offset %d; no array offset (an array is not reached from the stack pointer with a constant)" % (setting, sp))
        else:
            print("   PREDICTED at setting %d: stack pointer offset %d, s_pages offset %d, dot_q offset %d" % (
                setting, sp, (sp + s_byte) % PAGE, (sp + q_byte) % PAGE))


if __name__ == "__main__":
    main()
