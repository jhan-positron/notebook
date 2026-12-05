#!/usr/bin/env python3
"""pr5022-bisect-20261202, test of 2026-12-04: the entry code and the exit code of the kernel in the builds o and l.

Words: rinzler = the production server of tron (the inference program under test). Build = one compiled rinzler.
Kernel = the attention function of Muse Glimmer inside rinzler. Kernel byte = the distance of an instruction from
the first byte of the kernel. Entry code = the instructions that save registers and make the stack frame. Exit code
= the instructions that remove the frame, restore the registers and return.

Why: sp-other-samples.py gives, for a sampler run, the kernel byte of every sample that is not at the main stack
pointer offset. This tool lists the instructions at the start of the kernel and at its return, so that a reader can
see whether such a kernel byte lies in the entry code or in the exit code. It reads the address and the size of the
kernel from desk/desk-facts.json and the instructions with objdump. It changes no file of a build.

Usage: kernel-entry-exit.py <gate-off evidence folder> <output .txt> <output .json>
"""
import json
import os
import re
import subprocess
import sys


def listing(path, start, stop):
    """[(address, text of the instruction)] of one address range of a build."""
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "--start-address=%d" % start, "--stop-address=%d" % stop, path],
                         check=True, capture_output=True, text=True).stdout
    return [(int(m.group(1), 16), " ".join(m.group(2).split())) for m in re.finditer(r"^\s*([0-9a-f]+):\s+(\S.*)$", out, re.M)]


def main():
    folder, txt, js = sys.argv[1:4]
    desk = json.load(open(os.path.join(folder, "desk", "desk-facts.json")))
    lines, out = [], {}
    for arm in "ol":
        f, path = desk[arm]["attention"]["G"], desk[arm]["path"]
        base, size = f["address"], f["bytes"]
        head = [(a - base, t) for a, t in listing(path, base, base + 40)]
        tail = [(a - base, t) for a, t in listing(path, base, base + size)]
        # the frame is complete after the first "sub ...,%rsp"; the exit code starts at the last "lea ...(%rbp),%rsp" before the first "ret"
        frame = [i for i, (_, t) in enumerate(head) if re.match(r"sub\s+\$0x[0-9a-f]+,%rsp$", t)]
        ret = [i for i, (_, t) in enumerate(tail) if t.startswith("ret")]
        if not frame or len(ret) != 1:
            sys.exit("build %s: the kernel does not have one frame instruction and one return" % arm)
        lea = [i for i, (_, t) in enumerate(tail[:ret[0]]) if re.match(r"lea\s+-?0x[0-9a-f]+\(%rbp\),%rsp$", t)]
        if not lea:
            sys.exit("build %s: no instruction that removes the frame stands before the return" % arm)
        exit_rows = tail[lea[-1]:ret[0] + 1]
        if any(not re.match(r"(lea|pop|vzeroupper|ret)\b", t) for _, t in exit_rows):
            sys.exit("build %s: the exit code holds an instruction that is not lea, pop, vzeroupper or ret" % arm)
        entry_rows = head[:frame[0] + 1]
        frame_done = head[frame[0] + 1][0]
        out[arm] = {"build": path, "sha256": desk[arm]["sha256"], "kernel_address": base, "kernel_bytes": size,
                    "frame_complete_at_kernel_byte": frame_done, "exit_code_first_kernel_byte": exit_rows[0][0], "return_at_kernel_byte": exit_rows[-1][0],
                    "entry_code": entry_rows, "exit_code": exit_rows}
        lines.append("build %s (sha256 %s), kernel at 0x%x, %d bytes" % (arm, desk[arm]["sha256"][:16], base, size))
        lines.append("  entry code (kernel byte, instruction); the stack frame is complete at kernel byte %d:" % frame_done)
        lines += ["    %5d  %s" % r for r in entry_rows]
        lines.append("  exit code (kernel byte, instruction), from the instruction that removes the frame to the return:")
        lines += ["    %5d  %s" % r for r in exit_rows]
        lines.append("")
    open(txt, "w").write("\n".join(lines))
    json.dump(out, open(js, "w"), indent=1)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
