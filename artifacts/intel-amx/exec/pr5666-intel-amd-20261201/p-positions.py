#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: where the two work arrays of the attention kernel lie, from the samples of spsample.

Words: tron = the inference program under test. runtron = its command-line tool. rinzler = its production server.
Attention kernel = the compiled function apply_page_range of the Muse Glimmer shape (4 cards). s_pages = the score
array of the kernel. dot_q = the copy of the query vectors. Both are on the stack. Offset = address modulo 4096 (a
memory page has 4,096 bytes). spsample (folder sampler/) starts the program and reads the registers of every
thread by ptrace. One line of its table is one thread at one sample: instruction pointer rip, stack pointer rsp,
thread pointer fs_base, and the general registers.

How an address is read from a sample. The dot-product loop of the kernel runs 16 passes per key token. The script
finds the loop in the listing of the program file (objdump -d -M intel) by its instructions:
    vmovaps zmm0, [Q + rsi + ...]        three reads of the query copy (Q is "rsp + constant" or a register)
    vdpbf16ps zmm3, zmm0, [rax + rcx]    the dot product with the key vector (four of them)
    vmovss [rdx + rsi], xmm0             the write of one score
    add rsi, 0x100 ; cmp rsi, 0x1000 ; jne <start of the loop>
and it reads which register holds the index of the key token: rdx is loaded as "start of s_pages + 4 x index"
right before the loop (the index register is r12 in the builds of commit d78690dbf6 and r14 in the nightly file
of 2026-11-25). So, for a sample whose rip lies inside the loop:
    start of s_pages = rdx - 4 x index
    start of dot_q   = Q without the rsi part (rsp + constant, or the register)
    start of the key block of the KV page = rax
For a sample whose rip lies anywhere inside the kernel, the script also reports rsp modulo 4096.
The load address of the program comes from the maps file that spsample copies (the mapping of the file with
offset 0). The kernel is given as a file address and a size (nm -S), or as a pattern for the symbol name.

Usage: p-positions.py --tsv RUN.tsv --maps RUN.maps.0 --binary-maps PATH_ON_THE_TEST_MACHINE --binary-local PATH
           (--kernel START:SIZE | --kernel-sym REGEX) [--json FILE]
"""
import collections
import json
import re
import subprocess
import sys

PAGE = 4096


def opt(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def kernel_by_symbol(binary, pattern):
    out = subprocess.run(["nm", "-S", "-C", "--defined-only", binary], capture_output=True, text=True).stdout
    hits = []
    for line in out.splitlines():
        f = line.split(None, 3)
        if len(f) == 4 and re.search(pattern, f[3]):
            hits.append((int(f[0], 16), int(f[1], 16), f[3]))
    if len(hits) != 1:
        raise SystemExit("the pattern %r matches %d symbols of %s (need exactly 1)" % (pattern, len(hits), binary))
    return hits[0][0], hits[0][1]


def find_loop(binary, start, size):
    """(loop start, loop end, register of dot_q, constant of dot_q, register of the token index) from the listing."""
    out = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel", "--start-address=%d" % start,
                          "--stop-address=%d" % (start + size), binary], capture_output=True, text=True).stdout
    ins = []
    for line in out.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)$", line)
        if m:
            ins.append((int(m.group(1), 16), re.sub(r"\s+", " ", m.group(2)).strip()))
    found = []
    for i, (addr, text) in enumerate(ins):
        m = re.match(r"jne ([0-9a-f]+)", text)
        if not m or i < 3:
            continue
        if not (ins[i - 1][1] == "cmp rsi,0x1000" and ins[i - 2][1] == "add rsi,0x100"
                and re.match(r"vmovss DWORD PTR \[rdx\+rsi\*1\],xmm0", ins[i - 3][1])):
            continue
        target = int(m.group(1), 16)
        j = next((k for k, (a, _) in enumerate(ins) if a == target), None)
        if j is None or j >= i:
            continue
        body = [t for _, t in ins[j:i + 1]]
        if sum(1 for t in body if t.startswith("vdpbf16ps") and "[rax+rcx*1" in t) != 4:
            continue
        m = re.match(r"vmovaps zmm0,ZMMWORD PTR \[(rsp|r\d+|r[a-z]{2})\+rsi\*1\+(0x[0-9a-f]+)\]", body[0])
        if not m:
            continue
        before = " ; ".join(t for _, t in ins[max(0, j - 8):j])
        idx = re.search(r"lea rdx,\[[^\]]*?(r\d+|r[a-z]{2})\*4", before)
        if not idx:
            raise SystemExit("the loop at %#x does not load rdx with 4 x <token index> in front of it: %s" % (target, before))
        found.append((target, ins[i + 1][0] if i + 1 < len(ins) else start + size, m.group(1), int(m.group(2), 16), idx.group(1)))
    if len(found) != 1:
        raise SystemExit("found %d dot-product loops in the kernel at %#x of %s (need exactly 1)" % (len(found), start, binary))
    return found[0]


def load_bases(maps_path, binary):
    bases, pid = {}, None
    for line in open(maps_path, errors="replace"):
        if line.startswith("# pid "):
            pid = int(line.split()[2])
            continue
        f = line.split()
        if len(f) >= 6 and f[5] == binary and int(f[2], 16) == 0:
            bases.setdefault(pid, int(f[0].split("-")[0], 16))
    return bases


def counts(values):
    c = collections.Counter(values)
    return ", ".join("%d (%d lines)" % (v, n) for v, n in sorted(c.items(), key=lambda kv: -kv[1]))


def main():
    argv = sys.argv[1:]
    tsv, maps, bmaps = opt(argv, "--tsv"), opt(argv, "--maps"), opt(argv, "--binary-maps")
    blocal = opt(argv, "--binary-local", bmaps)
    if not tsv or not maps or not bmaps or not (opt(argv, "--kernel") or opt(argv, "--kernel-sym")):
        raise SystemExit(__doc__)
    if opt(argv, "--kernel"):
        k0, ksize = (int(x, 0) for x in opt(argv, "--kernel").split(":"))
    else:
        k0, ksize = kernel_by_symbol(blocal, opt(argv, "--kernel-sym"))
    l0, l1, qreg, qadd, ireg = find_loop(blocal, k0, ksize)
    bases = load_bases(maps, bmaps)
    if not bases:
        raise SystemExit("the program file %s is not in %s" % (bmaps, maps))
    rows = []
    with open(tsv) as f:
        head = f.readline().rstrip("\n").split("\t")
        need = ["sample", "pid", "tid", "comm", "rip", "rsp", "fs_base", "rdx", "rax", "rcx", ireg] + ([qreg] if qreg != "rsp" else [])
        missing = [n for n in need if n not in head]
        if missing:
            raise SystemExit("the table %s has no column %s" % (tsv, ", ".join(missing)))
        for line in f:
            v = line.rstrip("\n").split("\t")
            if len(v) != len(head):
                raise SystemExit("a line of %s has %d fields, the header has %d" % (tsv, len(v), len(head)))
            r = dict(zip(head, v))
            for k in head:
                if k != "comm":
                    r[k] = int(r[k], 0)
            rows.append(r)
    kernel, loop = [], []
    for r in rows:
        base = bases.get(r["pid"])
        if base is None:
            continue
        rel = r["rip"] - base
        if k0 <= rel < k0 + ksize:
            kernel.append(r)
            if l0 <= rel < l1:
                r["_s"] = (r["rdx"] - 4 * r[ireg]) % PAGE
                r["_q"] = (r[qreg] + qadd) % PAGE
                r["_k"] = r["rax"] % PAGE
                r["_srel"] = (r["rdx"] - 4 * r[ireg]) - r["rsp"]
                loop.append(r)
    kt = {(r["pid"], r["tid"]) for r in kernel}
    lt = {(r["pid"], r["tid"]) for r in loop}
    out = {
        "tsv": tsv, "program": bmaps, "kernel": [hex(k0), ksize], "loop": [hex(l0), hex(l1)],
        "dot_q_rule": "%s + %d" % (qreg, qadd), "token_index_register": ireg, "load_base": {str(k): hex(v) for k, v in bases.items()},
        "lines": len(rows), "samples": len({r["sample"] for r in rows}),
        "threads": len({(r["pid"], r["tid"]) for r in rows}),
        "kernel_lines": len(kernel), "kernel_threads": len(kt), "loop_lines": len(loop), "loop_threads": len(lt),
        "rsp_mod_4096": dict(collections.Counter(r["rsp"] % PAGE for r in kernel)),
        "s_pages_offset": dict(collections.Counter(r["_s"] for r in loop)),
        "dot_q_offset": dict(collections.Counter(r["_q"] for r in loop)),
        "key_block_offset": dict(collections.Counter(r["_k"] for r in loop)),
        "s_pages_minus_rsp": dict(collections.Counter(r["_srel"] for r in loop)),
        "token_index_out_of_range": sum(1 for r in loop if not 0 <= r[ireg] < 64),
        "fs_base_mod_4096_kernel_threads": dict(collections.Counter(
            fs % PAGE for fs in {(r["pid"], r["tid"]): r["fs_base"] for r in kernel}.values())),
        "s_pages_offset_threads": {str(k): len({(r["pid"], r["tid"]) for r in loop if r["_s"] == k}) for k in {r["_s"] for r in loop}},
    }
    print("%s  (program %s)" % (tsv.rsplit("/", 1)[-1], bmaps))
    print("  kernel at %#x, %d bytes; dot-product loop %#x to %#x; dot_q starts at %s" % (k0, ksize, l0, l1, out["dot_q_rule"]))
    print("  table: %d lines, %d samples, %d threads" % (out["lines"], out["samples"], out["threads"]))
    print("  inside the kernel: %d lines of %d threads; inside the dot-product loop: %d lines of %d threads" % (
        len(kernel), len(kt), len(loop), len(lt)))
    if kernel:
        print("  stack pointer modulo 4096 inside the kernel: %s" % counts(r["rsp"] % PAGE for r in kernel))
        print("  thread pointer modulo 4096 of these threads: %s" % ", ".join(
            "%d (%d threads)" % (v, n) for v, n in sorted(out["fs_base_mod_4096_kernel_threads"].items())))
    if loop:
        print("  offset of s_pages (rdx - 4 x %s): %s" % (ireg, counts(r["_s"] for r in loop)))
        print("  offset of dot_q (%s): %s" % (out["dot_q_rule"], counts(r["_q"] for r in loop)))
        print("  s_pages minus the stack pointer, bytes: %s" % counts(r["_srel"] for r in loop))
        print("  offset of the key block (rax): %s" % counts(r["_k"] for r in loop))
        if out["token_index_out_of_range"]:
            print("  WARNING: %d loop lines have a token index %s outside 0 to 63" % (out["token_index_out_of_range"], ireg))
    else:
        print("  NO SAMPLE inside the dot-product loop")
    if opt(argv, "--json"):
        json.dump(out, open(opt(argv, "--json"), "w"), indent=1)


main()
