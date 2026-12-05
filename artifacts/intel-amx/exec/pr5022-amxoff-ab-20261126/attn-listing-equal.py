#!/usr/bin/env python3
"""pr5022-amxoff-ab-20261126: are the compiled attention functions of two builds the same instructions at other
addresses?

Words: build x, a, b, y = four commits of tron (the inference program) in the order of its main branch. a is the
last commit before tron PR 5022 and b is the merge of that PR. Listing = the objdump output of the largest
self_attention function of one model in one build, saved by attn-objcmp.sh as objcmp/<model>-<build>.dis.
glm = Muse Glimmer on 4 cards, l8b = llama-3.1-8b on 2 cards.

The script reads the saved listings only. It removes what depends on the position of the code: the address of
every instruction, the targets of jumps and calls, and the offsets from the instruction pointer. Stack offsets and
register names stay. Then it compares the two listings line by line. It also prints the start address of the
function modulo 64 (64 bytes = one cache line), which shows whether the function moved.

Usage: python3 -B attn-listing-equal.py [folder with the listings]
"""
import re
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else
           "/home/jhan/workspace/intel-AMX/exec/results/pr5022-amxoff-ab-20261126/objcmp")
PAIRS = (("x", "a"), ("a", "b"), ("b", "y"))


def load(path):
    start, lines = None, []
    for line in path.read_text().splitlines():
        m = re.match(r"^\s+([0-9a-f]+):\s+(.*)$", line)
        if not m:
            continue
        if start is None:
            start = int(m.group(1), 16)
        t = re.sub(r"\s+", " ", m.group(2).strip())
        t = re.sub(r"^(j[a-z]+|call) [0-9a-f]+ <([^>]*)>",
                   lambda k: k.group(1) + " <" + re.sub(r"\+0x[0-9a-f]+$", "+N", k.group(2)) + ">", t)
        t = re.sub(r"# [0-9a-f]+ <.*$", "# <data>", t)
        lines.append(re.sub(r"\[rip\+0x[0-9a-f]+\]", "[rip+N]", t))
    return start, lines


def main():
    for model in ("glm", "l8b"):
        for first, second in PAIRS:
            (sa, a), (sb, b) = load(OUT / ("%s-%s.dis" % (model, first))), load(OUT / ("%s-%s.dis" % (model, second)))
            differ = sum(1 for p, q in zip(a, b) if p != q) + abs(len(a) - len(b))
            print("%s build %s against build %s: %d and %d instructions, %d lines differ, start address mod 64 = %d and %d"
                  % (model, first, second, len(a), len(b), differ, sa % 64, sb % 64))


main()
