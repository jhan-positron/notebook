#!/usr/bin/env python3
"""amd-mech-20261130, step 1 of muse-glimmer/status/PR5666-root-cause.md: the desk model.

Words: attention kernel = the compiled function of tron (the inference program under test) that computes attention
on the CPU. KV page = 64 stored tokens. K row = the key vector of one stored token (256 bytes, 4 cache lines).
s_pages = the score array of the kernel: one row of 64 float scores per query head (16 rows for Muse Glimmer 30B,
4 rows for llama-3.1-8b). Offset = the start address of s_pages modulo 4,096 (one memory page). Pass = the dot
product of one query head with one K row, followed by one score write. In-flight store = a write that the CPU has
not yet written to its cache. Bits 11:0 = the place of an address inside its memory page.

The model lists the reads of K rows and the score writes of one visit of a KV page in program order, as the listing
of the kernel gives them, and computes numbers per offset that the hypotheses of the plan name:

  alias(W)   Per visit: K-line reads (64 bytes) that overlap, in bits 11:0, a score write (4 bytes) among the last
             W score writes before the read. The two addresses differ above bit 11, so nothing is forwarded. The
             vendor text says that the CPU uses bits 11:0 to pick a store for forwarding (file vendor-texts.md,
             fact 5). W stands for the number of writes that are still in flight: the store queue has 64 entries,
             and one pass has one score write. Hypotheses H1b and H2 name this pairing.
  first(W)   The same, counted only for the reads of the first pass of a token (the reads that can miss the cache
             and that a prefetcher learns from).
  page_start The same as first(W), counted only for the tokens whose K row is the first or second row of a memory
             page of K data (H1b in the wording of the plan: "the first reads of a K row").
  rows2      The number of score rows that lie in the second memory page of s_pages, with halves (H1a and H1c name
             patterns of the writes; the model cannot compute a prefetcher, so it gives the split of the rows).

The K blocks start at a page boundary: every sampled K row of the 4 stored runs starts at a multiple of 256 bytes,
in the first 16 KiB of a 32 KiB block (results d1-*.json, key k_align). So the K row of token i lies at bits 11:0
= 256 x (i modulo 16).

Then it prints each number beside the stored layer times of the offset scans of the fix work (build E on
andoria-11: Muse Glimmer with both arrays moved, 19 offsets; llama-3.1-8b with s_pages moved, 32 offsets), with
the correlation. A number that does not change with the offset cannot explain a curve.

Usage: desk-model.py [--json FILE]
"""
import json
import os
import statistics
import sys

L = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/andoria-11/l2/logs"
PAGE, ROW, LINE, TOKENS = 4096, 256, 64, 64


def trace(rows, offset):
    """Program order of one visit: ('K', token, pass, line, bits 11:0 of the first byte) and ('S', token, pass, bits)."""
    out = []
    for i in range(TOKENS):
        for h in range(rows):
            for j in range(4):
                out.append(("K", i, h, j, (ROW * i + LINE * j) % PAGE))
            out.append(("S", i, h, (offset + ROW * h + 4 * i) % PAGE))
    return out


def overlap(load_lo, store_lo):
    """A 64-byte read at load_lo and a 4-byte write at store_lo share bytes modulo one page."""
    d = (store_lo - load_lo) % PAGE
    return d < LINE or d > PAGE - 4


def numbers(rows, offset, windows=(1, 2, 4, 8, 16, 64)):
    t = trace(rows, offset)
    res = {"alias": {w: 0 for w in windows}, "first": {w: 0 for w in windows}, "page_start": {w: 0 for w in windows}}
    stores = []          # bits 11:0 of the score writes so far, newest last
    # The visit before left its last writes in flight: the same trace, shifted by nothing (tokens 48..63).
    for ev in trace(rows, offset):
        if ev[0] == "S":
            stores.append(ev[3])
    stores = stores[-64:]
    for ev in t:
        if ev[0] == "S":
            stores.append(ev[3])
            continue
        _, i, h, j, lo = ev
        for w in windows:
            if any(overlap(lo, s) for s in stores[-w:]):
                res["alias"][w] += 1
                if h == 0:
                    res["first"][w] += 1
                    if i % 16 in (0, 1):
                        res["page_start"][w] += 1
    # rows of s_pages in the second memory page (a row that straddles the boundary counts by its share)
    end = offset + ROW * rows
    res["rows2"] = max(0.0, (end - PAGE) / ROW) if end > PAGE else 0.0
    return res


def stored_curve(name):
    d = json.load(open(os.path.join(L, name)))
    return {int(k): v for k, v in d["arms"]["E"]["points"].items()}


def pearson(xs, ys):
    if len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5
    return num / den


def main():
    out = {}
    for label, rows, file in (("Muse Glimmer 30B, 16 rows, both arrays moved", 16, "s3a-G-both.json"),
                              ("llama-3.1-8b, 4 rows, s_pages moved", 4, "s3a-L-s.json")):
        curve = stored_curve(file)
        offs = sorted(curve)
        nums = {o: numbers(rows, o) for o in offs}
        print("=== %s (%d offsets of %s)" % (label, len(offs), file))
        cols = [("alias(1)", lambda n: n["alias"][1]), ("alias(4)", lambda n: n["alias"][4]), ("alias(16)", lambda n: n["alias"][16]),
                ("alias(64)", lambda n: n["alias"][64]), ("first(4)", lambda n: n["first"][4]), ("first(16)", lambda n: n["first"][16]),
                ("page_start(4)", lambda n: n["page_start"][4]), ("page_start(16)", lambda n: n["page_start"][16]), ("rows2", lambda n: n["rows2"])]
        print("%7s %9s  %s" % ("offset", "layer us", " ".join("%14s" % c for c, _ in cols)))
        for o in offs:
            print("%7d %9.2f  %s" % (o, curve[o], " ".join("%14.1f" % f(nums[o]) for _, f in cols)))
        ys = [curve[o] for o in offs]
        print("%7s %9s  %s" % ("", "corr.", " ".join("%14s" % ("%+.2f" % r if r is not None else "constant") for r in
                                                      (pearson([f(nums[o]) for o in offs], ys) for _, f in cols))))
        out[label] = {str(o): {"layer_us": curve[o], **{c: f(nums[o]) for c, f in cols}} for o in offs}
        print()
    if "--json" in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
