import gzip, re, sys, collections
R='/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07/l2/logs/'
# attention function of Muse Glimmer, tp4 copy: start address and size in the build
K={'o':(0x1935440,10119),'l':(0x19353c0,10119)}
for arm,p in (('o',9601),('l',9602)):
    a,size=K[arm]
    for e in ('0-2','1-2'):
        c=collections.Counter(); n=0
        for line in gzip.open(R+'G__%s__p%d.%s.sp.gz'%(arm,p,e),'rt'):
            m=re.search(r'rinzler\+0x([0-9a-f]+)\).*SP:0x([0-9a-f]+)',line)
            if not m: continue
            ip=int(m.group(1),16)+0x1000; sp=int(m.group(2),16)
            if a<=ip<a+size:
                n+=1; c[sp%4096]+=1
        top=c.most_common(4)
        print(arm,p,e,'samples inside the function',n,'offsets',top,'other',n-top[0][1], 'share %.3f'%(100*top[0][1]/n))
