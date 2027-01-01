import sys; sys.path.insert(0,'/home/user/sf/tools')
from geo import *
import datetime
P=json.load(open('parcels.json')); par={p['blklot']:p for p in P}
MB={}
for p in P:
    if p['mapblklot'] not in MB and p['blklot']==p['mapblklot']: MB[p['mapblklot']]=p
for p in P: MB.setdefault(p['mapblklot'],p)
G={}
for k,p in MB.items():
    g=geom(p['shape']); c=g.centroid
    if X0-60<c.x<X1+60 and Y0-60<c.y<Y1+60 and g.area>4: G[k]=g
K=list(G); TP=STRtree([G[k] for k in K]); print('lots',len(K))
lots=collections.defaultdict(list)
for p in P: lots[p['mapblklot']].append(p['blklot'])
roll=collections.defaultdict(list)
for r in json.load(open('roll.json')): roll[r['parcel_number']].append(r)
num=lambda v:int(float(v or 0))
USE={'Single Family Residential':'House','Multi-Family Residential':'Apartments','Commercial Retail':'Retail','Commercial Office':'Office','Commercial Misc':'Other commercial','Miscellaneous/Mixed-Use':'Mixed use','Commercial Hotel':'Hotel','Industrial':'Industrial','Government':'Government'}
def assess(m):
    R=[r for l in set(lots.get(m,[])+[m]) for r in roll.get(l,[])]
    if not R: return None
    ys=[num(r.get('year_property_built')) for r in R]; ys=[y for y in ys if 1840<y<2027]
    y=max(set(ys),key=lambda v:(ys.count(v),v)) if ys else 0
    cl=collections.Counter(r.get('property_class_code_definition') or '' for r in R).most_common(1)[0][0]
    u=collections.Counter(r.get('use_definition') or '' for r in R).most_common(1)[0][0]; use=USE.get(u,'')
    if 'Condominium' in cl and use in('House','Apartments'): use='Condominiums'
    v=sum(num(r.get('assessed_improvement_value'))+num(r.get('assessed_land_value')) for r in R); q=sum(num(r.get('property_area')) for r in R)
    st=max([num(r.get('number_of_stories')) for r in R]); un=sum(num(r.get('number_of_units')) for r in R)
    if use=='Condominiums': un=max(un,sum('Condominium' in (r.get('property_class_code_definition') or '') and 'Store' not in (r.get('property_class_code_definition') or '') and 'Parking' not in (r.get('property_class_code_definition') or '') for r in R))
    sale=max([num((r.get('current_sales_date') or '0')[:4]) for r in R]) if len(R)<4 else 0
    return dict(y=y,use=use,v=v,q=q,st=st if st<70 else 0,un=un,sale=sale if sale>1900 else 0,cl=cl,n=len(R),lot=sum(num(r.get('lot_area')) for r in R[:1]))
SUF={'ST':'St','AVE':'Ave','AV':'Ave','PL':'Pl','ALY':'Alley','AL':'Alley','CT':'Ct','LN':'Ln','WAY':'Way','TER':'Ter','BLVD':'Blvd','DR':'Dr','PLZ':'Plaza','SQ':'Sq','RD':'Rd'}
def tc(s): return ' '.join(w.capitalize() if not re.match(r'\d+(ST|ND|RD|TH)$',w) else w.lstrip('0').lower() for w in (s or '').split()).replace("O'farrell","O’Farrell").replace('Ofarrell','O’Farrell').replace('Mcallister','McAllister').replace('Mccormick','McCormick').replace('The Embarcadero','The Embarcadero')
def addr(m):
    L=[p for l in lots.get(m,[m]) for p in [par.get(l)] if p and p.get('from_address_num') and p.get('street_name')]
    if not L: return ''
    s=collections.Counter((p['street_name'],p.get('street_type') or '') for p in L).most_common(1)[0][0]; L=[p for p in L if (p['street_name'],p.get('street_type') or '')==s]
    a=min(int(p['from_address_num']) for p in L); b=max(int(p.get('to_address_num') or p['from_address_num']) for p in L)
    if b-a>60: b=a
    return (f'{a}–{b}' if b>a else str(a))+' '+tc(s[0])+(' '+SUF.get(s[1],tc(s[1])) if s[1] else '')
OB=json.load(open('orig_buildings.json')); old=[Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(0) for b in OB]
def lot_at(g):
    best=None;a=0
    for i in TP.query(g):
        x=G[K[i]].intersection(g).area
        if x>a: a=x;best=K[i]
    return best if a>.3*g.area else None
rows=[];ex=[]
for b,g in zip(OB,old):
    b=list(b); m=b[12] if b[12] in G else lot_at(g) or b[12]; a=assess(m)
    if a:
        if not b[4]: b[4]=a['y']
        if not b[5]: b[5]=a['use']
        if not b[6]: b[6]=a['v']
        if not b[7]: b[7]=a['q']
        if a['st']>1 and b[8]<2: b[8]=a['st']
        if not b[9]: b[9]=a['un']
        if not b[10]: b[10]=a['sale']
    if not b[11]: b[11]=addr(m)
    if not b[12]: b[12]=m
    rows.append(b); ex.append(g)
# new construction since the 2010 height survey
F=json.load(open('foot.json')); FT=[]
for f in F:
    for r in f['shape']['coordinates']:
        g=big(Polygon(xy(r[0]),[xy(h) for h in r[1:]]).buffer(0)); c=g.centroid
        if g.area>12 and X0<c.x<X1 and Y0<c.y<Y1: FT.append((f,g))
HT={'3706276':(155,'706 Mission'),'3704240':(28,''),'3736':(0,''),'0342042':(38,''),'3720009':(0,'skip'),'3719450':(0,'skip'),'3737042':(120,''),'3725129':(120,''),'3746008':(118,''),'0766001':(0,'skip'),'3750600':(0,'skip'),'0695007':(0,'skip'),'0269028':(82,'')}
byaddr=collections.defaultdict(list)
for m,p in MB.items():
    if m in G and p.get('from_address_num'): byaddr[p['street_name'].lstrip('0')].append((int(p['from_address_num']),int(p.get('to_address_num') or p['from_address_num']),m))
norm=lambda s:(s or '').upper().lstrip('0').replace("'",'')
newlots={}
for p in json.load(open('permits.json')):
    if 'new construction' not in (p.get('permit_type_definition') or '') or p.get('status')!='complete' or (p.get('issued_date') or '')<'2009': continue
    st=num(p.get('number_of_proposed_stories'))
    if st<3 or re.search('shed|power plant',p.get('proposed_use') or ''): continue
    n=num(p['street_number']); l=p['block']+p['lot']; m=par[l]['mapblklot'] if l in par else None
    if m not in G:
        c=[x for x in byaddr[norm(p['street_name'])] if x[0]<=n<=x[1] and abs(int(re.sub(r'\D','',x[2][:4]))-int(re.sub(r'\D','',p['block'])))<=0]; m=c[0][2] if c else None
    if not m or HT.get(m,('',''))[1]=='skip': continue
    a=assess(m)
    if a and a['y'] and a['y']<2008: continue
    h=HT[m][0] if m in HT else st*(4.0 if 'office' in (p.get('proposed_use')or'') else 3.15)+(5 if 'office' in (p.get('proposed_use')or'') else 2.5)
    if m not in newlots or newlots[m][0]<h: newlots[m]=(h,st,p['issued_date'][:4],n)
TO=STRtree(ex); added=[]
for m,h,st in(('3725129',115,25),('0342042',41,13)): newlots[m]=(h,st,'2018',0)
for m,(h,st,yr,n) in newlots.items():
    g=big(G[m]).buffer(-.25); 
    if any(ex[i].intersection(g).area>.35*g.area for i in TO.query(g)): continue
    cur=[(f,q) for f,q in FT if q.intersection(g).area>.5*q.area]
    if cur and max(float(f['hgt_median_m'])*q.area for f,q in cur)/g.area>h*.72: continue
    if g.area>3500: print('BIG',m,h,round(g.area),addr(m))
    added.append((m,g,h,st))
print('new-built',len(added),[ (addr(m),round(h)) for m,g,h,s in added][:80])
AG=STRtree([g for _,g,_,_ in added])
def put(m,g,h,gr,st=0):
    a=assess(m) if m else None; a=a or dict(y=0,use='',v=0,q=0,st=0,un=0,sale=0)
    g=big(g.simplify(.3)); 
    if g.is_empty: return
    pts=np.round(np.array(g.exterior.coords[:-1])*10).astype(int).ravel().tolist()
    rows.append([len(rows),'',round(h,1),round(gr,1),a['y'],a['use'],a['v'],a['q'],st or a['st'],a['un'],a['sale'],addr(m) if m else '',m or '','',-1,-1,pts]); ex.append(g)
for m,g,h,st in added: c=g.representative_point(); put(m,g,h,gz(c.x,c.y),st)
nn=0
# keep each measured footprint; where one shape spans several lots, split it along the lot lines
for f,g in FT:
    if any(ex[i].intersection(g).area>.25*g.area for i in TO.query(g)): continue
    if any(added[i][1].intersection(g).area>.4*g.area for i in AG.query(g)): continue
    h=float(f['hgt_median_m']); 
    if h<2.2: continue
    parts=[]
    for i in TP.query(g):
        q=G[K[i]].intersection(g)
        if q.area>max(35,.06*g.area): parts.append((K[i],q))
    if len(parts)<=1: put(parts[0][0] if parts else lot_at(g),g,h,float(f['gnd_mediancm'])/100)
    else:
        for m,q in parts: put(m,big(q),h,float(f['gnd_mediancm'])/100)
    nn+=1
for i,r in enumerate(rows): r[0]=i
print(len(rows),'rows',nn,'pts',sum(len(r[16])//2 for r in rows)); print(collections.Counter(r[5] for r in rows))
json.dump(rows,open('rows.json','w'),separators=(',',':'),ensure_ascii=False)
