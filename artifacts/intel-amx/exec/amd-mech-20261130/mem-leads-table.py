#!/usr/bin/env python3
"""amd-mech-20261130, step D1: one table over the four runs that mem-leads.py analysed (2 machines, slow and fast
place of the score array s_pages, same binary). Input: the JSON files d1-<host>-<run>.json. All values are shares of
sampled operations in percent. A K row is the stored key vector of one token. L1 is the first-level data cache.

Usage: mem-leads-table.py <results folder>
"""
import json
import os
import sys

RES = sys.argv[1]
RUNS = [("andoria-11", "G__M__p6900", "slow (512)"), ("andoria-11", "G__M__p6901", "fast (3968)"),
        ("andoria-07", "G__M__p6900", "slow (512)"), ("andoria-07", "G__M__p6901", "fast (3968)")]


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


rows = []
for host, run, place in RUNS:
    j = json.load(open(os.path.join(RES, "d1-%s-%s.json" % (host, run))))
    nk = j["n"]["k"]
    lv = j["k"]["levels"]
    slot = j["k_by_slot"]
    mid = [slot[str(s)] for s in range(2, 15)]
    start = [slot[str(s)] for s in (0, 1)]
    line = j["k_by_line"]
    same = j["k_same_set"]
    srow = j["s_by_row"]
    ns = j["n"]["s"]
    others = sorted(srow[str(r)]["n"] for r in range(16) if r not in (8, 9))
    base = others[len(others) // 2]                 # median of the 14 other rows
    pile = srow["8"]["n"] + srow["9"]["n"] - 2 * base
    rows.append({
        "machine": host, "place of s_pages": place, "sampled K-row reads": nk,
        "miss L1": pct(nk - lv.get("L1 hit", 0), nk), "from L2": pct(lv.get("L2 hit", 0), nk), "from L3": pct(lv.get("L3 hit", 0), nk),
        "from memory": pct(lv.get("RAM hit", 0), nk), "wait 30 cycles or more": j["k_slow_pct"],
        "miss L1, K rows 2 to 14 of a memory page": pct(sum(c["miss"] for c in mid), sum(c["n"] for c in mid)),
        "miss L1, K rows 0 and 1 of a memory page": pct(sum(c["miss"] for c in start), sum(c["n"] for c in start)),
        "miss L1, line 1 of the K row": pct(line["0"]["miss"], line["0"]["n"]), "miss L1, line 4 of the K row": pct(line["3"]["miss"], line["3"]["n"]),
        "miss L1, K line in the set of a score line": pct(same["True"]["miss"], same["True"]["n"]),
        "miss L1, K line in no set of a score line": pct(same["False"]["miss"], same["False"]["n"]),
        "score stores in L1": pct(j["s"]["levels"].get("L1 hit", 0), ns), "dot_q reads in L1": pct(j["q"]["levels"].get("L1 hit", 0), j["n"]["q"]),
        "K-row reads with the address translation in the first-level table": pct(j["k"]["tlb"].get("L1 hit", 0), nk),
        "score-store samples piled up at passes 9 and 10, share of all score-store samples": pct(pile, ns),
    })
keys = [k for k in rows[0] if k not in ("machine", "place of s_pages")]
w = max(len(k) for k in keys)
print("%-*s  %s" % (w, "", "  ".join("%-22s" % ("%s %s" % (r["machine"], r["place of s_pages"])) for r in rows)))
for k in keys:
    print("%-*s  %s" % (w, k, "  ".join("%-22s" % (("%.2f %%" % r[k]) if isinstance(r[k], float) else "{:,}".format(r[k])) for r in rows)))
json.dump(rows, open(os.path.join(RES, "d1-mem-leads.json"), "w"), indent=1)
