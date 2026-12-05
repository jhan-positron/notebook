import gzip, re, collections, glob, sys
LINE = re.compile(r"^\s*(?P<comm>.+?)\s+(?P<tid>\d+)\s+\[(?P<cpu>\d+)\]\s+(?P<addr>[0-9a-f]+)\s+(?P<src>[0-9a-f]+)\s+\|OP (?P<op>[^|]*)\|LVL (?P<lvl>[^|]*)\|SNP (?P<snp>[^|]*)\|TLB (?P<tlb>[^|]*)\|LCK (?P<lck>[^|]*)\|BLK\s+(?P<blk>\S+)\s+(?P<weight>\d+)\s+(?P<ip>[0-9a-f]+)\s+\((?P<dso>.*?)(?:\+0x(?P<off>[0-9a-f]+))?\)\s*$")
K = {"193f4b5","193f4cb","193f4d3","193f4db"}
RES="/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128"
for host,run in [("andoria-11","G__M__p6900"),("andoria-11","G__M__p6901"),("andoria-07","G__M__p6900"),("andoria-07","G__M__p6901")]:
    full=collections.Counter(); auth=collections.Counter(); tlbf=collections.Counter(); tlba=collections.Counter()
    for f in sorted(glob.glob("%s/%s/l2/logs/%s.*.mem.gz" % (RES,host,run))):
        for line in gzip.open(f,"rt",errors="replace"):
            if "rinzler+0x" not in line: continue
            if line.rsplit("+0x",1)[1].split(")")[0] not in K: continue
            p=line.split("|"); op=p[1][3:].strip(); lvl=p[2][4:].strip(); tlb=p[4][4:].strip()
            addr=int(p[0].split()[-2],16)
            if op!="LOAD" or addr==0: continue
            full[lvl]+=1; tlbf[tlb]+=1
            if LINE.match(line): auth[lvl]+=1; tlba[tlb]+=1
    nf=sum(full.values()); na=sum(auth.values())
    print("%s %s: full n=%d L1 hit %d -> miss L1 %.2f %% | author's pattern n=%d L1 hit %d -> miss L1 %.2f %%" % (host,run,nf,full["L1 hit"],100*(nf-full["L1 hit"])/nf,na,auth["L1 hit"],100*(na-auth["L1 hit"])/na))
    print("    full levels:", dict(full))
    print("    TLB L1 hit: full %.4f %% (%d of %d), author's pattern %.4f %% (%d of %d)" % (100*tlbf["L1 hit"]/nf, tlbf["L1 hit"], nf, 100*tlba["L1 hit"]/na, tlba["L1 hit"], na))
