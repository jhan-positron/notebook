import sys, collections
from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
TP="/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell"
path=sys.argv[1]
with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP, load_timeout=600)) as tp:
    nf=[r.n for r in tp.query("SELECT COUNT(*) AS n FROM slice WHERE name=\"forward\" AND dur>=0")][0]
    q = """SELECT s.name AS name, t.name AS tname, COUNT(*) AS n, SUM(s.dur)/1e3 AS us, MAX(s.dur)/1e3 AS mx
           FROM slice s JOIN thread_track tt ON s.track_id = tt.id JOIN thread t USING (utid)
           WHERE s.dur >= 0 AND s.name IN ("legacy tx_launch", "attn tx_launch", "rx collecting results")
           GROUP BY s.name, t.name ORDER BY s.name, t.name"""
    print("==", path.split("/")[-1], "forward passes", nf)
    for r in tp.query(q):
        print("   %-22s %-14s %7.1f per pass  %9.1f us per pass  mean %6.2f us  max %8.1f us" % (r.name, (r.tname or "").strip(), r.n/nf, r.us/nf, r.us/r.n, r.mx))
