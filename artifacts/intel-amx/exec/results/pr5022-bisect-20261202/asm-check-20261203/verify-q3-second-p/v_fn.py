#!/usr/bin/env python3
"""Verifier: disassemble each PV kernel function named in the v2-elf-<tag>.json files
(objdump on the address range only), store the listing, and report
 - the number of instructions,
 - every instruction that names the fs register,
 - every negative displacement that equals (TLS symbol offset - rounded block size)
   of a P-buffer symbol of that build (so: which buffer the function addresses),
 - every call, and every jump whose target lies outside the function.
Also reads the raw bytes of the function straight from the ELF (no objdump) and
counts the byte pattern of 'mov rax, fs:0x0' (64 48 8b 04 25 00 00 00 00) and the
32-bit little-endian displacements of the P buffers.
usage: v_fn.py OUTDIR TAG [TAG...]"""
import json, re, struct, subprocess, sys
out = sys.argv[1]
for tag in sys.argv[2:]:
    r = json.load(open("%s/v2-elf-%s.json" % (out, tag)))
    path = r["path"]
    rounded = r["pt_tls"]["memsz_rounded"]
    bufs = {s["offset"] - rounded: s["name"] for s in r["p_buffers"]}
    text = r["text"]
    print("=== build %s: rounded block %d bytes; P buffers at tp offset %s" % (
        tag, rounded, ", ".join("%d (-0x%x)" % (k, -k) for k in sorted(bufs))))
    with open(path, "rb") as fh:
        for i, f in enumerate(r["pv_functions"]):
            lo, hi = f["addr"], f["addr"] + f["size"]
            fh.seek(text["offset"] + lo - text["addr"])
            raw = fh.read(f["size"])
            pat = bytes.fromhex("6448 8b04 2500 0000 00".replace(" ", ""))
            n_fs = raw.count(pat)
            print("  function 0x%x..0x%x (%d bytes) %s" % (lo, hi, f["size"], f["name"]))
            print("    raw bytes: 'mov rax,fs:0' pattern count %d" % n_fs)
            for k in sorted(bufs):
                d = struct.pack("<i", k)
                # every displacement from k to k+2047 that occurs as 32-bit LE (rows of the buffer)
                hits = 0
                for row in range(0, 2048, 64):
                    hits += raw.count(struct.pack("<i", k + row))
                print("    raw bytes: 32-bit displacements inside buffer at tp%+d (64-byte steps): %d, "
                      "of them the base itself: %d" % (k, hits, raw.count(d)))
            name = "%s/v3-%s-pv-%d.asm" % (out, tag, i)
            txt = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-M", "intel",
                                  "--start-address=0x%x" % lo, "--stop-address=0x%x" % hi, path],
                                 capture_output=True, text=True, check=True).stdout
            open(name, "w").write(txt)
            ins = [l for l in txt.splitlines() if re.match(r"^\s*[0-9a-f]+:\t", l)]
            print("    objdump: %d instructions, listing %s" % (len(ins), name))
            for l in ins:
                m = re.match(r"^\s*([0-9a-f]+):\t(\S+)\s*(.*)$", l)
                addr, op, args = int(m.group(1), 16), m.group(2), m.group(3)
                if "fs:" in l:
                    print("      fs    : %s" % l.strip())
                if op.startswith("call"):
                    print("      call  : %s" % l.strip())
                if op.startswith("j"):
                    t = re.match(r"([0-9a-f]+)", args)
                    if t and not (lo <= int(t.group(1), 16) < hi):
                        print("      jump out: %s" % l.strip())
            disp = {}
            for l in ins:
                for m in re.finditer(r"\[(r[a-z0-9]+)-0x([0-9a-f]+)\]", l):
                    v = -int(m.group(2), 16)
                    for k in bufs:
                        if k <= v < k + 2048:
                            disp.setdefault(k, []).append((v, l.strip()))
            for k in sorted(disp):
                vs = sorted(set(v for v, _ in disp[k]))
                print("      uses buffer at tp%+d: %d operands, displacements %d..%d; first: %s" % (
                    k, len(disp[k]), vs[0], vs[-1], disp[k][0][1]))
            if not disp:
                print("      uses NO P buffer displacement")
