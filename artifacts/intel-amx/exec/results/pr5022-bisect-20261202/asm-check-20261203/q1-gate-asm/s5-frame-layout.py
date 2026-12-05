#!/usr/bin/env python3
"""q1-gate-asm step 5: where the stack frame of the attention function of Muse Glimmer grows.
Reads the stored listings s3-listing-<build>.txt (no new disassembly, except the two AVX arrays, which are read
with dot_loop() and array_access() of the record's kernel-pair.py on its own listing).
Prints per build:
  - the frame bytes of the AVX arrays s_pages and dot_q (method of the record)
  - the stack addresses passed to the AMX kernels: argument 3 (rdx = s) of qk_rowmajor_128x4, arguments 2 (rsi =
    exp_rows) and 4 (rcx = o) of weights_times_v_128x4, read from the "lea" in front of each call
  - every constant C of an operand [rsp+...+C] in the function, as sorted ranges, with the number of instructions
"""
import importlib.util, os, re, sys, collections
REC = "/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202"
spec = importlib.util.spec_from_file_location("kernel_pair", os.path.join(REC, "kernel-pair.py"))
kp = importlib.util.module_from_spec(spec); argv, sys.argv = sys.argv, ["kernel_pair"]; spec.loader.exec_module(kp); sys.argv = argv

out_dir = sys.argv[1]
for item in sys.argv[2:]:
    name, _, path = item.partition("=")
    addr, size, _ = kp.kernel_symbol(path, "G")
    L = kp.listing(path, addr, size)
    fsize, falign = kp.frame(L)
    lo, hi, _ = kp.dot_loop(L)
    s_text, q_text, _, _ = kp.array_access(L, lo, hi)
    print("=== build %s: frame %d bytes (aligned to %d)" % (name, fsize, falign))
    print("AVX branch (record method): s_pages reached by %s; dot_q reached by %s" % (s_text, q_text))
    raw = open(os.path.join(out_dir, "s3-listing-%s.txt" % name)).read().splitlines()
    ins = [(int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2).strip())) for l in raw for m in [re.match(r"\s*([0-9a-f]+):\s+(.*)", l)] if m]
    for i, (a, t) in enumerate(ins):
        if t.startswith("call") and ("17qk_rowmajor_128x4" in t or "21weights_times_v_128x4" in t):
            which = "qk_rowmajor_128x4" if "17qk_rowmajor" in t else "weights_times_v_128x4"
            regs = {}
            alias = {}
            for b, u in reversed(ins[max(0, i - 14):i]):
                m = re.match(r"lea (r\w+),\[rsp\+0x([0-9a-f]+)\]$", u)
                if m and m.group(1) not in regs:
                    regs[m.group(1)] = int(m.group(2), 16)
                m = re.match(r"mov (r\w+),(r\w+)$", u)
                if m and m.group(1) not in alias and m.group(1) not in regs:
                    alias[m.group(1)] = m.group(2)
            # r14 of weights_times_v may be set earlier than 14 instructions: search farther back for an alias source
            for dst, src in alias.items():
                if dst not in regs:
                    for b, u in reversed(ins[max(0, i - 40):i]):
                        m = re.match(r"lea %s,\[rsp\+0x([0-9a-f]+)\]$" % src, u)
                        if m:
                            regs[dst] = int(m.group(1), 16); break
            show = ", ".join("%s = rsp+%d (0x%x)" % (r, v, v) for r, v in sorted(regs.items()) if r in ("rdi", "rsi", "rdx", "rcx"))
            print("AMX branch: call of %s at +0x%x; stack addresses in argument registers: %s" % (which, a - addr, show))
    consts = collections.Counter()
    for a, t in ins:
        for m in re.finditer(r"\[rsp(?:\+r\w+(?:\*\d)?)?\+0x([0-9a-f]+)\]", t):
            consts[int(m.group(1), 16)] += 1
    ks = sorted(consts)
    print("distinct constants C in operands [rsp(+index)+C]: %d, smallest %d, largest %d" % (len(ks), ks[0], ks[-1]))
    # ranges: a new range starts when the gap to the last constant is more than 256 bytes
    start = prev = ks[0]; n = consts[ks[0]]; rows = []
    for k in ks[1:]:
        if k - prev > 256:
            rows.append((start, prev, n)); start = k; n = 0
        n += consts[k]; prev = k
    rows.append((start, prev, n))
    for s, e, n in rows:
        print("   constants %5d to %5d (0x%x to 0x%x): %d operand uses" % (s, e, s, e, n))
