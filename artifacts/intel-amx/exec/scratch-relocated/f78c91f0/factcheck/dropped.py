import gzip, re, collections, glob, sys
# the author's pattern, copied from exec/amd-fix-20261128/perf-mem-summary.py line 36
LINE = re.compile(r"^\s*(?P<comm>.+?)\s+(?P<tid>\d+)\s+\[(?P<cpu>\d+)\]\s+(?P<addr>[0-9a-f]+)\s+(?P<src>[0-9a-f]+)\s+\|OP (?P<op>[^|]*)\|LVL (?P<lvl>[^|]*)\|SNP (?P<snp>[^|]*)\|TLB (?P<tlb>[^|]*)\|LCK (?P<lck>[^|]*)\|BLK\s+(?P<blk>\S+)\s+(?P<weight>\d+)\s+(?P<ip>[0-9a-f]+)\s+\((?P<dso>.*?)(?:\+0x(?P<off>[0-9a-f]+))?\)\s*$")
OFF = {"M": {"193f4b5":"k","193f4cb":"k","193f4d3":"k","193f4db":"k","193f490":"q","193f49b":"q","193f4a6":"q","193f4bc":"q","193f50f":"s"},
       "S": {"193fa65":"k","193fa7b":"k","193fa83":"k","193fa8b":"k","193fa40":"q","193fa4b":"q","193fa56":"q","193fa6c":"q","193fabf":"s"}}
RES="/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128"
host, run, build = sys.argv[1:4]
n=collections.Counter(); lvl_drop=collections.Counter(); lvl_all=collections.Counter(); wrongmatch=0; alllines=0; nomatch_all=0; nomatch_lvl=collections.Counter()
for f in sorted(glob.glob("%s/%s/l2/logs/%s.*.mem.gz" % (RES,host,run))):
    for line in gzip.open(f,"rt",errors="replace"):
        alllines+=1
        m=LINE.match(line)
        if not m:
            nomatch_all+=1
            p=line.split("|")
            nomatch_lvl[p[2][4:].strip() if len(p)==7 else "other shape"]+=1
        if "rinzler+0x" not in line: continue
        kind=OFF[build].get(line.rsplit("+0x",1)[1].split(")")[0])
        if not kind: continue
        p=line.split("|"); lvl=p[2][4:].strip()
        lvl_all[(kind,lvl)]+=1
        if not m:
            n["dropped "+kind]+=1; lvl_drop[(kind,lvl, p[1][3:].strip(), p[4][4:].strip())]+=1
        else:
            n["matched "+kind]+=1
            # does the pattern read the right ip?
            if m.group("off") is None: wrongmatch+=1
print("== %s %s: %s | all lines %d, lines the pattern does not match %d %s" % (host,run,dict(n),alllines,nomatch_all,dict(nomatch_lvl)))
print("   dropped by (kind, cache level, op, tlb):", dict(lvl_drop))
print("   all samples of the 9 instructions with cache level 'Remote core, same node Any cache hit':", {k[0]:v for k,v in lvl_all.items() if k[1].startswith("Remote core")})
