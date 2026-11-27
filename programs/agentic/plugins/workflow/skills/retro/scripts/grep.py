import json,sys,re
p=sys.argv[1]; pat=re.compile(sys.argv[2],re.I); lim=int(sys.argv[3]) if len(sys.argv)>3 else 300
maxhits=int(sys.argv[4]) if len(sys.argv)>4 else 40
h=0
for line in open(p):
    d=json.loads(line); t=d.get('type')
    if t not in('user','assistant'): continue
    ts=(d.get('timestamp') or '')[:16]
    c=d['message'].get('content')
    blocks=[{'type':'text','text':c}] if isinstance(c,str) else c
    for b in blocks:
        bt=b.get('type'); s=''
        if bt=='text': s=b['text']
        elif bt=='tool_use': s=json.dumps(b.get('input'))
        elif bt=='tool_result':
            cc=b.get('content'); s=cc if isinstance(cc,str) else ' '.join(x.get('text','') for x in (cc or []) if isinstance(x,dict))
        elif bt=='thinking': s=b.get('thinking','')
        m=pat.search(s or '')
        if m:
            a=max(0,m.start()-lim//2)
            print(f"[{ts} {t}/{bt}] ...{s[a:a+lim]}...".replace('\n',' ')); h+=1
            if h>=maxhits: sys.exit()
