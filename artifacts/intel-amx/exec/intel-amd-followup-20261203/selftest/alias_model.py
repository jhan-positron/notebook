#!/usr/bin/env python3
"""A desk model of the memory reads and writes of ONE page visit of the AMX code in build YB, in the order of the
compiled code (listing of rinzler YB: first kernel 0x1a6f9a0, second kernel 0x1a70230, calling function 0x1193fb0,
path with an earlier valid state). It counts the reads whose address has the same low 12 bits as an earlier write
to ANOTHER address (the "4K aliasing" case of the Intel optimization manual, section 15.8).

Rule for one read: take the newest earlier write whose byte range modulo 4096 overlaps the range of the read. When
that write goes to the same address, the read takes its data (no event). When it goes to another address, this is
one event, and its distance is the number of writes between the two (0 = the write directly before).
The visit repeats: the reads at the start of a visit see the writes at the end of the visit before.

Fixed places (measured in the nightly build y, run H__y__p39107): K plane 0, V plane 0, v_star 0. Frame of the
calling function and of the first kernel: aligned to 4096 in build YB (compiled code), so a slot has its
displacement modulo 4096. Left out: heap bookkeeping, m_star and s_star (4 bytes each, place changes per token),
the inside of expf and of the page lookup function, thread-local flags.
THIS IS A MODEL OF ADDRESSES, NOT A MEASUREMENT OF TIME."""
import json, sys, collections

def visit(q, t, s, p, o):
    ops = []   # (kind, region, lin, size, pageoff)
    base = {"Q": q, "K": 0, "T": t, "S": s, "P": p, "V": 0, "O": o, "VS": 0, "FR": 0, "F1": 0, "RO": 0}
    def add(kind, region, lin, size):
        ops.append((kind, region, lin, size, (base[region] + lin) % 4096))
    L = lambda r, lin, size=8: add("L", r, lin, size)
    W = lambda r, lin, size=8: add("W", r, lin, size)
    # --- before the first kernel (frame slots of the calling function, from the listing 1194e89..1195138)
    for d in (0x4f0, 0x530): L("FR", d)
    for d in (0x410, 0x610, 0x7f8, 0x7f0): W("FR", d)
    L("FR", 0x678); L("FR", 0x470); W("FR", 0x630, 4); L("FR", 0x4b0); W("FR", 0x480); W("FR", 0x500)
    L("FR", 0x450); L("FR", 0x40b, 1); L("FR", 0x448); L("FR", 0x5d0)
    W("FR", 0x600); W("FR", 0x458); W("FR", 0x7d0)
    L("FR", 0x480, 4); L("FR", 0x630, 4); L("FR", 0x500, 4); L("FR", 0x4ac, 4); L("FR", 0x4b0)
    W("FR", 0xa000); L("FR", 0x410); W("FR", 0x1000); W("FR", 0x4c8); W("FR", 0xc000); W("FR", 0x480)
    W("FR", -8)                                    # call of the page lookup function
    for d in (0xc000, 0xc008, 0xc010): W("FR", d)  # its 24-byte result
    L("FR", -8)
    for d in (0xc000, 0xc008, 0xc010): L("FR", d)
    W("FR", 0x618); L("FR", 0x480); W("FR", 0x450)
    # --- first kernel
    W("FR", -8)
    for d in (-16, -24, -32, -40, -48, -56): W("FR", d)
    L("FR", 0x618); W("F1", 0xff8)
    for step in range(4):
        for row in range(16): L("Q", 1024 * step + 64 * row, 64)
        for b in range(4):
            for row in range(16): L("K", 4096 * b + 64 * step + 256 * row, 64)
    for i in range(64): W("T", 64 * i, 64)
    L("F1", 0xff8)
    for r in range(4):
        for j in range(16): L("T", 1024 * r + 64 * j, 64)
        for h in range(16): W("S", 64 * r + 256 * h, 64)
    for d in (-56, -48, -40, -32, -24, -16, -8): L("FR", d)
    # --- softmax step
    L("FR", 0x680); W("FR", 0x448); L("FR", 0x438); L("RO", 0xb3c, 4); L("FR", 0x40c, 1); L("FR", 0x458)
    consts = (0x4d8, 0x820, 0x290, 0x5c0, 0x4d4, 0x264, 0x91c, 0x918, 0x948, 0x498)
    for h in range(16):
        L("FR", 0x800, 64)
        for k in range(4):
            L("S", 256 * h + 64 * k, 64); W("S", 256 * h + 64 * k, 64)
        for c in consts: L("RO", c, 4)
        for k in range(4): W("S", 256 * h + 64 * k, 64)
        W("FR", 0xa000 + 4 * h, 4); W("FR", 0x1000 + 4 * h, 4)
        W("FR", -8); L("FR", -8)                   # call of expf and its return
        L("FR", 0x458); L("FR", 0x40c, 1); L("RO", 0xb3c, 4)
        W("FR", 0x7000 + 4 * h, 4)
    # --- between the softmax step and the second kernel
    L("FR", 0x640); L("FR", 0x4c0); L("FR", 0x4b0); W("FR", 0x4a0); W("FR", 0x498); W("FR", 0x4c8)
    W("FR", -8)
    for d in (0x4c8, 0x4d0, 0x4d8): W("FR", d)
    L("FR", -8)
    for d in (0x4c8, 0x4d0, 0x410, 0x4d8, 0x450): L("FR", d)
    # --- second kernel
    W("FR", -8)
    for d in (-16, -24, -32, -40, -48, -56, -64): W("FR", d)
    for i in range(32):
        L("S", 128 * i + 64, 64); L("S", 128 * i, 64); W("P", 64 * i, 64)
    for half in range(2):
        for sidx in range(2):
            for row in range(16): L("P", 64 * sidx + 128 * row, 64)
            for tt in range(4):
                for row in range(16): L("V", 8192 * sidx + 256 * half + 64 * tt + 512 * row, 64)
        for tt in range(4):
            for row in range(16): W("O", 256 * half + 64 * tt + 512 * row, 64)
    for d in (-56, -48, -40, -32, -24, -16, -8): L("FR", d)
    # --- update of the running sums
    L("FR", 0x508); W("FR", 0x508); L("FR", 0x448); L("FR", 0x438); L("RO", 0xb3c, 4); L("RO", 0xb3c, 4); L("FR", 0x518); L("FR", 0x40c, 1)
    for h in range(16):
        L("FR", 0x7000 + 4 * h, 4); L("FR", 0x508)
        for c in range(8):
            L("VS", 256 * h + 32 * c, 32); L("O", 512 * h + 64 * c, 64); W("VS", 256 * h + 32 * c, 32)
        L("FR", 0x1000 + 4 * h, 4); L("FR", 0xa000 + 4 * h, 4)
    return ops

def overlap_mod(a, la, b, lb):
    """Do [a, a+la) and [b, b+lb) overlap modulo 4096?"""
    d = (b - a) % 4096
    return d < la or (4096 - d) < lb

def events(ops):
    """One entry per read with an event: (store region, load region, distance in writes)."""
    n = len(ops)
    widx = [i for i, op in enumerate(ops) if op[0] == "W"]
    wcount_before = []          # number of writes before position i
    c = 0
    for op in ops:
        wcount_before.append(c)
        if op[0] == "W": c += 1
    nw = c
    out = []
    for i, op in enumerate(ops):
        if op[0] != "L": continue
        _, reg, lin, size, po = op
        # walk the writes backwards, cyclic, at most one full visit
        k = wcount_before[i] - 1
        for step in range(nw):
            w = ops[widx[(k - step) % nw]]
            if overlap_mod(po, size, w[4], w[3]):
                same = (w[1] == reg) and (w[2] < lin + size and lin < w[2] + w[3])
                if not same:
                    out.append((w[1], reg, step))
                break
    return out

def table(p, windows=(16, 56, 112)):
    ev = events(visit(p["Q"], p["T"], p["S"], p["P"], p["O"]))
    res = {}
    for wname in windows:
        c = collections.Counter()
        for sr, lr, dist in ev:
            if dist < wname:
                c[sr + ">" + lr] += 1
        res[wname] = c
    return res

if __name__ == "__main__":
    plan = json.load(open(sys.argv[1]))
    pl = plan["placements"]
    named = {"E0 (placement 0)": pl[0], "SA": dict(pl[0], S=512), "SB": dict(pl[0], S=2304), "DB": plan["placement_d"],
             "N": plan["placement_n"], "N2": plan["placement_n2"]}
    ops = visit(**{k.lower(): v for k, v in pl[0].items()})
    print("ops in one visit: %d reads, %d writes" % (sum(o[0] == "L" for o in ops), sum(o[0] == "W" for o in ops)))
    for W in (16, 56, 112):
        print()
        print("window: the %d writes before a read" % W)
        rows = [table(p, (W,))[W] for p in pl]
        pairs = sorted({k for r in rows for k in r} | {k for p in named.values() for k in table(p, (W,))[W]})
        tot = [sum(r.values()) for r in rows]
        print("  %-8s %5s %5s %5s   %s" % ("pair", "min", "max", "mean", "  ".join("%-6s" % n.split()[0] for n in named)))
        for k in pairs:
            v = [r.get(k, 0) for r in rows]
            if max(v) == 0 and all(table(p, (W,))[W].get(k, 0) == 0 for p in named.values()): continue
            print("  %-8s %5d %5d %5.1f   %s" % (k, min(v), max(v), sum(v) / len(v), "  ".join("%-6d" % table(p, (W,))[W].get(k, 0) for p in named.values())))
        print("  %-8s %5d %5d %5.1f   %s" % ("ALL", min(tot), max(tot), sum(tot) / len(tot), "  ".join("%-6d" % sum(table(p, (W,))[W].values()) for p in named.values())))
