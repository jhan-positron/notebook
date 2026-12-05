import sys, collections
from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
TP="/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell"
path=sys.argv[1]
with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP, load_timeout=600)) as tp:
    fw = [(r.ts, r.dur) for r in tp.query("SELECT ts, dur FROM slice WHERE name='forward' AND dur>0 ORDER BY ts")]
    t0, d0 = fw[len(fw)//2]
    print("forward at", t0, "dur us", d0/1e3)
    q = """SELECT s.ts AS ts, s.dur AS dur, s.name AS name, s.category AS cat, t.name AS tname, s.arg_set_id AS a
           FROM slice s JOIN thread_track tt ON s.track_id = tt.id JOIN thread t USING (utid)
           WHERE s.ts >= %d AND s.ts < %d ORDER BY s.ts""" % (t0, t0 + d0)
    rows = [(r.ts, r.dur, r.name, r.cat, (r.tname or "").strip(), r.a) for r in tp.query(q)]
    ids = sorted(set(r[5] for r in rows if r[5] is not None))
    args = collections.defaultdict(dict)
    if ids:
        for r in tp.query("SELECT arg_set_id AS a, key, string_value AS s, int_value AS i FROM args WHERE arg_set_id >= %d AND arg_set_id <= %d" % (ids[0], ids[-1])):
            args[r.a][r.key] = r.s if r.s is not None else r.i
    # print the events of layers around the 10th 'Save K' of the forward thread, without the worker sections
    names = collections.Counter(r[2] for r in rows)
    print(names.most_common(40))
    savek = [r for r in rows if r[2] == "Save K"]
    a, b = savek[8][0] - 150000, savek[10][0] + 120000
    for ts, dur, name, cat, tname, aid in rows:
        if a <= ts <= b and not (name in ("Attention Ready", "attention: join") and "worker" in tname and not tname.startswith(("_36", "_69", "_34", "_37"))):
            ar = {k.replace("debug.", ""): v for k, v in args.get(aid, {}).items()} if aid is not None else {}
            print("%9.1f %7.1f  %-22s %-34s %s" % ((ts - a) / 1e3, dur / 1e3, tname[:22], name[:34], str(ar)[:110]))
