#!/usr/bin/env python3
"""amd-mech-20261130: the visit classes of build K (leaves <class>_probe3 and <class>_probe4 of tron's attention
statistics), and the scan over the page shift of the score array.

Words: tron = the inference program under test. Visit = one call of the attention kernel for one KV page (a
64-token block of stored keys and values) and one query token. Ready pass = the visits of the pages that were
complete before the forward. Pending pass = the visits of the pages with the new tokens. Quarter = bits 15 and 16
of the address of the K rows of the visit (four address classes with a period of 128 KiB). User = the place of the
query token in the minibatch. Age = the number of KV pages between the K tokens of the visit and the query token.
Loop = the dot-product loop of the kernel. s_pages = the score array of the kernel. Page shift = the value of
TRON_PROBE_S_PAGE: s_pages is moved by that many whole memory pages. Tick = one tick of the CPU time stamp counter
(2.4 GHz on andoria-b1a3). T5 = the time a worker waits in the join.

Mode 1, pairs (side A against side B, mean over the runs of each side):
  class-table.py --l2 <l2 folder> --cell G --a "K:23101 K:23103" --b "K:23102 K:23104" [--cls decode_like]
Mode 2, the scan of the page shift (one run per point; the pass numbers follow specs/ks-G.spec):
  class-table.py --l2 <l2 folder> --cell G --scan K:24000 --shifts "0 1 2 3 4 6 8 12 16 24 31"
"""
import argparse
import glob
import json
import os
import statistics
import sys

AGES = ["0", "1", "2", "3", "4 to 7", "8 to 15", "16 to 31", "32 and more"]
CLASSES = (["quarter %d" % i for i in range(4)] + ["user %d" % i for i in range(8)]
           + ["age %s pages" % a for a in AGES])
VALUES = ["cls_visits", "cls_k_tokens", "cls_cycles", "cls_loop_cycles"]


def read(l2, run, cls):
    """Per pass: the four class arrays summed over the engines. Also the totals for T4, T3 and T5."""
    out = {"ready": None, "pending": None, "tot": {}}
    n_eng = 0
    for path in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.attnstats"))):
        sec = None
        for line in open(path):
            line = line.rstrip("\n")
            if line.startswith("== "):
                sec = line.rsplit("/attention/", 1)[-1]
            elif line.startswith("{") and sec in (cls + "_probe3", cls + "_probe4"):
                d = json.loads(line)
                if not d:
                    continue
                key = "ready" if sec.endswith("3") else "pending"
                if out[key] is None:
                    out[key] = {v: list(d[v]) for v in VALUES}
                else:
                    for v in VALUES:
                        out[key][v] = [x + y for x, y in zip(out[key][v], d[v])]
            elif line.startswith("{") and sec == cls + "_totals":
                d = json.loads(line)
                n_eng += 1
                for k in ("period_cycles_w0", "period_count_w0", "wall_cycles_w0", "join_wait_cycles", "busy_cycles",
                          "ready_avx_k_tokens", "pending_avx_k_tokens", "attn_jobs"):
                    out["tot"][k] = out["tot"].get(k, 0) + d.get(k, 0)
    if n_eng == 0:
        return None
    t = out["tot"]
    per = max(t["period_count_w0"], 1)
    out["T4"] = t["period_cycles_w0"] / per
    out["T3"] = t["wall_cycles_w0"] / per
    out["T5 per job"] = t["join_wait_cycles"] / max(t["attn_jobs"], 1)
    return out


def name_of(cell, item):
    arm, p = item.split(":")
    return "%s__%s__p%s" % (cell, arm, p)


def ratio(num, den):
    return num / den if den else float("nan")


def pairs_mode(args):
    A = [name_of(args.cell, x) for x in args.a.split()]
    B = [name_of(args.cell, x) for x in args.b.split()]
    da = [read(args.l2, r, args.cls) for r in A]
    db = [read(args.l2, r, args.cls) for r in B]
    pairs = [(x, y) for x, y in zip(da, db) if x and y and x["ready"] and y["ready"]]
    if not pairs:
        print("no complete pair with the class leaves")
        return 1
    print(args.name or "visit classes")
    print("forward class %s, %d pairs. Ticks of the time stamp counter. Mean over the runs of each side; sd = standard "
          "deviation of the pair differences." % (args.cls, len(pairs)))
    print("side A: " + " ".join(A))
    print("side B: " + " ".join(B))
    for ps in ("ready", "pending"):
        if not all(p[0][ps] and p[1][ps] for p in pairs):
            continue
        print("")
        print("%s pass" % ps)
        print("  %-22s %8s | %28s | %36s | %36s" % ("class", "share of", "ticks per visit", "loop ticks per visit", "K tokens per visit"))
        print("  %-22s %8s | %9s %9s %8s | %9s %9s %8s %7s | %9s %9s" % ("", "visits %", "side A", "side B", "A - B", "side A", "side B", "A - B", "sd", "side A", "side B"))
        for c, cname in enumerate(CLASSES):
            if statistics.mean(p[0][ps]["cls_visits"][c] for p in pairs) < 1:
                continue
            group = 0 if c < 4 else (4 if c < 12 else 12)
            width = 4 if c < 4 else 8
            share = 100.0 * statistics.mean(
                ratio(p[0][ps]["cls_visits"][c], sum(p[0][ps]["cls_visits"][group:group + width])) for p in pairs)
            def val(d, key):
                return ratio(d[ps][key][c], d[ps]["cls_visits"][c])
            va = [val(p[0], "cls_cycles") for p in pairs]
            vb = [val(p[1], "cls_cycles") for p in pairs]
            la = [val(p[0], "cls_loop_cycles") for p in pairs]
            lb = [val(p[1], "cls_loop_cycles") for p in pairs]
            ld = [x - y for x, y in zip(la, lb)]
            sd = statistics.stdev(ld) if len(ld) > 1 else float("nan")
            ka = statistics.mean(val(p[0], "cls_k_tokens") for p in pairs)
            kb = statistics.mean(val(p[1], "cls_k_tokens") for p in pairs)
            print("  %-22s %8.1f | %9.0f %9.0f %+8.0f | %9.0f %9.0f %+8.0f %7.0f | %9.1f %9.1f" % (
                cname, share, statistics.mean(va), statistics.mean(vb), statistics.mean(va) - statistics.mean(vb),
                statistics.mean(la), statistics.mean(lb), statistics.mean(ld), sd, ka, kb))
    return 0


def scan_mode(args):
    arm, first = args.scan.split(":")
    first = int(first)
    shifts = [int(x) for x in args.shifts.split()]
    print(args.name or "scan of the page shift of s_pages")
    print("forward class %s, one run per point. A = s_pages at offset 512, B = s_pages at offset 2304. T4 = layer period, "
          "T5 = join wait per job, both in ticks (2,400 ticks = 1 us)." % args.cls)
    print("%5s | %9s %9s %8s | %8s %8s %8s | loop ticks per visit of the ready pass by quarter 0 1 2 3: A, then A - B" % (
        "shift", "T4 A", "T4 B", "A - B", "T5 A", "T5 B", "A - B"))
    for k in shifts:
        ra = read(args.l2, "%s__%s__p%d" % (args.cell, arm, first + 2 * k), args.cls)
        rb = read(args.l2, "%s__%s__p%d" % (args.cell, arm, first + 2 * k + 1), args.cls)
        if not ra or not rb:
            print("%5d | a run is missing" % k)
            continue
        def loops(r):
            if not r["ready"]:
                return [float("nan")] * 4
            return [ratio(r["ready"]["cls_loop_cycles"][q], r["ready"]["cls_visits"][q]) for q in range(4)]
        qa, qb = loops(ra), loops(rb)
        print("%5d | %9.0f %9.0f %+8.0f | %8.0f %8.0f %+8.0f | %s | %s" % (
            k, ra["T4"], rb["T4"], ra["T4"] - rb["T4"], ra["T5 per job"], rb["T5 per job"], ra["T5 per job"] - rb["T5 per job"],
            " ".join("%7.0f" % x for x in qa), " ".join("%+6.0f" % (x - y) for x, y in zip(qa, qb))))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", required=True)
    ap.add_argument("--cell", required=True)
    ap.add_argument("--a", default="")
    ap.add_argument("--b", default="")
    ap.add_argument("--scan", default="")
    ap.add_argument("--shifts", default="0 1 2 3 4 6 8 12 16 24 31")
    ap.add_argument("--cls", default="decode_like")
    ap.add_argument("--name", default="")
    args = ap.parse_args()
    return scan_mode(args) if args.scan else pairs_mode(args)


if __name__ == "__main__":
    sys.exit(main())
