import json, sys
p='/home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/0b1efc8d-4b5f-49cb-ac06-39a7c9f817cc.jsonl'
lo,hi=sys.argv[1],sys.argv[2]
maxlen=int(sys.argv[3]) if len(sys.argv)>3 else 3000
for line in open(p):
    try: o=json.loads(line)
    except Exception: continue
    ts=o.get('timestamp','')
    if not (lo<=ts<=hi): continue
    m=o.get('message',{})
    c=m.get('content')
    if isinstance(c,str):
        print('=====',ts,o.get('type'),'TEXT');print(c[:maxlen]);continue
    if isinstance(c,list):
        for b in c:
            t=b.get('type')
            if t=='text': print('=====',ts,o.get('type'),'text');print(b.get('text','')[:maxlen])
            elif t=='tool_use': print('=====',ts,o.get('type'),'tool_use',b.get('name'));print(json.dumps(b.get('input',{}))[:maxlen])
            elif t=='tool_result':
                cc=b.get('content')
                if isinstance(cc,list): cc=' '.join(x.get('text','') for x in cc if isinstance(x,dict))
                print('=====',ts,o.get('type'),'tool_result');print(str(cc)[:maxlen])
