import json,sys
p=sys.argv[1]; start=sys.argv[2]; end=sys.argv[3]; lim=int(sys.argv[4])
for line in open(p):
    d=json.loads(line)
    if d.get('type')!='assistant': continue
    ts=d.get('timestamp') or ''
    if not(start<=ts<end): continue
    for b in d['message'].get('content',[]):
        if b.get('type')=='text' and len(b['text'])>200:
            print(f"#### {ts[:16]}\n{b['text'][:lim]}\n")
