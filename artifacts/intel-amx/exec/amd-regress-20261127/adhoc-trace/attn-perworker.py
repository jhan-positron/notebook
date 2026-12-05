import sys, statistics, collections, json
from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
TP="/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell"
path=sys.argv[1]
with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP, load_timeout=600)) as tp:
    q = """SELECT s.dur AS dur, t.name AS tname,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.dot products") AS dots,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.pages") AS pages
           FROM slice s JOIN thread_track tt ON s.track_id = tt.id JOIN thread t USING (utid)
           WHERE s.dur >= 0 AND s.name = "Attention Ready" """
    per=collections.defaultdict(list)
    for r in tp.query(q):
        if r.dots and r.dots>=500: per[(r.tname or "").strip()].append((1e0*r.dur/r.dots, r.dur/1e3, r.dots))
out={}
for t,v in per.items():
    nsd=sorted(x[0] for x in v)
    out[t]={"n":len(v),"median":nsd[len(nsd)//2],"mean":statistics.fmean(nsd),"p90":nsd[int(0.9*(len(nsd)-1))],"p99":nsd[int(0.99*(len(nsd)-1))],"dots":statistics.fmean(x[2] for x in v)}
json.dump(out, open(sys.argv[2],"w"))
alln=sorted(x[0] for v in per.values() for x in v)
print(path.split("/")[-1], "sections with 500 dot products or more:", len(alln), "ns per dot product: median %.2f mean %.2f p90 %.2f p99 %.2f p99.9 %.2f"%(alln[len(alln)//2], statistics.fmean(alln), alln[int(0.9*(len(alln)-1))], alln[int(0.99*(len(alln)-1))], alln[int(0.999*(len(alln)-1))]))
