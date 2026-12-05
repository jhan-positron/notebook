import re,sys
def load(p):
    out=[]
    for l in open(p):
        m=re.match(r'^\s+([0-9a-f]+):\s+(.*)$',l)
        if not m: continue
        ins=m.group(2).strip()
        raw=ins
        # mask: jump/call targets, rip-relative addresses
        ins=re.sub(r'\s+#.*$','',ins)
        ins2=re.sub(r'^(j[a-z]+|call)\s+[0-9a-f]+ <.*$',r'\1 T',ins)
        ins2=re.sub(r'-?0x[0-9a-f]+\(%rip\)','X(%rip)',ins2)
        out.append((ins2,raw))
    return out
a=load(sys.argv[1]); b=load(sys.argv[2])
print(len(a),len(b))
diff=[(i,x[1],y[1]) for i,(x,y) in enumerate(zip(a,b)) if x[0]!=y[0]]
print('differing (targets and rip-relative masked):',len(diff))
for d in diff[:8]: print(d)
# call targets by name
def calls(p):
    return [re.sub(r'\+0x[0-9a-f]+','',re.search(r'<(.*)>',l).group(1))[:90] for l in open(p) if re.search(r'\scall\s+[0-9a-f]+ <',l)]
ca,cb=calls(sys.argv[1]),calls(sys.argv[2])
print('calls',len(ca),len(cb),'differing call names:',sum(1 for x,y in zip(ca,cb) if x!=y))
for x,y in zip(ca,cb):
    if x!=y: print('  ',x,'|',y)
