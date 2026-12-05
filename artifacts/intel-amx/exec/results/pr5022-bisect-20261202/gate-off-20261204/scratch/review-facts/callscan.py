import sys, re, subprocess, numpy as np, bisect
path=sys.argv[1]; target=int(sys.argv[2],16)
sec=subprocess.run(['readelf','-SW',path],capture_output=True,text=True).stdout
for l in sec.splitlines():
    m=re.match(r'\s*\[\s*(\d+)\]\s+(\S+)\s+(\S+)\s+([0-9a-f]{16})\s+([0-9a-f]+)\s+([0-9a-f]+)',l)
    if m and m.group(2)=='.text': base,off,size=int(m.group(4),16),int(m.group(5),16),int(m.group(6),16)
sym=subprocess.run(['readelf','-sW',path],capture_output=True,text=True).stdout
allf=[]
for l in sym.splitlines():
    p=l.split()
    if len(p)>=8 and p[3]=='FUNC' and p[6]!='UND':
        allf.append((int(p[1],16), int(p[2],0) , p[7]))
allf=sorted(set(allf)); starts=[f[0] for f in allf]
def holder(addr):
    i=bisect.bisect_right(starts,addr)-1
    return allf[i][2] if i>=0 and allf[i][0]<=addr<allf[i][0]+max(allf[i][1],1) else '?'
f=open(path,'rb'); f.seek(off); buf=np.frombuffer(f.read(size),dtype=np.uint8)
n=len(buf)-4; b=buf.astype(np.int64)
rel=(b[0:n]|(b[1:n+1]<<8)|(b[2:n+2]<<16)|(b[3:n+3]<<24)); rel=np.where(rel>=2**31,rel-2**32,rel)
tgt=base+np.arange(n,dtype=np.int64)+4+rel
hit=np.nonzero(tgt==target)[0]
import subprocess as sp
for p in hit:
    kind='call' if buf[p-1]==0xE8 else 'jmp' if buf[p-1]==0xE9 else 'other'
    h=holder(base+int(p))
    model='Muse_Glimmer' if 'Muse_Glimmer' in h else 'llm' if '3llmI' in h else '-'
    what='apply_page_range' if '16apply_page_rangeI' in h else ('ctor C1/C2' if re.search(r'C[12]E',h) else 'other')
    dem=h[:38]
    print(kind,hex(base+int(p)-1),model,what,dem, 'len',len(h))
