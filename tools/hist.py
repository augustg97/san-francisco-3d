# Building histories: writes sm (summary), hs (paragraphs), tl (dated events), ex (past businesses), so (sources) into data/r
# Run after pack.py and names_fix.py, once, on freshly written data (git checkout HEAD~1 -- site/data/r site/data/buildings.json before a rerun): it tidies tenant names in place. Sources: tools/hist/*.txt (hand written), raw/kt (Know This Place pages), raw/dpr.json, records.
import json,re,glob,collections,sys,hashlib
sys.path.insert(0,'/home/user/sf/tools'); from ktparse import *
RT='/home/user/sf/'; B=json.load(open(RT+'site/data/buildings.json')); R={};TF={}
for f in glob.glob(RT+'site/data/r/*.json'):
    d=json.load(open(f)); TF[f]=d
    for p in d: R[p]=d[p]
DS=(json.load(open(RT+'site/data/names.json')).get('ds') or [])
main={}
for r in B:
    if r[12] and (r[12] not in main or r[2]>main[r[12]][2]): main[r[12]]=r
KTP=load(); MT=json.load(open(RT+'raw/kt_match.json')); PG=collections.defaultdict(list); OFF=[]
READ=set(sum([l[1:].split() for f in glob.glob(RT+'tools/hist/[abce]_*.txt') for l in open(f) if l[0]=='@' and ' kt' in l],[]))
for u,v in MT.items():
    if u in KTP:
        # a page on the same street but numbered well outside this building belongs to a neighbor
        b=B[v[0]]; q=u.strip('/').split('/'); n=re.match(r'(\d+)',q[-1]); m=re.match(r'(\d+)(?:[–-](\d+))? (\S+)',b[11] or '')
        if b[12] not in READ and n and m and re.sub(r'\W','',q[-2]).startswith(re.sub(r'\W','',m[3].lower())[:6]) and not int(m[1])-12<=int(n[1])<=int(m[2] or m[1])+12: OFF.append((b[12],b[11],u)); continue
        PG[b[12]].append(u)
DPR=json.load(open(RT+'raw/dpr.json')); NEWY={'0350002':2022,'3747019':2014,'3719018':2000,'3733008':2019,'3789A001':2015,'3776094':2024}
STRIP=re.compile(r'\s*(?:Historic Structure Report:[^.]*(?:, vol)?\.?|[^.]*\bDEIR\b[^.]*(?:Dept)?\.?|The San Francisco Standard, “.*|SF Dept\.?)$')
hsh=lambda s,n:int(hashlib.md5(s.encode()).hexdigest(),16)%n
# ---------- hand-written entries
W={}
for f in sorted(glob.glob(RT+'tools/hist/[abce]_*.txt')):
    cur=None
    for l in open(f):
        l=l.rstrip('\n')
        if l.startswith('@'):
            t=l[1:].split(); ps=[x for x in t if re.match(r'^\d{4}[A-Z]?\d{3}[A-Z]?$',x)]; cur={'S':'','H':[],'k':[x for x in t if x not in ps],'p':ps[0]}
            for p in ps: W.setdefault(p,cur)
        elif l.startswith('S '): cur['S']=l[2:]
        elif l.startswith('H '): cur['H'].append(l[2:])
# ---------- helpers
NUMW=dict(zip('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(),range(1,21)))
def nw(n): return {v:k for k,v in NUMW.items()}.get(n,str(n))
def an(w): return ('an ' if re.match(r'(?i)(a|e|i|o|u(?!n[ei]|s)|8|11\b|18\b|80)',w) and not re.match(r'(?i)(one|eu|uni)',w) else 'a ')+w
cap=lambda s:s[:1].upper()+s[1:]
AB=[(r'\bWm\b\.?','William'),(r'\bGeo\b\.?','George'),(r'\bChas\b\.?','Charles'),(r'\bJas\b\.?','James'),(r'\bJno\b\.?','John'),(r'\bThos\b\.?','Thomas'),(r'\bEdw\b\.?','Edward'),(r'\bRobt\b\.?','Robert'),(r"\bFred'?k\b\.?",'Frederick'),(r'\bFredk\b\.?','Frederick'),(r'\bBldg\b\.?','Building'),(r'\bCorp\.','Corporation'),(r'\bInv\.','Investment'),(r'\bConst\.','Construction'),(r'\bCo\b\.?','Company'),(r'\bBros\b\.?','Brothers')]
def nm(s):
    s=s.strip(' ,;.')
    for a,b in AB: s=re.sub(a,b,s)
    s=re.sub(r'\b([A-Z])\.(?=[A-Z][a-zA-Z.’])',r'\1. ',s); s=re.sub(r'(?<![’\'&] )(?<![’\'])\b([A-HJ-Z]) (?=[A-Z][a-z]|[A-Z] [A-Z][a-z])',r'\1. ',s)
    return re.sub(r'\s+',' ',s).replace("'",'’')
US=[('storeys','stories'),('storeyed','story'),('storey','story'),('neighbourhood','neighborhood'),('colour','color'),('theatre was','theater was'),('grey ','gray '),('centre','center'),('neighbouring','neighboring'),('remodelling','remodeling'),('totalling','totaling'),('traded from','operated at'),('dwelling units','homes'),('storey','story'),('favourite','favorite'),('harbour','harbor'),('rumour','rumor'),('jewellery','jewelry'),('cheque','check'),('sceptic','skeptic'),('rebuilt here','rebuilt here'),('travelled','traveled'),('honour','honor'),('labour','labor'),('recognised','recognized'),('modernised','modernized'),('remodelled','remodeled'),('organisation','organization'),('storefront bays','storefront bays'),('kerb','curb'),('programme','program'),('lifts','elevators'),('licence','license'),('metres','meters'),('mould','mold'),('panelled','paneled'),('catalogue','catalog')]
def us(s):
    for a,b in US: s=re.sub(r'(?<![A-Za-z])'+a if a.islower() else a,b,s); s=s.replace(cap(a),cap(b))
    s=re.sub(r' — ([^—]+) — ',r', \1, ',s); s=re.sub(r' — ',', ',s); s=re.sub(r' - (?=[a-z])',', ',s); return s.replace("'",'’')
def clip(s,n=250):
    s=STRIP.sub('',STRIP.sub('',s)); s=re.sub(r'(?<=\.) [A-Z][^.]{0,40}(?: No| vol| Dept| p)\.$','',s); s=us(re.sub(r'\s*\((?:Motion|Resolution|Ordinance|Case|Final Map|Parcel|Record|Permit|Appeal|Site as)[^)]*\)','',s)); s=re.sub(r',? \d-\d(?=,| |\.$)','',s); s=re.sub(r'\b(approved|disapproved|proposed|refused|denied|granted|authorized),? *, (?=a |an |the |to |that )',r'\1 ',s); s=re.sub(r'\b(approved|disapproved|proposed|refused|denied), (?=a |an |the |to |that )',r'\1 ',s); s=re.sub(r'approved (?:a |the )?conditional[- ]use(?: authorization)?(?=,? (?:to|for) )','approved a request',s); s=re.sub(r'approved a certificate of appropriateness to','approved a request to',s); s=re.sub(r' Cross streets:[^.]*\.','',s); s=re.sub(r'(Site as recorded:[^.]*\.)','',s)
    if len(s)<=n: return s.strip()
    q=re.split(r'(?<=[a-z0-9)”"]{2}\.) (?=[A-Z“])',s); o=q[0]
    for t in q[1:]:
        if len(o)+len(t)<n: o+=' '+t
        else: break
    if len(o)>n+90:
        c=max(o.rfind(k,90,n) for k in ('; ',': ',' — ')); 
        if c<0: c=o.rfind(', ',120,n)
        if c<0: return ''
        o=o[:c].rstrip(' ,;:')+'.'
    return o.strip()
SDATE=re.compile(r'^((?:%s)) \d{1,2}, (\d{4})$'%MON); 
MA={'January':'Jan','February':'Feb','August':'Aug','September':'Sept','October':'Oct','November':'Nov','December':'Dec'}
def dshort(d):
    m=SDATE.match(d); d=f'{m[1]} {m[2]}' if m else d
    return re.sub(r'^[A-Z][a-z]+',lambda q:MA.get(q[0],q[0]),d.replace('-','–'))
def full(d): return re.sub(r'^(Jan|Feb|Aug|Sept|Oct|Nov|Dec)\b',lambda q:{v:k for k,v in MA.items()}[q[1]],d)
def src(s):
    if 'Modern Architecture' in s: return 'City modernism study'
    if 'Flats and' in s or 'Large Apartment' in s: return 'City apartment study'
    if 'Neighborhood Commercial Buildings' in s: return 'City storefront study'
    if 'Filipino Heritage' in s: return 'Filipino heritage study'
    if 'Donna Graves' in s: return 'City counterculture study'
    if 'Community Investment' in s: return 'Redevelopment Agency'
    if 'of City Planning' in s: return 'Environmental report'
    if 'Damon Scott' in s: return 'Friends of 1800 study'
    if s.strip()=='I' or 'Asian Art' in s: return 'Building study'
    if 'Can it survive' in s: return 'San Francisco Standard'
    if 'Dikas' in s: return 'South Park history study'
    if 'Kostura' in s: return 'Kostura building study'
    s=s.replace("McCord's Edwards Abstract from Records",'Edwards Abstract'); s=re.sub(r'\(?(Internet Archive|San Francisco Public Library).*','',s); m=re.match(r'((?:The )?San Francisco Call)[, (]*(.*)',s)
    if m: return 'San Francisco Call'
    if s.startswith('Edwards Abstract'): return 'Edwards Abstract'
    if 'LGBTQ History' in s: return 'City LGBTQ history study'
    if 'landmark designation' in s: return 'Landmark record'
    for a,b in (('Architecture, Planning','City architects study'),('National Register','National Register file'),('Draft National','North Beach survey'),('Organized Labor','Organized Labor'),('Legacy Business','Legacy Business Registry'),('East/West','East/West'),('Bay Area Reporter','Bay Area Reporter'),('Crocker-Langley','City directory'),("Polk's",'City directory'),('San Francisco neighborhood news','Neighborhood newspapers'),('San Francisco Bay Guardian','Bay Guardian'),('San Francisco Business','San Francisco Business'),('San Francisco News Letter','San Francisco News Letter'),('The Coast Review','The Coast Review'),('Building permit','Building permit'),('San Francisco City Planning Comm','Planning Commission'),('San Francisco Planning Comm','Planning Commission'),('San Francisco Historic Pres','Preservation Commission'),('San Francisco Landmarks','Landmarks board'),('Board of Superv','Board of Supervisors'),('San Francisco Board of Superv','Board of Supervisors'),('SF Treasurer','Business registry'),('Affordable','City housing data'),('Tall','City tall building list'),('NoeHill','NoeHill'),('Redevelopment','Redevelopment Agency'),('San Francisco Redev','Redevelopment Agency'),('Municipal Record','Municipal Record'),('Art Comm','Arts Commission')):
        if s.startswith(a): return b
    if re.search(r'^\d{4}\.\d+|Environmental|DEIR|EIR|Initial Study|Negative Declaration|Notice of',s): return 'Environmental report'
    if re.match(r'\d',s): return 'Building study'
    if 'Context Statement' in s: return cap(re.sub(r'(?:Citywide )?(?:Historic )?Context Statement.*','history study',re.sub(r'^.*?(?:Watson|Bogdan), ','',s)))[:44]
    if re.search(r'[Ss]urvey',s): return 'City survey'
    s=re.sub(r'[,(:].*','',s).strip(); s=s if len(s)<44 else s[:44].rsplit(' ',1)[0]; return re.sub(r' (?:of|the|and|of the|for|&)$','',re.sub(r' (?:of|the|and|for|&)$','',s))
DROP=re.compile(r"\bgraded [A-D]\b|^Or later|recommend designat|to designate |designating|\brated\b|appraisers|The building contract re\w+ for the building named|^(?:\S+ ){1,6}was at \d|Architectural Survey|Civic Art Collection|existing (?:one|two|three|four)-story|building with homes above|vacant (?:store|ground)|voted to recommend|designated a|designation|financial service \(|restaurant\)|occupied the premises|take-out food|Splendid Survivors|Architectural Inventory|architectural inventory|[Pp]hotographed|[Ll]iquor|rated buildings|was on the City Planning|Landmark No|final map|tentative map|storefront system|signage|sign program|parking (?:lot|operator)|iscretionary|filmed here|Board of Permit|granted the permit|overruled|upheld the|denial of|mustered|survey of|survey as|survey's|city’s survey|city's survey|Category (?:I|V)|limited live performance|place of entertainment|revenue bonds|air rights|unreinforced|antenna|closed session|storage tank|fuel-oil|Mello|CEQA|California Environmental|certified the|certification|contributor|rated the|extended hours|condominium project|historical property contract|Otis|loan of|\bEIR\b|environmental impact|performance period|conditions of approval|\bGFA\b|Shadow|tax assessment|gasoline|awning|flagpole|Site Permit|garage here|firearms|dance hall keeper|massage|cigarette|tobacco permit|A-frame|sidewalk table|police report|murder|shot |stabb|killed|suicide|raid(?:ed)? ",re.I)
CON=re.compile(r'building (?:contracts?|notice|permit) (?:was|were|for)|A permit was sought|issued (?:a|the) building permit|contracted (?:for|to)|A contract was recorded|contracts (?:for|were)|was accepted as completed|architects? (?:was|were) ',re.I)
ALT=re.compile(r'alter|addition|additional|repair|store ?front|partition|remodel|fixtures? |earlier building|sign\b|elevator|interior',re.I)
ERL=re.compile(r'earlier building|stood (?:here|on this|at this|on the)|then (?:here|on)|present building|since (?:replaced|demolished)|before the (?:fire|present|tower)|building is gone|on this site|demolish|was destroyed|cleared',re.I)
AR=[r"The architects? (?:was|were) (.+?)\.(?= |$)",r"(?:^|\. )(.{3,70}?) (?:was|were) named as (?:the )?architects?",r"to (.{3,50}?)['’]s?’? plans",r"to plans by (.+?)(?:\.|,| of| and built)",r"[Dd]esigned by (?:the )?(?:architects? |firm |firm of )*(.+?)(?:\.|,| of | in | with | as |;| for | built)",r"to (?:the )?designs? (?:of|by) (?:the )?(?:architects? |and engineers? |firm )*(.+?)(?:\.|,| of |;| built)",r"by the architects? (.+?)(?:\.|,| built)",r"gives (.+?) as architect"]
CT=[r"^(.{3,70}?) contracted (?:to put up|to build|for)",r"architects? and (.{3,70}?) as (?:the )?(?:contractors?|builders?|superint)",r"(?:^|\. )(.{3,60}?) (?:was|were) named as (?:the )?(?:contractors?|builders?)",r"^Built by (.+?)\.*$",r"gives (.+?) as builder",r"built by (.+?)\."]
OW=[r"The owner was (.+?)\.(?= |$)",r"(?:^|\. )(.{3,70}?) (?:was|were) (?:listed|named) as owners?",r"building, for (.+?), (?:at|to) ",r"[Bb]uilt for (.+?)(?:,| to |\.| in | and designed| at )"]
def clean_name(s,arch=0):
    s=nm(re.sub(r'^(?:the |The |architects? |firm )+','',s)); s=re.sub(r',? (?:\()?\d{4}\b.*','',s); s=re.sub(r'(?: and built.*| (?:and|&))$','',s); s=re.split(r'(?<=[a-z]{3})\. ',s)[0];  s=re.sub(r'^(?:prolific|noted|local|master) ','',s)
    if len(s)<4 or len(s)>60 or not re.match(r'[A-Z]',s) or re.search(r'\d|unspecified|[Uu]nknown|not named|\bbuilding contract|^A |^An |others| was | contract|Further|Engineering Dept',s): return ''
    if s in('Owner','Same','Day','Days','None','None Named'): return ''
    return s
def pick(P,x,f=clean_name):
    x=re.sub(r"\b([A-Z]|Mc|Jr|Sr|St|Wm|Geo|Chas|Jas|Co|Bros|Fredk|Theo|Edw|Thos|Robt|Jno|Inc|Corp|Bldg)\.(?= [A-Za-z&])",lambda m:m[1]+chr(1),x)
    for q in P:
        m=re.search(q,x)
        if m:
            s=f(m[1].replace(chr(1),'.'))
            if s: return s
    return ''
def money(x):
    m=re.search(r'(?:at|estimated at|cost of|costing|estimated to cost) \$([\d,]{4,})',x); return int(m[1].replace(',','')) if m else 0
def yint(v):
    m=re.search(r'(1[789]\d\d|20[012]\d)',str(v or '')); return int(m[1]) if m else 0
KIND={'Apartments':'apartment building','Retail':'store building','Office':'office building','Condominiums':'condominium building','Hotel':'hotel','House':'house','Other commercial':'commercial building','Industrial':'industrial building','Mixed use':'mixed-use building','Government':'public building','Parking garage':'parking garage'}
def ktype(x):
    x=x.lower()
    for k,v in (('apartment','apartment building'),('flats','building of flats'),('hotel','hotel'),('lodging','lodging house'),('rooming','rooming house'),('garage','garage'),('stable','stable'),('warehouse','warehouse'),('church','church'),('theat','theater'),('laundry','laundry'),('school','school'),('factory','factory'),('residence','house'),('dwelling','house'),('loft','loft building'),('stores and office','store and office building'),('store and office','store and office building'),('bank','bank'),('office','office building'),('store','store building')):
        if k in x: return v
    return ''
def mat(x):
    x=x.lower()
    for k,v in (('reinforced concrete','concrete'),('steel frame','steel-frame'),('steel-frame','steel-frame'),('class a','steel-frame'),('brick','brick'),('frame','wood-frame'),('concrete','concrete')):
        if k in x: return v
    return ''
def story(x):
    m=re.search(r'\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|\d{1,2})[- ]stor(?:e?y|ies)',x,re.I); return (NUMW.get(m[1].lower()) or int(m[1])) if m else 0
STY={'apartment building':'apartments','hotel':'hotel rooms','condominium building':'condominiums'}
out=collections.Counter(); OUT={}
def facts(p):
    b=main[p]; r=R.get(p,{}); n=r.get('nr') or {}; d=DPR.get(p) or {}; F=dict(arch='',con='',own='',cost=0,cd='',typ='',mat='',st=0,y=0,names=[],alts=[],tl=[],pre=[],news=[],pages=[],frame='',site='')
    y0=yint(n.get('y')) or yint(d.get('y')); ky=0; ev=[]
    for u in PG.get(p,[]):
        F['pages'].append(u); ev+=events(KTP[u])
    for dt,x,s,k in ev:
        if re.match(r'(?:Built|Completed|Assessor)',x) and not k: ky=max(ky,yr(dt)) if yr(dt)>1900 else ky
    y=y0 or ky or (b[4] if b[4] and b[4]!=1900 else 0)
    # new-building contracts
    cons=[(yr(dt),dt,x,s) for dt,x,s,k in ev if not k and CON.search(x) and not ALT.search(x.split('. ')[0]) and not ERL.search(x) and re.search(r'stor(?:e?y|ies)|build|flats|class [abc]',x,re.I)]
    if not y or (b[4]==1900 and not y0 and not ky):
        c=[q[0] for q in cons if 1906<=q[0]<=1931]; y=min(c) if c else y
    m=[re.search(r'[Aa] new \d+-story .*?built here from \d{4} to (?:\w+ )?(\d{4})(?:, designed by (.+?)(?:,|\.|$))?',x) for dt,x,s,k in ev if not k]; m=[q for q in m if q]
    F['new']=0
    pb=[int(q[1]) for q in (re.search(r'present building dates from (\d{4})',x) for dt,x,s,k in ev) if q]
    if pb and pb[0]>1985 and not m and not y0: y=pb[0]
    if m: y=int(m[-1][1]); F['new']=1; F['narch']=m[-1][2] or ''; F['st']=story(m[-1][0]); F['typ']='church' if 'church' in m[-1][0] else 'hotel' if 'hotel' in m[-1][0] else ''
    elif p in NEWY: y=NEWY[p]; F['new']=1
    elif b[4]>=1985 and y<1970 and not n and not r.get('lm') and not PG.get(p): y=b[4]; F['new']=1
    F['y']=y
    near=[q for q in cons if y and y-2<=q[0]<=y+1]; near.sort(key=lambda q:(not re.search(r'to put up|for (?:a|an) .{0,40}stor',q[2]),-money(q[2])))
    F['arch']=nm(str(n.get('a') or '')) if n.get('a') and not re.search(r'(?i)unknown|none',str(n.get('a'))) else clean_name(d.get('a2') or d.get('a') or '') if (d.get('a2') or d.get('a')) and not re.search(r'(?i)unknown|none|n/a',str(d.get('a2') or d.get('a'))) else ''
    if not F['arch'] and r.get('lm') and len(r['lm'])>3 and r['lm'][3] and not re.search(r'(?i)unknown|none',str(r['lm'][3])): F['arch']=nm(str(r['lm'][3]))
    if F['new']: F['arch']=clean_name(F.get('narch') or '')
    for q in near:
        x=q[2]; F['con']=F['con'] or pick(CT,x); F['own']=F['own'] or pick(OW,x); F['arch']=F['arch'] or pick(AR,x)
        if not F['cost'] and money(x)>=1000 and re.search(r'to put up|permit was sought for a|most of the work|all work|notice was listed|building permit for',x): F['cost']=money(x); F['cd']=q[1]
        F['typ']=F['typ'] or ktype(x.split('. ')[0]); F['mat']=F['mat'] or mat(x.split('. ')[0]); F['st']=F['st'] or story(x)
        if not F['cd']: F['cd']=q[1]
    for dt,x,s,k in ev:
        Y=yr(dt)
        if k:
            if Y>=2025: F['news'].append((dt,x,s))
            continue
        if y and y-2<=Y<=y+1 and len(x)<700 and not ERL.search(x):
            if not F['arch'] and not CON.search(x): F['arch']=pick(AR,x)
            if not F['con'] and re.match(r'Built by',x): F['con']=pick(CT,x)
            if not F['own'] and re.search(r'uilt for',x): F['own']=pick(OW,x)
        if 'draft' in x and 'nomination gives' in x:
            F['arch']=F['arch'] or pick(AR,x); F['con']=F['con'] or pick(CT,x); continue
        m=re.search(r'Its structure is (.+?), clad in (.+?)\.',x)
        if m or 'feet tall' in x and 'Tall' in s:
            if m: F['frame']=f'{m[1]}, clad in {m[2]}'
            continue
        m=re.match(r'(?:The building was|Known as) (?:an apartment house |a hotel |a rooming house |an office building )?(?:called |known as )?(?:the )?(.{3,50}?)(?:;|\.|,| in )(?:.*?name in (\d{4}))?',x)
        if m and ('irector' in s or 'Known as' in x):
            nn=m[1].strip(' "“”'); nn=nn.title() if nn.isupper() else nn
            if re.match(r'[A-Z]',nn) and 'irector' in s: F['names'].append((Y,int(m[2]) if m[2] else 0,nm(nn),'hotel' if 'a hotel' in x[:40] else 'apartment house' if 'apartment house' in x[:40] else ''))
            continue
        if re.match(r'(?:Built|Completed|Current structure|Assessor)\b',x) and len(x)<90: continue
        if x.startswith('Built as') and n.get('y'): continue
        if 'NoeHill' in s and len(x)<60 or 'determination of compliance' in x.lower() or 'determinations of compliance' in x.lower() or re.search(r'major permit to alter|office development allocation|CNEL|dBA',x): continue
        if DROP.search(x) or len(x)<30 or 'Permit Appeals' in s: continue
        if re.search(r'\b(lived|resided|residence of|her home|his home)\b',x) and Y>1950: continue
        early=(y and Y!=0 and Y<y-(15 if re.search(r'^(?:Designed|Built) |, designed by',x) else 6)) or re.match(r'An earlier building',x) or (ERL.search(x) and (not y or Y<y or 'stood' in x))
        if CON.search(x):
            if early or (y and Y<=y+1): continue
            if ALT.search(x) or 'permit' in x or 'contract' in x:
                w=re.search(r'(?:for|:) (?:the )?(?:alterations?(?: and [a-z]+)?(?: to| and repairs)?[: ]*)?(.{6,140}?)(?:, at \$|, estimated|\.)',x); c=money(x)
                if c>=(4000 if Y<1950 else 60000): F['alts'].append((Y,dt,c,pick(AR,x),x))
            continue
        if re.search(r'Planning Commission|Board of Supervisors|Preservation (?:Advisory )?(?:Board|Commission)|Zoning Administrator',x) and not re.search(r'demoli|convert|conversion|new (?:building|tower|hotel)|tower|-stor(?:e?y) (?:building|hotel|office|apart|resid|mixed)|landmark',x): continue
        if re.search(r'had \d+ units, of which|stood at the property|self-service restaurant|counted \d+ units|vacant lot|telecommunic|cannabis|had not been|surface parking',x): continue
        x=re.sub(r'^An earlier building on (?:part of )?this (?:site|lot): ','',x)
        t=clip(cap(x))
        if len(t)<30: continue
        F['pre' if early else 'tl'].append((Y,dshort(dt),t,src(s)))
    return F
def dedupe(L):
    o=[]
    for q in L:
        k=set(re.findall(r'[a-z]{5,}',q[2].lower()))
        if any(q[0]==z[0] and len(k&zk)>.5*min(len(k),len(zk)) for z,zk in [(z,set(re.findall(r'[a-z]{5,}',z[2].lower()))) for z in o]): continue
        o.append(q)
    return o

ORG=re.compile(r'\b(Company|Corporation|Association|Society|Church|Bank|Club|Estate|Brothers|Sons|Inc|Investment|Realty|Union|Lodge|Archbishop|Institute|School|Trust|Hotel|Theat|League|Temple|District|City|Benevolent|Tong|Company\b)',re.I)

def era(y,k,p):
    if 1906<=y<=1915 and not burn(p): return 'It dates from the years of heavy building between the 1906 earthquake and the 1915 world’s fair.'
    if 1906<=y<=1909: L=['It went up in the first rush of rebuilding after the 1906 fire.','It belongs to the first wave of construction after the 1906 earthquake and fire.','It was part of the quick rebuilding that followed the 1906 fire.']
    elif 1910<=y<=1915: L=['It dates from the years between the 1906 fire and the 1915 world’s fair, when the last burned blocks were filling in.','It came in the second round of building after the 1906 fire.']
    elif 1920<=y<=1930: L=['It is a product of the 1920s building boom.','It dates from the building boom of the 1920s.']
    elif 1931<=y<=1945: L=['It dates from the Depression and war years, when little was built.']
    else: L=['']
    return L[hsh(p,len(L))]
def ak(a): return re.sub(r'[^a-z]','',re.sub(r'(?i)\b(and|the)\b|&','',a.lower()))
BL=collections.defaultdict(list); AC=collections.Counter()
def prep():
    for q,F in FA.items():
        if main[q][2]>4: BL[q[:4]].append((F['y'],main[q][2],q))
        if F['arch']: AC[ak(F['arch'])]+=1
HOODN=['Nob Hill','Tenderloin','Chinatown','Financial District','South of Market','North Beach','Russian Hill','Pacific Heights','Western Addition','Hayes Valley','']
def burn(p): return min([a for a,h,q in BL[p[:4]] if a] or [1906])>=1906 and HOODN[main[p][18] if isinstance(main[p][18],int) and main[p][18]<len(HOODN) else -1] not in('Pacific Heights','Western Addition','Hayes Valley')
def block(p,y,b,V=0):
    L=BL[p[:4]]; Y=[a for a,h,q in L if a]
    if len(Y)<5: return ''
    if y and y==min(Y) and Y.count(y)==1 and y<1930: return 'By city records it is the oldest building on its block.'
    H=sorted((h for a,h,q in L),reverse=True)
    if b[2]==H[0] and H[0]>H[1]+3: return 'It is the tallest building on its block.'
    n=sum(1 for a in Y if 1906<=a<=1909)
    if y and 1906<=y<=1909 and n>=5: return [f'It is one of {nw(n)} buildings on this block that went up in the three years after the 1906 fire.',f'The rush to rebuild after 1906 put up {nw(n)} buildings on this block, this one among them.','It was part of the rush to rebuild after the 1906 fire.',f'The 1906 fire cleared the block, and {nw(n)} buildings, this one included, were back up by 1909.'][V//7%4 if burn(p) else 0]
    n=sum(1 for a in Y if 1910<=a<=1915)
    if 1910<=y<=1915 and n>=6: return [f'It is one of {nw(n)} on this block built between 1910 and 1915, as the burned district filled back in.' if burn(p) else f'It is one of {nw(n)} on this block built between 1910 and 1915.','It belongs to the second wave of rebuilding after 1906, in the years before the 1915 world’s fair.',f'The years from 1910 to 1915 added {nw(n)} buildings to this block, this one among them.'][V//7%3 if burn(p) else 0]
    n=sum(1 for a in Y if 1920<=a<=1930)
    if 1920<=y<=1930 and n>=5: return [f'It is one of {nw(n)} on this block that came with the 1920s building boom.','It came with the building boom of the 1920s.',f'The 1920s boom put up {nw(n)} buildings on this block, this one among them.'][V//7%3]
    if y and y==max(Y) and Y.count(y)==1 and y>1950: return 'By city records it is the newest building on its block.'
    return ''
ACR={'CVS','SF','YMCA','YWCA','ATM','USA','UPS','FEDEX','BBQ','LLP','AT&T','AAA','DJ','KQED','ACT','SFMOMA','TNDC','LGBTQ','LGBT','HQ','VR','IT','II','III','IV','TV','GYM','ATT','WECO','EV','BMW'}-{'GYM','ACT','IT'}
CORPW=re.compile(r'(?i)\b(inc|llc|corp|company|group|partners|trust|foundation|church|bank|club|center|centre|services?|studios?|gallery|shop|store|house|tea|spa|nails|salon|clinic|theat\w*|print\w*|design\w*|capital|labs?|media|ventures|solutions|systems|international|global|city|street|san|francisco|market|law|room|bar|coffee|express|kitchen|jewel\w*|art|arts|hair|beauty|fitness|yoga|school|academy|institute|society|temple|hall|hotel|inn|liquor|wine|food|foods|tours|travel|agency|architects|advisors|associates|management|technolog\w+|software|health\w*|dental|medical|care|music|dance|works|collective|project|union|council|office|news|press|creative|digital|security|financial|insurance|consulting|engineering|construction|cleaners|laundry|boutique|fashion|collection|co)\b')
def tn(x):
    x=re.sub(r'\s*#\s*\d[\w-]*|\s*#\s*[\w-]+$','',x); x=re.sub(r'\s+',' ',x); x=re.sub(r'(?i)\b(l\.?l\.?c|inc|ltd)\.?$','',x).strip(' ,')
    w=x.split(' '); o=[]
    for i,q in enumerate(w):
        u=re.sub(r'[^A-Za-z&]','',q).upper()
        if q.isupper()==False and u in ACR: q=q.upper()
        elif re.match(r'Cvs/',q): q='CVS'
        elif i and q in('Of','And','The','For','At','In','On','By','De','Del','La','Y') and q not in('La','Y','De','Del','The') : q=q.lower()
        o.append(q)
    return ' '.join(o).replace("'",'’')
FN=collections.Counter()
for q in json.load(open(RT+'raw/biz.json')):
    w=(q.get('ownership_name') or '').replace('+',' ').split()
    if 2<=len(w)<=3 and all(re.fullmatch(r"[A-Z][a-z'-]+|[A-Z]\.?",x) for x in w) and not CORPW.search(' '.join(w)): FN[w[0]]+=1
FN={k for k,v in FN.items() if v>=6}-set('American New Golden First North South East West The La Le El California Ng Birmingham Tung Community Murphy Tenderloin Old Big Little Red Blue Green Black White Royal Grand Great Pacific Pearl China Chinatown Asian Bay Sunset Mission Noble Silver Lucky Happy Good Hop Hing Wing Sun Star Imperial'.split())
def person(n):
    w=re.sub(r',.*','',n).split()
    if w and w[-1] in('MD','DDS','Phd','PhD','Md','Dds','Lmft','LMFT','Mft','MFT','Esq','Lcsw','LCSW','Lac','LAc','Cpa','CPA','Dmd','DMD','Law','Consulting','Dc','DC','Od','OD'): w=w[:-1]
    return 2<=len(w)<=3 and w[0] in FN and all(re.fullmatch(r"[A-Z][a-z-]+|[A-Z]\.?|Mc[A-Z][a-z]+",x) for x in w) and not CORPW.search(n) and not PUB.search(n)
def tn2(q):
    m=re.match(r'^(.*?)((?:, since \d+)?)$',q); return tn(m[1])+m[2]
def units(b): 
    n=b[9] or 0; return int(n) if 1<n<2500 else 0
def street(r,b):
    t=(r.get('t') or [[],[]])[0]; o=[]; sn=re.sub(r'^[\d–-]+ | (St|Ave|Pl|Way|Blvd)$','',b[11] or '').lower(); nmn=re.sub(r'\W','',(b[17] or b[1] or '').lower())
    for q in t:
        a=tn(re.sub(r', since \d+$','',q)).split(',')[0]
        if len(a)<3 or re.search(r'(?i)\b(management|properties|property|trust|parking|garage|laundr|coin|family|families|partners|partnership|investments?|owner|holdings|apartments?|apts|estate|enterprises|realty|associates|lp|rentals?|assoc|impark|abm|eurest|guckenheimer|canteen|electrical|contractors?|services?|services-west|facilities|engineering|corporations?|7-eleven|association|owners|hotel|vending|wash)\b',a): continue
        if re.match(r'\d+ ',a) and sn and sn.split()[0] in a.lower(): continue
        a=re.sub(r' Pbc$','',a); k=re.sub(r'\W','',a.lower())
        if any(k[:7]==re.sub(r'\W','',z.lower())[:7] for z in o): continue
        if k and nmn and (k in nmn or nmn in k): continue
        o.append(a)
    return o
def join(L): return L[0] if len(L)==1 else ' and '.join([', '.join(L[:-1]),L[-1]])
def the(x):
    x=re.sub('^[Tt]he ','',x); return x if re.match(r'(La|El|Le|Los|Las|San|St|Santa|Casa)\b\.?',x) else 'the '+x
def origin(F,r):
    n=r.get('nr') or {}; u=str(n.get('u') or '').lower(); t=ktype(u) if u else ''
    return t or F['typ'] or ''
SAME={'building of flats':'apartment building','condominium building':'apartment building','lodging house':'hotel','rooming house':'hotel','loft building':'industrial building','warehouse':'industrial building','factory':'industrial building','store building':'commercial building','garage':'parking garage','laundry':'industrial building'}
def use_(u):
    u=re.sub(r'^(an?|the) ','',u.split(';')[0].strip()); u=re.sub(r'(\d+) (unit|room|bed)\b(?! )',r'\1-\2',u); u=re.sub(r'(\d+) (unit|room) (hotel|apart|room|build|flat)',r'\1-\2 \3',u); u=u[:1].lower()+u[1:]; u=re.sub(r'^apartment with','apartment building with',u)
    return u if re.match(r'\w+(?<!s)s\b',u) else an(u)
def summary(p,F):
    b=main[p]; r=R.get(p,{}); n=r.get('nr') or {}; d=DPR.get(p) or {}; n={} if F['new'] else n; d={} if F['new'] else d; y=F['y']; use=b[5] or ''; now=KIND.get(use,'building'); o=origin(F,r); W2=r.get('h') or {}
    if not y: y=yint(W2.get('y')); F['y']=y
    arch=F['arch'] or (nm(str(W2['a'])) if W2.get('a') else ''); arch=re.sub(r'(?i),? architects?\b.*','',arch); arch=re.sub(r'\s*[;(].*','',arch); arch=re.sub(r' and ',' and ',arch)
    if len(arch)>58: arch=re.split(r', | and ',arch)[0]
    if re.search(r'(?i)builder',str(n.get('a') or '')): arch=re.sub(r'(?i)\W*builder\W*','',arch)
    arch=re.sub(r',? \(?\d{4}\b.*','',arch); arch=re.sub(r'(?:,? engineers?\b.*| and built.*| (?:and|&))$','',arch); F['ar']=arch
    st=F['st'] if F['new'] and F['st'] else int(b[8]) if 0<(b[8] or 0)<80 else F['st']; 
    if b[2] and st and b[2]/st<2.2 and st>3: st=F['st']
    if st and b[2]>12 and b[2]/st>7.5: st=F['st'] if F['st'] and b[2]/F['st']<=7.5 else 0
    m=mat(str(n.get('m') or '')) or F['mat'] or mat(' '.join((d.get('c') or [])[1:]) if isinstance(d.get('c'),list) else '')
    if y>1970: m=''
    k=o if o and y and (y<1970 or F['new']) else now
    if k in('store building','office building','house') and use in('Apartments','Hotel') : k=now
    if k=='house' and (st or 0)>=4: k='building'
    big=(b[2] or 0)>=40
    head=(f'{nw(st)}-story ' if st and st>0 else '')+(m+' ' if m else '')+k
    S=[]
    if y: s=an(f'{y} {head}') if hsh(p,3)==0 and (st or m) else an(head)+f' {"from" if hsh(p,2) else "built in"} {y}'
    else: s=an(head)
    if arch: s+=f', designed by {arch}' if hsh(p+'a',3)==0 else f' by {arch}' if not re.search(r'\d{4}$',s) or hsh(p+'a',3)==1 else f', the work of {arch}'
    S.append(cap(s)+'.')
    X=[]
    own=nm(str(n.get('w') or '')) if n.get('w') else F['own']; own=re.sub(r'\s*[;(].*','',own); own=re.sub(r',? \(?\d{4}\b.*$','',own); own=re.sub(r',? (?:capitalist|owner|investor|real estate.*|realtors?)$','',own)
    u=str(n.get('u') or ''); rm=re.search(r'(\d+)[- ](?:room|unit|apartment|two|three)',u) or re.search(r'with (\d+) ',u)
    if own and (ORG.search(own) or p[-1:] and n.get('w')) and len(own)<60: 
        q='the '+own if own.startswith('Bank of') else own if re.search(r'&|(Brothers|Sons)\b|^(St|San|Saint|The|Mrs|Mr|Dr|A|E|J|H|M|W|C|F|G|L|R|S|T)\b|, ',own) or not ORG.search(own) else 'the '+own
        X.append(f'It was built for {q}'+(' as '+use_(u.split(',')[0]) if u and rm and len(u)<60 else '')+'.')
    elif u and rm and len(u)<60: X.append('It opened as '+use_(u)+'.')
    cur=re.sub(r'\W|hotel|apartments?|the|building','',(b[17] or b[1] or '').lower())
    N=[]
    for q in re.split(r', |; ',str(n.get('n') or '')):
        m2=re.match(r'^(.*?)\s*\((?:since |c\. ?)?(\d{4}).*\)$',q); q2=re.sub(r' \d{4}$','',(m2[1] if m2 else q).strip())
        kk=re.sub(r'\W|hotel|apartments?|the|building','',q2.lower())
        if not re.fullmatch(r'(?i)(the )?(parking lot|garage|flats?|dwelling|apartments?|store|stores|hotel|building|laundry|warehouse|office|lofts?)( building)?',q2) and 4<len(q2)<40 and re.match(r'[A-Z]',q2) and kk and kk not in cur and (cur not in kk or not cur) and not (m2 and int(m2[2])>=1975): N.append(nm(q2))
    for q in F['names']:
        kk=re.sub(r'\W|hotel|apartments?|the|building','',q[2].lower())
        if q[0]<1960 and kk and kk not in cur and (not cur or cur not in kk) and not any(kk in re.sub(r'\W','',z.lower()) for z in N): N.append(q[2])
    if N: X.append(f'It was once {the(N[0])}.' if len(N)==1 else f'It has also been {join([the(z) for z in N[:3]])}.')
    if o and SAME.get(o,o)!=SAME.get(now,now) and k==o and y and y<1970 and use not in('','Other commercial','Mixed use','Retail'): X.append(f'It is now {an(now)}.')
    if not X and p in EX:
        e=max(EX[p],key=lambda q:q[1]-q[0])
        if e[1]-e[0]>=8 and not re.search(r'(?i)hotel|garage|parking|starbucks|peet|eurest|guckenheimer|associates|premier|market lp|foundation|specialty|dining|flower stand',e[2]) and not any(re.sub(r'\W','',tn(e[2]).lower())[:9]==re.sub(r'\W','',z.lower())[:9] for z in street(r,b)): X.append(f'{tn(e[2])} was here from {e[0]} to {e[1]}.')
    ds=[DS[i] for i in r.get('ds') or [] if i<len(DS)]
    pool=[]; H=hsh(p+'pool',1000)
    if arch and AC[ak(arch)]>=5:
        c=AC[ak(arch)]; c=nw(c) if c<=20 else str(c); are='are' if re.search(r'&| and |Brothers',arch) else 'is'
        pool.append([f'{arch} {are} behind {c} buildings on this map.',f'It is one of {c} buildings on this map by {arch}.' if arch not in S[0] or 1 else ''][H%2])
    q=block(p,y,b,H)
    if q: pool.append(q)
    sty=re.sub(r'(?<=[a-z])s$','',str(n.get('o') or '')).strip()
    sty={'Renaissance/Baroque':'Renaissance','Mission/Spanish Colonial Revival':'Spanish Colonial','Beaux Art':'Beaux-Arts','Renaissance and Mission/Spanish Colonial Revival':'Spanish Colonial'}.get(sty,sty)
    if re.fullmatch(r'Renaissance|Spanish Colonial(?: Revival)?|Gothic(?: Revival)?|Beaux-Arts|Colonial Revival|Moderne|Art Deco|Tudor(?: Revival)?|Byzantine|Art Nouveau|Romanesque|Moorish|Egyptian Revival|Spanish Gothic',sty): pool.append([f'The ornament is {sty}.',f'Its front is in the {sty} manner.',f'The style is {sty}.'][H%3])
    dn=[re.sub(r' (Historic|Conservation) District.*','',x) for x in ds if re.search('Uptown Tenderloin|Lower Nob Hill|^Chinatown|Jackson Square H|South End|Kearny-Market|New Montgomery|Russian Hill|South Park|Sixth Street',x)]
    if dn and str(n.get('d'))!='0' and (n or not re.search('Uptown|Lower Nob',dn[0])): pool.append([f'It is part of the {dn[0]} historic district.',f'It stands in the {dn[0]} historic district.'][H%2] if 'Kearny' not in dn[0] and 'Montgomery' not in dn[0] else f'It stands in the {dn[0].replace("Kearny-Market-Mason-Sutter","Union Square area")} conservation district.' if 'Kearny' in dn[0] else '')
    if any('Auto' in x for x in ds): pool.append('It was built for the car trade on Van Ness Avenue’s Auto Row.')
    if 1900<(b[10] or 0)<1988 and (not y or b[10]>=y): pool.append([f'It last sold in {b[10]}, by the tax roll.',f'The tax roll shows no sale since {b[10]}.'][H%2])
    pool=[x for x in pool if x]
    r0=H//3
    while pool and len(X)<2: X.append(pool.pop(r0%len(pool)))
    if not X and y: X.append(era(y,k,p))
    if not y: S[0]=S[0].rstrip('.')+' with no firm construction date in city records.'
    S+=[x for x in X[:2] if x]
    un=units(b); T=street(r,b); t=''
    if use=='Hotel' and un<8 or st and st>=6 and un<st: un=0
    if use in('Apartments','Condominiums','Hotel') and un: 
        w={'Apartments':'apartments','Condominiums':'condominiums','Hotel':'rooms'}[use]; w0=w if k!='building of flats' else 'flats'
        t=f'It has {un} {w0}' if hsh(p+'u',2) else f'Today it has {un} {w0}'
        if T: t+=f', with {join(T[:2])} at street level'
        t+='.'
    elif T: t=(f'{join(T[:2])} {"is" if len(T)==1 else "are"} here now.' if hsh(p+'t',2) else f'Today it is home to {join(T[:2])}.')
    if t: S.append(t)
    return re.sub(r'\.\.(?= |$)','.',re.sub(r'\s+',' ',' '.join(S)))
def usd(c): return '${:,}'.format(int(c))
def built(p,F):
    y=F['y']; o=[]; dt=full(dshort(F['cd'])) if F['cd'] else ''
    if F['con'] and ak(F['con'])!=ak(F['arch']):
        s=f'{F["con"]} took the building contract in {dt}' if dt else f'{F["con"]} was the builder'
        if F['cost']: s+=f' at {usd(F["cost"])}'
        o.append(s+'.')
    elif F['cost'] and dt: o.append(f'The building was contracted in {dt} at {usd(F["cost"])}.' if hsh(p,2) else f'The cost was put at {usd(F["cost"])} in {dt}.')
    if F['own'] and not ORG.search(F['own']): o.append(f'The owner was {F["own"]}.')
    if F['frame']: o.append('Its frame is '+re.sub(r'\b(with|one|two|three|four|five) stor(y|ies) below grade','',F['frame'])+'.')
    N=[]
    for x in sorted(F['names']):
        if N and N[-1][2].lower()==x[2].lower(): N[-1]=(N[-1][0],max(x[1],x[0],N[-1][1]),x[2],x[3]); continue
        N.append(x)
    if N:
        L=[f'{the(x[2])} ({x[0]}{" to "+str(x[1]) if x[1]>x[0] else ""})' for x in N[:4]]; o.append(f'City directories list it as {join(L)}.')
    A=sorted(F['alts'],key=lambda q:-q[2])[:2]; A.sort()
    for Y,dt,c,ar,x in A: o.append(f'It was altered in {Y} at a cost of about {usd(c)}'+(f', to plans by {ar}' if ar else '')+'.')
    return ' '.join(o)
# past businesses from ended city registrations
PUB=re.compile(r'\b(restaurant|cafe|café|coffee|bar|grill|pizza|bakery|market|grocery|theat(?:er|re)|gallery|books?|bookstore|hotel|club|lounge|saloon|pub|tavern|deli|sushi|noodle|kitchen|museum|cinema|florist|jewel(?:ry|ers)|shoes?|bistro|diner|taqueria|bank|camera|records|toys|hardware|pharmacy|drugs?|furniture|clothiers?)\b',re.I)
def past_biz():
    import importlib.util
    st=collections.defaultdict(list); SUF={'ST':'','AVE':'','AVENUE':'','STREET':'','ALY':'','ALLEY':'','PL':'','PLACE':'','BLVD':'','LN':'','CT':'','WAY':'','SQ':''}
    def key(x): 
        w=[q for q in re.sub(r"[^A-Z0-9 ]",'',x.upper()).split()]; return ' '.join(q for q in w if q not in SUF).lstrip('0')
    for b in main.values():
        m=re.match(r'(\d+)(?:[–-](\d+))? (.+)$',b[11] or '')
        if m: st[key(m[3])].append((int(m[1]),int(m[2] or m[1]),b[12]))
    Z=collections.defaultdict(dict)
    for q in json.load(open(RT+'raw/biz_old.json')):
        if person((q.get('dba_name') or '').replace('+',' ').strip().title()): continue
        a=(q.get('full_business_address') or '').replace('+',' '); n=(q.get('dba_name') or '').replace('+',' ').strip(); o=(q.get('ownership_name') or '').replace('+',' ')
        if re.search(r'(?i)#|\b(apt|ste|suite|unit|fl|floor|rm|room)\b',a) or not PUB.search(n) or len(n)>42 or re.search(r'(?i)\b(inc|llc|corp)\b$',n) and len(n)<8: continue
        m=re.match(r'(\d+)(?:-\d+)?[A-Z]? (.+)$',a)
        if not m: continue
        no=int(m[1]); c=[(0 if lo<=no<=hi else min(abs(no-lo),abs(no-hi)),p) for lo,hi,p in st.get(key(m[2]),[]) if (lo-no)%2==0]
        if not c: continue
        dd,p=min(c)
        if dd>4: continue
        s=int((q.get('dba_start_date') or q.get('location_start_date') or '0')[:4]); s=max(s,int((q.get('location_start_date') or '0')[:4]) if int((q.get('location_start_date') or '0')[:4])<s+30 else s); e=int((q.get('location_end_date') or q.get('dba_end_date') or '0')[:4])
        if not s or e-s<3 or s<1900: continue
        if re.fullmatch(r"[A-Z][a-z]+ [A-Z][a-z]+",n) and not PUB.search(n): continue
        n=re.sub(r"(?i),? ?(inc|llc|corp|corporation|ltd|co)\.?$",'',n).strip(' ,').replace("'",'’'); n=n.title() if n.isupper() else n
        k=re.sub(r'\W','',n.lower())[:12]; z=Z[p].get(k); Z[p][k]=(min(s,z[0]) if z else s,max(e,z[1]) if z else e,n)
    return {p:sorted(sorted(v.values(),key=lambda x:x[0]-x[1])[:6]) for p,v in Z.items()}
if __name__=='__main__':
    FA={p:facts(p) for p in main if p}; prep()
    print('neighbor pages left out',len(OFF)); json.dump(OFF,open(RT+'raw/kt_off.json','w'))
    EX=past_biz(); print('past businesses at',len(EX))
    SRCN={'dpr':lambda p:['City survey form',f'https://sfplanninggis.org/docs/DPRForms/{p}.pdf']}
    KTU='https://knowthis.place'
    n=collections.Counter(); tot=0
    for p in main:
        if not p or p not in R: continue
        r=R[p]; F=FA[p]; w=W.get(p); so=[]
        for k in ('sm','hs','tl','pr','ex','so','nk'): r.pop(k,None)
        F['tl']=dedupe(F['tl']); F['pre']=dedupe(F['pre'])
        r.pop('w',None)
        if (r.get('nr') or {}).get('w'): r['nr']['w']=re.sub(r',? \(?\d{4}\)?$','',r['nr']['w'])
        if w: r['sm']=w['S']; hs=list(w['H']); r['w']=1
        else:
            r['sm']=summary(p,F); hs=[]
        if w: summary(p,F)
        bt=built(p,F) if not w or len(w['H'])<2 else ''
        if bt: hs.append(bt)
        if hs: r['hs']=hs
        if w:
            for k in w['k']:
                if k=='dpr': so.append(SRCN['dpr'](w['p']))
                elif re.match(r'lm\d+$',k): so.append(['City landmark report',f'https://sfplanninggis.org/docs/landmarks_and_districts/LM{k[2:]}.pdf'])
                elif k.startswith('wp:'): so.append(['Wikipedia','https://en.wikipedia.org/wiki/'+k[3:]])
                elif k.startswith('nr:'): so.append(['National Register file','https://npgallery.nps.gov/AssetDetail/NRIS/'+k[3:]])
        elif DPR.get(p) and not F['new'] and (DPR[p].get('a') or DPR[p].get('a2') or DPR[p].get('y')) and glob.glob(RT+f'raw/dpr/{p}.pdf'): so.append(SRCN['dpr'](p))
        def score(q): return (len(q[2])>70)+2*bool(re.search(r'(?i)headquarter|opened|first|founded|union|club|theat|restaurant|newspaper|moved|convert|leased|school|church|strike|artist|jazz|gay|lesbian|Chinese|Japan|Filipino|African|Russian',q[2]))-(q[3] in('NoeHill','Environmental report'))-2*bool(re.match(r'\w+[^.]{0,60}, designed by',q[2]))
        def top(L,k): return sorted(sorted(L,key=lambda q:-score(q))[:k],key=lambda q:q[0])
        tl=[q for q in F['tl'] if not (len(q[2])<110 and re.match(r'(?:Designed by|Built (?:in \d+ )?(?:to|by)|\S[^.]{0,50}, designed by)',q[2]) and any(z in q[2] for z in [F['arch'].split(' ')[-1]] if len(z)>3)) and not (w and re.search(r', designed by|to the design|Built (?:as|for|to)',q[2]) and len(q[2])<130)]
        tl=top(tl,4 if w and len(w['H'])>1 else 7); pre=top(F['pre'],3)
        if tl: r['tl']=[[q[1],q[2],q[3]] for q in tl]
        if pre: r['pr']=[[q[1],q[2],q[3]] for q in pre]
        if F['news']: r['nk']=[[dshort(a),us(x),s] for a,x,s in sorted(F['news'],key=lambda q:-yr(q[0]))[:3]]
        if p in EX:
            cur={re.sub(r'\W','',q.lower())[:10] for q in sum(r.get('t') or [[],[]],[])}
            e=[[a,b,tn(c)] for a,b,c in EX[p] if re.sub(r'\W','',c.lower())[:10] not in cur]
            e=[q for q in e if main[p][5] in('Hotel','Apartments') or not re.search('(?i)hotel',q[2])]
            if e: r['ex']=e
        if F['pages'] and (bt or tl or pre or F['news'] or not w): so.append(['Know This Place',KTU+F['pages'][0]])
        if so: r['so']=so
        if r.get('t'): r['t']=[[tn2(q) for q in L if not person(re.sub(r', since \d+$','',tn(q)))] for L in r['t']]
        for k in ('sm','hs','tl','pr','ex','so','nk'):
            if k in r: n[k]+=1
    NM={1394:'Four Seasons Hotel San Francisco',1444:'Four Seasons Hotel San Francisco',1541:'706 Mission, Four Seasons Private Residences',1684:'555 Montgomery Street and the old Subtreasury',1848:'350 Bush Street',1247:'222 Second Street',1071:'425 California Street',1540:'The Jay',1289:'Hilton San Francisco Union Square',1432:'Hilton San Francisco Union Square'}
    NMP={'0311013':'Mechanics’ Institute','3706064':'Kamm Building','0264004':'One California','3735005':'Volker Building','3718026':'201 Mission Street','3708095':'560 Mission Street','3740033':'211 Main Street','0308001':'The Westin St. Francis','0236017':'100 California Street','3738012':'Del Monte Building','0238008':'350 California Street','3705Z001':'Pacific Building','0268008':'Mills Building and Tower','0266008':'Levi Strauss Building','0127029':'The Summit','0215001':'The Comstock','0762026':'Opera Plaza','0255001':'Stanford Court','0125026':'The Bellaire','0121A001':'Green Hill Tower','0322A001':'Alexander Hamilton','0242005':'Hartford Building','0237011':'Newhall Building','0142001':'American Biscuit Company building','3766012':'BridgeView','0262013':'John Hancock Building','0267016':'Hongkong Bank Building','0266001':'111 Pine Street','0293001':'Sherman Clay Building','3724072':'InterContinental San Francisco','3704079':'Hale Brothers warehouse','0207037':'Two Transamerica Center'}
    RW={1848:'An office tower finished in 2018 behind the old Mining Exchange, whose 1923 temple front on Pine Street was kept as part of the project.',1527:'Willis Polk’s brick power substation of 1907, made into the Contemporary Jewish Museum in 2008 by Daniel Libeskind with a blue steel cube set into its side.'}
    for b in B:
        if b[0] in NM: b[1]=NM[b[0]]
        elif b[12] in NMP: b[1]=NMP[b[12]]
    # search: old names, architects, past businesses
    S=json.load(open(RT+'raw/search0.json'))
    for q in S.values(): q[0]=[tn(x) for x in q[0] if not person(tn(x))]
    for p,r in R.items():
        if p not in FA: continue
        F=FA[p]; add=[x[2] for x in F['names']]+[x[2] for x in r.get('ex',[])]; ar=F.get('ar') or F['arch']
        q=S.get(p) or [[],[],'']
        have={re.sub(r'\W','',z.lower()) for z in q[1]}
        for a in add:
            k=re.sub(r'\W','',a.lower())
            if k and k not in have: have.add(k); q[1].append(a)
        if not q[2] and ar: q[2]=ar
        nmz=re.findall(r"[A-Z][\w’'.&-]*(?: (?:of |the |and |& )?[A-Z][\w’'.&-]*)+",' . '.join(([r['sm']]+r.get('hs',[]) if r.get('w') else [])+[x[1] for x in r.get('tl',[])+r.get('pr',[])]).replace("'",'’'))
        nmz=list(dict.fromkeys(x for x in nmz if not re.search(r'^(The )?(San Francisco|City Planning|Planning Commission|Board of|Mayor|Redevelopment)',x)))
        q=q[:3]+[' '.join(nmz)[:600]]
        if q[1] or q[2] or q[0]: S[p]=q
    json.dump(S,open(RT+'site/data/search.json','w'),ensure_ascii=False,separators=(',',':')); print('search',len(S))
    # one-line summaries for the written places
    ps=dict(l.rstrip('\n').split(' ',1) for l in open(RT+'tools/hist/d_places.txt') if ' ' in l)
    open(RT+'site/sums.js','w').write('// One-line summary for each written place. Made by tools/hist.py from tools/hist/d_places.txt.\n{const S='+json.dumps(ps,ensure_ascii=False,separators=(',',':'))+';PLACES.forEach(p=>{p.s=S[p.id];});}\n')
    for i,t in RW.items(): R[B[i][12]].setdefault('rw',{})[str(i)]=t
    json.dump(B,open(RT+'site/data/buildings.json','w'),ensure_ascii=False,separators=(',',':'))
    for f,d in TF.items(): json.dump(d,open(f,'w'),ensure_ascii=False,separators=(',',':'))
    json.dump({},open(RT+'raw/facts.json','w')); print(len(R),n)
    import os; print(sum(os.path.getsize(f) for f in TF)/1e6,'MB',max(os.path.getsize(f) for f in TF)/1e3,'KB max')
