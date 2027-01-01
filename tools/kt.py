import json,re,glob,collections
def load():
    D={}
    for f in glob.glob('/tmp/claude-tool-results/8064289f-c878-5734-9263-3f6d03556238/mcp-task-result-*.txt')+glob.glob('/home/user/sf/raw/kt/*.json'):
        r=open(f).read(); i=r.find('{')
        try: d=json.loads(r[i:r.rfind('}')+1])
        except Exception as e: print('bad',f,e); continue
        for x in d.get('data',[]):
            u=x['metadata'].get('sourceURL') or x['metadata'].get('url')
            if x.get('parsed'): D[re.sub(r'https?://[^/]+','',u)]=x['parsed']
    return D
MON='January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec'
DATE=re.compile(r'^((?:by |before |after |not before |c\. |about |early |late |mid-)?(?:(?:%s)(?: \d{1,2},)? )?\d{4}s?(?:[–-]\d{2,4})?)\s+(.*)$'%MON,re.S)
BORE=re.compile(r'Splendid Survivors|Architectural Inventory|[Pp]hotographed|liquor license|rated buildings|Type-\d|sign permit|condominium map|final map|tentative map|storefront system|signage|closed session|continued|parking (?:lot|garage) (?:permit|operator)|Discretionary|Film Locations|architectural inventory|was on the City Planning|Landmark No|unreinforced masonry|SFMTA|encroachment',re.I)
def events(p):
    out=[]
    for t in p['t']:
        m=DATE.match(re.sub(r'^By (\d{4}) ',r'by \1 ',re.sub(r'^circa ','c. ',t.strip())))
        if not m: continue
        d,x=m[1],m[2]
        if re.match(r'(?:\S+ )?(?:\w+ )*Permit [\dA-Z]',x[:40]) or 'Permit 'in x[:30]: continue
        out.append((d,x))
    return out
