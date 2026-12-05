#!/usr/bin/env python3
"""intel-amd-diff-20261202: exploring read-out of the worker that completes a KV head, side A against side B.

Words: worker = a CPU thread of an engine that computes attention. Attention job = the work of one worker for one
attention layer of one forward. KV head = one head of the stored keys and values. Section = the page visits of one
worker for one KV head in one pass. Completion = the end of the last section of a KV head in a job: the joins of
that KV head wait for it. The probe builds Y and Y2 file a profile of the completing worker at each completion
(statistics leaf decode_like_probe2, fields crit_ready and crit_pending, tron enum probe_crit):
  end        ticks from the entry of the job to the completion
  entry      its wait from the entry of the job to the start of its ready pass
  ready      its ready pass (up to the completion when the KV head ends there)
  upstream   its wait for the new K and V rows between the two passes
  pending    its pending pass up to the completion
  kernel     its ticks inside the attention kernel, by pass
  last visit ticks of its last page visit
  dec        ticks of the decrement of the counter of open sections
The profile is filed by the pass in which the completion happened: ready pass or pending pass. The values are sums
over all layers, also over the layers with a pass of the FPGA cards.
Side A = the slow array offset of the comparison, side B = the fast one. Every value is exploring.

Usage: crit-profile.py <cell> <arm> "<a:b a:b ...>" [--intel] [--json FILE]
"""
import json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
argv = [a for a in sys.argv[1:] if a != "--intel"]
intel = "--intel" in sys.argv
js = None
if "--json" in argv:
    js = argv[argv.index("--json") + 1]
    del argv[argv.index("--json"):argv.index("--json") + 2]
if len(argv) != 3:
    raise SystemExit(__doc__)
cell, arm = argv[0], argv[1]
pairs = [tuple(int(x) for x in p.split(":")) for p in argv[2].split()]
L2 = os.path.normpath(os.path.join(HERE, "..", "results", *(("intel-amd-diff-20261202", "delphi-3b35", "l2") if intel else
                                                             ("amd-mech-20261130", "andoria-b1a3", "l2"))))
ENGINE = "1-2" if intel else "0-2"
NAMES = ("count", "end", "entry", "ready", "upstream", "pending", "visits ready", "visits pending", "key tokens ready",
         "key tokens pending", "kernel ready", "kernel pending", "last visit", "dec")


def run(p):
    name, probe2, summary, totals = None, None, None, None
    for line in open(os.path.join(L2, "logs", "%s__%s__p%d.%s.attnstats" % (cell, arm, p, ENGINE))):
        if line.startswith("== "):
            name = line.strip().rsplit("/attention/", 1)[-1]
        elif name and line.startswith("{"):
            if name == "decode_like_probe2":
                probe2 = json.loads(line)
            elif name == "summary":
                summary = json.loads(line)
            elif name == "decode_like_totals":
                totals = json.loads(line)
            name = None
    out = {"hz": float(summary["tsc_hz"])}
    for pas in ("ready", "pending"):
        c = probe2["crit_" + pas]
        n = c[0]
        r = {NAMES[i]: (c[i] / n if n else 0.0) for i in range(1, 14)}
        r["after entry"] = r["end"] - r["entry"]
        r["count"] = n
        d = probe2["dec_" + pas]
        r["dec of every section"] = d[0] / d[1] if d[1] else 0.0
        r["sections"] = d[1]
        out[pas] = r
    n = out["ready"]["count"] + out["pending"]["count"]
    out["share pending"] = 100.0 * out["pending"]["count"] / n
    out["all"] = {k: (out["ready"][k] * out["ready"]["count"] + out["pending"][k] * out["pending"]["count"]) / n
                  for k in ("end", "after entry", "entry")}
    out["join wait per job"] = totals["join_wait_cycles"] / totals["attn_jobs"]
    return out


A, B = [run(a) for a, _ in pairs], [run(b) for _, b in pairs]
hz = statistics.fmean(r["hz"] for r in A + B)
print("exploring read-out of the worker that completes a KV head, read %s" % os.popen("date -u +%FT%TZ").read().strip())
print("%s, engine %s, cell %s, arm %s, pairs (side A:side B) %s, tick rate %.4f GHz" % (
    "delphi-3b35 (Intel CPU)" if intel else "andoria-b1a3 (AMD CPU)", ENGINE, cell, arm, " ".join("%d:%d" % p for p in pairs), hz / 1e9))
out = {"cell": cell, "arm": arm, "pairs": pairs, "engine": ENGINE, "hz": hz}


def line(title, get, unit="ticks"):
    a, b = statistics.fmean(get(r) for r in A), statistics.fmean(get(r) for r in B)
    d = [get(x) - get(y) for x, y in zip(A, B)]
    out[title] = {"a": a, "b": b, "d": d, "mean": statistics.fmean(d), "above_zero": sum(1 for x in d if x > 0)}
    extra = " = %+.3f us" % ((a - b) / hz * 1e6) if unit == "ticks" else ""
    print("  %-46s side A %10.1f  side B %10.1f  A - B %+9.1f %s (%+6.2f %%)%s, pairs above zero %d of %d" % (
        title, a, b, a - b, unit, 100 * (a - b) / b if b else 0.0, extra, sum(1 for x in d if x > 0), len(d)))


print()
print("all completions of KV heads, all layers:")
line("share of completions in the pending pass", lambda r: r["share pending"], "points")
line("all: entry of the job to the completion", lambda r: r["all"]["end"])
line("all: start of the ready pass to the completion", lambda r: r["all"]["after entry"])
line("join wait per job, all layers (for scale)", lambda r: r["join wait per job"])
for pas in ("ready", "pending"):
    print()
    print("completions in the %s pass (count per run on side B: %.0f):" % (pas, statistics.fmean(r[pas]["count"] for r in B)))
    for k in ("after entry", "entry", "ready", "upstream", "pending", "kernel ready", "kernel pending", "last visit", "visits ready", "visits pending",
              "key tokens ready", "key tokens pending", "dec", "dec of every section"):
        line("%s: %s" % (pas, k), lambda r, k=k: r[pas][k], "ticks" if "visits" not in k and "tokens" not in k else "units")
if js:
    json.dump(out, open(js, "w"), indent=1)
