"""Writes the disassembly of the function stream_thread of two local lab builds as stored read-outs for the report
page. The report generator cuts the lines of the copy code from these two text files.
usage: disasm_readout.py <hello folder> <results folder>"""
import hashlib
import os
import subprocess
import sys

hello, res = sys.argv[1:3]
for b in ("load3", "load5"):
    path = os.path.join(hello, "kvmini4." + b)
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", path], capture_output=True, text=True, check=True).stdout
    keep, on = [], False
    for line in out.split("\n"):
        if "<stream_thread>:" in line:
            on = True
        if on:
            if not line.strip():
                break
            keep.append(line.rstrip())
    assert keep, "no function stream_thread in " + path
    name = os.path.join(res, "report-disasm-%s-stream_thread.txt" % b)
    with open(name, "w") as f:
        f.write("# objdump -d --no-show-raw-insn hello/kvmini4.%s, function stream_thread; sha256 of the build %s\n" % (b, sha))
        f.write("\n".join(keep) + "\n")
    print("wrote", name, len(keep), "lines, sha256", sha)
