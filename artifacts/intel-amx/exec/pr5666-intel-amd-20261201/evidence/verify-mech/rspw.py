#!/usr/bin/env python3
"""List every instruction of one function that writes rsp. Usage: rspw.py <elf> <start-hex> <size-hex>"""
import re,subprocess,sys,collections
elf,start,size=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16)
out=subprocess.run(['objdump','-d','--no-show-raw-insn','-M','intel','--start-address=%d'%start,'--stop-address=%d'%(start+size),elf],capture_output=True,text=True).stdout
w=collections.Counter(); n=0
for line in out.splitlines():
    m=re.match(r'\s*([0-9a-f]+):\s+(.*)',line)
    if not m: continue
    n+=1; t=re.sub(r'\s+',' ',m.group(2).strip()); op=t.split(' ')[0]
    if op in('push','pop','leave','enter','pushf','popf'): w[op]+=1
    elif re.match(r'\w+ rsp,',t) and op not in ('cmp','test'): w[t]+=1
print('%s 0x%x: %d instructions; rsp writers: %s'%(elf.split('/')[-3]+'/'+elf.split('/')[-1],start,n,dict(w)))
