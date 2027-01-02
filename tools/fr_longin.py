# the far parts of long fronts (tools/fr_long.py), read by Astra from sheets of their own (raw/cards3/ans_long/*.jsonl), go back into the long front they belong to; a part no photo shows repeats the front's first 30 m
# start: raw/ss/fronts_b4long.json (made on the first run) -> site/data/fronts.json; up_fronts, fr_runs and fr_split run after it
import json,gzip,base64,os,sys,glob,shutil,collections,math; sys.path.insert(0,'/home/user/sf/tools')
import fr_read as Q
R='/home/user/sf/raw/'; P='/home/user/sf/site/data/fronts.json'; BK=R+'ss/fronts_b4long.json'
if not os.path.exists(BK): shutil.copy(P,BK); shutil.copy(R+'fronts_feet.json',R+'ss/feet_b4long.json')
ld=lambda p: json.loads(gzip.decompress(base64.b64decode(json.load(open(p))['z']))); F=ld(BK); FT=json.load(open(R+'ss/feet_b4long.json')); F=[FT.get(f['k'],f) if f.get('up') else f for f in F]; BY={f['k']:f for f in F}
A={}; c=collections.Counter(); r2=lambda v:round(float(v),3)
for p in sorted(glob.glob(R+'cards3/ans_long/*.jsonl')):
    for l in open(p):
        try: a=json.loads(l); A.setdefault(str(a['id']).lstrip('f'),{}).update(a)
        except Exception: c['bad line']+=1
ONE={'col','orn','lamp','ac','pipe','flag','blade','quo'}; AT={'run':2,'sg':2}; REP={'pil','lines','run','pan','pat','col','bal','orn'}
def move(q,u,k=1):   # k=1: everything u meters along the wall
    q=json.loads(json.dumps(q)); q['W']=[[round(w[0]+u*100),round(w[1]+u*100),*w[2:]] for w in q.get('W') or []]
    for v in q.get('co') or []: v[0],v[1]=r2(v[0]+u),r2(v[1]+u)
    for g in q.get('g') or []:
        g[1],g[2]=r2(g[1]+u),r2(g[2]+u)
        for h in('d','d2'):
            if len(g)>5 and isinstance(g[5],dict) and isinstance(g[5].get(h),list): g[5][h][:2]=[r2(v+u) for v in g[5][h][:2]]
    for x in q.get('x') or []:
        i=AT.get(x[0],1); x[i]=r2(x[i]+u)
        if x[0] not in ONE: x[i+1]=r2(x[i+1]+u)
    return q
# words that a photo's edge or a tree cut off: written out where the business is known, left out otherwise ('')
MEND={'188':{'RBUCKS COF':'STARBUCKS COFFEE'},'225':{'CESA':'','FINE C':''},'475':{'OCKER':'CROCKER'},'10882':{'esforce East':'Salesforce East'},'1751':{'VUITTON':'LOUIS VUITTON'},'1760':{'Tratto':''},'11243':{'BUCKS':'STARBUCKS'},'2719':{'SE':''},'2814':{'#':''},'3251':{'ON':'RINCON'},'11556':{'O CENTER':''},'11619':{'tion':''},'2239':{'us':''},'13035':{'SCONE':'MOSCONE'},'7319':{'thi':''},'13041':{'thi':''},'13180':{'TAL':'RENTAL'},'7842':{'NEW IS':''},'13364':{'ERVICE':'SERVICE'},'8017':{'CLIPSE':'ECLIPSE'},'8396':{'bi Jjim':'','ollei':''},'11273':{'tavern':''},'11051':{'#CREST DINER':'','CREST DINER':['PINECREST DINER',440,860]}}
def mend(k,q):
    T=MEND.get(k)
    if not T: return
    out=[]
    for x in q.get('x') or []:
        if x[0] in('sg','cl') and isinstance(x[7],list):
            t=[v for v in x[7] if v and v[0]=='t']
            if t and all(T.get(v[1])=='' for v in t): continue
            x[7]=[v if not(v and v[0]=='t' and v[1] in T) else [v[0],T[v[1]],*v[2:]] if isinstance(T[v[1]],str) else [v[0],T[v[1]][0],T[v[1]][1],*v[3:5],T[v[1]][2],*v[6:]] for v in x[7] if not(v and v[0]=='t' and T.get(v[1])=='')]
        out.append(x)
    q['x']=out
def box(f): return [(w[0]/100,w[1]/100,w[2]/100,w[3]/100) for w in f.get('W') or []],[(g[1],g[2],g[3],g[4]) for g in f.get('g') or [] if len(g)>4],[(v[0],v[1],v[3]['z0'],v[3]['z1']) for v in f.get('co') or [] if len(v)>3 and isinstance(v[3],dict) and 'z0' in v[3]]
def join(f,q,L):   # what the part adds, as long as nothing stands there yet
    w,g,b=box(f); M=w+g+b; free=lambda l,r,z,t:r<L-.05 and not any(l<m[1]-.03 and r>m[0]+.03 and z<m[3]-.03 and t>m[2]+.03 for m in M)
    f.setdefault('W',[]); f['W']=f['W'] or []; f['co']=f.get('co') or []; f['g']=f.get('g') or []; f['x']=f.get('x') or []
    for v in q.get('g') or []:
        if free(*v[1:5]): f['g'].append(v)
    for v in q.get('co') or []:
        if free(v[0],v[1],v[3]['z0'],v[3]['z1']): f['co'].append(v)
    f['W']+=[v for v in q.get('W') or [] if free(v[0]/100,v[1]/100,v[2]/100,v[3]/100)]; f['g'].sort(key=lambda v:v[1])
    f['x']+=[x for x in q.get('x') or [] if x[0]!='crown']
LG=json.load(open(R+'long.json')); N={q['k']:q for q in json.load(open(R+'long_fronts.json'))}; G0={k:json.loads(json.dumps(BY[v[0]])) for k,v in LG.items() if v[0] in BY}
for k,(p,u0,u1) in LG.items():
    f=BY.get(p)
    if not f or k not in N: c['no parent']+=1; continue
    L=math.dist(f['a'],f['e']); a=A.get(k); w=u1-u0; q=None; src=G0[k]
    if a and a.get('v')=='ok' and (a.get('conf') or 0)>=.3:
        s=dict(N[k],z0=f['z0'],top=f['top'],est=1); s.pop('cut',None)
        if f.get('cut'): s['cut']=f['cut']
        try: q=Q.build(s,a); c['read']+=1
        except Exception as ex: c['build '+repr(ex)[:50]]+=1
        if q and q.get('gm') and not f.get('gm') and not f.get('up'): f['gm'],f['gz']=q['gm'],q['gz']
        if q and not src.get('W') and not src.get('g') and src.get('est'): f['m']=q['m']; f['t'],f['sc']=q['t'],q['sc']; c['color from the part']+=1
    if not q:
        ok=lambda l,r:r<min(w,30)-.05 and l>.1; s=dict(W=[v for v in src.get('W') or [] if ok(v[0]/100,v[1]/100)],co=[v for v in src.get('co') or [] if ok(v[0],v[1])],g=[v for v in src.get('g') or [] if len(v)>4 and v[0]=='s' and ok(v[1],v[2])],x=[x for x in src.get('x') or [] if x[0] in REP and ok(x[AT.get(x[0],1)],x[AT.get(x[0],1)+(x[0] not in ONE)])]); q=s; c['repeated' if s['W'] or s['g'] else 'nothing to repeat']+=1
    mend(p,q); join(f,move(q,u0),L); f.pop('fl',None) if f.get('W') else 0
b=json.dumps(F,separators=(',',':'),ensure_ascii=False).encode(); json.dump({'z':base64.b64encode(gzip.compress(b,9,mtime=0)).decode()},open(P,'w')); print(dict(c),dict(Q.BAD),len(A),'answers',os.path.getsize(P)//1000,'KB')
