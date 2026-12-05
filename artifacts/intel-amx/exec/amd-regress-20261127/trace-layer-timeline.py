#!/usr/bin/env python3
"""amd-regress-20261127: the timeline of one model layer inside tron's trace captures, step by step.

Words: tron = the inference program under test. Trace capture = tron's own recording of its application events.
Forward pass = one decode step. Matrix job = one matrix multiplication that an FPGA card computes (FPGA = the
accelerator card). Q, K, V = the query, key and value vectors of the attention of one layer; each comes from its own
matrix job. Ready section = attention work of a pool worker over stored K and V pages; it can start when Q is ready.
Pending section = attention work over the page that holds the K and V of the current tokens; it can start only when
the forward thread has saved the new K and V. Join = the workers fold their partial results; the layer output is
ready after it. o_proj = the matrix job that takes the attention output.

For every layer of every forward pass the script takes the time of each step relative to one reference point, the
moment when the last card got the Q matrix job of the layer (end of the driver span "legacy tx_launch" with the
label self_attn_q_proj_weight_<N>). It reports the mean and the median of every step over all layers of a kind:
  SW layers: layers whose attention runs in software (many ready sections)
  HW layers: layers whose attention runs on the FPGA cards (hardly any software section)
It needs the Python package "perfetto" and the pinned trace processor (see trace-summary.py). Runs on delphi-3b35.

Usage: trace-layer-timeline.py TRACE... [--json FILE]
"""
import bisect
import collections
import json
import os
import re
import statistics
import sys

TP_BIN = os.environ.get(
    "TRON_TP_BIN", "/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell")
LABEL = re.compile(r"^(self_attn_[qkvo]_proj|self_attn_gate_proj)_weight_(\d+)$")
STEPS = ["k_job_sent", "v_job_sent", "q_rope_start", "q_rope_end", "first_ready_start", "median_ready_start", "last_ready_start", "median_ready_end", "last_ready_end",
         "save_k_start", "save_v_end", "first_pending_start", "last_pending_start", "last_pending_end",
         "first_join_start", "last_join_end", "gate_job_sent", "o_job_wait_start", "o_job_sent", "next_q_job_sent"]


def analyze(path):
    from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
    with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP_BIN, load_timeout=600)) as tp:
        q = """SELECT s.ts AS ts, s.dur AS dur, s.name AS name, t.name AS tname,
                      (SELECT a.string_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = 'debug.label') AS label,
                      (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = 'debug.dot products') AS dots
               FROM slice s JOIN thread_track tt ON s.track_id = tt.id JOIN thread t USING (utid)
               WHERE s.dur >= 0 AND (s.name IN ('legacy tx_launch', 'Save K', 'Save V', 'Attention Pending', 'Attention Ready',
                                                'attention: join', 'forward') OR s.name LIKE 'kernel_rmsnorm_rope_%')
               ORDER BY s.ts"""
        rows = [(r.ts, r.dur, r.name, (r.tname or "").strip(), r.label, r.dots) for r in tp.query(q)]
    forwards = [(ts, ts + dur) for ts, dur, name, *_ in rows if name == "forward"]
    # reference points: per (layer label N) the end of the last q_proj launch, in time order
    launches = collections.defaultdict(lambda: collections.defaultdict(list))   # kind -> N-th occurrence key -> spans
    seq = []     # (ts_end_max, kind, n, start_min) built from groups of launches with the same label that lie close together
    open_groups = {}
    for ts, dur, name, tname, label, dots in rows:
        if name != "legacy tx_launch" or not label:
            continue
        m = LABEL.match(label)
        if not m:
            continue
        key = (m.group(1), int(m.group(2)))
        g = open_groups.get(key)
        if g and ts - g["first"] < 2_000_000:      # the cards of one job start within 2 ms
            g["start"] = min(g["start"], ts)
            g["end"] = max(g["end"], ts + dur)
        else:
            if g:
                seq.append(g)
            open_groups[key] = {"kind": key[0], "n": key[1], "first": ts, "start": ts, "end": ts + dur}
    seq += list(open_groups.values())
    seq.sort(key=lambda g: g["end"])
    qs = [g for g in seq if g["kind"] == "self_attn_q_proj"]
    qends = [g["end"] for g in qs]
    by_kind = collections.defaultdict(list)
    for g in seq:
        by_kind[g["kind"]].append(g)
    def in_window(kind, lo, hi, field="end"):
        return [g for g in by_kind[kind] if lo <= g[field] < hi]
    named = collections.defaultdict(list)
    for ts, dur, name, tname, label, dots in rows:
        if name in ("Save K", "Save V", "Attention Pending", "Attention Ready", "attention: join"):
            named[name].append((ts, dur, dots or 0))
        elif name.startswith("kernel_rmsnorm_rope_"):
            named["rope"].append((ts, dur, int(name.rsplit("_", 1)[1])))
    starts = {k: [e[0] for e in v] for k, v in named.items()}
    def events(name, lo, hi):
        i, j = bisect.bisect_left(starts[name], lo), bisect.bisect_left(starts[name], hi)
        return named[name][i:j]
    out = {"SW": collections.defaultdict(list), "HW": collections.defaultdict(list)}
    fstarts = [f[0] for f in forwards]
    n_layers = collections.Counter()
    for i in range(len(qs) - 1):
        t0, t1 = qs[i]["end"], qs[i + 1]["end"]
        fi = bisect.bisect_right(fstarts, t0) - 1
        if fi <= 0 or fi >= len(forwards) - 1 or t1 > forwards[fi][1] or t1 - t0 > 3_000_000:
            continue      # only layers that lie inside one complete forward pass (the last layer of a pass is left out)
        ready = [e for e in events("Attention Ready", t0, t1)]
        big = [e for e in ready if e[2] >= 500]
        kind = "SW" if len(big) >= 20 else "HW"
        rec = {}
        k, v = in_window("self_attn_k_proj", t0 - 50_000, t1), in_window("self_attn_v_proj", t0 - 50_000, t1)
        if k:
            rec["k_job_sent"] = k[0]["end"] - t0
        if v:
            rec["v_job_sent"] = v[0]["end"] - t0
        rope = events("rope", t0, t1)
        if rope:
            first_id = rope[0][2]
            qr = [e for e in rope if e[2] == first_id]
            rec["q_rope_start"] = min(e[0] for e in qr) - t0
            rec["q_rope_end"] = max(e[0] + e[1] for e in qr) - t0
        if big:
            st = sorted(e[0] for e in big)
            en = sorted(e[0] + e[1] for e in big)
            rec["first_ready_start"], rec["median_ready_start"], rec["last_ready_start"] = st[0] - t0, st[len(st) // 2] - t0, st[-1] - t0
            rec["median_ready_end"], rec["last_ready_end"] = en[len(en) // 2] - t0, en[-1] - t0
        sk, sv = events("Save K", t0, t1), events("Save V", t0, t1)
        if sk:
            rec["save_k_start"] = sk[0][0] - t0
        if sv:
            rec["save_v_end"] = sv[0][0] + sv[0][1] - t0
        pend = events("Attention Pending", t0, t1)
        if pend:
            rec["first_pending_start"] = min(e[0] for e in pend) - t0
            rec["last_pending_start"] = max(e[0] for e in pend) - t0
            rec["last_pending_end"] = max(e[0] + e[1] for e in pend) - t0
        joins = events("attention: join", t0, t1)
        if joins:
            rec["first_join_start"] = min(e[0] for e in joins) - t0
            rec["last_join_end"] = max(e[0] + e[1] for e in joins) - t0
        g = in_window("self_attn_gate_proj", t0, t1)
        if g:
            rec["gate_job_sent"] = g[0]["end"] - t0
        o = in_window("self_attn_o_proj", t0, t1)
        if o:
            rec["o_job_wait_start"], rec["o_job_sent"] = o[0]["start"] - t0, o[0]["end"] - t0
        rec["next_q_job_sent"] = t1 - t0
        n_layers[kind] += 1
        for key, val in rec.items():
            out[kind][key].append(val / 1e3)
        if pend:
            out[kind]["pending_sections"].append(len(pend))
            out[kind]["pending_longest"].append(max(e[1] for e in pend) / 1e3)
            out[kind]["pending_dots"].append(sum(e[2] for e in pend))
        if big:
            out[kind]["ready_sections"].append(len(big))
            out[kind]["ready_longest"].append(max(e[1] for e in big) / 1e3)
            out[kind]["ready_mean"].append(statistics.fmean(e[1] for e in big) / 1e3)
    res = {"trace": path, "forwards": len(forwards), "layers": dict(n_layers), "steps": {}}
    for kind in ("SW", "HW"):
        res["steps"][kind] = {k: {"mean": statistics.fmean(v), "median": statistics.median(v), "n": len(v)} for k, v in out[kind].items() if v}
    return res


def main():
    argv = sys.argv[1:]
    js = argv[argv.index("--json") + 1] if "--json" in argv else None
    paths = [a for a in argv if not a.startswith("--") and a != js]
    allr = []
    for p in paths:
        r = analyze(p)
        allr.append(r)
        print("== %s: %d forward passes; layers used: %s" % (os.path.basename(p), r["forwards"], r["layers"]))
        for kind in ("SW", "HW"):
            st = r["steps"][kind]
            print("   %s layers, microseconds after the Q matrix job was sent (mean / median):" % kind)
            for k in STEPS + ["ready_sections", "ready_mean", "ready_longest", "pending_sections", "pending_longest", "pending_dots"]:
                if k in st:
                    print("      %-22s %8.1f %8.1f   (n=%d)" % (k, st[k]["mean"], st[k]["median"], st[k]["n"]))
    if js:
        json.dump(allr, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
