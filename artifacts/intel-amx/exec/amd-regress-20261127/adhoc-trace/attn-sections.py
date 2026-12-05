import sys, statistics, collections, bisect
from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
TP="/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell"
path=sys.argv[1]
with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP, load_timeout=600)) as tp:
    q = """SELECT s.ts AS ts, s.dur AS dur, s.name AS name, tt.utid AS utid, t.name AS tname,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.layer") AS layer,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.app thread id") AS app,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.pages") AS pages,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.dot products") AS dots,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.relevant q tokens") AS qtok,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.kv head") AS kvh
           FROM slice s JOIN thread_track tt ON s.track_id = tt.id JOIN thread t USING (utid)
           WHERE s.dur >= 0 AND (s.name = "Attention Ready" OR s.name = "attention: join" OR s.name = "forward") ORDER BY s.ts"""
    rows=[(r.ts,r.dur,r.name,r.utid,(r.tname or "").strip(),r.layer,r.app,r.pages,r.dots,r.qtok,r.kvh) for r in tp.query(q)]
fw=[(r[0],r[0]+r[1]) for r in rows if r[2]=="forward"]; fst=[f[0] for f in fw]
per=collections.defaultdict(list)
for r in rows:
    if r[2]!="forward": per[r[3]].append(r)
jobs=collections.defaultdict(list)   # (fi, layer) -> list of sections (dur, app, pages, dots, qtok, kvh, tname)
for utid, ev in per.items():
    pend=[]
    for r in ev:
        if r[2]=="Attention Ready": pend.append(r); continue
        fi=bisect.bisect_right(fst, r[0])-1
        if fi<1 or fi>=len(fw)-1 or r[0]>fw[fi][1]: pend=[]; continue
        for p in pend:
            if p[0]>=fw[fi][0]: jobs[(fi,r[5])].append((p[1]/1e3,p[6],p[7],p[8],p[9],p[10],p[4]))
        pend=[]
mx=collections.Counter(); mxdur=collections.defaultdict(list); alls=collections.defaultdict(list)
maxpages=[]; maxdots=[]; meanpages=[]; meandots=[]; maxdur=[]; byl=collections.defaultdict(list)
for (fi,layer),secs in jobs.items():
    if len(secs)<2: continue
    m=max(secs)
    mx[m[6]]+=1; mxdur[m[6]].append(m[0]); maxpages.append(m[2] or 0); maxdots.append(m[3] or 0); maxdur.append(m[0])
    meanpages.append(statistics.fmean((s[2] or 0) for s in secs)); meandots.append(statistics.fmean((s[3] or 0) for s in secs))
    byl[layer].append(m[0])
    for s in secs: alls[s[6]].append((s[0], s[3] or 0, s[2] or 0))
print("==", path.split("/")[-1], "jobs", len(maxdur))
print("   longest section of a job: mean %.1f us; its pages mean %.2f, its dot products mean %.0f; all sections: pages mean %.2f, dot products mean %.0f" % (statistics.fmean(maxdur), statistics.fmean(maxpages), statistics.fmean(maxdots), statistics.fmean(meanpages), statistics.fmean(meandots)))
print("   threads that hold the longest section most often (thread, share of jobs, mean us when longest; its mean section us, dot products, pages over all jobs):")
tot=sum(mx.values())
for t,n in mx.most_common(8):
    a=alls[t]
    print("     %-14s %5.1f %%  %6.1f us | %6.1f us  %7.0f dots  %5.2f pages  (%d sections)" % (t, 100.0*n/tot, statistics.fmean(mxdur[t]), statistics.fmean(x[0] for x in a), statistics.fmean(x[1] for x in a), statistics.fmean(x[2] for x in a), len(a)))
ns_per_dot=[1e3*x[0]/x[1] for a in alls.values() for x in a if x[1]>0]
print("   time per dot product over all sections: mean %.2f ns, median %.2f ns" % (statistics.fmean(ns_per_dot), statistics.median(ns_per_dot)))
print("   longest section by layer (mean us), layers 0..51:", " ".join("%.0f"%statistics.fmean(byl[l]) for l in sorted(byl)))
