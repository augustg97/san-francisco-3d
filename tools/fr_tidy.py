# last look over all fronts: corners meet, awnings keep off bays, off each other and off signs, loose letters keep off windows
import math,collections
r2=lambda v:round(v,2)
def lap(a,b,c,d): return min(b,d)-max(a,c)
def corners(F,C):
    S={}
    for f in F:
        t=f.get('tr')
        S.setdefault(f['b'],[]).append(f)
    for L in S.values():
        N=[]
        for A in L:
            for B in L:
                if A is B or math.dist(A['e'],B['a'])>.8: continue
                ax,ay,bx,by=A['e'][0]-A['a'][0],A['e'][1]-A['a'][1],B['e'][0]-B['a'][0],B['e'][1]-B['a'][1]
                if ax*by-ay*bx<.4*math.hypot(ax,ay)*math.hypot(bx,by): continue
                a,b=A.get('tr'),B.get('tr')
                if a and b:
                    if a[3]!=b[2]: C['side wall in the plane of its neighbor']+=1   # one is not set back: its neighbor's side wall would lie in its own face
                    a[3]=b[2]=1
                N.append((A,B))
        for _ in range(3):
            for A,B in N:
                lo,hi=sorted((A,B),key=lambda f:f['z0']+f['top']); d=hi['z0']+hi['top']-lo['z0']-lo['top']
                if not .02<d<=.8 or lo.get('cut') or hi.get('cut') or lo.get('_up',0)+d>.85: continue
                H=lo['top']; lo['top']=round(H+d,3); lo['_up']=lo.get('_up',0)+d; C['corner brought to one height']+=1
                for x in lo['x']:
                    if x[0]=='crown' and abs(x[3]-H)<.4: x[3]=round(x[3]+d,3)
                for c in lo['co']:
                    if c[2]=='b' and c[3].get('rt'): c[3]['z1']=round(c[3]['z1']+d,3)
    for f in F: f.pop('_up',0)
def signs(f,C):
    X=f['x']; A=[x for x in X if x[0] in('aw','cl')]; S=[x for x in X if x[0]=='sg' and x[1] in('box','let')]; drop=set()
    txt=lambda x:bool(x[7]) if len(x)>7 else False
    rank=lambda x:(x[0]=='cl',txt(x),x[2]-x[1])   # the one that stays
    A.sort(key=rank,reverse=True); keep=[]
    def lower(x,z,why):   # the awning ends under what it would cover
        if z-x[3]>=.45: x[4]=r2(z); C[why+': lower']+=1; return True
        drop.add(id(x)); C[why+': dropped']+=1; return False
    for x in A:
        if any(lap(x[1],x[2],y[1],y[2])>.3*min(x[2]-x[1],y[2]-y[1]) and lap(x[3],x[4],y[3],y[4])>.2*min(x[4]-x[3],y[4]-y[3]) for y in keep): drop.add(id(x)); C['awning in an awning']+=1; continue
        for y in keep:   # only the ends meet
            if lap(x[1],x[2],y[1],y[2])>.02 and lap(x[3],x[4],y[3],y[4])>.05 and not txt(x):
                if x[1]<y[1]: x[2]=r2(y[1]-.02)
                else: x[1]=r2(y[2]+.02)
        if x[2]-x[1]<.5: drop.add(id(x)); C['awning in an awning']+=1; continue
        ok=True
        for c in f['co']:
            b0,b1=c[3].get('z0',0),c[3].get('z1',0)
            if ok and lap(x[1],x[2],c[0],c[1])>.25 and lap(x[3],x[4],b0,b1)>.12: ok=lower(x,b0-.04,'awning in a bay')
        if ok and not txt(x):
            for s in sorted(S,key=lambda s:s[4]):
                if ok and lap(x[1],x[2],s[2],s[3])>.25*(s[3]-s[2]) and lap(x[3],x[4],s[4],s[5])>.15*(s[5]-s[4]):
                    ok=lower(x,s[4]-.05,'awning over a sign') if s[4]>x[3]+.1 else lower(x,x[3],'awning over a sign')
        if ok: keep.append(x)
    for s in S:
        for x in keep:
            if txt(x) and id(s) not in drop and lap(x[1],x[2],s[2],s[3])>.25*(s[3]-s[2]) and lap(x[3],x[4],s[4],s[5])>.3*(s[5]-s[4]):
                h=s[5]-s[4]
                if f['top']-x[4]>h+.3 and h<.8 and not any(w[0]/100<s[3] and w[1]/100>s[2] and w[2]/100<x[4]+h+.1 and w[3]/100>x[4]+.05 for w in f['W']): s[4],s[5]=r2(x[4]+.05),r2(x[4]+.05+h); C['sign raised over its awning']+=1
                else: drop.add(id(s)); C['sign behind an awning']+=1
        if s[1]!='let' or id(s) in drop: continue
        W=[w for w in f['W'] if lap(w[0]/100,w[1]/100,s[2],s[3])>.08 and lap(w[2]/100,w[3]/100,s[4],s[5])>.04]
        if not W: continue
        if any(w[0]/100<=s[2]+.1 and w[1]/100>=s[3]-.1 and w[2]/100<=s[4]+.1 and w[3]/100>=s[5]-.1 for w in W): C['letters on a window pane']+=1; continue
        h=s[5]-s[4]; free=lambda z:z>2 and z+h<f['top'] and not any(w[0]/100<s[3]+.02 and w[1]/100>s[2]-.02 and w[2]/100<z+h+.06 and w[3]/100>z-.06 for w in f['W']) and not any(g[1]<s[3] and g[2]>s[2] and g[4]>z-.02 for g in f['g']) and not any(y is not s and lap(y[2],y[3],s[2],s[3])>0 and lap(y[4],y[5],z,z+h)>0 for y in S) and not any(lap(y[1],y[2],s[2],s[3])>0 and lap(y[3],y[4],z,z+h)>0 for y in keep)
        Z=[s[4]+k*.05*e for k in range(1,19) for e in(-1,1) if free(s[4]+k*.05*e)]
        if Z: s[4],s[5]=r2(Z[0]),r2(Z[0]+h); C['letters moved off a window']+=1
        else:
            g=next((g for g in f['g'] if g[0] in 'sn' and g[1]<s[2]+.05 and g[2]>s[3]-.05 and g[4]-g[3]>h+.3),None)   # letters on the shop's glass
            if g: s[1]='vin'; s[5]=r2(g[4]-.12); s[4]=r2(s[5]-h); C['letters onto the shop glass']+=1
            else: C['letters over a window stay']+=1
    win=lambda l,r,b,t:any(w[0]/100<r and w[1]/100>l and w[2]/100<t and w[3]/100>b for w in f['W'])
    for k in [x for x in X if x[0]=='can']:   # a hard canopy: one cover at a place, and its lettering on its edge or clear of it
        if any(lap(k[1],k[2],x[1],x[2])>.4*min(k[2]-k[1],x[2]-x[1]) and lap(k[3]-.1,k[3]+k[4]+.1,x[3],x[4])>0 for x in keep): drop.add(id(k)); C['canopy in an awning']+=1; continue
        for s in S:
            if id(s) in drop or lap(s[2],s[3],k[1],k[2])<.15: continue
            h=s[5]-s[4]; o=lap(s[4],s[5],k[3],k[3]+k[4])
            if o<.02: continue
            if o>.6*h and len(s)>8: s[8]=r2(k[5]+.06); C['lettering onto the canopy edge']+=1; continue
            z=k[3]+k[4]+.03; z2=k[3]-h-.03
            if s[4]+s[5]<2*k[3] and z2>2.1: s[4],s[5]=r2(z2),r2(z2+h); C['sign clear of a canopy']+=1
            elif z+h<f['top']-.05 and not win(s[2],s[3],z+.04,z+h-.04): s[4],s[5]=r2(z),r2(z+h); C['sign clear of a canopy']+=1
            elif s[5]-z>.55*h: s[4]=r2(z); C['sign clear of a canopy']+=1
            elif s[4]-k[4]-.03>2.1: k[3]=r2(s[4]-k[4]-.03); C['canopy under its sign']+=1
            else: drop.add(id(s)); C['sign in a canopy']+=1
    for b in [x for x in X if x[0]=='blade']:   # a hanging sign does not cut through cloth
        for x in [*keep,*(s for s in S if id(s) not in drop)]:
            i=2 if x[0]=='sg' else 1; l,r,z0,z1=x[i:i+4]
            if not(l-.1<b[1]<r+.1 and lap(b[2],b[3],z0,z1)>.06): continue
            if b[1]-l<.16*(r-l) and r-b[1]>.8: x[i]=r2(b[1]+.14); C['cloth beside a hanging sign']+=1
            elif r-b[1]<.16*(r-l) and b[1]-l>.8: x[i+1]=r2(b[1]-.14); C['cloth beside a hanging sign']+=1
            elif b[3]-z1>.45: b[2]=r2(z1+.05); C['hanging sign above its awning']+=1
            else: h=b[3]-b[2]; b[2],b[3]=r2(z1+.05),r2(z1+.05+h); C['hanging sign above its awning']+=1
    f['x']=[x for x in X if id(x) not in drop]
def ends(f,C):   # nothing reaches past the corner where the next front begins; a shop keeps a post there, so that its room stays inside
    t=f.get('tr')
    if not t: return
    L=math.dist(f['a'],f['e']); A=lambda i:t[0]+i if t[2] else min(0,t[0]); B=lambda i:t[1]-i if t[3] else max(L,t[1])
    def cut(Q,i,k,ins,mn):
        o=[]
        for q in Q:
            e=ins(q); a,b=max(q[i]*k,A(e)),min(q[i+1]*k,B(e))
            if b-a<mn: C['part past a corner: dropped']+=1; continue
            if a>q[i]*k+.005 or b<q[i+1]*k-.005: q[i],q[i+1]=(round(a/k),round(b/k)) if k!=1 else (round(a,3),round(b,3)); C['part past a corner: cut']+=1
            o.append(q)
        return o
    f['W']=cut(f['W'],0,.01,lambda q:.1,.25); f['co']=cut(f['co'],0,1,lambda q:.02,.6); f['g']=cut(f['g'],1,1,lambda q:.27 if q[0] in 'sn' else .1,.6)
    for g in f['g']:
        for k in('d','d2'):
            v=g[5].get(k)
            if isinstance(v,list) and isinstance(v[0],(int,float)) and (v[0]<g[1] or v[1]>g[2]):
                w=min(v[1]-v[0],g[2]-g[1]-.04); u=min(max(v[0],g[1]+.02),g[2]-.02-w); v[0],v[1]=r2(u),r2(u+w)
    X=[]
    for x in f['x']:
        if x[0] in('cl','aw','sg'):
            i=2 if x[0]=='sg' else 1; w=x[i+1]-x[i]; a,b=A(.04),B(.04)
            if x[i]<a or x[i+1]>b:
                C['sign past a corner']+=1; w=min(w,b-a)
                if w<.25: continue
                if x[0]=='sg': u=min(max(x[i],a),b-w); x[i],x[i+1]=r2(u),r2(u+w)
                else: x[i],x[i+1]=r2(max(x[i],a)),r2(min(x[i+1],b))
                if x[i+1]-x[i]<.25: continue
        X.append(x)
    f['x']=X
def doubles(F,HAND,C):   # one wall, one front: twin records of one building and groups that overlap were built on top of each other
    import json,os
    AL=set(json.load(open('/home/user/sf/raw/alive.json'))); out=set(); g=collections.defaultdict(list)   # buildings that have a body of their own in the page
    for f in F:
        L=math.dist(f['a'],f['e']); n=int(L/8)+1
        for c in {(round((f['a'][0]+(f['e'][0]-f['a'][0])*i/n)/15),round((f['a'][1]+(f['e'][1]-f['a'][1])*i/n)/15)) for i in range(n+1)}: g[c].append(f)
    sc=lambda f:(f['k'] in HAND)*1e3+len(f['W'])+3*len(f['co'])+2*len(f['g'])+2*sum(x[0] in('sg','cl','blade') for x in f['x'])-15*bool(f.get('est')); seen=set()
    for (x,y),l in list(g.items()):
        M=[h for i in(-1,0,1) for j in(-1,0,1) for h in g.get((x+i,y+j),[])]
        for f in l:
            L=math.dist(f['a'],f['e']); t=((f['e'][0]-f['a'][0])/L,(f['e'][1]-f['a'][1])/L)
            for h in M:
                k=(f['k'],h['k'])
                if h is f or f['k'] in out or h['k'] in out or k in seen: continue
                l2=math.dist(h['a'],h['e']); u=[(p[0]-f['a'][0])*t[0]+(p[1]-f['a'][1])*t[1] for p in(h['a'],h['e'])]; d=[(p[0]-f['a'][0])*t[1]-(p[1]-f['a'][1])*t[0]+h['d']-f['d'] for p in(h['a'],h['e'])]
                if l2>L or u[1]-u[0]<.97*l2: continue   # h is the shorter one
                o=min(L,u[1])-max(0,u[0]); seen.add(k)
                if o<.4 or max(map(abs,d))>1.3 or abs(f['z0']-h['z0'])>1.2: continue
                df,dh=f['b'] not in AL,h['b'] not in AL
                if f['b']!=h['b'] and df!=dh and o>.85*l2:   # twins: the better reading stays, for the building that stands there
                    if l2>.9*L:
                        w=f if sc(f)>=sc(h) else h; z=h if w is f else f; out.add(z['k']); w['b']=h['b'] if df else f['b']; C['twin front']+=1
                    else: out.add((f if df else h)['k']); C['twin front']+=1
                    continue
                if df!=dh and o>.5*(L if df else l2): out.add((f if df else h)['k']); C['front of a twin']+=1; continue
                if max(map(abs,d))>.75 or abs(f['top']-h['top'])>3: continue   # a low front before a taller wall is no double
                if o>.8*l2:
                    if h['k'] not in HAND: out.add(h['k']); C['front within a front']+=1
                    continue
                a,b=h.get('tr') or [0,l2,0,0],None; a=list(a)
                if u[0]<L<u[1]: a[0]=round(L-u[0]+.01,3); a[2]=1
                elif u[0]<0<u[1]: a[1]=round(-u[0]-.01,3); a[3]=1
                else: continue
                if a[1]-a[0]>1: h['tr']=a; C['overlap cut']+=1
    F[:]=[f for f in F if f['k'] not in out]
def tidy(F,HAND=()):
    C=collections.Counter(); doubles(F,HAND,C); corners(F,C)
    for f in F:
        if f['k'] not in HAND: ends(f,C); signs(f,C)
    print('tidy',dict(C)); return F
