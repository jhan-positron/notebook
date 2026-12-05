import sys, statistics, collections, bisect
from perfetto.trace_processor import TraceProcessor, TraceProcessorConfig
TP="/nix/store/ckr5l4nrg5svb7gywhscazwmhvvirs5n-perfetto-trace-processor-shell-57.2/bin/trace_processor_shell"
path=sys.argv[1]
with TraceProcessor(trace=path, config=TraceProcessorConfig(bin_path=TP, load_timeout=600)) as tp:
    fw=[(r.ts,r.ts+r.dur,r.utid) for r in tp.query("SELECT s.ts AS ts, s.dur AS dur, tt.utid AS utid FROM slice s JOIN thread_track tt ON s.track_id=tt.id WHERE s.name=\"forward\" AND s.dur>=0 ORDER BY s.ts")]
    futid=fw[0][2]
    main=[(r.ts,r.ts+r.dur,r.name) for r in tp.query("SELECT s.ts AS ts, s.dur AS dur, s.name AS name FROM slice s JOIN thread_track tt ON s.track_id=tt.id WHERE tt.utid=%d AND s.dur>=0 AND s.name!=\"forward\" ORDER BY s.ts" % futid)]
    q = """SELECT s.ts AS ts, s.dur AS dur, s.name AS name, tt.utid AS utid,
             (SELECT a.int_value FROM args a WHERE a.arg_set_id = s.arg_set_id AND a.key = "debug.layer") AS layer
           FROM slice s JOIN thread_track tt ON s.track_id = tt.id
           WHERE s.dur >= 0 AND (s.name = "Attention Ready" OR s.name = "Attention Pending" OR s.name = "attention: join") ORDER BY s.ts"""
    rows=[(r.ts,r.dur,r.name,r.utid,r.layer) for r in tp.query(q)]
fst=[f[0] for f in fw]
per=collections.defaultdict(list)
for r in rows: per[r[3]].append(r)
jobs=collections.defaultdict(lambda: {"s0":None,"send":0,"jend":0,"n":0})
for utid, ev in per.items():
    pend=[]
    for ts,dur,name,u,layer in ev:
        if name!="attention: join": pend.append((ts,dur)); continue
        fi=bisect.bisect_right(fst, ts)-1
        if fi<1 or fi>=len(fw)-1 or ts>fw[fi][1]: pend=[]; continue
        j=jobs[(fi,layer)]
        for p in pend:
            if p[0]>=fw[fi][0]:
                j["s0"]=p[0] if j["s0"] is None else min(j["s0"],p[0]); j["send"]=max(j["send"],p[0]+p[1]); j["n"]+=1
        j["jend"]=max(j["jend"],ts+dur); pend=[]
mstart=[m[0] for m in main]; mend=sorted(m[1] for m in main)
hand=[]; disp=[]; wall=[]; nextname=collections.Counter(); prevname=collections.Counter()
byl=collections.defaultdict(list)
for (fi,layer),j in jobs.items():
    if j["s0"] is None or j["n"]<2: continue
    i=bisect.bisect_left(mstart, j["jend"])
    if i<len(main) and main[i][0]<fw[fi][1]:
        hand.append((main[i][0]-j["jend"])/1e3); nextname[main[i][2]]+=1; byl[layer].append((main[i][0]-j["jend"])/1e3)
    k=bisect.bisect_right(mend, j["s0"])-1
    if k>=0: disp.append((j["s0"]-mend[k])/1e3)
    wall.append((j["jend"]-j["s0"])/1e3)
def st(v): 
    v=sorted(v); return "mean %.2f median %.2f p90 %.2f p99 %.2f (n=%d)"%(statistics.fmean(v), v[len(v)//2], v[int(0.9*(len(v)-1))], v[int(0.99*(len(v)-1))], len(v))
n=len(fw)-2
print("==", path.split("/")[-1], "forward passes", len(fw))
print("   job wall (first section start to last join end), us:", st(wall), "| sum per pass %.0f us"%(sum(wall)/n))
print("   handoff (last join end to the next span of the forward thread), us:", st(hand), "| sum per pass %.0f us"%(sum(hand)/n))
print("   dispatch (last span end of the forward thread before the job to the first section start), us:", st(disp), "| sum per pass %.0f us"%(sum(disp)/n))
print("   next span of the forward thread after a job:", nextname.most_common(4))
