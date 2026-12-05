import json, sys
p='/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/0b1efc8d-4b5f-49cb-ac06-39a7c9f817cc.jsonl'
pats=sys.argv[1:]
def texts(o):
    m=o.get('message',{})
    c=m.get('content')
    out=[]
    if isinstance(c,str): out.append(('text',c))
    elif isinstance(c,list):
        for b in c:
            t=b.get('type')
            if t=='text': out.append(('text',b.get('text','')))
            elif t=='tool_use': out.append(('tool_use',json.dumps(b.get('input',{}))))
            elif t=='tool_result':
                cc=b.get('content')
                if isinstance(cc,list): cc=' '.join(x.get('text','') for x in cc if isinstance(x,dict))
                out.append(('tool_result',str(cc)))
    return out
for line in open(p):
    try: o=json.loads(line)
    except Exception: continue
    ts=o.get('timestamp','')
    role=o.get('type','')
    for kind,t in texts(o):
        for pat in pats:
            i=t.find(pat)
            if i>=0:
                print(ts,role,kind,'|',pat,'|',t[max(0,i-200):i+500].replace('\n','\\n'))
                print()
