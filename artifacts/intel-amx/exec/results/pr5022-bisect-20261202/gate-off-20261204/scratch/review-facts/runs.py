import re, glob, os, collections, json
R='/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07'
runs={}
for f in sorted(glob.glob(R+'/l2/G__*__p*.txt')):
    name=os.path.basename(f)[:-4]; m=re.match(r'G__(\w)__p(\d+)$',name)
    arm,p=m.group(1),int(m.group(2))
    t=open(f,errors='replace').read()
    head=t.split('\n',1)[0]
    ok=os.path.exists(f[:-4]+'.ok')
    lb=re.search(r'^load: busy_all=([\d.]+)%.*?foreign_max=([\d.]+)%\(([^)]*)\).*?users=\[([^\]]*)\] loadavg=([\d.]+) sample=([\d.]+)s',t,re.M)
    la=re.search(r'^load after the run: busy_all=([\d.]+)%.*?foreign_max=([\d.]+)%\(([^)]*)\).*?users=\[([^\]]*)\] loadavg=([\d.]+)',t,re.M)
    pc=re.search(r'page cache before the start: \S+: (\d+) pages of 4 KiB: (.*)$',t,re.M)
    sha=re.search(r'^binary: sha256 (\w+) \(expected (\w+)\), (\d) of (\d)',t,re.M)
    env=re.findall(r'extra environment: (\S*)',t)
    tm=re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)$',head)
    runs[arm,p]=dict(ok=ok,head=head,lb=lb.groups() if lb else None,la=la.groups() if la else None,pc=pc.groups() if pc else None,sha=sha.groups() if sha else None,env=env,start=tm.group(1) if tm else None,
                     pkg=re.search(r'package=(\S+)',head).group(1))
counted={k:v for k,v in runs.items() if k[1]<9000 and v['ok']}
allok={k:v for k,v in runs.items() if v['ok']}
print('logs',len(runs),'with .ok',len(allok),'counted (.ok, pass<9000)',len(counted), 'sampler with log',len([k for k in runs if k[1]>=9000]))
oks=[os.path.basename(x) for x in glob.glob(R+'/l2/G__*__p*.ok')]
print('.ok markers',len(oks),'below 9000:',len([x for x in oks if int(re.search(r'p(\d+)',x).group(1))<9000]), '9000+:',len([x for x in oks if int(re.search(r'p(\d+)',x).group(1))>=9000]))
grp=collections.Counter()
for (a,p) in counted:
    grp[p//100]+=1
print('counted per hundred',dict(sorted(grp.items())))
heads=collections.Counter(re.sub(r'^### run=\S+ arm=\S+ package=\S+ ','',re.sub(r' hugepages.*$','',v['head'])) for v in counted.values())
print(heads)
G={k:v for k,v in runs.items() if 601<=k[1]<=604}
print('gate runs',len(G))
print('busy before max',max(float(v['lb'][0]) for v in G.values()),'after max',max(float(v['la'][0]) for v in G.values()))
fm=max(G.items(),key=lambda kv: float(kv[1]['lb'][1])); print('foreign max before',fm[0],fm[1]['lb'][1:3])
fa=max(G.items(),key=lambda kv: float(kv[1]['la'][1])); print('foreign max after',fa[0],fa[1]['la'][1:3])
print('logins before',set(v['lb'][3] for v in G.values()),'after',set(v['la'][3] for v in G.values()))
lb=[float(v['lb'][4]) for v in G.values()]; la=[float(v['la'][4]) for v in G.values()]
print('loadavg before %.2f to %.2f after %.2f to %.2f'%(min(lb),max(lb),min(la),max(la)))
print('env',collections.Counter(tuple(v['env']) for v in G.values()))
print('sha/pkg',sorted(set((k[0],v['pkg'],v['sha'][0],v['sha'][0]==v['sha'][1],v['sha'][2:]) for k,v in G.items())))
for a in 'CDgopl':
    print(a,[ v['pc'] for k,v in sorted(G.items()) if k[0]==a][:1])
print('sample seconds',collections.Counter(v['lb'][5] for v in G.values()))
for p in (601,602,603,604): print(p,' '.join(k[0] for k,v in sorted(G.items(),key=lambda kv:kv[1]['start']) if k[1]==p), min(v['start'] for k,v in G.items() if k[1]==p))
first=min(G.items(),key=lambda kv:kv[1]['start']); print('first counted run',first[0],first[1]['start'])
json.dump({'%s_%d'%k:v for k,v in runs.items()},open('/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/gate-off-20261204/scratch/review-facts/runs.json','w'))
