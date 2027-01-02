#!/usr/bin/env python3
"""walls that no photo and no reading covers -> fronts of their own, so that no building side stays a plain painted wall.
A wall takes the arrangement of the most alike front (its own building's first), fitted to its length and height, and the colors
of its building. Sides over yards and alleys get windows, pipes and a back door, no shops and no ornament. All are marked est:1
and keyed r<group>. Runs after fr_read.py and changes nothing else in site/data/fronts.json; running it again starts over.
   python3 tools/fr_rest.py
   python3 tools/fr_rest.py bare   only adds the walls that tools/fr_bare.py found (keys <number>b), and keeps all other fronts"""
import json,os,sys,math,base64,gzip,random,collections
import numpy as np
D0=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'; sys.path.insert(0,D0+'tools')
from cityfile import packed
from pano import ground
P=D0+'site/data/fronts.json'; r3=lambda v:round(float(v),3)
BARE='bare' in sys.argv; ALL=[f for f in packed() if not str(f['k']).endswith('b')]; L=[f for f in ALL if not str(f['k']).endswith('r')]; G=json.load(open(D0+('raw/bare.json' if BARE else 'raw/groups.json'))); B=json.load(open(D0+'site/data/buildings.json')); alive=set(json.load(open(D0+'raw/alive.json')))
by=collections.defaultdict(list); [by[f['b']].append(f) for f in (ALL if BARE else L)]
ln=lambda f:math.dist(f['a'],f['e']); num=lambda v,d=0:v if isinstance(v,(int,float)) else d
def covered(g):
    a,e=np.array(g['a']),np.array(g['e']); ok=0
    for t in np.linspace(.06,.94,9):
        p=a+(e-a)*t
        for f in by[g['b']]:
            fa,fe=np.array(f['a']),np.array(f['e']); l=np.hypot(*(fe-fa)); d=(fe-fa)/l
            if -.3<(p-fa)@d<l+.3 and abs((p-fa)@np.array([d[1],-d[0]]))<2.5: ok+=1; break
    return ok>=5
pool=[f for f in L if not f.get('est') and not f.get('pt') and len(f['W'])+3*len(f['co'])>=max(2,.25*ln(f)/2.6*max(1,(f['top']-4)/3.6)) or f.get('cut') and f['g']]
X=np.array([[(f['a'][0]+f['e'][0])/2,(f['a'][1]+f['e'][1])/2,ln(f),f['top'],num(B[f['b']][4],1915) or 1915,1 if f.get('cut') else 0] for f in pool]); use=[B[f['b']][5] for f in pool]
SIDE={'run','lines','pipe','ac','fe','crown'}; PLAIN=SIDE|{'pil','pat','orn','lamp','pan','bal','pent','box','gab','col'}
def fit(f,g,H,rnd,side,own):
    L1,L0=g['l'],ln(f); n=max(1,round(L1/L0)) if L1>L0*1.35 else 1; ku=L1/(L0*n); kz=H/f['top']; q=json.loads(json.dumps(f)); U=lambda v,i:r3((v+i*L0)*ku); Z=lambda v:r3(v*kz)
    for k in('_u','fl','pt'): q.pop(k,0)
    q.update(k='',b=g['b'],a=g['a'],e=g['e'],d=f['d'] if own else .05,z0=r3(g['g0']),top=r3(H),est=1,tr=[0,r3(L1),0,0])
    if 'gz' in q: q['gz']=Z(q['gz'])
    a,e=np.array(g['a']),np.array(g['e']); t=(e-a)/L1; nn=np.array([t[1],-t[0]]); gu=lambda u:(lambda p:float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0]))(a+t*u+nn*1.2)-q['z0']
    W=[];C=[];S=[];E=[]
    for i in range(n):
        W+=[[round(w[0]*ku+i*L0*ku*100),round(w[1]*ku+i*L0*ku*100),round(w[2]*kz),round(w[3]*kz),*w[4:]] for w in f['W']]
        for c in json.loads(json.dumps(f['co'])):
            c[0]=U(c[0],i); c[1]=U(c[1],i); o=c[3]
            for k in('z0','z1'):
                if k in o: o[k]=Z(o[k])
            if 'F' in o: o['F']=[[Z(p[0]),Z(p[1]),*p[2:]] for p in o['F']]
            C.append(c)
        for it in json.loads(json.dumps(f['g'])):
            it[1]=U(it[1],i); it[2]=U(it[2],i); z=max(0,gu((it[1]+it[2])/2)); h=it[4]-it[3]; it[3]=r3(z+.05); it[4]=r3(max(z+2.1,min(z+h,Z(it[4])+.6)))
            o=it[5] if len(it)>5 else {}
            for k in('st','steps','p'): o.pop(k,0)
            for k in('d','d2'):
                if k in o: o[k]=[U(o[k][0],i),U(o[k][1],i),*o[k][2:]]
            S.append(it)
        for x in json.loads(json.dumps(f['x'])):
            k=x[0]
            if k not in(SIDE if side else PLAIN): continue
            if k=='run': x[1]=Z(x[1]); x[2]=U(x[2],i); x[3]=U(x[3],i)
            elif k=='crown': x[1]=U(x[1],i); x[2]=U(x[2],i); x[3]=Z(x[3])
            elif k=='fe': x[1]=U(x[1],i); x[2]=U(x[2],i); x[3]=[Z(v) for v in x[3]]
            elif k in('lines','pil','pat','pan','pent','gab'): x[1]=U(x[1],i); x[2]=U(x[2],i); x[3]=Z(x[3]); x[4]=Z(x[4])
            elif k=='bal': x[1]=U(x[1],i); x[2]=U(x[2],i); x[3]=Z(x[3])
            elif k in('ac','orn','lamp'): x[1]=U(x[1],i); x[2]=Z(x[2])
            elif k=='pipe': x[1]=U(x[1],i); x[2]=Z(x[2]); x[3]=Z(x[3])
            else:
                if abs(ku-1)+abs(kz-1)>.06 or n>1: continue
            E.append(x)
    if side:   # a yard or an alley: one back door, no shop; the windows of the lowest floor stay small and high
        u=L1*(.15+.7*rnd.random()); z=max(0,gu(u)); S=[['d',r3(max(.3,u-.5)),r3(min(L1-.3,u+.5)),r3(z+.05),r3(z+2.15),{'k':'p','c':rnd.choice(['#3c3f41','#5a5e5c','#6b6257','#2e3330']),'r':.1}]] if g['w']>2.8 and L1>4 and rnd.random()<.55 else []
        q.pop('gm',0); q.pop('gz',0); E=[x for x in E if x[0]!='crown' or g['main']]
        W=[w for w in W if rnd.random()>.12 and not any(w[0]/100<s[2]+.25 and w[1]/100>s[1]-.25 and w[2]/100<s[4]+.3 for s in S)]
        if L1>5 and rnd.random()<.6 and not any(x[0]=='pipe' for x in E): 
            u=r3(L1*(.1+.8*rnd.random()))
            if not any(w[0]/100-.2<u<w[1]/100+.2 for w in W): E.append(['pipe',u,.2,r3(H-.4),'#8c8a84'])
    if BARE:   # no window hangs over the wall's end or lies behind a door, and no door is taller than the wall
        S=[x for x in S if x[4]<H-.1]; W=[w for w in W if w[0]>=12 and w[1]<=L1*100-12 and not any(w[0]/100<x[2]+.05 and w[1]/100>x[1]-.05 and w[2]/100<x[4]+.05 and w[3]/100>x[3] for x in S)]
    q['W']=W; q['co']=C if not side else []; q['g']=S; q['x']=E; return q
def main():
    out=[]; c=collections.Counter(); ex=next(x for f in L for x in f['x'] if x[0]=='pipe'); print('a pipe reads',ex)
    for i,g in enumerate(G):
        if g['b'] not in alive or g.get('dead') or g['l']<2.6 or not BARE and covered(g): continue
        H=g['top']-g['g0']; rnd=random.Random(i*7+3)
        if H<(2.6 if BARE else 3.2): c['too low']+=1; c[f"- row {g['b']}"]+=BARE; continue
        side=not g['main'] and g['w']<9
        if side and g['w']<1.6: c['in a gap']+=1; continue
        sib=[f for f in by[g['b']] if not f.get('est')] or by[g['b']]; cutS=[f['cut'] for f in sib if f.get('cut')]; cut=None
        if cutS or H>46:
            if side and H>46: c['tower side']+=1; continue
            cut=min(cutS) if cutS else 0
        m=((g['a'][0]+g['e'][0])/2,(g['a'][1]+g['e'][1])/2); b=B[g['b']]; want=cut or H; yr=num(b[4],1915) or 1915
        n=np.maximum(1,np.round(g['l']/X[:,2])); ku=g['l']/(X[:,2]*n); kz=want/X[:,3] if want else np.ones(len(X)); s=np.abs(np.log(ku))*2.5+np.abs(np.log(kz))*4+(n-1)*.25+np.abs(yr-X[:,4])/25+np.hypot(X[:,0]-m[0],X[:,1]-m[1])/350+np.array([0 if u==b[5] else .4 for u in use])
        s+=np.where((ku<.72)|(ku>1.38)|(kz<.78)|(kz>1.28),9,0)+np.where(X[:,5]!=(1 if cut is not None else 0),9,0); s-=np.array([1. if f['b']==g['b'] else 0 for f in pool]); j=int(s.argmin())
        if s[j]>(8.5 if BARE else 5): c['nothing alike']+=1; c[f"- row {g['b']}"]+=BARE; continue
        f=pool[j]; H1=f['top'] if cut==0 else want
        if BARE:   # a front whose windows all fall away on this wall is passed over
            for j in np.argsort(s)[:25]:
                if fit(pool[j],g,pool[j]['top'] if cut==0 else want,random.Random(i*7+3),side,pool[j]['b']==g['b'])['W'] and s[j]<8.5: f=pool[j]; H1=f['top'] if cut==0 else want; break
        q=fit(f,g,H1,rnd,side,f['b']==g['b']); q['k']=f"{i}{'b' if BARE else 'r'}"
        if cut is not None: q['cut']=q['top']=r3(H1)
        if sib:
            o=max(sib,key=ln)
            for k in('m','t','sc','w'): q[k]=json.loads(json.dumps(o[k]))
            if side: q['m']=[q['m'][0] if q['m'][0] in(0,1,2,3) else 0,q['m'][1]]
        if not q['W'] and not q['co'] and not q['g']: c['empty']+=1; c[f"- row {g['b']}"]+=BARE; continue
        out.append(q); by[g["b"]].append(q); c['side' if side else 'street']+=1; c['from the same building' if f['b']==g['b'] else 'from a neighbor']+=1
    b=json.dumps((ALL if BARE else L)+out,separators=(',',':'),ensure_ascii=False).encode(); json.dump({'z':base64.b64encode(gzip.compress(b,9,mtime=0)).decode()},open(P,'w')); print(dict(c),len(ALL if BARE else L)+len(out),'fronts',os.path.getsize(P)//1000,'KB')
if __name__=='__main__': main()
