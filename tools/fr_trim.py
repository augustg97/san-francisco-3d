# where two fronts of one building meet at a corner, both end where their set-back walls really cross (tr = [from the left end, from the right end], metres)
import math
def trim(F):
    by={}; n=0
    for f in F: f.pop('tr',0); by.setdefault(f['b'],[]).append(f)
    fr=lambda f:(lambda l:((f['e'][0]-f['a'][0])/l,(f['e'][1]-f['a'][1])/l,l))(math.dist(f['a'],f['e']))
    for L in by.values():
        for A in L:
            for B in L:
                if A is B or math.dist(A['e'],B['a'])>.8: continue
                ax,ay,la=fr(A); bx,by_,lb=fr(B); c=ax*by_-ay*bx
                if c<.4: continue
                # x.nA=dA, x.nB=dB with n=(ty,-tx); measured from the corner
                n1,n2=(ay,-ax),(by_,-bx); D=n1[0]*n2[1]-n1[1]*n2[0]; dx,dy=B['a'][0]-A['e'][0],B['a'][1]-A['e'][1]; p=A['d']; q=B['d']+dx*n2[0]+dy*n2[1]
                x=((p*n2[1]-q*n1[1])/D,(n1[0]*q-n2[0]*p)/D); ea=x[0]*ax+x[1]*ay; sb=(x[0]-dx)*bx+(x[1]-dy)*by_
                if abs(ea)>2.6 or abs(sb)>2.6 or la+ea<1.5 or lb-sb<1.5: continue
                A.setdefault('tr',[0,0])[1]=round(ea,3); B.setdefault('tr',[0,0])[0]=round(sb,3); n+=1
    m=0
    for f in F:
        if 'tr' not in f: continue
        L=math.dist(f['a'],f['e']); a,b=f['tr'][0],L+f['tr'][1]; f['tr']=[round(a,3),round(b,3),int(f['tr'][0]!=0),int(f['tr'][1]!=0)]; lo,hi=a+.04,b-.04
        def cl(u0,u1,mn=.5):
            v0,v1=max(u0,lo),min(u1,hi); return None if v1-v0<min(mn,.6*(u1-u0)) else (round(v0,3),round(v1,3))
        def part(L_,i,k=1,mn=.5):
            nonlocal m; o=[]
            for q in L_:
                c=cl(q[i]*k,q[i+1]*k,mn)
                if c is None: m+=1; continue
                if c!=(round(q[i]*k,3),round(q[i+1]*k,3)): q[i],q[i+1]=(round(c[0]/k),round(c[1]/k)) if k!=1 else c; m+=1
                o.append(q)
            return o
        if f.get('W'): f['W']=part(f['W'],0,.01,.4)
        if f.get('co'): f['co']=part(f['co'],0,1,.6)
        if f.get('g'): f['g']=part(f['g'],1,1,.7)
        o=[]
        for q in f.get('x',[]):
            i={'crown':1,'run':2,'aw':1,'fe':1,'box':1,'sign':1}.get(q[0])
            if i is None or not isinstance(q[i],(int,float)) or not isinstance(q[i+1],(int,float)): o.append(q); continue
            if q[0] in('crown','run'):
                if q[i]<max(.35,a+.35) : q[i]=a
                if q[i+1]>min(L-.35,b-.35): q[i+1]=b
                if q[i+1]-q[i]>.3: o.append(q)
                continue
            c=cl(q[i],q[i+1],.02 if q[0]=='box' else .5)
            if c is None: m+=1; continue
            if q[0]!='sign': q[i],q[i+1]=c
            o.append(q)
        if 'x' in f: f['x']=o
    print(n,'corners trimmed',m,'parts cut or dropped')
