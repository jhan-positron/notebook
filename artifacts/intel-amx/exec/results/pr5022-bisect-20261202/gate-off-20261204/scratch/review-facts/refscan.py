import sys, re, subprocess, numpy as np, bisect
path=sys.argv[1]
sec=subprocess.run(['readelf','-SW',path],capture_output=True,text=True).stdout
secs=[]
for l in sec.splitlines():
    m=re.match(r'\s*\[\s*(\d+)\]\s+(\S+)\s+(\S+)\s+([0-9a-f]{16})\s+([0-9a-f]+)\s+([0-9a-f]+)\s+\S+\s+(\S*)',l)
    if m: secs.append((m.group(2),m.group(3),int(m.group(4),16),int(m.group(5),16),int(m.group(6),16),m.group(7)))
text=[s for s in secs if s[0]=='.text'][0]
sym=subprocess.run(['readelf','-sW',path],capture_output=True,text=True).stdout
funcs=[]; allf=[]
for l in sym.splitlines():
    p=l.split()
    if len(p)>=8 and p[3]=='FUNC' and p[6]!='UND':
        a=int(p[1],16); n=int(p[2]) if not p[2].startswith('0x') else int(p[2],16)
        allf.append((a,n,p[7]))
        if 'amx_attn_h128g4' in p[7] and re.search(r'(pack_q_group_128x4|qk_rowmajor_128x4|weights_times_v_128x4)',p[7]) and not p[7].startswith('_ZZ'):
            funcs.append((a,n,p[7]))
funcs=sorted(set(funcs)); allf=sorted(set(allf)); starts=[f[0] for f in allf]
def holder(addr):
    i=bisect.bisect_right(starts,addr)-1
    if i>=0 and allf[i][0]<=addr<allf[i][0]+max(allf[i][1],1): return allf[i][2]
    return '?'
f=open(path,'rb'); f.seek(text[3]); buf=np.frombuffer(f.read(text[4]),dtype=np.uint8)
base=text[2]
n=len(buf)-4
b=buf.astype(np.int64)
rel=(b[0:n]|(b[1:n+1]<<8)|(b[2:n+2]<<16)|(b[3:n+3]<<24))
rel=np.where(rel>=2**31,rel-2**32,rel)
pos=np.arange(n,dtype=np.int64)
tgt=base+pos+4+rel   # address that a rel32 at byte pos points to
print('text',hex(base),text[4],'kernel functions',len(funcs))
for a,size,name in funcs:
    heads=re.search(r'ILm(\d+)E',name); 
    short=re.search(r'\d+(pack_q_group_128x4|qk_rowmajor_128x4|weights_times_v_128x4)',name).group(1)+('<%s>'%heads.group(1) if heads else '')
    hit=np.nonzero(tgt==a)[0]
    calls=[int(p) for p in hit if p>0 and buf[p-1]==0xE8]
    jumps=[int(p) for p in hit if p>0 and (buf[p-1]==0xE9 or (p>1 and buf[p-2]==0x0F and 0x80<=buf[p-1]<=0x8F))]
    other=[int(p) for p in hit if int(p) not in calls and int(p) not in jumps]
    inside=np.nonzero((tgt>a)&(tgt<a+size))[0]
    # rel32 hits to the inside of the function that come from outside the function
    ext=[int(p) for p in inside if not (a<=base+int(p)<a+size)]
    print(f'{short:28s} addr {a:#x} size {size} calls {len(calls)} jumps {len(jumps)} other rel32 to start {len(other)} | rel32 from outside into the body: {len(ext)}')
    for p in calls: 
        h=holder(base+p)
        print('      call from',hex(base+p-1), 'in', ('apply_page_range ' if '16apply_page_rangeI' in h else '')+('Muse_Glimmer' if 'Muse_Glimmer' in h or 'ingested_meta' in h else 'llm' if '3llmI' in h else '')+' '+h[:50])
# 8-byte address values in the file (little endian) and relocations with this addend
whole=np.fromfile(path,dtype=np.uint8)
for a,size,name in funcs:
    pat=np.frombuffer(a.to_bytes(8,'little'),dtype=np.uint8)
    idx=np.nonzero(whole[:-8]==pat[0])[0]
    for k in range(1,8): idx=idx[whole[idx+k]==pat[k]]
    print('  8-byte value',hex(a),'found in file at',[hex(int(i)) for i in idx][:5], 'count',len(idx))
