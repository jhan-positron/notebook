#!/usr/bin/env python3
"""amd-regress-20261127: which attention section ends last in a model layer, per KV head, inside one trace capture.

Words: tron = the inference program under test. Trace capture = tron's own recording of its application events.
Layer with software attention = a layer in which the pool workers of the CPU compute the attention. Ready section =
the attention work of one worker over stored K and V pages. Pending section = the work over the page that holds the
K and V of the current tokens. KV head = a group of query heads that share one set of K and V vectors. Join = the
workers fold their partial results. Dot product = one query vector times one K vector, the unit of the work.

For every layer with software attention (20 or more ready sections of 500 or more dot products) the script takes,
per KV head, in microseconds after the Q matrix job of the layer was sent: the end of the last, the second-last and
the median ready section, the end of the last pending section, the start and the end of the join, and the length of
the longest fold. It also counts which thread had the last section, and gives per thread the median length and the
median end of its ready sections.
It needs the Python package "perfetto" and the pinned trace processor (see trace-summary.py). Runs on delphi-3b35.

Usage: trace-last-section.py TRACE OUT.json
"""
import sys, collections, bisect, statistics, json, re, os
from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
TP="/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell"
LABEL = re.compile(r"^self_attn_q_proj_weight_(\d+)$")
path=sys.argv[1]
with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP, load_timeout=600)) as tp:
    q = """SELECT s.ts AS ts, s.dur AS dur, s.name AS name, t.name AS tname, s.arg_set_id AS a
           FROM slice s JOIN thread_track tt ON s.track_id = tt.id JOIN thread t USING (utid)
           WHERE s.dur >= 0 AND s.name IN ('legacy tx_launch', 'Attention Pending', 'Attention Ready', 'attention: join', 'forward') ORDER BY s.ts"""
    rows = [(r.ts, r.dur, r.name, (r.tname or "").strip(), r.a) for r in tp.query(q)]
    args = collections.defaultdict(dict)
    for r in tp.query("SELECT arg_set_id AS a, key, string_value AS s, int_value AS i FROM args WHERE key IN ('debug.label','debug.kv head','debug.app thread id','debug.dot products','debug.pages','debug.kv_head','debug.worker_ix','debug.relevant q tokens')"):
        args[r.a][r.key[6:]] = r.s if r.s is not None else r.i
forwards = [(ts, ts+dur) for ts, dur, name, tn, a in rows if name == "forward"]
fstarts = [f[0] for f in forwards]
# q job groups
groups = {}; qends = []
for ts, dur, name, tn, a in rows:
    if name != "legacy tx_launch": continue
    lab = args.get(a, {}).get("label") or ""
    m = LABEL.match(lab)
    if not m: continue
    k = int(m.group(1)); g = groups.get(k)
    if g and ts - g[0] < 2_000_000: g[1] = max(g[1], ts+dur)
    else:
        if g: qends.append(g[1])
        groups[k] = [ts, ts+dur]
qends += [g[1] for g in groups.values()]; qends.sort()
ev = collections.defaultdict(list)
for ts, dur, name, tn, a in rows:
    if name in ("Attention Ready", "Attention Pending", "attention: join"):
        ar = args.get(a, {})
        ev[name].append((ts, dur, tn, ar.get("kv head", ar.get("kv_head")), ar.get("app thread id", ar.get("worker_ix")), ar.get("dot products") or 0, ar.get("pages") or 0, ar.get("relevant q tokens") or 0))
st = {k: [e[0] for e in v] for k, v in ev.items()}
def events(name, lo, hi):
    return ev[name][bisect.bisect_left(st[name], lo):bisect.bisect_left(st[name], hi)]
res = collections.defaultdict(list); last_thr = collections.Counter(); long_thr = collections.Counter(); last_head = collections.Counter()
per_thr_dur = collections.defaultdict(list); per_thr_dots = collections.defaultdict(list); per_thr_end = collections.defaultdict(list)
n = 0
for i in range(len(qends)-1):
    t0, t1 = qends[i], qends[i+1]
    fi = bisect.bisect_right(fstarts, t0) - 1
    if fi <= 0 or fi >= len(forwards)-1 or t1 > forwards[fi][1] or t1 - t0 > 3_000_000: continue
    ready = [e for e in events("Attention Ready", t0, t1) if e[5] >= 500]
    if len(ready) < 20: continue
    n += 1
    pend = events("Attention Pending", t0, t1); joins = events("attention: join", t0, t1)
    for h in (0, 1):
        rh = [e for e in ready if e[3] == h]; ph = [e for e in pend if e[3] == h]; jh = [e for e in joins if e[3] == h]
        if not rh: continue
        ends = sorted((e[0]+e[1]-t0)/1e3 for e in rh)
        res["h%d_last_ready_end" % h].append(ends[-1]); res["h%d_second_last_ready_end" % h].append(ends[-2]); res["h%d_median_ready_end" % h].append(ends[len(ends)//2])
        res["h%d_ready_sections" % h].append(len(rh)); res["h%d_ready_dots" % h].append(sum(e[5] for e in rh))
        res["h%d_longest_ready" % h].append(max(e[1] for e in rh)/1e3)
        if ph:
            res["h%d_last_pending_end" % h].append(max((e[0]+e[1]-t0)/1e3 for e in ph)); res["h%d_pending_dots" % h].append(sum(e[5] for e in ph))
            res["h%d_sections_end" % h].append(max(ends[-1], max((e[0]+e[1]-t0)/1e3 for e in ph)))
        else:
            res["h%d_sections_end" % h].append(ends[-1])
        if jh:
            res["h%d_first_join_start" % h].append(min((e[0]-t0)/1e3 for e in jh)); res["h%d_last_join_end" % h].append(max((e[0]+e[1]-t0)/1e3 for e in jh))
            big = sorted(jh, key=lambda e: -e[1])[:4]
            res["h%d_fold_longest" % h].append(big[0][1]/1e3); res["h%d_fold_mean_of_4" % h].append(statistics.fmean(e[1] for e in big)/1e3)
    last = max(ready, key=lambda e: e[0]+e[1]); last_thr[(last[2], last[3])] += 1; last_head[last[3]] += 1
    lng = max(ready, key=lambda e: e[1]); long_thr[(lng[2], lng[3])] += 1
    res["last_ready_dots"].append(last[5]); res["last_ready_dur"].append(last[1]/1e3); res["last_ready_start"].append((last[0]-t0)/1e3)
    for e in ready:
        per_thr_dur[e[2]].append(e[1]/1e3); per_thr_dots[e[2]].append(e[5]); per_thr_end[e[2]].append((e[0]+e[1]-t0)/1e3)
out = {"trace": os.path.basename(path), "sw_layers": n, "steps": {k: {"mean": statistics.fmean(v), "median": statistics.median(v)} for k, v in res.items()},
       "last_thread": [[k[0], k[1], c] for k, c in last_thr.most_common(12)], "longest_thread": [[k[0], k[1], c] for k, c in long_thr.most_common(12)],
       "last_head": dict(last_head),
       "threads": {t: {"n": len(v), "dur_mean": statistics.fmean(v), "dur_median": statistics.median(v), "dots": statistics.fmean(per_thr_dots[t]), "end_mean": statistics.fmean(per_thr_end[t]), "end_median": statistics.median(per_thr_end[t])} for t, v in per_thr_dur.items()}}
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(out["trace"], "SW layers", n, "last head", dict(last_head))
for k in sorted(res): print("   %-28s mean %8.1f median %8.1f" % (k, out["steps"][k]["mean"], out["steps"][k]["median"]))
print("   thread with the last ready end (thread, head, layers):", out["last_thread"][:8])
print("   thread with the longest ready section:", out["longest_thread"][:8])
