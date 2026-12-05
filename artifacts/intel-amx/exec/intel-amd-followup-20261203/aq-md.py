#!/usr/bin/env python3
"""Prints the tables of the record sections for the queues aq2 and aq3 from the JSON read-out of aq-readout.py.

Use: python3 -B aq-md.py <aq-readout.json>
Every number comes from the JSON file. The script writes no file and reads nothing else.
"""
import json
import sys

J = json.load(open(sys.argv[1]))
USERS = {"T": 4, "X": 16}
# part key, name of the part, what the first and the second side of a pair are
PARTS = (
    ("part_c", "C", "slowest placement of the scan", "fastest placement of the scan"),
    ("part_d", "D", "test build YB at the offsets of probe build Y", "probe build Y"),
    ("part_e", "E", "test build YB at the offsets of probe build Y", "test build YB at placement 0"),
    ("part_f", "F", "test build YB at the places of the nightly build y", "test build YB at placement 0"),
    ("part_g", "G", "nightly layout, score array at 512", "nightly layout moved by 1,792 bytes, score array at 2,304"),
)
QUANT = (("layer", "layer time", "us", "%.2f"), ("rate", "decode rate", "tokens/s", "%.3f"), ("kernel", "kernel time for each key token", "ticks", "%.2f"))


def pct(v):
    return "%+.3f %%" % v


def span(vals):
    v = [x for x in vals if x is not None]
    return (min(v), max(v)) if v else (None, None)


def refs(key, name):
    r = J.get(key) or {}
    lay = ", ".join("missing" if x is None else "%.2f" % x for x in r.get("layer_us") or [])
    tps = ", ".join("missing" if x is None else "%.3f" % x for x in r.get("tps") or [])
    print("- Reference runs of the queue %s (nightly build y in cell H, passes %s): layer time %s us, decode rate %s tokens/s. "
          "Span of the layer time: %s %% of the mean. Complete: %s. Noisy by the rule (span above 1.17 %%): %s. Void: %d." % (
              name, ", ".join(str(p) for p in r.get("passes") or []), lay, tps,
              "no value" if r.get("span_percent") is None else "%.2f" % r["span_percent"],
              "yes" if r.get("complete") else "NO", "yes" if r.get("noisy") else "no", len(r.get("void") or [])))


def runs_of(prefix_passes):
    """The runs whose pass number starts one of the given 3-digit prefixes."""
    return [r for r in (J.get("runs") or {}).values() if str(r.get("pass"))[:3] in prefix_passes]


print("## Queue aq2, read-out of %s" % J.get("read"))
q = J.get("aq2_runs") or {}
print("- Runs: %s of %s complete. Queue complete: %s. Not complete: %s." % (
    q.get("complete"), q.get("listed"), "yes" if J.get("complete_aq2") else "NO", ", ".join(q.get("not_complete") or []) or "none"))
refs("references_c", "aq2")
ra = J.get("reference_all") or {}
if ra.get("span_percent") is not None:
    print("- Span of the layer time over the reference runs of the queues aq and aq2 together (exploring): %.2f %%." % ra["span_percent"])
print("- Void runs in the whole read-out: %s." % (json.dumps(J.get("void")) if J.get("void") else "none"))
aq2 = runs_of(("990", "991", "992", "993", "994", "995", "996", "997", "998", "999", "891", "892", "893", "894"))
if aq2:
    yb = [r for r in aq2 if r.get("threads_seen")]
    for k in ("busy_all", "busy_node0", "busy_node1"):
        lo, hi = span([(r.get("load") or {}).get(k) for r in aq2])
        print("- Load before each run, %s: %s to %s %% (%d runs)." % (k, "no value" if lo is None else "%.2f" % lo, "no value" if hi is None else "%.2f" % hi, len(aq2)))
    for c in ("T", "X"):
        lo, hi = span([r.get("amx_share") for r in aq2 if r.get("cell") == c])
        print("- AMX share, %d users: %s to %s %%." % (USERS[c], "%.2f" % lo if lo is not None else "no value", "%.2f" % hi if hi is not None else "no value"))
    ts = sorted({v for r in yb for v in (r.get("threads_seen") or {}).values()})
    print("- Threads that reported each array in a run of test build YB: %s (%d runs)." % (", ".join(str(x) for x in ts), len(yb)))
    print("- Runs with a problem line: %d." % sum(1 for r in aq2 if r.get("problems")))

print()
print("| Part | Users | First side | Second side | Quantity | First | Second | Difference (interval) | Word of the rule |")
print("|---|---|---|---|---|---|---|---|---|")
for key, name, first, second in PARTS:
    for c in ("T", "X"):
        p = (J.get(key) or {}).get(c) or {}
        f1, f2 = first, second
        if key == "part_c":
            f1, f2 = "placement %s (%s)" % (p.get("slow"), first), "placement %s (%s)" % (p.get("fast"), second)
        for qk, qn, unit, fm in QUANT:
            m = p.get(qk) or {}
            if not m or m.get("mean") is None:
                print("| %s | %d | %s | %s | %s | no value | no value | no value | no word (%s) |" % (name, USERS[c], f1, f2, qn, p.get("no_verdict") or "no data"))
                continue
            word = m.get("word") if p.get("complete") and not p.get("no_verdict") else None
            if qk == "kernel":
                word_t = "no rule"
            else:
                word_t = word or ("no word (%s; %d of %d pairs)" % (p.get("no_verdict") or "not complete", p.get("rounds_done") or 0, p.get("rounds") or 0))
            print("| %s | %d | %s | %s | %s | %s %s | %s %s | %s (%s to %s %%), factor %.4f, %d pairs | %s |" % (
                name, USERS[c], f1, f2, qn,
                fm % m["mean_first"] if m.get("mean_first") is not None else "no value", unit,
                fm % m["mean_second"] if m.get("mean_second") is not None else "no value", unit,
                pct(m["mean"]), "%+.3f" % m["lo"], "%+.3f" % m["hi"], m.get("factor") or 0.0, m.get("n") or 0, word_t))

print()
print("Pair differences, in percent of the second side (one value for each pair, in the order of the rounds):")
for key, name, _, _ in PARTS:
    for c in ("T", "X"):
        p = (J.get(key) or {}).get(c) or {}
        for qk, qn, _, _ in QUANT[:2]:
            d = (p.get(qk) or {}).get("d") or []
            print("- part %s, %d users, %s: %s" % (name, USERS[c], qn, " ".join("%+.3f" % x for x in d) or "no value"))
        w = p.get("wq_cpu") or {}
        print("- part %s, %d users, CPU of the engine thread work_queue: %s" % (name, USERS[c], "; ".join("%s %s" % (k, v) for k, v in w.items()) or "no value"))

print()
print("Exploring lines (no rule):")
for c in ("T", "X"):
    e = (J.get("exploring") or {}).get(c) or {}
    L, t, n = e.get("layer_us") or {}, e.get("tps") or {}, e.get("n_against_mean_placement") or {}
    if L:
        print("- %d users: %s runs at placement 0 in the queue aq2 against 8 base runs of the queue aq: layer time %s us against %s us (%s), decode rate %s against %s tokens/s (%s)." % (
            USERS[c], e.get("e0_runs"), "%.2f" % L["e0_mean"], "%.2f" % L["base_mean"], pct(L["diff_percent"]), "%.3f" % t["e0_mean"], "%.3f" % t["base_mean"],
            pct(t["diff_percent"])))
    if n:
        print("- %d users: nightly layout against the mean placement of the scan: (N - E0) %s minus the mean of the %s scan differences %s = %s (%s pairs)." % (
            USERS[c], pct(n["n_minus_e0"]), n.get("placements"), pct(n["mean_d"]), pct(n["diff"]), n.get("pairs")))

print()
print("## Queue aq3 (second pass of the scan), read-out of %s" % J.get("read"))
q3 = J.get("aq3_runs") or {}
print("- Runs: %s of %s complete. Queue complete: %s." % (q3.get("complete"), q3.get("listed"), "yes" if J.get("complete_aq3") else "NO"))
refs("references_3", "aq3")
for c, b2 in (J.get("part_b2") or {}).items():
    L = ((b2.get("measures") or {}).get("layer_us")) or {}
    d = {int(k): v for k, v in (L.get("d") or {}).items()}
    if not d:
        print("- part B, second pass, %d users: no values (%s; %s of 8 base runs, %s of 40 placements)." % (
            USERS.get(c, 0), b2.get("no_verdict"), b2.get("base_done"), b2.get("placements_done")))
        continue
    lo, hi = min(d, key=d.get), max(d, key=d.get)
    vals = list(d.values())
    m = sum(vals) / len(vals)
    sd = (sum((x - m) ** 2 for x in vals) / (len(vals) - 1)) ** 0.5
    print("- part B, second pass, %d users: complete %s, void %d. Base runs: mean %.2f us, sd %.3f %%, span %.3f %%. d2 of the %d placements: lowest %s (placement %d), "
          "highest %s (placement %d), mean %s, sd %.3f %%. Largest |d2|: %.3f %%. Other keys of the part: %s." % (
              USERS.get(c, 0), "yes" if b2.get("complete") else "NO", len(b2.get("void") or []), L.get("base_mean") or 0.0, L.get("base_sd_percent") or 0.0,
              L.get("base_span_percent") or 0.0, len(d), pct(d[lo]), lo, pct(d[hi]), hi, pct(m), sd, max(abs(x) for x in vals),
              ", ".join(k for k in b2 if k not in ("measures", "placements", "passes", "wq_cpu", "cell", "base_done", "placements_done", "complete", "void", "no_verdict"))))
    for k, v in b2.items():
        if k in ("pick", "word", "scan_word", "candidates", "reach", "exclude") or (isinstance(v, (str, int, float)) and k not in ("cell",)):
            print("  - %s: %s" % (k, json.dumps(v)[:400]))
for c, sp in (J.get("second_pass") or {}).items():
    print("- both passes, %d users:" % USERS.get(c, 0))
    for k, v in sp.items():
        if isinstance(v, dict) and len(json.dumps(v)) > 400:
            continue
        print("  - %s: %s" % (k, json.dumps(v)[:400]))
