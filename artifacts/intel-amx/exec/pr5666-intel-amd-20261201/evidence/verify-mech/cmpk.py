#!/usr/bin/env python3
"""Compare one function in two ELF files instruction by instruction, with code addresses and rip-relative operands masked.
Usage: cmpk.py <elfA> <startA-hex> <elfB> <startB-hex> <size-hex>"""
import re,subprocess,sys,hashlib
def lst(elf,start,size):
    out=subprocess.run(['objdump','-d','--no-show-raw-insn','-M','intel','--start-address=%d'%start,'--stop-address=%d'%(start+size),elf],capture_output=True,text=True).stdout
    res=[]
    for line in out.splitlines():
        m=re.match(r'\s*([0-9a-f]+):\s+(.*)',line)
        if not m: continue
        t=re.sub(r'\s+',' ',m.group(2).strip())
        t=re.sub(r'#.*$','',t).strip()
        t=re.sub(r'\[rip[+-]0x[0-9a-f]+\]','[rip+X]',t)
        if re.match(r'(j\w+|call) ',t): t=re.sub(r' [0-9a-f]+( <.*>)?$',' ADDR',t)
        res.append((int(m.group(1),16)-start,t))
    return res
a=lst(sys.argv[1],int(sys.argv[2],16),int(sys.argv[5],16)); b=lst(sys.argv[3],int(sys.argv[4],16),int(sys.argv[5],16))
same=sum(1 for x,y in zip(a,b) if x==y)
ha=hashlib.sha256('\n'.join(t for _,t in a).encode()).hexdigest()[:16]; hb=hashlib.sha256('\n'.join(t for _,t in b).encode()).hexdigest()[:16]
print('A %d instructions, B %d instructions, equal at the same offset: %d; hash A %s, hash B %s'%(len(a),len(b),same,ha,hb))
diff=[(x,y) for x,y in zip(a,b) if x!=y][:5]
for x,y in diff: print('  first differences:',x,y)
