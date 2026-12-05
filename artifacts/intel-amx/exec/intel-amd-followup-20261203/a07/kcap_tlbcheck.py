#!/usr/bin/env python3
"""Checks of the TLB bits of the sample lists of the K-row capture.

1. Per sample list of the op window: samples whose data access missed the first-level TLB and the second-level
   TLB, against the exact counters of counter group 1 of the same run and engine. One sample stands for
   1,000,000 operations. The counter window is another round of the same run (12 s; the op window spans 12.3 s).
2. All loads and stores of the attention kernel function, per side and window: TLB miss samples, TLB refill
   time and cache-miss wait.
3. The instructions of the kernel function with the most TLB miss samples.
Use: kcap_tlbcheck.py L2DIR SLOWRUN,SLOWRUN FASTRUN,FASTRUN
"""
import gzip, sys, collections

KF0 = 0x193f190 - 0x1000          # attention kernel function of build E, as a file offset
KF1 = KF0 + 13649

def samples(path):
    with gzip.open(path, "rt") as f:
        head = f.readline().rstrip("\n").split("\t")
        ix = {k: i for i, k in enumerate(head)}
        for line in f:
            c = line.rstrip("\n").split("\t")
            yield c, ix

def main():
    l2dir = sys.argv[1]
    sides = {"slow": sys.argv[2].split(","), "fast": sys.argv[3].split(",")}
    logs = l2dir + "/logs"
    print("== 1. Sample lists of the op window against the exact counters (user mode)")
    print("run          engine  loads+stores  L1 TLB miss samples (user, kernel mode)  expected from the counter  "
          "L2 TLB miss samples (user)  expected  refill>0 without the miss bit  miss bit with refill 0")
    sum_l2 = sum_l2e = 0.0
    for side, runs in sides.items():
        for run in runs:
            for eng in ("0-2", "1-2"):
                c_ = collections.Counter()
                for c, ix in samples(f"{logs}/{run}.{eng}.ibsop.tsv.gz"):
                    if not (c[ix["ld"]] == "1" or c[ix["st"]] == "1"):
                        continue
                    kern = c[ix["ip"]].startswith("ffff")
                    t1 = c[ix["l1tlb"]] == "1"
                    tl = int(c[ix["tlblat"]])
                    c_["n"] += 1
                    c_["l1k" if kern else "l1u"] += t1
                    c_["l2u"] += (c[ix["l2tlb"]] == "1") and not kern
                    c_["a"] += (tl > 0 and not t1)
                    c_["b"] += (t1 and tl == 0)
                cnt = {}
                for line in open(f"{logs}/{run}.{eng}.kstat1"):
                    p = line.strip().split(",")
                    if len(p) > 3 and p[0].isdigit():
                        cnt[p[2]] = int(p[0])
                e1 = cnt["ls_l1_d_tlb_miss.all:u"] / 1e6 * 12.3 / 12
                e2 = cnt["ls_l1_d_tlb_miss.all_l2_miss:u"] / 1e6 * 12.3 / 12
                sum_l2 += c_["l2u"]; sum_l2e += e2
                print(f"{run} ({side})  {eng}  {c_['n']:9d}  {c_['l1u']:5d} {c_['l1k']:4d}  {e1:9.1f}  "
                      f"{c_['l2u']:4d}  {e2:6.2f}  {c_['a']:4d}  {c_['b']:4d}")
    print(f"L2 TLB miss samples of all lists: {sum_l2:.0f}; expected from the counters: {sum_l2e:.1f}")
    res = {}
    share = {}
    print("\n== 2. All loads and stores of the kernel function (user mode)")
    for mode in ("ibsop", "ibscyc"):
        for side, runs in sides.items():
            n = collections.Counter(); l1 = collections.Counter(); tl = collections.Counter()
            tot = collections.Counter(); perlist = []
            for run in runs:
                for eng in ("0-2", "1-2"):
                    pl = 0
                    for c, ix in samples(f"{logs}/{run}.{eng}.{mode}.tsv.gz"):
                        if c[ix["ip"]].startswith("ffff"):
                            continue
                        try:
                            o = int(c[ix["off"]], 16)
                        except ValueError:
                            continue
                        if not (KF0 <= o < KF1):
                            continue
                        tot["all"] += 1
                        if not (c[ix["ld"]] == "1" or c[ix["st"]] == "1"):
                            continue
                        tot["ldst"] += 1; n[o] += 1
                        t = int(c[ix["tlblat"]]); tot["tlblat"] += t; tot["lat"] += int(c[ix["lat"]])
                        if c[ix["l1tlb"]] == "1":
                            l1[o] += 1; tl[o] += t; tot["l1"] += 1; pl += 1
                        tot["l2"] += c[ix["l2tlb"]] == "1"
                    perlist.append(pl)
            res[(mode, side)] = (n, l1, tl)
            share[(mode, side)] = (tot["all"], tot["tlblat"])
            print(f"{mode} {side}: samples {tot['all']:,}; loads+stores {tot['ldst']:,}; L1 TLB misses {tot['l1']} "
                  f"(per list {perlist}) = {100 * tot['l1'] / tot['ldst']:.4f} %; L2 TLB misses {tot['l2']}; "
                  f"TLB refill {tot['tlblat']:,} cycles = {tot['tlblat'] / tot['ldst']:.4f} per access; "
                  f"cache-miss wait (DcMissLat) {tot['lat']:,} cycles = {tot['lat'] / tot['ldst']:.2f} per access")
    # est.: one op-window sample stands for 1,000,000 operations, so the refill sum of the samples times 1,000,000
    # is the refill time of the window. One cycle-window sample of the kernel function stands for 1,000,000 clock
    # cycles. The op window spans 12.3 s and the cycle window 10.3 s (table 0 of the read-out). Refills can
    # overlap other work, so the share is an upper bound of the direct time.
    print("\n== 2b. est. upper bound of the TLB refill time as a share of the clock cycles of the kernel function")
    for side in sides:
        kf_cycles = share[("ibscyc", side)][0] * 1e6 * 12.3 / 10.3
        refill = share[("ibsop", side)][1] * 1e6
        print(f"{side}: refill {refill:.3e} cycles in the op windows; kernel function est. {kf_cycles:.3e} cycles "
              f"in windows of that length; share {100 * refill / kf_cycles:.3f} %")
    ns, l1s, tls = res[("ibsop", "slow")]; nf, l1f, tlf = res[("ibsop", "fast")]
    offs = sorted(set(l1s) | set(l1f), key=lambda o: -(l1s[o] + l1f[o]))[:20]
    print("\n== 3. Op window: instructions of the kernel function with the most L1 TLB miss samples")
    print("address (file offset + 0x1000)   slow: misses / samples (%)   fast: misses / samples (%)   "
          "refill cycles slow / fast")
    for o in offs:
        print(f"0x{o + 0x1000:x}   {l1s[o]:4d} / {ns[o]:6d} ({100 * l1s[o] / max(ns[o], 1):6.3f})   "
              f"{l1f[o]:4d} / {nf[o]:6d} ({100 * l1f[o] / max(nf[o], 1):6.3f})   {tls[o]} / {tlf[o]}")

    # The 64 fill stores of s_pages stand 8 bytes apart from 0x1940654 on; store i writes bytes 64*i to 64*i+63.
    print("\n== 4. Op window: fill stores of s_pages by the 4 KiB page of the stack (0 = page of the array start)")
    first = 0x1940654 - 0x1000
    for side, runs in sides.items():
        pg = collections.Counter(); pgm = collections.Counter(); byi = collections.Counter()
        for run in runs:
            for eng in ("0-2", "1-2"):
                for c, ix in samples(f"{logs}/{run}.{eng}.ibsop.tsv.gz"):
                    try:
                        k = int(c[ix["off"]], 16) - first
                    except ValueError:
                        continue
                    if not (0 <= k < 64 * 8 and k % 8 == 0 and c[ix["st"]] == "1"):
                        continue
                    i = k // 8
                    a = int(c[ix["addr"]], 16)
                    rel = (a >> 12) - ((a - i * 64) >> 12)
                    t = c[ix["l1tlb"]] == "1"
                    pg[rel] += 1; pgm[rel] += t; byi[i] += t
        print(f"{side}: " + "; ".join(f"page {r}: {pgm[r]} L1 TLB misses in {pg[r]} samples" for r in sorted(pg))
              + f"; misses by store number: { {i: byi[i] for i in sorted(byi) if byi[i]} }")

main()
