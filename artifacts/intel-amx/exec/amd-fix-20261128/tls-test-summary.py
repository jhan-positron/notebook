#!/usr/bin/env python3
"""amd-regress-20261127: the stack position test (queue-andoria-07j.sh), one line per run.

Words: tron = the inference program under test. rinzler = its production server. Arm = one rinzler file under test.
TLS = thread-local storage, a block of per-thread variables. glibc puts the TLS block at the top of every thread
stack, so its size sets where the stack frames of the thread lie. The glibc setting glibc.rtld.optional_static_tls
adds spare bytes to the block (512 by default). Stack pointer = the CPU register that holds the address of the
current stack frame. Software-attention layer = a model layer in which the pool workers of the CPU compute the
attention. Attention kernel = the function apply_page_range.

For every run of the given passes the script reads:
  - the extra environment of the engines from the run record (the setting that was really applied)
  - tron's own attention timers (TRON_ATTN_STATS=1): the time of one software-attention layer, of one layer with
    attention on the FPGA cards, and of the decode step, as the mean over the engines of the run
  - the stack pointer samples of the pool workers (hook PERFSP): the most frequent value of the stack pointer
    modulo 4096 among the samples inside the attention kernel. The script also prints the position that the sizes
    predict: minus (TLS size + spare bytes - 512) minus the frame size of the kernel, modulo 4096. The two differ by
    a constant of the commit (the frames of the callers).
  - the decode rate of the second round

amd-fix-20261128: --alias "t=y" gives arm t the kernel address, the TLS size and the frame size of arm y. It is
for an arm that runs the file of another arm with a different environment (the moved file y of step S1c).

Usage: tls-test-summary.py --l2 DIR --passes "101 102 ..." [--cell G] [--alias "t=y"] [--json FILE]
"""
import collections
import glob
import gzip
import importlib.util
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
U = "/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked"
# the attention kernel per model and file: virtual address and size (find-function.py, nm of our builds)
KERNELS = {"G": {"x": ("2026.11.25-73ab1891", 0x887ced0, 0x2787), "y": ("2026.11.26-d78690db", 0x88f68c0, 0x337d),
                 "X": ("b35build.x-73ab1891", 0x1923240, 0x2787), "Y": ("b35build.y-d78690db", 0x1939480, 0x337d)},
           "L": {"x": ("2026.11.25-73ab1891", 0xb96e3f0, 0x3278), "y": ("2026.11.26-d78690db", 0xba200c0, 0x32a2),
                 "X": ("b35build.x-73ab1891", 0x1cfcba0, 0x3278), "Y": ("b35build.y-d78690db", 0x1d1b640, 0x32a2)}}
KERNELS["C"] = KERNELS["L"]
TLS = {"x": 17856, "y": 19968, "X": 14464, "Y": 16512}     # PT_TLS size rounded up to its alignment of 64 bytes
# stack frame of the attention kernel ("sub rsp" in its first lines): Muse Glimmer and llama-3.1-8b
FRAMES = {"G": {"x": 0x24c0, "y": 0x3600, "X": 0x24c0, "Y": 0x3600}, "L": {"x": 0x29c0, "y": 0x2a00, "X": 0x29c0, "Y": 0x2a00}}
FRAMES["C"] = FRAMES["L"]
KERNEL, FRAME = KERNELS["G"], FRAMES["G"]

def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def sp_mode(path, arm):
    """Most frequent stack pointer (modulo 4096) among the samples inside the attention kernel, with its share."""
    if not os.path.exists(path) or arm not in KERNEL:
        return None
    version, start, size = KERNEL[arm]
    segs = module("perf_funcs", "perf-funcs.py").load_segments("%s/%s/opt/positron/bin/rinzler" % (U, version))
    def vaddr(off):
        for p_offset, p_vaddr, p_filesz in segs:
            if p_offset <= off < p_offset + p_filesz:
                return off - p_offset + p_vaddr
        return None
    inside, anywhere = collections.Counter(), collections.Counter()
    with gzip.open(path, "rt", errors="replace") as fh:
        for line in fh:
            m = re.search(r"SP:0x([0-9a-f]+)", line)
            if not m:
                continue
            sp = int(m.group(1), 16)
            anywhere[sp % 4096] += 1
            d = re.search(r"rinzler\+0x([0-9a-f]+)\)", line)
            if d:
                va = vaddr(int(d.group(1), 16))
                if va is not None and start <= va < start + size:
                    inside[sp % 4096] += 1
    if not anywhere:
        return None
    c = inside or anywhere
    top = c.most_common(3)
    n = sum(c.values())
    return {"mod4096": top[0][0], "share": top[0][1] / n, "samples": n, "in_kernel": bool(inside),
            "top": [[v, k / n] for v, k in top]}


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, passes, cell = opt("--l2"), opt("--passes").split(), opt("--cell", "G")
    global KERNEL, FRAME
    KERNEL, FRAME = KERNELS[cell], FRAMES[cell]
    for pair in opt("--alias", "").split():
        new, _, known = pair.partition("=")
        KERNEL[new], FRAME[new], TLS[new] = KERNEL[known], FRAME[known], TLS[known]
    ats = module("attnstats_summary", "attnstats-summary.py")
    rows = []
    for p in passes:
        for rec in sorted(glob.glob(os.path.join(l2, "%s__?__p%s.txt" % (cell, p)))):
            run = os.path.basename(rec)[:-4]
            arm = run.split("__")[1]
            text = open(rec, errors="replace").read()
            env = sorted(set(re.findall(r"extra environment: (.*)", text)))
            spare = re.search(r"optional_static_tls=(\d+)", " ".join(env))
            spare = int(spare.group(1)) if spare else 512
            engines = []
            for f in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.attnstats"))):
                r = ats.engine_record(f)
                if not r:
                    continue
                sw = [v for v in r["layers"].values() if v["fpga_query_passes"] == 0 and v["T4_us"] > 0]
                hw = [v for v in r["layers"].values() if v["fpga_query_passes"] > 0 and v["T4_us"] > 0]
                engines.append({"T1": r["T1_us"], "sw": sum(v["T4_us"] for v in sw) / max(len(sw), 1), "hw": (sum(v["T4_us"] for v in hw) / len(hw)) if hw else 0.0,
                                "wait": r["T5_us"], "compute": r["compute_us"]})
            rate = None
            jf = os.path.join(l2, run + ".json")
            if os.path.exists(jf):
                q = [x["tps_all_tokens"] for x in json.load(open(jf))["requests"] if x["round"] == 1]
                rate = statistics.fmean(q) if q else None
            sps = [sp_mode(f, arm) for f in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.sp.gz")))]
            sps = [s for s in sps if s]
            row = {"run": run, "arm": arm, "pass": p, "spare": spare, "env": env, "ok": os.path.exists(os.path.join(l2, run + ".ok")),
                   "expected_mod4096": (-(TLS[arm] + spare - 512) - FRAME[arm]) % 4096 if arm in TLS else None,
                   "sp": sps, "engines": engines, "rate": rate}
            for k in ("T1", "sw", "hw", "wait", "compute"):
                row[k] = statistics.fmean(e[k] for e in engines) if engines else None
            rows.append(row)
    print("%-13s %-6s %-22s %-22s %8s %8s %9s %9s %7s" % ("run", "spare", "stack position, rel.", "sp mod 4096 in kernel", "SW layer", "HW layer", "step", "join wait", "rate"))
    for r in rows:
        sp = ", ".join("%d (%.0f %%)" % (s["mod4096"], 100 * s["share"]) for s in r["sp"]) or "-"
        f = lambda v, fmt: (fmt % v) if v is not None else "-"  # noqa: E731
        print("%-13s %-6d %-22s %-22s %8s %8s %9s %9s %7s%s" % (
            r["run"], r["spare"], "frame at const + %s" % r["expected_mod4096"], sp, f(r["sw"], "%.1f"), f(r["hw"], "%.1f"), f(r["T1"], "%.0f"),
            f(r["wait"], "%.0f"), f(r["rate"], "%.2f"), "" if r["ok"] else "  (run not ok)"))
    js = opt("--json")
    if js:
        json.dump(rows, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
