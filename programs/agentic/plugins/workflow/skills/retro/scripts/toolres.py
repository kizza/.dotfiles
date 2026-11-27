import json,sys,re
p=sys.argv[1]; start,end=sys.argv[2],sys.argv[3]; pat=re.compile(sys.argv[4]); lim=int(sys.argv[5])
uses={}
for line in open(p):
    d=json.loads(line); ts=d.get('timestamp') or ''
    if d.get('type')=='assistant':
        for b in d['message'].get('content',[]):
            if b.get('type')=='tool_use': uses[b['id']]=json.dumps(b.get('input'))
    if d.get('type')!='user' or not(start<=ts<end): continue
    c=d['message']['content']
    if isinstance(c,str): continue
    for b in c:
        if b.get('type')!='tool_result': continue
        u=uses.get(b.get('tool_use_id'),'')
        if not pat.search(u): continue
        cc=b.get('content'); s=cc if isinstance(cc,str) else '\n'.join(x.get('text','') for x in (cc or []) if isinstance(x,dict))
        print(f"==== {ts[:16]} CMD {u[:200]}\n{s[:lim]}\n")
