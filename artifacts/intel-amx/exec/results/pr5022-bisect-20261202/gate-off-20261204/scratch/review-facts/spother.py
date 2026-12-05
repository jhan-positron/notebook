import gzip, re, collections
R='/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07/l2/logs/'
K={'o':(0x1935440,10119,3456),'l':(0x19353c0,10119,1408)}
FR=9408
tot=0; allo=0
for arm,p in (('o',9601),('l',9602)):
    a,size,main=K[arm]
    for e in ('0-2','1-2'):
        n=0; other=[]
        for line in gzip.open(R+'G__%s__p%d.%s.sp.gz'%(arm,p,e),'rt'):
            m=re.search(r'rinzler\+0x([0-9a-f]+)\).*SP:0x([0-9a-f]+)',line)
            if not m: continue
            ip=int(m.group(1),16)+0x1000; sp=int(m.group(2),16)
            if a<=ip<a+size:
                n+=1
                if sp%4096!=main: other.append((ip-a,(sp%4096-main-FR)%4096))
        tot+=n; allo+=len(other)
        print('G__%s__p%d engine %s: %d samples inside the attention function, %d at another offset (%.3f %% at the main offset %d): (byte in the function, stack pointer above the top of the frame) %s'%(arm,p,e,n,len(other),100*(n-len(other))/n,main,sorted(other)))
print('both runs:',allo,'of',tot)
