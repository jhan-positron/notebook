#!/usr/bin/env python3
"""intel-amd-followup-20261203: copy of exec/intel-amd-diff-20261202/smoke-check.py of 2026-12-03 for the queue "fq" on
delphi-3b35 (intel-queue.md in this folder). Changes: the default run folder is the one of this work, the helper
scripts are read from their old folders, and the AMX check takes its expectation from --amx on|off (the old file
demands an AMX share of 0 with --probe). --blocks asks for the block timers of probe build Y. The text of the old
file follows.

intel-amd-diff-20261202: check the files of one finished run on andoria-b1a3 against what the run list asked for.

Words: tron = the inference program under test. Engine = one server process of tron with its 4 FPGA cards. Cell G =
Muse Glimmer 30B, 2 engines, 8 users. Cell H = the first engine of cell G alone, 4 users. Worker = a CPU thread of
an engine that computes attention. Run record = the text file that the run script writes for a run. Statistics
file = tron's own attention timers of one engine. Software-attention layer = a model layer in which the CPU
computes the whole attention (39 of the 52 layers of Muse Glimmer).

The script reads only stored files (the shared results folder). It prints one line per point with PASS or FAIL,
and a last line SMOKE-CHECK: all passed, or SMOKE-CHECK: <n> failed.

Usage: smoke-check.py RUN --engines "0,2" --users 4 --hugepages 44 --workers 70 [--sha fbd8a277d9bb7059]
                      [--layout TP4A] [--like G__E__p9201] [--env "TRON_PROBE_S_OFFSET=2304"]
  RUN        run name, for example H__E__p42991
  --engines  the instances that the run must have started, in order ("0,2" or "0,2 1,2")
  --workers  worker threads of each engine, in the order of --engines ("70" or "70 71")
  --like     a stored run whose worker threads of engine 0-2 must be on the same CPUs (only with 70 workers)
  --l2       the run folder (default: the folder of andoria-b1a3). Added for the runs of test 2 on delphi-3b35.
  --amx on|off   the AMX code must have worked on more than 0 % (on) or on exactly 0 % (off) of the key tokens of
             the CPU
  --blocks   also check the timers of probe build Y: the block timers of the ready pass hold blocks
"""
import glob
import os
import re
import sys

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "intel-amd-diff-20261202")
L2 = os.path.join(HERE, "..", "results", "intel-amd-followup-20261203", "delphi-3b35", "l2")
fails = 0


def point(ok, text):
    global fails
    fails += 0 if ok else 1
    print("%s %s" % ("PASS" if ok else "FAIL", text))


def workers(path):
    """{thread name: CPUs that the thread may use} for the worker threads of one engine (names end with 'worker')."""
    out = {}
    for line in open(path):
        m = re.match(r"\s*\d+\s+(\S+) last_cpu=\S* allowed=(\S+)", line)
        if m and m.group(1).endswith("-worker"):
            out[m.group(1)] = m.group(2)
    return out


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    run = argv[0]
    global L2
    L2 = opt("--l2", L2)
    engines = opt("--engines").split()
    users, hp = int(opt("--users")), int(opt("--hugepages"))
    want_workers = [int(x) for x in opt("--workers").split()]
    sha, layout, like, env = opt("--sha", "fbd8a277d9bb7059"), opt("--layout"), opt("--like"), opt("--env")
    rec_path = os.path.join(L2, run + ".txt")
    rec = open(rec_path).read() if os.path.exists(rec_path) else ""
    head = rec.split("\n")[0]
    print("run %s: %s" % (run, head[:200]))
    point(os.path.exists(os.path.join(L2, run + ".ok")) and "RUN-OK " + run in rec, "the run is complete (marker .ok and RUN-OK)")
    point("instances=[%s]" % " ".join(engines) in head, "the record names the instances [%s] and no other" % " ".join(engines))
    if layout:
        point("layout=%s " % layout in head, "layout %s" % layout)
    point("users=%d " % users in head, "%d users" % users)
    point("hugepages_per_engine=%d " % hp in head, "%d huge pages per engine in the head line" % hp)
    for e in engines:
        point(re.search(r"engine %s: \[info \] heap_v2: pool expanded by %d hugepages" % (e, hp), rec) is not None,
              "engine %s: its log says that the pool has %d huge pages" % (e, hp))
        if env:
            line = re.search(r"engine %s extra environment: (.*)" % e, rec)
            point(line is not None and all(x in line.group(1).split() for x in env.split()),
                  "engine %s: the environment holds [%s]" % (e, env))
    point("binary: sha256 %s (expected %s), %d of %d engine processes run it" % (sha, sha, len(engines), len(engines)) in rec,
          "sha256 %s, %d of %d engine processes run the file" % (sha, len(engines), len(engines)))
    m = re.search(r"L2-LOAD COMPLETE: (\d+) of (\d+) requests", rec)
    point(m is not None and m.group(1) == m.group(2) == str(users), "the load line says COMPLETE with %d of %d requests" % (users, users))
    stats = sorted(os.path.basename(f).split(".")[-2] for f in glob.glob(os.path.join(L2, "logs", run + ".*.attnstats")))
    tags = [e.replace(",", "-") for e in engines]
    point(stats == sorted(tags), "statistics files of the engines %s and of no other (found: %s)" % (" ".join(tags), " ".join(stats) or "none"))
    sys.path.insert(0, HERE)
    import importlib.util
    spec = importlib.util.spec_from_file_location("jw", os.path.join(HERE, "..", "amd-mech-20261130", "join-wait-pairs.py"))
    jw = importlib.util.module_from_spec(spec)
    sys.argv = ["jw"]
    spec.loader.exec_module(jw)
    cell, arm, p = re.match(r"(\w+?)__(\w+?)__p(\d+)$", run).groups()
    for tag, n in zip(tags, want_workers):
        try:
            t = jw.totals(L2, cell, arm, int(p), "sw", tag)
            point(t["layers"] == (39,), "engine %s: 39 software-attention layers with timers (found %s), layer time %.2f us, %d forwards"
                  % (tag, t["layers"], t[jw.PILOT_TIME], t["forwards"][0]))
        except SystemExit as e:
            point(False, "engine %s: the statistics file cannot be read (%s)" % (tag, e))
        tp = os.path.join(L2, "logs", "%s.%s.threads" % (run, tag))
        w = workers(tp) if os.path.exists(tp) else {}
        cpus = sorted(int(c) for c in w.values() if c.isdigit())
        point(len(w) == n and len(set(cpus)) == n, "engine %s: %d worker threads, each on a CPU of its own (found %d threads on %d CPUs)"
              % (tag, n, len(w), len(set(cpus))))
        print("     worker CPUs of engine %s: %s" % (tag, ",".join(map(str, cpus))))
        if like and tag == "0-2":
            ref = workers(os.path.join(L2, "logs", "%s.0-2.threads" % like))
            point(w == ref, "engine 0-2: the same worker threads on the same CPUs as in the stored run %s (%d threads there)" % (like, len(ref)))
    others = [t for t in ("0-2", "1-2") if t not in tags and glob.glob(os.path.join(L2, "logs", "%s.%s.*" % (run, t)))]
    point(not others, "no file of an engine that the run should not have started (found: %s)" % (" ".join(others) or "none"))
    amx = opt("--amx")
    if amx or "--blocks" in argv:
        spec = importlib.util.spec_from_file_location("t2", os.path.join(HERE, "test2-readout.py"))
        t2 = importlib.util.module_from_spec(spec)
        sys.argv = ["t2"]
        spec.loader.exec_module(t2)
        try:
            r = t2.one_run(L2, cell, arm, int(p))
            if "--blocks" in argv:
                point(r.get("blocks", 0) > 0 and "places" in r, "the block timers of the ready pass hold %d blocks (mean %.1f ticks), and the place timers exist"
                      % (r.get("blocks", 0), r.get("block", 0.0)))
            if amx == "off":
                point(r["amx_share"] == 0.0, "AMX off: the AMX code worked on %.2f %% of the key tokens of the CPU" % r["amx_share"])
            elif amx == "on":
                point(r["amx_share"] > 50.0, "AMX on: the AMX code worked on %.2f %% of the key tokens of the CPU (more than 50 %% expected)" % r["amx_share"])
            print("     layer time %.2f us, tick rate %.4f GHz, own time per key token %.1f ticks, CPU use before the run: %s" % (
                r["layer_us"], r["hz"] / 1e9, r["own"], ", ".join("%s %.2f %%" % kv for kv in sorted(r["load"].items()))))
        except SystemExit as e:
            point(False, "the timers of the run cannot be read (%s)" % e)
    js = os.path.join(L2, run + ".json")
    try:
        import json
        summ = json.load(open(js)).get("summary", {})
        point(summ.get("tps", 0) > 0, "decode rate of the load client: %.3f tokens per second per user (all tokens: %s, time to first token: %s)"
              % (summ.get("tps", 0), summ.get("tps_all_tokens"), summ.get("ttft")))
    except (OSError, ValueError) as e:
        point(False, "the request file %s cannot be read (%s)" % (js, e))
    print("SMOKE-CHECK: all passed" if fails == 0 else "SMOKE-CHECK: %d failed" % fails)
    sys.exit(0 if fails == 0 else 1)


if __name__ == "__main__":
    main()
