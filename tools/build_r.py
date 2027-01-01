import sys,io,contextlib; sys.path.insert(0,'/home/user/sf/tools')
with contextlib.redirect_stdout(io.StringIO()): from build_b import *
import nom,datetime
REC=collections.defaultdict(dict)
A=[]  # address index over real buildings' lots
have={r[12] for r in rows if r[12]}
S2={'STREET':'ST','AVENUE':'AVE','AV':'AVE','PLACE':'PL','ALLEY':'ALY','COURT':'CT','LANE':'LN'}
def st_key(s): s=re.sub(r"[.'’]",'',s.upper()); s=re.sub(r'\b0+(\d+(ST|ND|RD|TH))',r'\1',s); W=s.split(); W=[w for w in W if w not in('ST','STREET','AVE','AV','AVENUE','PL','PLACE','ALY','ALLEY','CT','COURT','LN','LANE','WAY','PLZ','SQ','BLVD')]; return ' '.join(W)
IX=collections.defaultdict(list)
for p in P:
    m=p['mapblklot']
    if m in have and p.get('from_address_num'): IX[st_key(p['street_name'])].append((int(p['from_address_num']),int(p.get('to_address_num') or p['from_address_num']),m))
def find(n,s,tol=0):
    L=IX.get(st_key(s),[]); b=None
    for a,z,m in L:
        if a<=n<=z and (n-a)%2==0:
            if b is None or z-a<b[0]: b=(z-a,m)
    if b: return b[1]
    if tol:
        L=[(min(abs(a-n),abs(z-n)),m) for a,z,m in L if (a-n)%2==0]; L.sort()
        if L and L[0][0]<=tol: return L[0][1]
def ad(s): m=re.match(r'(\d+)[\d\-–/&, ]* (.+)',s); return (int(m[1]),m[2]) if m else (0,'')
unmatched=0;cnt=collections.Counter()
LG=json.load(open('parcels.json'))
def par_of(blk): 
    if blk in par: return par[blk]['mapblklot']
for e in nom.ut():
    m=next((par_of(a) for a in e['ap'] if par_of(a) in have),None) or find(*ad(e['ad']),tol=2)
    if not m: unmatched+=1; continue
    r=dict(e['r']); r['k']='ut'; r['d']=1 if e['c'] else 0
    if r and ('nr' not in REC[m] or len(r)>len(REC[m]['nr'])): REC[m]['nr']=r
    cnt['ut']+=1
for e in nom.lnh():
    m=find(*ad(e['ad']),tol=2)
    if not m: unmatched+=1; continue
    r=dict(e['r']); r['k']='nr'; r['d']=1
    if 'nr' not in REC[m]: REC[m]['nr']=r; cnt['lnh']+=1
for r in REC.values():
    n=r.get('nr')
    if n and 'fl' in n: n['fl']=re.sub(r'^([\d½\-]+)B stor(y|ies)',lambda q:q[1]+' stor'+('y' if q[1]=='1' else 'ies')+' and basement',n['fl'])
    if n and n.get('d')==0: pass
print('noms',cnt,'unmatched',unmatched)
# planning department
def nm(s): 
    s=(s or '').strip()
    if s.isupper() or s.islower(): s=' '.join(w if re.match(r'^(&|[IVX]+|[A-Z]\.?([A-Z]\.?)+|\d+)$',w) and len(w)<4 and w not in('THE','AND','OF','FOR','ST') else w.capitalize() for w in s.split())
    s=re.sub(r"\b(And|Of|The|For|De|To)\b",lambda q:q[0].lower(),s); s=s[:1].upper()+s[1:]; return re.sub(r'\s+',' ',s).replace("'","’")
ART={'I':'Category I, a significant building','II':'Category II, a significant building','III':'Category III, a contributory building','IV':'Category IV, a contributory building'}
CEQ={'A':'Listed as a historic resource','B':'Not yet surveyed','C':'Studied and found not historic'}
def clean(s): return re.sub(r'\s+',' ',(s or '')).strip()
for p in json.load(open('pres.json')):
    m=p.get('landuse_mapblklot') or p.get('FC_mapblklot'); m=par_of(m) or m
    if m not in have: continue
    r=REC[m]; b=nm(p.get('FC_buildingname'))
    if b and b.lower() not in('none','n/a','unknown') : r['hn']=b
    if p.get('FC_ceqacode'): r['cq']=p['FC_ceqacode']
    if p.get('A11_article11') in ART or p.get('A11_name'):
        if p.get('A11_name'): r['hn']=nm(p['A11_name'])
        if p.get('A11_article11') in ART: r['a11']=p['A11_article11']
    if p.get('A10_landmarkno') and clean(p.get('A10_name')):
        d=clean(p.get('A10_description')); d='' if 'Coming Soon' in d else d
        r['lm']=[str(p['A10_landmarkno']),clean(p['A10_name']),clean(str(p.get('A10_yeardes') or '')),clean(p.get('A10_archbuild')).replace('N/A',''),clean(p.get('A10_style')).replace('N/A',''),d,clean(str(p.get('A10_yearbuilt') or ''))]
    if p.get('NR_propname') and p.get('NR_status_')=='Listed' and p.get('NR_requesttype') in('Single','Single '):
        t=p.get('NR_listeddate'); y=datetime.datetime.fromtimestamp(t/1000,datetime.UTC).year if t else ''
        r['nl']=[clean(p['NR_propname']),str(y),clean(p.get('NR_archtsblders'))]
    if p.get('zoning_districtname'): r['z']=re.sub(r'\s+',' ',p['zoning_districtname']).capitalize()
print('landmarks',sum('lm' in r for r in REC.values()),'names',sum('hn' in r for r in REC.values()),'a11',sum('a11' in r for r in REC.values()),'nr listed',sum('nl' in r for r in REC.values()))
# historic districts, by location
DS=[]
for f,kd in(('nrd','n'),('a10d','a'),('a11d','c')):
    for d in json.load(open(f+'.json')):
        if re.search('Discont|Port of|Cable Car|Cultural Landscape|Old Ohio',d['name_1']): continue
        g=unary_union([Polygon(xy(r)).buffer(0) for r in d['g']['rings']]); DS.append((d['name_1'].strip(),kd,g))
DN=[]; 
for r,g in zip(rows,ex):
    if not r[12]: continue
    c=g.representative_point(); L=[]
    for n,k,q in DS:
        if q.contains(c):
            if n not in DN: DN.append(n)
            if DN.index(n) not in L: L.append(DN.index(n))
    if L: REC[r[12]]['ds']=L
# survey ratings
SV=collections.defaultdict(list)
for s in json.load(open('surveys.json')):
    m=par_of(s['APN']) or s['APN']
    if m not in have: continue
    n=s['SurveyName']; rt=clean(s.get('Rating')); de=clean(s.get('R_CodeDesc'))
    if n.startswith('Foundation') and rt: SV[m].append(('Heritage',rt+(', '+de.lower() if de else '')))
    elif n.startswith('Here Today'): SV[m].append(('Here Today','in the 1968 Junior League survey'))
    elif n.startswith('DCP 1976') and rt and rt not in '0': SV[m].append(('1976 survey',rt+' of 5' if rt.isdigit() else rt))
    elif rt and n not in('NATIONAL REGISTER','CALIFORNIA REGISTER','APARTMENT HOTEL DISTRICT','Upper Tenderloin') and de: SV[m].append((n.title() if n.isupper() else n,de[:120]))
for m,v in SV.items(): REC[m]['sv']=[list(x) for x in dict(v).items()][:4]
# permits
PM=collections.defaultdict(dict); NP=collections.Counter()
for p in json.load(open('permits.json')):
    m=par_of(p['block']+p['lot'])
    if m not in have: 
        m=find(num(p.get('street_number')),p.get('street_name') or '') if p.get('status')!='x' else None
        if not m or m[:4]!=p['block']: continue
    NP[m]+=1; c=max(num(p.get('revised_cost')),num(p.get('estimated_cost'))); d=(p.get('issued_date') or p.get('filed_date') or '')[:7]
    if p.get('status') not in('complete','issued','filed','approved','reinstated','plancheck','triage') or not d: continue
    if p['status'] in('filed','plancheck','triage','approved') and d<'2023': continue
    t=clean(p.get('description')); 
    if len(t)<8 or re.match(r'(street space|to final|renew|final insp|extend|revision to app)',t,re.I) and c<1e6: continue
    PM[m][p['permit_number']]=(d,'complete' if p['status']=='complete' else 'filed' if p['status'] in('filed','plancheck','triage','approved') else 'issued',c,t,'new construction' in (p.get('permit_type_definition')or''))
def sent(t):
    t=re.sub(r'\b(ref|per|pa#|app#|bpa).{0,3}#? ?\d{6,}[\-s]*','',t,flags=re.I); t=re.sub(r'\*+','',t); t=re.sub(r'\s+',' ',t).strip(' .;-')
    if t.isupper(): t=t.lower()
    for a_,b_ in ((r"\(e\)","existing"),(r"\(n\)","new"),(r"\bw/ ?","with "),(r"\bbldg\b","building"),(r"\bdwelling units?\b","homes"),(r"\b1/f\b","first floor"),(r"\bti\b|t\.i\.","tenant improvements"),(r"\b1st flr?\b","first floor"),(r"\bflr\b","floor")): t=re.sub(a_,b_,t,flags=re.I)
    return (t[:1].upper()+t[1:])[:170].rstrip(' ,;')+('…' if len(t)>170 else '')
for m,v in PM.items():
    V=list(v.values()); rec=sorted([x for x in V if x[0]>='2021' and x[2]>=30000],key=lambda x:-x[2])[:5]; bigp=sorted([x for x in V if x[2]>=60000],key=lambda x:-x[2])[:4]; nw=[x for x in V if x[4]][:2]
    fu=[x for x in V if x[1]!='complete' and x[4] and x[0]>='2022']
    L=[];seen=set()
    for x in sorted(set(rec+bigp+nw+fu),key=lambda x:x[0],reverse=True):
        k=re.sub(r'\W','',x[3])[:40]
        if k in seen: continue
        seen.add(k); L.append([x[0],x[1],int(x[2]),sent(x[3])])
    if L: REC[m]['pm']=L[:8]
    REC[m]['np']=NP[m]
# businesses
CORP=re.compile(r'\b(inc|llc|l\.l\.c|corp|co|company|ltd|lp|llp|pc|p\.c|group|partners|trust|association|assoc|foundation|church|bank|club|center|society|university|hotel|restaurant|cafe|market|school|city|county|services|studio|gallery|bar|grill|pizza|salon|shop|store|laundry|cleaners|tea|bakery|kitchen|jewel\w*|house|liquor|deli|massage|spa|nails|barber|temple|clinic|pharmacy|theat\w+|print\w*|design\w*|media|labs?|ventures|capital)\b',re.I)
NA={'7225':'Restaurant or café','7224':'Bar','4451':'Grocery','4453':'Liquor store','8121':'Salon or spa','8123':'Laundry','7211':'Hotel','5411':'Law office','5413':'Architecture or engineering','4483':'Jeweler','6212':'Dentist','6211':'Doctors','5221':'Bank','4461':'Pharmacy','6111':'School','8131':'Religious or community group','7139':'Fitness','4539':'Shop','8129':'Services','5615':'Travel agency','4481':'Clothing','4531':'Florist'}
TK=lambda s:set(re.findall(r"[a-z]{2,}",s.lower()))
BZ=collections.defaultdict(list); drop=collections.Counter()
for b in json.load(open('biz.json')):
    if b.get('administratively_closed') or (b.get('city')or'').lower() not in('san francisco','san+francisco','sf',''): continue
    a=(b.get('full_business_address') or '').replace('+',' '); n=clean((b.get('dba_name') or '').replace('+',' ')); o=(b.get('ownership_name') or '').replace('+',' ')
    q=re.match(r'(\d+)(?:-\d+)?[A-Z]? (.+?)(?:\s+(#.*|Apt.*|Ste.*|Suite.*|Unit.*|Fl\b.*|Floor.*|\d+(?:st|nd|rd|th) Fl.*|Rm.*|Bsmt.*|Lobby.*|Ph.*))?$',a,re.I)
    if not q or not n: continue
    m=find(int(q[1]),q[2],tol=4)
    if not m: drop['noaddr']+=1; continue
    NB=REC[m]; NB['rc']=NB.get('rc',0)+1
    lic=b.get('lic_code_descriptions_list') or ''; food=bool(re.search('RESTAURANT|BAR|MKTS|BAKER|CAFE|HOTEL|LAUNDR|SALON|THEAT|ASSEMBLY',lic))
    unit=(q[3] or ''); tn,to=TK(n),TK(o)
    person=not CORP.search(o) and 2<=len(o.split())<=4
    if person and len(tn&to)>=1 and not food: drop['person']+=1; continue
    if person and not food and not CORP.search(n): drop['person?']+=1; continue
    if not CORP.search(n) and re.fullmatch(r"[A-Z][a-z]+( [A-Z]\.?)? [A-Z][a-z]+( (MD|DDS|LMFT|MFT|PhD|LCSW|Esq))?",n) and not food: drop['name']+=1; continue
    if re.match(r'apt|unit',unit,re.I): drop['apt']+=1; continue
    nc=b.get('self_reported_naics_code') or ''
    if nc.startswith(('485','5311','5313','4921','4922','531')) or re.search(r'airbnb|rental prop|\bparking\b|vending',n,re.I): drop['rent']+=1; continue
    inside=bool(unit) and not re.match(r'(#|ste\.?|suite) ?(a|b|c|1|100|g)$',unit,re.I)
    kind='Hotel' if 'HOTEL' in lic else 'Restaurant' if 'RESTAURANT' in lic else 'Bar' if 'BARS' in lic else 'Market' if 'MKTS' in lic else next((v for k,v in NA.items() if nc.startswith(k)),'')
    n2=re.sub(r",? ?(Inc|LLC|L\.L\.C|Corp|Corporation|Ltd|LP|LLP|Llc|Pc|P\.C)\.?$",'',n,flags=re.I).strip(' ,').replace("'",'’'); n2=re.sub(r'\b(Llc|Llp|Lp)\b',lambda x:x[0].upper(),n2)
    if len(n2)<3: continue
    BZ[m].append((0 if inside else 1,1 if food else 0,1 if kind else 0,b.get('location_start_date','9')[:4],n2[:46],kind,o))
for m,L in BZ.items():
    seen=set();S=[];I=[]
    for x in sorted(L,key=lambda x:(-x[1],-x[2],x[3])):
        k=re.sub(r'\W','',x[4].lower())[:14]
        if k in seen: continue
        seen.add(k); y=int(x[3]) if x[3].isdigit() else 0
        t=x[4]+(', '+x[5].lower() if x[5] and x[5].split()[0].lower() not in x[4].lower() else '')+(f', since {y}' if 1900<y<=2005 else '')
        (S if x[0] else I).append(t)
    REC[m]['t']=[S[:7],I[:14]]
print('biz drop',drop,'with tenants',sum(1 for r in REC.values() if r.get('t') and any(r['t'])))
# films shot at a building
FX=collections.defaultdict(dict)
for f in json.load(open('film.json')):
    l=f.get('locations') or ''; q=re.search(r'\b(\d{1,4})(?:-\d+)? ([A-Z][\w\'’]+(?: [A-Z][\w]+)?) (?:St|Ave|Street|Avenue|Pl|Alley|Way|Blvd)\b',l)
    m=find(int(q[1]),q[2]) if q else None
    if not m and f.get('point'):
        x,y=xy([f['point']['coordinates']])[0]; T_=[w for w in re.findall(r'[A-Z][a-z]{4,}',l) if w not in('Street','Avenue','Hotel','Building','Francisco','between','Square','Plaza','Tower','Center')]
        for i,g in enumerate(ex):
            if g.distance(Point(x,y))<60 and rows[i][12]:
                nms=((REC[rows[i][12]].get('hn') or '')+' '+rows[i][1]+' '+(REC[rows[i][12]].get('lm') or ['',''])[1]).lower()
                if any(w.lower() in nms.split() for w in T_): m=rows[i][12]; break
    if m: FX[m].setdefault(f['title'],[f['title'],f.get('release_year') or '',clean(f.get('fun_facts'))[:200]])
for m,v in FX.items(): REC[m]['fx']=sorted(v.values(),key=lambda x:x[1])[:8]
print('films',len(FX))
# class of building, zoning
for m in have:
    a=assess(m)
    if a and a['cl']: REC[m]['cl']=a['cl']
json.dump({'rec':REC,'ds':DN,'rows':rows},open('rec.json','w'),ensure_ascii=False)
print(len(REC),'records', len(json.dumps(REC,ensure_ascii=False))/1e6,'MB'); print(DN)
c=collections.Counter()
for m in have:
    r=REC[m]
    for k in r: c[k]+=1
print(c)
for m in('0279057','0279005','0337006','0194004'): print(m,json.dumps(REC.get(m),ensure_ascii=False)[:1500])
