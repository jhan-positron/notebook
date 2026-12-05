#!/usr/bin/env python3
"""pr5022-bisect-20261202: count the samples of every sampler run that are not at the main stack pointer offset.

Words: tron = the inference program under test. rinzler = its production server. Arm = one build with its
environment. Kernel = the attention function of Muse Glimmer inside rinzler. Sampler run = a run with the stack
pointer sampler (never counted for decode perf). Stack pointer offset = the stack pointer of a worker thread
modulo 4,096 bytes. Main offset = the offset that places.py reports for the arm (the most frequent one).
Frame = the stack frame of the kernel, in bytes (from the listing of the build).

Why: places.py prints the share of the samples at the main offset rounded to 0.1 %. This tool gives the exact
counts, and it says where the other samples lie. A sample at the entry or at the exit of the kernel has a stack
pointer above the top of the frame (the function has not made its frame yet, or has removed it already). The tool
prints, for every other sample, that distance in bytes and the byte of the kernel where the sample was taken.
A sample in the first 16 bytes of the kernel is a sample of its entry code (the pushes of the saved registers).

It reads the arms from places.py (table ARMS), the main offset and the frame from places.json, and the sample
files l2/logs/<sampler run>.<engine>.sp.gz. It changes no run file.

Usage: sp-other-samples.py <results folder of one host> [--json FILE]
"""
import collections
import glob
import gzip
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def module(name, file):
    """Load a script of this folder as a module, without its command line."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    res = sys.argv[1]
    out_file = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    pl, kp, pf = module("places", "places.py"), module("kernel_pair", "kernel-pair.py"), module("perf_funcs", "perf-funcs.py")
    places = json.load(open(os.path.join(res, "places.json")))
    out = {}
    for arm, (label, folder, setting, run, kernel, sym) in pl.ARMS.items():
        binary = folder + "/opt/positron/bin/rinzler"
        if kernel:
            start, size = (int(v, 16) for v in kernel.split(":"))
        else:
            start, size, _ = kp.kernel_symbol(binary, "G")
        segs = pf.load_segments(binary)

        def vaddr(off):
            for p_offset, p_vaddr, p_filesz in segs:
                if p_offset <= off < p_offset + p_filesz:
                    return off - p_offset + p_vaddr
            return None

        frame, sp = places[arm]["frame"], places[arm]["measured"]["sp"]
        engines = []
        for f in sorted(glob.glob(os.path.join(res, "l2", "logs", run + ".*.sp.gz"))):
            inside, at = collections.Counter(), collections.Counter()
            with gzip.open(f, "rt", errors="replace") as fh:
                for line in fh:
                    m = re.search(r"SP:0x([0-9a-f]+)", line)
                    d = re.search(r"rinzler\+0x([0-9a-f]+)\)", line)
                    if not (m and d):
                        continue
                    va = vaddr(int(d.group(1), 16))
                    if va is not None and start <= va < start + size:
                        offset = int(m.group(1), 16) % 4096
                        inside[offset] += 1
                        if offset != sp:
                            at[(va - start, (offset - sp - frame) % 4096)] += 1
            other = {k: c for k, c in inside.items() if k != sp}
            above = sorted(((k - sp - frame) % 4096, c) for k, c in other.items())   # bytes above the top of the frame
            engines.append({"engine": os.path.basename(f).split(".")[-3], "inside": sum(inside.values()), "main": inside[sp],
                            "other": sum(other.values()), "bytes_above_frame_top": above,
                            "kernel_byte_and_bytes_above_frame_top": sorted([k, d, c] for (k, d), c in at.items())})
        if not engines:
            raise SystemExit("no sample file of the sampler run %s" % run)
        out[arm] = {"run": run, "engines": engines}
        print(arm, run, " ".join("engine %s: %d samples in the kernel, %d not at the main offset %s"
                                 % (e["engine"], e["inside"], e["other"], e["bytes_above_frame_top"]) for e in engines))
    every = [e for a in out.values() for e in a["engines"]]
    total, other = sum(e["inside"] for e in every), sum(e["other"] for e in every)
    print("all sampler runs: %d samples inside the kernel, %d not at the main offset (%.3f %%)" % (total, other, 100.0 * other / total))
    print("largest count in one engine of one run: %d" % max(e["other"] for e in every))
    print("smallest share at the main offset in one engine of one run: %.3f %%" % min(100.0 * e["main"] / e["inside"] for e in every))
    print("distances above the top of the frame, in bytes: %s" % sorted(set(d for e in every for d, _ in e["bytes_above_frame_top"])))
    entry = sum(c for e in every for k, _, c in e["kernel_byte_and_bytes_above_frame_top"] if k < 16)
    print("of the %d other samples: %d in the first 16 bytes of the kernel (entry code), %d elsewhere" % (other, entry, other - entry))
    for arm in out:
        later = sorted((k, d, c) for e in out[arm]["engines"] for k, d, c in e["kernel_byte_and_bytes_above_frame_top"] if k >= 16)
        if later:
            print("  %s: outside the first 16 bytes (kernel byte, bytes above the top of the frame, count): %s" % (arm, later))
    if out_file:
        json.dump(out, open(out_file, "w"), indent=1)
        print("written:", out_file)


if __name__ == "__main__":
    main()
