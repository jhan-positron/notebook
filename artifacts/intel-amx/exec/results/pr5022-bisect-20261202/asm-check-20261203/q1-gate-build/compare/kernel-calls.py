#!/usr/bin/env python3
# asm-check-20261203, question 1: list the functions that the attention function of Muse Glimmer calls, per build.
# The attention function is found as kernel-pair.py finds it (symbol of apply_page_range for the Muse Glimmer
# shape), and only its address range is disassembled. The script counts the call instructions per target and
# marks the targets of the namespace amx_attn_h128g4 (the AMX kernels) and any target named group_heads_ok,
# shape_ok or eligible.
# Usage: kernel-calls.py NAME=<rinzler> [NAME=<rinzler> ...]
import collections, importlib.util, os, re, subprocess, sys
R = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
spec = importlib.util.spec_from_file_location("kernel_pair", os.path.join(R, "kernel-pair.py"))
kp = importlib.util.module_from_spec(spec); spec.loader.exec_module(kp)
for item in sys.argv[1:]:
    name, _, path = item.partition("=")
    start, size, sym = kp.kernel_symbol(path, "G")
    out = subprocess.run(["objdump", "-d", "-C", "--no-show-raw-insn", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), path], capture_output=True, text=True).stdout
    insns = [l for l in out.splitlines() if re.match(r"\s*[0-9a-f]+:\s", l)]
    calls = collections.Counter()
    for l in insns:
        m = re.match(r"\s*[0-9a-f]+:\s+call\s+(.*)", l)
        if m:
            t = m.group(1)
            t = re.sub(r"^[0-9a-f]+ <(.*)>$", r"\1", t)
            calls[t[:150]] += 1
    print("build %s: attention function at 0x%x, %d bytes, %d instructions, %d call instructions to %d targets" % (
        name, start, size, len(insns), sum(calls.values()), len(calls)))
    amx = {t: n for t, n in calls.items() if "amx_attn_h128g4" in t}
    gate = {t: n for t, n in calls.items() if re.search(r"group_heads_ok|shape_ok|eligible", t)}
    print("   calls of a gate function (group_heads_ok, shape_ok, eligible): %d" % sum(gate.values()))
    print("   calls of an AMX kernel function (namespace amx_attn_h128g4): %d" % sum(amx.values()))
    for t, n in sorted(calls.items(), key=lambda x: -x[1]):
        print("   %3d x %s" % (n, t))
