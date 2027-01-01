# final city files: buildings.json, records by map tile, search index, roof offsets
import json,re,math,collections,numpy as np,os,glob,sys; sys.path.insert(0,'/home/user/sf/tools')
from geo import *
from PIL import Image; from scipy import ndimage as nd
D=json.load(open('rec.json')); R=D['rec']; rows=D['rows']
exec(open('/home/user/sf/tools/entries.py').read()) if os.path.exists('/home/user/sf/tools/entries.py') else None
E_=globals().get('ENT',{})
def best(m,y=0):
    r=R.get(m,{}); 
    for k,n in enumerate(((r.get('lm') or ['',''])[1],(r.get('nl') or [''])[0],r.get('hn'),re.sub(r'\s*\([^)]*\)?','',(r.get('nr') or {}).get('n','')).split(',')[0])):
        n=re.sub(r'\s*\((demolished|razed)[^)]*\)?','',(n or '')).split(';')[0].strip().rstrip('.')
        if k>1 and y>=1965: continue
        if sum(c.isupper() for c in n)>.6*max(1,sum(c.isalpha() for c in n)) and len(n)>5: n=n.title().replace("'S","'s")
        if 3<len(n)<60 and not re.fullmatch(r'(.*\bunknown.*|apartments?|hotel|store|garage|church|office building|commercial building|residential building|.*\d{3,}.*)',n,re.I): return n[0].upper()+n[1:]
    return ''
HD=[]
for h in json.load(open('hoods.json')):
    g=unary_union([Polygon(xy(p[0])).buffer(0) for p in h['the_geom']['coordinates']]); HD.append((h['nhood'],g))
HN=['Nob Hill','Tenderloin','Chinatown','Financial District','South of Market','North Beach','Russian Hill','Pacific Heights','Western Addition','Hayes Valley','Other']
AL={'Financial District/South Beach':'Financial District','Mission Bay':'South of Market'}
def hood(c):
    p=Point(*c)
    for n,g in HD:
        if g.contains(p):
            n=AL.get(n,n)
            if n=='Financial District' and (c[0]*.7193+c[1]*-.6947)>413: n='South of Market'
            return HN.index(n) if n in HN else 10
    d=sorted((g.distance(p),AL.get(n,n)) for n,g in HD)[0][1]; return HN.index(d) if d in HN else 10
meta=json.load(open('/home/user/sf/site/real/meta.json')); off=meta['off']
im=np.asarray(Image.open('../out/real/roof_s.jpg').convert('L'),float); gm=np.hypot(nd.sobel(im,0),nd.sobel(im,1)); gm=np.minimum(nd.gaussian_filter(gm,.7),220)
out=[];ti=collections.defaultdict(dict); S=[]
for r in rows:
    i=r[0]; p=np.array(r[16]).reshape(-1,2)/10; P=Polygon(p); c=P.representative_point(); c=(c.x,c.y); m=r[12]
    if i>=1842:
        q=np.vstack([p,p[:1]]); s=[]
        for a,b in zip(q[:-1],q[1:]):
            n=max(1,int(np.hypot(*(b-a))/1.5)); s+= [a+(b-a)*(k+.5)/n for k in range(n)]
        s=np.array(s); mx=min(9,1.5+.09*r[2]); st=np.arange(-math.ceil(mx),math.ceil(mx)+1); bv=None
        for dx in st:
            for dy in st:
                X=np.clip((s[:,0]+dx-X0).astype(int),0,3099);Y=np.clip((Y1-s[:,1]-dy).astype(int),0,2229); v=gm[Y,X].mean()-1.6*math.hypot(dx,dy)
                if bv is None or v>bv[0]: bv=(v,int(dx),int(dy))
        off[str(i)]=[bv[1],bv[2]]
    nm=best(m,r[4]) if m else ''; e=E_.get(m)
    if e and e.get('n') and not r[1]: r[1]=e['n']
    if m=='0279057': r[8]=11; r[9]=35
    if nm.lower()==r[1].lower(): nm=''
    tl=(int((c[0]-X0)//240),int((c[1]-Y0)//240)); q_=R.get(m,{}); t=((q_.get('nr') or {}).get('m') or '').lower(); f=0
    if 'brick' in t and 'stucco' not in t.split('bay')[0]: f|=2 if 'painted' in t else 1
    if re.search('stucco|cement|plaster',t): f|=4
    if re.search('stone|granite|terra cotta|marble|travertine',t): f|=8
    if re.search('galvan|bay window|bow window|bays',t): f|=16
    if 'concrete' in t: f|=32
    if re.search('ground floor residential|ground floor now',t): f|=64
    if (q_.get('t') or [[]])[0]: f|=128
    if re.search('wood|shingle|frame house',t): f|=256
    out.append(r+[nm,hood(c),tl[0]*10+tl[1] if m in R else -1,f])
    if m and m in R and P.area>0: ti[(int((c[0]-X0)//240),int((c[1]-Y0)//240))][m]={k:v for k,v in R[m].items() if v not in('',[],None,{})}
json.dump(out,open('../out/data/buildings.json','w'),separators=(',',':'),ensure_ascii=False); meta.update({k:v for k,v in json.load(open('../out/real/meta.json')).items() if k=='svf'}); json.dump(meta,open('../out/real/meta.json','w'),separators=(',',':'))
os.makedirs('../out/data/r',exist_ok=True); [os.remove(f) for f in glob.glob('../out/data/r/*')]
for (a,b),v in ti.items(): json.dump(v,open(f'../out/data/r/{a}_{b}.json','w'),separators=(',',':'),ensure_ascii=False)
si=collections.defaultdict(list)
for m,r in R.items():
    names=[x.split(', since')[0] for g in r.get('t',[]) for x in g]; hs=[(r.get('nr') or {}).get('n',''),r.get('hn','')]; a=(r.get('nr') or {}).get('a') or (r.get('lm') or ['']*4)[3]
    if names or any(hs) or a: si[m]=[names,[h for h in dict.fromkeys(hs) if h],a or '']
json.dump(si,open('../out/data/search.json','w'),separators=(',',':'),ensure_ascii=False)
json.dump({'ds':D['ds'],'hoods':HN},open('../out/data/names.json','w'),ensure_ascii=False)
sz=[os.path.getsize(f) for f in glob.glob('../out/data/r/*')]; print(len(out),'buildings',len(sz),'tiles',max(sz),sum(sz)/1e6,'MB'); print({f:os.path.getsize('../out/data/'+f) for f in('buildings.json','search.json','meta.json')}); print(collections.Counter(HN[r[18]] for r in out)); print(sum(1 for r in out if r[17]),[ (r[17],r[11]) for r in out[2000:2400:20] if r[17]])
