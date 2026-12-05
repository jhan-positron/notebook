import re,sys
def norm(path, keep_rip):
    out=[]
    for line in open(path):
        m=re.match(r'^\s*([0-9a-f]+):\t(.*)$', line.rstrip('\n'))
        if not m: continue
        ins=m.group(2)
        # jump/call targets: keep the symbol+offset, drop the absolute address
        ins=re.sub(r'\b[0-9a-f]{6,}\s+<([^>]*)>', r'<\1>', ins)
        # rip-relative: drop the comment with absolute address; mask displacement unless keep_rip
        ins=re.sub(r'\s+#\s+[0-9a-f]+\s+<[^>]*>\s*$', '', ins)
        ins=re.sub(r"\s+#.*$", "", ins)
        if not keep_rip: ins=re.sub(r'\[rip[+-]0x[0-9a-f]+\]', '[rip+X]', ins)
        ins=re.sub(r'\s+',' ',ins).strip()
        out.append(ins)
    return out
a,b=sys.argv[1],sys.argv[2]
for keep in (False,True):
    x,y=norm(a,keep),norm(b,keep)
    d=sum(1 for p,q in zip(x,y) if p!=q)
    print('rip displacement %s: %d and %d instructions, %d differ'%('kept' if keep else 'masked',len(x),len(y),d))
    if not keep:
        for p,q in list((p,q) for p,q in zip(x,y) if p!=q)[:5]: print('   ',p[:150],'|||',q[:150])
