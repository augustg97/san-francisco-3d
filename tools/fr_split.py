#!/usr/bin/env python3
"""every front in full -> what the page loads: data/fronts0.json, the lines and far looks of all fronts, and
data/f/<i>_<j>.json, the full descriptions in blocks of 240 m. cityfile.py runs it each time it packs the fronts.
   python3 tools/fr_split.py"""
import math,json,os,sys
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/site/data/'
js=lambda o:json.dumps(o,separators=(',',':'),ensure_ascii=False)
def frame(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy); return l,(dx/l,dy/l),(dy/l,-dx/l)
def far(f):
    """the painted wall that stands in from afar: rows and columns of windows like the front's own"""
    fl=f.get('fl'); nc=0
    if f.get('W') is not None and not fl:
        F=[]
        for w in sorted([[w[2]/100,w[3]/100] for w in f['W']]+[w for c in f.get('co') or [] for w in c[3].get('F') or []],key=lambda w:w[0]):
            if F and (w[0]<F[-1][1]-.3 or w[0]-F[-1][0]<.9): F[-1][2]+=1
            else: F.append([w[0],w[1],1])
        g=[q for q in F if q[2]>1 or len(F)<3]
        if g: fl=g; nc=max(q[2] for q in g)
    if not fl: return 0
    n=len(fl); co=nc or len(f.get('co') or []) or 1; L=frame(f['a'],f['e'])[0]; ch=(fl[-1][0]-fl[0][0])/(n-1) if n>1 else 3.2
    r=lambda v:(lambda q:int(q) if q==int(q) else q)(math.floor(v*1000+.5)/1000)
    return [r(v) for v in (L/co,ch,max(2.5,fl[0][0]-ch*.24),max(.3,f['top']-fl[-1][0]-ch*.76),min(.8,.45+.1*((f.get('w') or {}).get('n') or 1)),min(.8,(fl[0][1]-fl[0][0])/ch))]
def split(L,D=D):
    B={}; out=[]
    for f in L:
        l,t,n=frame(f['a'],f['e']); x=f['a'][0]+t[0]*l/2+n[0]*3; y=f['a'][1]+t[1]*l/2+n[1]*3
        B.setdefault(f'{math.floor(x/60)//4}_{math.floor(y/60)//4}',{})[f['k']]=f
        out.append([f['k'],f['b'],f['a'],f['e'],f.get('d'),f['z0'],f['top'],f.get('cut') or 0,f.get('m'),f.get('t'),far(f),[round(v*10) for g in f.get('g') or [] if g[0]=='s' and (g[5] if len(g)>5 else {}).get('bl',0)<.7 for v in g[1:3]] or 0])
    os.makedirs(D+'f',exist_ok=True); old=set(os.listdir(D+'f'))
    for k,q in B.items(): open(D+f'f/{k}.json','w').write(js(q)); old.discard(k+'.json')
    for o in old: os.unlink(D+'f/'+o)
    open(D+'fronts0.json','w').write(js(out)); return len(out),len(B)
if __name__=='__main__':
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from cityfile import packed
    print('%d fronts in %d blocks'%split(packed()))
