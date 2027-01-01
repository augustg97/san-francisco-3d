"""Second pass over the tenant lists: family trusts, sole practitioners and named contacts in permits come out. Rules only, no list of names here."""
import json,glob,os,re,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'; X=set(json.load(open(R+'raw/private_names.json'))) if os.path.exists(R+'raw/private_names.json') else set()
TR=re.compile(r"\b(family|living|revocable|marital|exemption|survivor'?s?|irrevocable)\b.*\btrust\b|\btrust$",re.I); KEEP=re.compile(r"bank|land trust|real estate|investment|public",re.I)
bad=lambda t:re.sub(r', since \d+$','',t) in X or (TR.search(re.sub(r",.*","",t)) and not KEEP.search(t))
if __name__=='__main__':
    out=[]
    for p in glob.glob(R+'site/data/r/*.json'):
        q=json.load(open(p)); m=0
        for r in q.values():
            if 't' in r:
                t=[[x for x in l if not bad(x)] for l in r['t']]; g=[x for l in r['t'] for x in l if bad(x)]; out+=g; m+=len(g); r['t']=t
                if r['t']==[[],[]]: r.pop('t')
            if 'ex' in r:
                g=[x for x in r['ex'] if bad(x[2])]; out+=[x[2] for x in g]; m+=len(g); r['ex']=[x for x in r['ex'] if not bad(x[2])]
                if not r['ex']: r.pop('ex')
            for x in r.get('pm',[]):
                s=re.sub(r"[ .&-]*(approved-)?contact:? [a-z .]+\(?\d{3}[-. )]+\d{3}[-. ]\d{4}.*$","",str(x[3]),flags=re.I) if len(x)>3 else ''
                if len(x)>3 and s!=x[3]: x[3]=s; m+=1
        if m: json.dump(q,open(p,'w'),separators=(',',':'),ensure_ascii=False)
    P=R+'site/data/search.json'; q=json.load(open(P)); n=0
    for v in q.values():
        for i in(0,1):
            if isinstance(v[i],list): e=[x for x in v[i] if not bad(x)]; n+=len(v[i])-len(e); v[i]=e
    if n: json.dump(q,open(P,'w'),separators=(',',':'),ensure_ascii=False)
    print(len(out),'tenants',n,'search'); print(sorted(set(out)))
