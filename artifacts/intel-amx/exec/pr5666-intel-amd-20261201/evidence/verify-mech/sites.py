#!/usr/bin/env python3
"""Check every call site of <target> inside one function listing: pushes directly before the call and the add rsp after it.
Usage: sites.py <listing> <func-start-hex> <func-end-hex> <target-hex>"""
import re,sys,collections
lst,fs,fe,tg=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16),sys.argv[4].lower()
ins=[]
for line in open(lst):
    m=re.match(r'\s*([0-9a-f]+):\s+(.*)',line)
    if m:
        a=int(m.group(1),16)
        if fs<=a<fe: ins.append((a,re.sub(r'\s+',' ',m.group(2).strip())))
res=collections.Counter()
rspw=collections.Counter()
for i,(a,t) in enumerate(ins):
    if re.match(r'call %s\b'%tg,t):
        n=0;j=i-1
        while ins[j][1].startswith('push '): n+=1;j-=1
        after=ins[i+1][1]
        res[(n,after if after.startswith(('add rsp','sub rsp')) else 'other:'+after.split(' ')[0])]+=1
for a,t in ins:
    if re.search(r'\brsp\b',t) and not re.search(r'\[.*rsp.*\]',t):
        rspw[re.sub(r'0x[0-9a-f]+','IMM',t) if t.startswith(('add rsp','sub rsp')) else t]+=1
    if t.startswith(('push','pop')): rspw[t.split(' ')[0]]+=1
print('instructions',len(ins)); print('call sites (pushes before, next instruction):',dict(res))
print('rsp-writing forms:',dict(rspw))
# every add/sub immediate value
vals=collections.Counter(t for a,t in ins if t.startswith(('add rsp','sub rsp','and rsp','lea rsp','mov rsp')))
print('exact rsp writes:',dict(vals))
