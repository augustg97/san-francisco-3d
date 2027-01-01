# descriptions of fronts -> site/data/fronts.json (hand-made fronts win over read ones), with the sidewalk tables and goods displays on the city's register
import gzip,base64,json,os,math,re,sys; sys.path.insert(0,'/home/user/sf/tools'); import numpy as np; M=np.array(json.load(open('/home/user/sf/raw/fit.json'))); xy=lambda c:np.c_[np.asarray(c,float)[:,0]+122.407,np.asarray(c,float)[:,1]-37.789,np.ones(len(c))]@M
R='/home/user/sf/'; P=R+'site/data/fronts.json'; old=json.load(open(P)); old=json.loads(gzip.decompress(base64.b64decode(old['z']))) if 'z' in old else old; hand=[f for f in old if f.get('k')=='1305s']; G=json.load(open(R+'raw/groups.json')); out=list(hand); skip=0
def rd(v): return round(v,3) if isinstance(v,float) else [rd(x) for x in v] if isinstance(v,(list,tuple)) else {k:rd(x) for k,x in v.items()} if isinstance(v,dict) else v
I=sorted(int(x[:-5]) for x in os.listdir(R+'raw/spec')); S={}
for n in I:
    f=json.load(open(R+f'raw/spec/{n}.json')); m=[(f['a'][k]+f['e'][k])/2 for k in(0,1)]
    if any(h['b']==f['b'] and math.hypot(m[0]-(h['a'][0]+h['e'][0])/2,m[1]-(h['a'][1]+h['e'][1])/2)<6 for h in hand): skip+=1; continue
    if not f['W'] and not f['co'] and not f['g']: skip+=1; continue
    f.pop('h',0); f['k']=str(n); S[n]=f
# the same stretch of wall listed twice: the longer face that looks onto a road stays
Bz={}
for n,f in S.items(): Bz.setdefault(f['b'],[]).append(n)
for b,v in Bz.items():
    v.sort(key=lambda n:-math.dist(S[n]['a'],S[n]['e'])*(1.5 if G[n]['main'] else 1)); keep=[]
    for n in v:
        A,E=np.array(S[n]['a']),np.array(S[n]['e']); L=np.hypot(*(E-A)); t=(E-A)/L; dup=0
        for a_,e_,t_,L_ in keep:
            if t@t_<.95 or abs((A+E-a_-e_)/2@np.array([t_[1],-t_[0]]))>1.3: continue
            u0,u1=sorted(((A-a_)@t_,(E-a_)@t_)); dup+=max(0,min(u1,L_)-max(u0,0))
        if dup>.5*L: S.pop(n); skip+=1
        else: keep.append((A,E,t,L))
# one building, one wall color: small faces follow the widest one that was read well, and landmarks keep the color chosen by hand
LK={int(b):[int(k),c] for b,k,c in re.findall(r"(\d+): \[\[\d, (\d), '(#\w{6})'",open(R+'site/real-marks.js').read().split('RS.marks')[0]) if int(k)<3}; BY={}
for n,f in S.items(): BY.setdefault(f['b'],[]).append((math.dist(f['a'],f['e'])*(1 if G[n]['main'] else .5)*(.4 if f.get('est') else 1),n))
rgb=lambda c:np.array([int(c[k:k+2],16) for k in(1,3,5)],float)
for b,v in BY.items():
    v.sort(reverse=True); w,n0=v[0]
    if b in LK:
        for _,n in v: S[n]['m']=list(LK[b])
        continue
    if S[n0].get('cut') and len(v)>1:   # the foot of a tower is one material all around; the sunnier picture shows it better
        n0=max([n for w1,n in v if w1>=.45*w],key=lambda n:rgb(S[n]['m'][1]).sum())
        for _,n in v: S[n]['m']=list(S[n0]['m'])
        continue
    for w1,n in v[1:]:
        if G[n]['main'] and w1<.6*w or np.abs(rgb(S[n]['m'][1])-rgb(S[n0]['m'][1])).max()<44:
            S[n]['m']=list(S[n0]['m'])
            if S[n].get('gm') and S[n0].get('gm') and (w1<.6*w or np.abs(rgb(S[n]['gm'][1])-rgb(S[n0]['gm'][1])).max()<46): S[n]['gm']=list(S[n0]['gm'])
            elif S[n].get('gm') and S[n]['top']<6.5 and not S[n0].get('gm'): S[n].pop('gm'); S[n].pop('gz',0)
GOODS=[('flowers',r'flor|flower|plant|garden|nurser'),('produce',r'market|produce|grocer|fruit|food|deli|supermarket|trading|farm'),('boxes',r'.')]
B=json.load(open(R+'site/data/buildings.json')); num=lambda s:[int(v) for v in re.findall(r'\d+',s.split(' ')[0].replace('–',' ').replace('-',' '))]; st=lambda s:re.sub(r'^\S+\s+','',re.sub(r'\s+',' ',s).upper())[:5]; nt=0
seen=set()
for q in json.load(open(R+'raw/city/dpch-7nr4.json')):
    if 'point' not in q: continue
    x,y=xy([q['point']['coordinates']])[0][:2]; key=(q.get('dbaname'),round(x),round(y))
    if not(-1420<x<1720 and -1070<y<1200) or key in seen: continue
    seen.add(key); best=(1e9,None,0); no=num(q['streetaddress']); s5=st(q['streetaddress'])
    for n,f in S.items():
        a,e=f['a'],f['e']; L=math.dist(a,e); t=((e[0]-a[0])/L,(e[1]-a[1])/L); u=(x-a[0])*t[0]+(y-a[1])*t[1]; o=(x-a[0])*t[1]-(y-a[1])*t[0]; d=math.hypot(max(0,-u,u-L),o)
        if d>28 or not G[n]['main']: continue
        ad=B[f['b']][11] or ''; an=num(ad); sc=d-(14 if st(ad)==s5 and an and no and min(an)<=no[0]<=max(an) else 0)-(7 if any(g[0]=='s' for g in f['g']) else 0)
        if sc<best[0]: best=(sc,n,min(max(u,1),L-1))
    if best[1] is None: continue
    f=S[best[1]]; u=best[2]; L=math.dist(f['a'],f['e']); sh=[g for g in f['g'] if g[0]=='s' and not g[5].get('used')]; dr=[(g[1],g[2]) for g in f['g'] if g[0] in 'nr']+[tuple(g[5]['d'][:2]) for g in f['g'] if g[0]=='s' and 'd' in g[5]]
    s=min(sh,key=lambda g:abs((g[1]+g[2])/2-u)) if sh else None; a,b=(s[1],s[2]) if s else (max(.2,u-2.4),min(L-.2,u+2.4))
    if s: s[5]['used']=1
    free=[(a,b)]
    for d0,d1 in dr: free=[p for c,d in free for p in((c,min(d,d0-.15)),(max(c,d1+.15),d)) if p[1]-p[0]>.5]
    free.sort(key=lambda p:p[0]-p[1])
    if not free: continue
    c,d=free[0]; d=min(d,c+5.2)
    if q.get('tablesandchairs') and d-c>1.5: f['x'].append(['out','tables',c,d-c]); nt+=1
    if q.get('displaymerchandise'): c2,d2=free[1] if len(free)>1 and q.get('tablesandchairs') else (c,d) if not q.get('tablesandchairs') else (0,0); d2-c2>.8 and f['x'].append(['out',next(k for k,r in GOODS if re.search(r,(q.get('dbaname') or '').lower())),c2,min(d2-c2,3.2)]); nt+=1
    nm=re.sub(r'\s+(LLC|INC\.?|CORP|CO|LP)\.?$','',(q.get('dbaname') or '').strip(),flags=re.I)
    own=set(re.findall(r'[a-z]+',(q.get('businessname') or '').lower())); tok=set(re.findall(r'[a-z]+',nm.lower()))
    if tok<=own and not own&{'llc','inc','corp','corporation','company','co','lp','ltd','restaurant','cafe','market','coffee'}: nm=''     # registered under a person's own name
    if s and 2<len(nm)<30 and not any(x[0]=='sign' and x[7] and x[1]<s[2] and x[2]>s[1] or x[0]=='aw' and x[7] and x[1]<s[2] and x[2]>s[1] for x in f['x']):
        z=max(s[4]+.06,2.5); X=[x for x in f['x'] if x[0]=='sign' and x[1]<s[2] and x[2]>s[1]]
        if X: X[0][7]=[[nm,.5,.52,.6,'#f3efe4' if sum(int(X[0][6][k:k+2],16) for k in(1,3,5))<380 else '#22262a',0]]
        elif not any(w[2]/100<z+.6 and w[3]/100>z and w[0]/100<s[2] and w[1]/100>s[1] for w in f['W']) and not any(x[0]=='aw' and x[1]<s[2] and x[2]>s[1] for x in f['x']): f['x'].append(['sign',s[1],s[2],z,z+.55,.1,'#2a2d30',[[nm,.5,.52,.6,'#f3efe4',0]],'box',.08])
# signs that could not be read: a shop from the city's business register at that address, each name once
import fr_spec as FS; MORE=re.compile(r'\b(bank|chase|wells fargo|citibank|thrift|closet|hotel|inn|studios?|gallery|fitness|gym|yoga|pilates|optical|cleaners?|laundr\w*|hardware|books?|toys|jewel\w*|gifts?|shoes?|theat\w+|bikes?|cycl\w+|tattoo|cannabis|dispensary|smoke|wireless|t-mobile|verizon|mattress|furniture|design|pet|vet\w*)\b',re.I); nb=0; US={}; HB={}
for f in S.values(): HB.setdefault(f['b'],[]).append(f)
for n,f in sorted(S.items(),key=lambda q:-G[q[0]]['main']):
    if f.get('est'): continue
    T_=US.setdefault(f['b'],[x for x in FS.tenants(f['b']) if (FS.ware(x,None) or MORE.search(x)) and len(x)<27 and not FS.PERSON.search(x)]); tx=FS.norm(' '.join(str(x[6:8]) for h in HB[f['b']] for x in h['x'] if x[0] in('sign','aw','blade'))) if T_ else ''
    T_[:]=[x for x in T_ if FS.norm(x)[:7] not in tx]
    for x in f['x']:
        if not T_: break
        if x[0]=='sign' and not x[7] and x[2]-x[1]>1.4 and x[3]<6.5 and x[4]-x[3]<1.7: x[7]=[[T_.pop(0),.5,.52,.5,'#f3efe4' if sum(int(x[6][k:k+2],16) for k in(1,3,5))<380 else '#22262a',0]]; nb+=1
        elif x[0]=='aw' and not x[6+1] and x[2]-x[1]>1.8 and x[3]<5: x[7]=T_.pop(0); nb+=1
print(nb,'names from the register')
# last look at the lettering: words that ran together, notices, and anything that reads like a person's own name
FN=set(open(R+'raw/first_names.txt').read().split()); GL=r'RESTAURANT|SUPERMARKET|MARKET|FOODS?|STREET|DENTAL|DESSERT|HOTEL|LIQUORS?|LAUNDRY|CLEANERS|BAKERY|KITCHEN|COFFEE|PIZZA|TRADING|JEWELRY|PHARMACY|GROCERY|THEATRE|THEATER|RESIDENCES?|SALON|GALLERY|CENTER|PRODUCE|SEAFOOD|SPIRITS?|WINES?|DELI|SUSHI'
def tidy(t):
    t=re.sub(r'^dba ','',re.sub(r', [a-zé ]+$','',t).strip(),flags=re.I)
    if re.search(r'availab|parking|rsf\b|for ?(lease|rent|sale)|leas(e|ing)\b|vacan|\btax\b|\bhelp\b|\bhours?\b|open \d',t,re.I): return ''
    # the reader of lettering runs words together: TheAABakery&Cafe, CHONG HINGSUPERMARKET
    t=' '.join(re.sub(r'\s+',' ',re.sub('('+GL+')',r' \1 ',v)).strip() if v.isupper() and len(v)>9 else re.sub(r'(?<=[a-zé])(?=[A-Z][a-z])|(?<=[A-Z])(?=[A-Z][a-z]{3})|(?<=[a-zé])(?=[A-Z]{2,}(?![a-z]))','_',re.sub(r'(?<=\w{2})&(?=\w{2})',' & ',v)).replace('_',' ') if len(v)>7 and re.search('[a-zé][A-Z]|[A-Z]{2}[a-z]{3}',v) and not re.match(r"(Mc|Mac|O')[A-Z]",v) else v for v in t.split())
    w=re.findall(r"[a-z'’]+",t.lower())
    if len(w)==2 and w[0] in FN and not (FS.ware(t,None) or MORE.search(t)): return ''
    if len(w)==1 and len(w[0])>8 and any(w[0][:k] in FN for k in range(4,10)) and not (FS.ware(re.sub('([a-z])([A-Z])',r'\1 \2',t),None) or MORE.search(t) or re.search(GL,t.upper())): return ''
    if re.search(r'medical|physician|clinic of|therap',t,re.I): return ''
    return re.sub(r',? N\.?A\.?$','',t)
for f in S.values():
    for x in f['x']:
        if x[0]=='aw' and x[7]: x[7]=tidy(x[7])
        elif x[0]=='sign' and x[7]: x[7]=[[tidy(q[0]),*q[1:]] for q in x[7]]; x[7]=[q for q in x[7] if q[0]]
for f in S.values():
    for g in f['g']: g[5].pop('used',0) if isinstance(g[5],dict) else 0
    out.append(rd(f))
# the modelled street level of a tall building ends at one height all around, so the floors above start on one line
BC={}
for f in out:
    if f.get('cut'): BC.setdefault(f['b'],[]).append(f)
nl=0
for L_ in BC.values():
    if len(L_)<2: continue
    lv=sorted(f['z0']+f['cut'] for f in L_); lv=lv[len(lv)//2]; need=lambda f: max([g[4] for g in f['g']]+[w[3]/100 for w in f['W']]+[x[4] for x in f['x'] if x[0] in('aw','sign')]+[3.2])+.42
    lv=max([lv]+[f['z0']+need(f) for f in L_ if f['z0']+need(f)<lv+2.2])
    for f in L_:
        c=round(lv-f['z0'],2)
        if abs(c-f['cut'])<.02 or c-f['cut']>3.2 or c<need(f) or c<3.4: continue
        d=c-f['cut']; f['cut']=f['top']=c; nl+=1
        for x in f['x']:
            if x[0]=='run' and abs(x[1]-(c-d-.34))<.1: x[1]=round(c-.34,2)
print(nl,'street levels lined up')
# built by hand from the street photos: Trader Joe's (1401 California), a tall glass box under a flat overhanging roof between two lower wings; surfaces from fr_tj.py
def tj(out):
    f=next(f for f in out if f.get('k')=='2136'); i=out.index(f); a,e=f['a'],f['e']; L=math.dist(a,e); at=lambda u:[round(a[0]+(e[0]-a[0])*u/L,2),round(a[1]+(e[1]-a[1])*u/L,2)]; W_='#c9d0d4'; N=[]
    for k,u0,u1,top in(('2136L',0,4.6,9.7),('2136',4.6,36.7,12.95),('2136R',36.7,L,9.35)):
        q=dict(f,k=k,a=at(u0),e=at(u1),top=top,W=[],co=[],g=[],x=[]); q.pop('gz',0); q.pop('gm',0); w=u1-u0
        if k=='2136': q['m']=[1,'#aab6c0']; q['t']='#c9d0d4'; q['x']=[['box',0,w,0,12.95,-24,-.06,'#a9b6c1'],['box',-1.5,w+1.5,12.97,13.55,-25.5,1.9,'#d9dad4'],['blade',11.1,6.4,9.1,.75,'#eef0f0',[["TRADER JOE'S",.5,.16,.09,'#a02030',0,{'mw':.86,'w':700}],['CVS',.5,.4,.2,'#23262e',0,{'mw':.8,'w':900}],['P',.5,.7,.26,'#a02030',0,{'w':900}]],.2,.1]]
        else: q['m']=[1,'#5c6068' if k[-1]=='R' else '#8aa0b4']; q['x']=[['crown',0,w,top+.05,'cap',.5]]
        N.append(q)
    out[i:i+1]=N
tj(out)
# 1400 California, Hyde side: the bays stop below the top floor, which has its own windows
f=next(f for f in out if f.get('k')=='2487'); F3=[[4.82,6.98],[8.43,10.11],[11.69,13.34]]; f['co']=[[1.6,4.65,'b',{'pf':'#cfc8b4','z0':3.93,'z1':13.62,'d':.85,'ch':.63,'n':1,'F':F3,'bal':1}],[19.2,21.9,'b',{'pf':'#cfc8b4','z0':4.2,'z1':13.62,'d':.85,'ch':.45,'n':1,'F':F3}]]; f['W']=[w for w in f['W'] if not(w[2]>1380 and (w[0]<480 or w[0]>1900))]+[[230,405,1430,1625,2],[1970,2145,1430,1625,2]]; f['t']='#d6cdb6'
for x in f['x']:
    if x[0]=='fe': x[1],x[2]=16.1,20.5
f['g']=f['g'][:1]; f['x']=[x for x in f['x'] if x[0]!='aw']
# fronts whose windows sat beside those in their own photo (fr_fit.py; NOFIT=1 leaves them, for a new fit)
from fr_fit import move,moveall
if not os.environ.get('NOFIT') and os.path.exists('/home/user/sf/raw/fits.json'):
    X=json.load(open('/home/user/sf/raw/fits.json')); n_=0
    for f in out:
        v=X.get(f.get('k')); 
        if v and not f.get('est'): (moveall if f['k'][-1]=='s' else move)(f,*v[2:5]); n_+=1
    print(n_,'fronts moved onto their photo')
import sys; sys.path.insert(0,'/home/user/sf/tools'); from fr_trim import trim; trim(out)
Z=json.dumps(out,separators=(',',':'),ensure_ascii=False).encode(); json.dump({'z':base64.b64encode(gzip.compress(Z,9)).decode()},open(P,'w')); print(len(out),'fronts',skip,'left out',nt,'tables/displays',os.path.getsize(P)//1024,'KB')
