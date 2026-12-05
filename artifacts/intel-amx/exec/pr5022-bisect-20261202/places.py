#!/usr/bin/env python3
"""pr5022-bisect-20261202: one table of the places of every arm, predicted at the desk and measured by a sampler run.

Words: tron = the inference program under test. rinzler = its production server. Arm = one build with its
environment. TLS block = thread-local storage, a memory block that every thread gets at the top of its stack.
Attention kernel = the compiled function apply_page_range of the Muse Glimmer shape. Frame = the stack memory of
one call of the kernel. s_pages = the score array of one KV page (a 64-token block of stored keys and values).
dot_q = the copy of the query vectors. Offset = an address modulo 4,096 bytes (one memory page). glibc setting =
GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default). Sampler run = a run with the hook PERFSP
of l2-run.sh: the profiler perf stores the stack pointer with every sample of the worker threads.

Predicted (frame-read.py): from the TLS block, the kernel frame and the frame bytes of the two arrays.
Measured (sp-check.py): the most frequent stack pointer offset inside the kernel, per engine, in the sampler run
of the arm. The array offsets "measured" are the measured stack pointer offset plus the frame byte of the listing.
A nightly build has no symbol table, so its kernel address and its frame come from the table of the earlier work
(tls-test-summary.py) and from the listing of our build of the same commit.

Usage: places.py <results folder of one host> [--json FILE]
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
U = "/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked"
ST = "/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked"
PAGE, RULE_CONSTANT, DEFAULT_SETTING = 4096, 64, 512
# arm: (label, build folder, glibc setting, sampler run, kernel "<address>:<size>" for a build without symbols,
#       build with symbols of the same commit for the frame)
ARMS = {
    "x": ("nightly build (all models), Nov 25", U + "/2026.11.25-73ab1891", 512, "G__x__p9001", "0x887ced0:0x2787", U + "/b35build.x-73ab1891"),
    "y": ("nightly build (all models), Nov 26", U + "/2026.11.26-d78690db", 512, "G__y__p9001", "0x88f68c0:0x337d", U + "/b35build.y-d78690db"),
    "C": ("our build (2 models), commit before PR 5022", U + "/b35build.a-1a7e0b63", 3968, "G__C__p9001", None, None),
    "S": ("commit before PR 5022 + gate line", ST + "/swdbuild.s-1a7e0b63", 3968, "G__S__p9101", None, None),
    "T": ("commit before PR 5022 + second thread-local buffer", ST + "/swdbuild.t-1a7e0b63", 3968, "G__T__p9102", None, None),
    "U": ("commit before PR 5022 + both changes", ST + "/swdbuild.u-1a7e0b63", 3968, "G__U__p9103", None, None),
    "D": ("our build (2 models), PR 5022", U + "/b35build.b-67a380d9", 3968, "G__D__p9001", None, None),
    "V": ("commit before PR 5022, stack moved to the slow place", U + "/b35build.a-1a7e0b63", 1344, "G__V__p9201", None, None),
    "W": ("PR 5022, stack moved to the fast place", U + "/b35build.b-67a380d9", 2496, "G__W__p9202", None, None),
    "K": ("commit before PR 5022 + gate line, stack moved to the slow place", ST + "/swdbuild.s-1a7e0b63", 1920, "G__K__p9203", None, None),
    "Z": ("commit before PR 5022 + both changes, stack moved to the fast place", ST + "/swdbuild.u-1a7e0b63", 2496, "G__Z__p9204", None, None),
    "Q": ("commit before PR 5022, stack moved to the place of the second-buffer build", U + "/b35build.a-1a7e0b63", 1920, "G__Q__p9301", None, None),
    # The revert builds of 2026-12-03: the PR commit with one code change of the PR taken out (patches/revert-*.patch).
    "g": ("PR 5022 without the gate line", ST + "/swdbuild.g-67a380d9", 3968, "G__g__p9401", None, None),
    "b": ("PR 5022 with one buffer P", ST + "/swdbuild.b-67a380d9", 3968, "G__b__p9402", None, None),
    "n": ("PR 5022 without the gate line, with one buffer P", ST + "/swdbuild.n-67a380d9", 3968, "G__n__p9403", None, None),
    "h": ("PR 5022 with the transpose loop in the source file", ST + "/swdbuild.h-67a380d9", 3968, "G__h__p9404", None, None),
    "f": ("PR 5022 with the zero fill of s_pages", ST + "/swdbuild.f-67a380d9", 3968, "G__f__p9405", None, None),
    "m": ("PR 5022 with the copy after the PV kernel", ST + "/swdbuild.m-67a380d9", 3968, "G__m__p9406", None, None),
    # The test of jhan of 2026-12-04: the PR commit with "return false" in shape_ok (o), and the same without the
    # three explicit instantiations for 16 heads (l, lower-case L).
    "o": ("PR 5022 with return false in shape_ok", ST + "/swdbuild.o-67a380d9", 3968, "G__o__p9601", None, None),
    "l": ("PR 5022 with return false in shape_ok, without the 16-head instantiations", ST + "/swdbuild.l-67a380d9", 3968, "G__l__p9602", None, None),
}


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def tls_bytes(path):
    out = subprocess.run(["python3", "-B", os.path.join(HERE, "tls_read.py"), path], capture_output=True, text=True).stdout
    m = re.search(r"memory bytes (\d+), alignment (\d+)", out)
    return int(m.group(1)), int(m.group(2))


def frame_of(kp, path):
    start, size, _ = kp.kernel_symbol(path, "G")
    L = kp.listing(path, start, size)
    fsize, _ = kp.frame(L)
    lo, hi, _ = kp.dot_loop(L)
    s_text, q_text, _, _ = kp.array_access(L, lo, hi)
    num = lambda t: int(re.match(r"stack pointer \+ (\d+)$", t).group(1))
    return fsize, num(s_text), num(q_text), len(L)


def measured(l2, run, rinzler, kernel):
    """List of (engine, most frequent stack pointer offset, share in percent, samples inside the kernel)."""
    if not os.path.exists(os.path.join(l2, run + ".txt")):
        return None
    cmd = ["python3", "-B", os.path.join(HERE, "sp-check.py"), "--l2", l2, "--run", run, "--cell", "G", "--binary", rinzler]
    if kernel:
        cmd += ["--kernel", kernel]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    res = []
    for m in re.finditer(r"engine (\S+) +samples +\d+, inside the kernel +(\d+); stack pointer modulo 4096 inside the kernel: (\d+) \(([\d.]+) %\)", out):
        res.append((m.group(1), int(m.group(3)), float(m.group(4)), int(m.group(2))))
    return res or None


def main():
    res = sys.argv[1]
    l2 = os.path.join(res, "l2")
    kp = module("kernel_pair", "kernel-pair.py")
    rows = {}
    print("%-3s %-68s %7s %7s %6s %7s %6s | %-22s | %-22s" % ("arm", "build", "setting", "TLS", "frame", "s_pages", "dot_q",
                                                         "predicted sp, s, q", "measured sp (share), s, q"))
    for arm, (label, folder, setting, run, kernel, sym_folder) in ARMS.items():
        rinzler = folder + "/opt/positron/bin/rinzler"
        if not os.path.exists(rinzler):
            continue
        mem, align = tls_bytes(rinzler)
        rounded = -(-mem // align) * align
        fsize, s_byte, q_byte, n_ins = frame_of(kp, (sym_folder or folder) + "/opt/positron/bin/rinzler")
        sp = (RULE_CONSTANT - rounded - (setting - DEFAULT_SETTING) - fsize) % PAGE
        row = {"label": label, "setting": setting, "tls": mem, "tls_rounded": rounded, "frame": fsize, "s_byte": s_byte,
               "q_byte": q_byte, "instructions": n_ins, "predicted": {"sp": sp, "s_pages": (sp + s_byte) % PAGE, "dot_q": (sp + q_byte) % PAGE},
               "sampler_run": run, "measured": None}
        got = measured(l2, run, rinzler, kernel)
        text = "no sampler run yet"
        if got:
            sps = sorted(set(g[1] for g in got))
            share = min(g[2] for g in got)
            row["measured"] = {"engines": [{"engine": g[0], "sp": g[1], "share": g[2], "samples": g[3]} for g in got]}
            if len(sps) == 1:
                row["measured"].update({"sp": sps[0], "s_pages": (sps[0] + s_byte) % PAGE, "dot_q": (sps[0] + q_byte) % PAGE,
                                        "min_share": share, "equal_to_prediction": sps[0] == sp})
                text = "%d (%.1f %%), %d, %d%s" % (sps[0], share, (sps[0] + s_byte) % PAGE, (sps[0] + q_byte) % PAGE,
                                                 "" if sps[0] == sp else "  DIFFERS from the prediction")
            else:
                text = "engines differ: %s" % sps
        rows[arm] = row
        print("%-3s %-68s %7d %7d %6d %7d %6d | %-22s | %s" % (arm, label, setting, mem, fsize, s_byte, q_byte,
                                                              "%d, %d, %d" % (sp, (sp + s_byte) % PAGE, (sp + q_byte) % PAGE), text))
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
            json.dump(rows, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
