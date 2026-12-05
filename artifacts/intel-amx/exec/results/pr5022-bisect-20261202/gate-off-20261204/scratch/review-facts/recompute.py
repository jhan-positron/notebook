import json, math, statistics, re, os
R='/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07'
arms='C D g o p l'.split(); passes=[601,602,603,604]
rate={}; rounds={}; eng={}
for a in arms:
    for p in passes:
        j=json.load(open(f'{R}/l2/G__{a}__p{p}.json'))['summary']
        assert j['complete'] and j['requests']==32 and not j['errors'] and j['users']==8 and j['rounds']==4
        assert os.path.exists(f'{R}/l2/G__{a}__p{p}.ok')
        rate[a,p]=j['tps']; rounds[a,p]=j['per_round']; eng[a,p]=[j['per_engine'][k] for k in sorted(j['per_engine'])]
# t quantile for 97.5% two-sided, df=3: 
try:
    from scipy import stats
    T=stats.t.ppf(1-0.025/2,3)
except Exception:
    T=4.176534845  # t(0.9875, 3)
print('t',T)
an=json.load(open(R+'/analysis-gateoff.json'))['cells']['G']
for a in arms:
    v=[rate[a,p] for p in passes]; print(a,' '.join('%.2f'%x for x in v),'mean %.3f'%statistics.mean(v))
    assert all(abs(an['rates'][a][str(p)]-rate[a,p])<1e-9 for p in passes)
pairs='C:D,C:g,C:o,C:p,C:l,g:o,g:p,o:p,D:g,D:o,D:p,D:l,o:l,p:l'.split(',')
two='C:o,C:p,C:l,g:o,g:p,o:p'.split(',')
pred={'C:D':(-3.4,-2.4),'C:g':(-2.0,-0.9),'C:o':(-2.0,-0.9),'C:p':(-2.0,-0.9),'g:o':(-0.9,0.9),'g:p':(-0.9,0.9),'o:p':(-0.9,0.9),'o:l':(0.9,2.0),'p:l':(0.9,2.0),'D:g':(0.6,1.6),'D:o':(0.6,1.6),'D:p':(0.6,1.6),'D:l':(2.4,3.6)}
held=0
for pr in pairs:
    x,y=pr.split(':')
    d=[(rate[y,p]-rate[x,p])/rate[x,p]*100 for p in passes]
    m=statistics.mean(d); sd=statistics.stdev(d); h=T*sd/2
    lo,hi=m-h,m+h
    if pr in two:
        v='stable' if lo>-0.85 and hi<0.85 else 'loss' if hi<-0.85 else 'gain' if lo>0.85 else 'open'
    else:
        v='loss' if hi<-0.85 else 'no loss of the nightly size' if lo>-0.85 else 'open'
    s='shows a loss' if hi<0 else 'shows a gain' if lo>0 else 'contains 0'
    A=an['pairs'][x+'_'+y]
    ok = abs(A['mean']-m)<1e-6 and abs(A['lo']-lo)<1e-3 and abs(A['hi']-hi)<1e-3 and A['verdict']==v and A['sign']==s
    if pr=='C:l': h_=(lo>-0.85 and hi<0.85 and v=='stable')
    elif pr in ('C:g','C:o','C:p'): h_=(pred[pr][0]<=m<=pred[pr][1] and hi<0 and v in('loss','open'))
    elif pr=='C:D': h_=(v=='loss' and pred[pr][0]<=m<=pred[pr][1])
    else: h_=pred[pr][0]<=m<=pred[pr][1]
    held+=h_
    miss=''
    if not h_ and pr in pred:
        miss=' miss %.3f'%(pred[pr][0]-m if m<pred[pr][0] else m-pred[pr][1])
    print(f'{pr:4s} {m:+.2f} [{lo:+.2f} {hi:+.2f}] '+' '.join('%+.2f'%z for z in d)+f' | {v} | {s} | file-equal {ok} | held {h_}{miss}')
print('held',held,'of',len(pairs))
print('share of PR loss: o %.1f %% p %.1f %%'%( -1.4012/-2.8071*100, -1.0743/-2.8071*100))
mC=statistics.mean(rate['C',p] for p in passes)
for a in arms: print(a,'rounds',[[round(z,3) for z in rounds[a,p]] for p in passes])
# per engine pairs
for pr in ('C:o','C:p','C:l'):
    x,y=pr.split(':')
    for e in (0,1):
        d=[(eng[y,p][e]-eng[x,p][e])/eng[x,p][e]*100 for p in passes]
        print(pr,'engine',e,'%+.2f'%statistics.mean(d))
