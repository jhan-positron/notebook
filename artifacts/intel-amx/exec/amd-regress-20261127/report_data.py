#!/usr/bin/env python3
"""amd-regress-20261127: data helpers of the result page (used by gen_report.py).

Words: arm = one binary under test. Pair = two arms that are compared inside every pass. Interval = the 97.5 %
confidence interval of the mean paired difference (see analyze.py). Level L3 = runtron with our own builds.
Level L2 = the rinzler file of a nightly package (or of our own build), started by hand, with the load and the
read-out of the nightly test.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path("/home/jhan/workspace/intel-AMX")
EXEC = ROOT / "exec/amd-regress-20261127"
RES = ROOT / "exec/results/amd-regress-20261127"


def analysis(host, passes, level="L3", pairs=None, name=None):
    """Runs analyze.py for one host and returns its JSON. The text output is stored next to the JSON."""
    name = name or "analysis-%s-p%s" % (level, passes)
    js = RES / host / (name + ".json")
    cmd = [sys.executable, "-B", str(EXEC / "analyze.py"), str(RES / host), passes, "--json", str(js)]
    if level == "L2":
        cmd += ["--level", "L2"]
    if pairs:
        cmd += ["--pairs", pairs]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    (RES / host / (name + ".txt")).write_text(out)
    return json.loads(js.read_text())


def forest_rows(a, cell, pairs, labels=None, subs=None, plain=()):
    """Rows for report_charts.forest() from the analysis of one cell. pairs: keys like "x_y". A pair in "plain" is
    not a test of the plan (for example two builds of one source): its row says only whether the interval is
    below 0, above 0 or contains 0, and it has no limit line."""
    rows = []
    c = a["cells"].get(cell)
    if not c:
        return rows
    for key in pairs:
        r = c["pairs"].get(key)
        if not r or "lo" not in r:
            continue
        verdict = r["verdict"]
        good = None
        if verdict in ("loss", "gain"):
            good = False
        elif verdict in ("no loss of the nightly size", "stable"):
            good = True
        lim = c["limit"]
        if key in plain:
            word = {"shows a loss": "second arm slower", "shows a gain": "second arm faster", "contains 0": "no difference shown"}[r["sign"]]
            rows.append({"label": (labels or {}).get(key, r["label"]), "sub": (subs or {}).get(key, ""), "diffs": r["diffs"],
                         "passes": r["passes"], "mean": r["mean"], "lo": r["lo"], "hi": r["hi"], "limits": [], "verdict": word, "good": None})
            continue
        rows.append({
            "label": (labels or {}).get(key, r["label"]), "sub": (subs or {}).get(key, ""),
            "diffs": r["diffs"], "passes": r["passes"], "mean": r["mean"], "lo": r["lo"], "hi": r["hi"],
            "limits": [-lim, lim] if verdict in ("stable", "gain") or "control" in c["label"] else [-lim],
            "verdict": verdict + ("" if r["sign"] == "contains 0" or verdict in ("loss", "gain") else "; " + {
                ("no loss of the nightly size", "shows a loss"): "a smaller loss is shown", ("no loss of the nightly size", "shows a gain"): "a gain is shown",
                ("stable", "shows a loss"): "a small loss is shown", ("stable", "shows a gain"): "a small gain is shown",
                ("open", "shows a loss"): "a loss is shown", ("open", "shows a gain"): "a gain is shown"}.get((verdict, r["sign"]), r["sign"])), "good": good})
    return rows


def membw(host):
    """Memory read throughput of both sockets (membw.sh): GB/s with both halves of a socket reading."""
    out = {}
    for line in (RES / host / ("membw-%s.txt" % host)).read_text().splitlines():
        m = re.match(r"socket (\d), both halves: half A ([\d.]+) GB/s .*half B ([\d.]+) GB/s .*together ([\d.]+) GB/s", line)
        if m:
            out[int(m.group(1))] = {"a": float(m.group(2)), "b": float(m.group(3)), "sum": float(m.group(4))}
    return out


def nightly(dut="andoria-b1a3", last=8):
    """The last nights of one CI machine from the nightly watch: date, tron version and the three series."""
    import datetime
    nights = json.loads((ROOT / "muse-glimmer/pr5022-nightly-watch/data/nights.json").read_text())
    rows = sorted((v for v in nights.values() if v.get("dut") == dut and v.get("ended")), key=lambda v: v["ended"])
    keys = {"G": "ingested_meta_models__muse_glimmer_30b_tp4_tps @ 8", "L": "llama_3_1_8b_instruct_good_tp2_tps @ 32",
            "C": "llama_3_1_8b_instruct_good_tp2_tps @ 8"}
    out = []
    for v in rows[-last:]:
        out.append({"date": datetime.datetime.utcfromtimestamp(v["started"] or v["ended"]).strftime("%Y-%m-%d"),
                    "version": v.get("tron_version"),
                    **{k: (v["series"].get(s) or {}).get("tps") for k, s in keys.items()}})
    return out


if __name__ == "__main__":
    for n in nightly():
        print(n)
    for h in ("andoria-11", "andoria-07"):
        print(h, membw(h))


def loads(host, level="L3"):
    """The load lines that were recorded before every run: count, range of the busy share of all CPUs (percent),
    the largest process of another account (percent of one CPU, name), logins of other accounts, refused runs."""
    lines = []
    if level == "L3":
        text = (RES / host / "rt-results.txt").read_text()
        lines = [ln for ln in text.splitlines() if ln.startswith("load:")]
        refused = text.count("RUN-REFUSED")
    else:
        refused = 0
        for f in sorted((RES / host / "l2").glob("*.txt")):
            t = f.read_text()
            lines += [ln for ln in t.splitlines() if ln.startswith("load:")][:1]
        # a refused start leaves no run record (the next attempt writes it again); the chain log keeps the line
        log = RES / host / "l2-chain.log"
        if log.exists():
            refused = len(re.findall(r"refused \(try \d+\)", log.read_text(errors="replace")))
    busy = [float(re.search(r"busy_all=([\d.]+)%", ln).group(1)) for ln in lines]
    foreign = [(float(m.group(1)), m.group(2)) for m in (re.search(r"foreign_max=([\d.]+)%\(([^)]*)\)", ln) for ln in lines) if m]
    users = sorted(set(u for ln in lines for u in re.search(r"users=\[([^\]]*)\]", ln).group(1).split() if u))
    return {"n": len(lines), "busy_min": min(busy), "busy_max": max(busy), "foreign_max": max(foreign) if foreign else (0.0, "-"),
            "users": users, "refused": refused}


def _attn_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("attnstats_summary", str(EXEC / "attnstats-summary.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def attn_timers(host, passes, cell="G", arms="xyXY"):
    """tron's own attention timers (pilot runs with TRON_ATTN_STATS=1) per engine: {arm: [engine record]}. An engine
    record holds, in microseconds per decode step: T1 (the decode step), the layer period summed over the layers
    with software attention (sw_period) and over the layers with attention on the FPGA cards (hw_period), the
    numbers of these layers, and the compute time and the join wait summed over the pool workers."""
    m = _attn_module()
    out = {}
    logs = RES / host / "l2" / "logs"
    for arm in arms:
        recs = []
        for p in passes:
            for f in sorted(logs.glob("%s__%s__p%s.*.attnstats" % (cell, arm, p))):
                r = m.engine_record(str(f))
                if not r:
                    continue
                sw = [v for v in r["layers"].values() if v["fpga_query_passes"] == 0 and v["T4_us"] > 0]
                hw = [v for v in r["layers"].values() if v["fpga_query_passes"] > 0 and v["T4_us"] > 0]
                recs.append({"T1": r["T1_us"], "sw_period": sum(v["T4_us"] for v in sw), "hw_period": sum(v["T4_us"] for v in hw),
                             "sw_layers": len(sw), "hw_layers": len(hw), "sw_T3": sum(v["T3_us"] for v in sw), "hw_T3": sum(v["T3_us"] for v in hw),
                             "compute": r["compute_us"], "wait": r["T5_us"], "forwards": r["forwards"], "workers": len(r["workers"])})
        if recs:
            out[arm] = recs
    return out


def trace_steps(host, prefix, cell="G", arms="xyXY", kind="SW", stat="median"):
    """Step times of a layer from the trace captures (trace-layer-timeline.py or the per-head script): per arm and
    step the mean over the captures of the per-capture statistic, with the range of the captures."""
    tr = RES / host / "l2" / "traces"
    out = {}
    for arm in arms:
        vals = {}
        for f in sorted(tr.glob("%s-%s__%s__p*.json" % (prefix, cell, arm))):
            d = json.loads(f.read_text())
            d = d[0] if isinstance(d, list) else d
            steps = d["steps"][kind] if kind in d["steps"] else d["steps"]
            for k, v in steps.items():
                vals.setdefault(k, []).append(v[stat])
        if vals:
            out[arm] = {k: {"mean": sum(v) / len(v), "min": min(v), "max": max(v), "n": len(v)} for k, v in vals.items()}
    return out


def excess_shares(host, cell="G", arms="xyXY", over="4"):
    """Per arm: for every trace capture the share (percent) of ready sections that took more than `over`
    microseconds longer than normal for their thread and their amount of work."""
    tr = RES / host / "l2" / "traces"
    out = {}
    for arm in arms:
        v = [(f.name.split("__")[2].split(".")[0] + "/" + f.name.split(".")[1], 100.0 * json.loads(f.read_text())["share_over"][over])
             for f in sorted(tr.glob("excess-%s__%s__p*.json" % (cell, arm)))]
        if v:
            out[arm] = v
    return out


def c2c_counts(host, run):
    """Load counts of one cache-line sampling report (perf c2c): total loads and loads that found their data
    modified in the cache of another core (HITM)."""
    f = RES / host / "l2" / "logs" / (run + ".c2c.txt")
    if not f.exists():
        return None
    t = f.read_text()
    g = lambda label: int(re.search(re.escape(label) + r"\s*:\s*(\d+)", t).group(1))  # noqa: E731
    return {"loads": g("Load Operations"), "hitm_local": g("Load Local HITM"), "hitm_remote": g("Load Remote HITM"),
            "l1": g("Load L1D hit"), "l2": g("Load L2D hit"), "llc": g("Load LLC hit"), "dram": g("Load Local DRAM"),
            "shared_lines": g("Total Shared Cache Lines")}
