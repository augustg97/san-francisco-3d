# street walls of a building that stand in one line -> one front each: raw/groups.json [{b,a,e,l,top,g0,g1,main,d(off per piece),pc}]
import json,numpy as np
R='/home/user/sf/raw/'; W=json.load(open(R+'walls.json')); from collections import defaultdict
B=defaultdict(list); [B[int(w[0])].append(w) for w in W]; out=[]
for b,L in B.items():
    L=[dict(a=np.array(w[1:3]),e=np.array(w[3:5]),g0=w[5],g1=w[6],top=w[7],main=w[8],w=w[9]) for w in L]
    for s in L: v=s['e']-s['a']; s['l']=np.hypot(*v); s['t']=v/s['l']; s['n']=np.array([s['t'][1],-s['t'][0]])
    L.sort(key=lambda s:-s['l']); used=set()
    for i,s in enumerate(L):
        if i in used: continue
        G=[s]; used.add(i); ch=1
        while ch:
            ch=0
            for j,q in enumerate(L):
                if j in used or q['t']@s['t']<.985: continue
                off=(q['a']-s['a'])@s['n']; off2=(q['e']-s['a'])@s['n']
                if max(abs(off),abs(off2))>2.2: continue
                u0,u1=sorted(((q['a']-s['a'])@s['t'],(q['e']-s['a'])@s['t'])); U0=min(min((g['a']-s['a'])@s['t'],(g['e']-s['a'])@s['t']) for g in G); U1=max(max((g['a']-s['a'])@s['t'],(g['e']-s['a'])@s['t']) for g in G)
                if u0>U1+3.2 or u1<U0-3.2: continue
                G.append(q); used.add(j); ch=1
        # a stretch with another roof height is a front of its own
        G.sort(key=lambda g:(g['a']-s['a'])@s['t']); runs=[]
        for g in G:
            if runs and abs(runs[-1][-1]['top']-g['top'])<=2.5: runs[-1].append(g)
            else: runs.append([g])
        ln_=lambda r:sum(g['l'] for g in r)
        while len(runs)>1 and min(map(ln_,runs))<3.4:
            k=min(range(len(runs)),key=lambda k:ln_(runs[k])); q=k-1 if k and (k==len(runs)-1 or ln_(runs[k-1])>=ln_(runs[k+1])) else k+1; a_,b_=min(k,q),max(k,q); runs[a_:b_+1]=[runs[a_]+runs[b_]]
        for G in runs:
            U=[((g['a']-s['a'])@s['t'],(g['e']-s['a'])@s['t'],(g['a']-s['a'])@s['n']) for g in G]; u0=min(u[0] for u in U); u1=max(u[1] for u in U); ln=sum(u[1]-u[0] for u in U)
            if u1-u0<3.4: continue
            # the wall line is where most of its length stands
            o=np.array([u[2] for u in U]); w=np.array([u[1]-u[0] for u in U]); k=np.argsort(o); cw=np.cumsum(w[k])/w.sum(); off=float(o[k][np.searchsorted(cw,.5)]); a=s['a']+s['t']*u0+s['n']*off; e=s['a']+s['t']*u1+s['n']*off
            out.append(dict(b=b,a=a.round(2).tolist(),e=e.round(2).tolist(),l=round(u1-u0,2),top=max((ln_([g for g in G if abs(g['top']-t)<1.2]),t) for t in {g['top'] for g in G})[1],tw=round(float(np.average([g['top'] for g in G],weights=w)),2),g0=min(g['g0'] for g in G),g1=max(g['g1'] for g in G),main=max(g['main'] for g in G),pc=[[round(u[0]-u0,2),round(u[1]-u0,2),round(u[2]-off,2),g['top']] for u,g in sorted(zip(U,G),key=lambda z:z[0][0])],w=s['w']))
json.dump(out,open(R+'groups.json','w'),separators=(',',':')); l=np.array([o['l'] for o in out]); print(len(out),len({o['b'] for o in out}),np.percentile(l,[5,25,50,75,95]),l.sum())
