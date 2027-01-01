# crosswalks and stop lines, fitted as whole shapes on every leg of every corner: bars at one pitch between kerbs, or two lines across.  -> raw/st_cross.json ;  st_cross.py view x y out.png
import sys,os,json,math,functools,cv2,numpy as np,shapely,pickle
R='/home/user/sf/raw/'; PX=.08; SS=.16
road=shapely.from_wkb(pickle.load(open(R+'street.pkl','rb'))[0]); shapely.prepare(road)
@functools.lru_cache(10)
def tile(i,j):
    f=f'{R}st/{i}_{j}_'
    if not os.path.exists(f+'E.png') or not os.path.exists(f+'m.png'): return None
    E=(cv2.imread(f+'E.png').astype(np.float32)-60)/160; m=np.log(cv2.imread(f+'m.png').astype(np.float32)+10); C=cv2.imread(f+'C.png',0); r=(C==1).astype(np.float32); l=m.mean(-1); b=lambda a:cv2.GaussianBlur(a,(0,0),14); hp=(l-b(l*r)/(b(r)+1e-3))*(r>0); c=m[...,2]-m[...,0]; ch=(c-b(c*r)/(b(r)+1e-3))*(r>0)
    F=np.maximum(np.maximum(E[...,0],E[...,1]),np.clip(hp,-.3,.5)*.8); return np.dstack([np.clip(F,-.25,.5),ch,E[...,1]])
def samp(X,Y):
    out=np.zeros(X.shape+(3,),np.float32); I=((X+1400)//200).astype(int); J=((Y+1050)//200).astype(int)
    for i,j in set(zip(I.ravel().tolist(),J.ravel().tolist())):
        t=tile(i,j) if 0<=i<16 and 0<=j<12 else None
        if t is None: continue
        k=(I==i)&(J==j); q=cv2.remap(t,((X-(-1408+200*i))/PX-.5).astype(np.float32),((-1050+200*j+208-Y)/PX-.5).astype(np.float32),1,borderValue=0); out[k]=q[k]
    return out
M=[s for s in json.load(open('/home/user/sf/site/data/meta.json'))['streets'] if not s[7] and s[1]>=4.5 and not any(q in s[0] for q in('Tunnel','Ramp','Skyway','Highway','I-80','Freeway'))]
ND={}
for s in M:
    p=np.array(s[3]).reshape(-1,2)/10
    for q,n,sg in((p,s[4],1),(p[::-1],s[5],-1)):
        l=np.r_[0,np.hypot(*np.diff(q,axis=0).T).cumsum()]; a=np.array([np.interp(min(d,l[-1]),l,q[:,k]) for d in(0,) for k in(0,1)]); b=np.array([np.interp(min(22,l[-1]),l,q[:,k]) for k in(0,1)]); d=b-a
        if l[-1]>9: ND.setdefault(n,[]).append(dict(c=a,t=d/np.hypot(*d),w=s[1],len=l[-1],ow=(s[6] or 0)*sg,n=s[0]))   # ow>0: traffic runs away from the corner
def fit(leg,back,ct,big=False):
    c,t,hw=leg['c'],leg['t'],leg['w']/2; n=np.array([-t[1],t[0]]); sk0=float(np.clip(-(ct@t)/(ct@n) if abs(ct@n)>.5 else 0,-.6,.6)) if ct is not None else 0.; sk0=-sk0
    U=np.arange(max(1.,back-3),min(back+(24 if big else 13),leg['len']*.62),SS); V=np.arange(-hw+.3,hw-.29,SS)
    if len(U)<20 or len(V)<20: return None
    B=None; lines=None; Ps=np.arange(1.2,2.9,.04) if big else np.arange(.84,1.75,.03)
    for sk in(np.linspace(-1.1,1.1,23) if big else (sk0-.08,sk0-.04,sk0,sk0+.04,sk0+.08)):
        uu=U[:,None]+sk*V[None]; X=c[0]+t[0]*uu+n[0]*V; Y=c[1]+t[1]*uu+n[1]*V; I=samp(X,Y); F=I[...,0]; seen=(F!=0); G=F-F.mean(1,keepdims=True)
        for rot in((-.12,-.06,0.,.06,.12) if big else (-.04,0.,.04)):   # bars may lean a little against the street
            z=np.stack([(G*np.exp(-2j*np.pi*(V[None]+rot*(U[:,None]-back-3))/p)).mean(1) for p in Ps],1)   # rows x pitch
            for ip,p in enumerate(Ps):
                c1=np.r_[0,np.cumsum(z[:,ip])]
                for L in((3.6,4.8,6.,7.5) if big else (2.4,2.8,3.2,3.6,4.2,4.8,5.6)):
                    k=int(L/SS)
                    if k>=len(U): break
                    A=np.abs(c1[k:]-c1[:-k])/k; q=A*L**.62; a=int(q.argmax())
                    if B is None or q[a]>B[0]: B=(float(q[a]),float(A[a]),sk,rot,float(p),L,a,I,float(np.angle(c1[a+k]-c1[a])))
        pr=np.median(F,1); cov=(F>.1).mean(1)
        if lines is None or cov.max()>lines[1].max()+.02: lines=(pr,cov)
    return B,U,V,lines
def corner(L):
    out=[]
    for a in L:
        cr=[b for b in L if b is not a and abs(a['t'][0]*b['t'][1]-a['t'][1]*b['t'][0])>.45]
        if not cr or a['w']<5.5: continue
        big=any(q['n']=='Market Street' for q in L); b=max(cr,key=lambda b:b['w']); r=fit(a,min(b['w']/2,9) if big else b['w']/2,b['t'],big)
        if r is None or r[0] is None: continue
        bk=min(b['w']/2,9) if big else b['w']/2; B,U,V,_=r; q,A,sk,rot,p,Lb,i0,I,ph=B; k=int(Lb/SS); u0=U[i0]; F=I[i0:i0+k,:,0]; c,t=a['c'],a['t']; n=np.array([-t[1],t[0]]); hw=a['w']/2; um=u0+Lb/2; W=lambda u,v:(c+t*(u+sk*v)+n*v)
        rec=dict(n=a['n'],A=round(A,3),q=round(q,3),p=round(p,2),L=Lb)
        if A>(.05 if big else .034) and q>.085:
            uu=U[i0:i0+k]; phs=((V[None]+rot*(uu[:,None]-bk-3))/p+ph/(2*np.pi)+.5)%1-.5; bar=np.abs(phs)<.2; gap=np.abs(phs)>.38; fold=np.array([F[(np.abs(phs)>=e)&(np.abs(phs)<e+.05)].mean() for e in np.arange(0,.5,.05)]); con=F[bar].mean()-F[gap].mean(); rec['con']=round(float(con),3); duty=2*(np.argmax(np.r_[fold<(fold[:2].mean()+fold[-2:].mean())/2,True])*.05); wd=float(np.clip(duty*p,.3,.72 if p<1.75 else .95)); ch=I[i0:i0+k,:,1]; yel=float(ch[bar].mean()-ch[gap].mean())>.085 or float(I[i0:i0+k,:,2][bar].mean())>.12
            e=int(.25/SS); g=lambda z:z[np.broadcast_to(gap[:len(z)],z.shape)].mean() if len(z) else 0; ends=[]
            for s,rows in((0,range(max(0,i0-3),i0+4)),(1,range(i0+k-4,min(len(U),i0+k+3)))): prf=[np.where(np.abs(((V+rot*(U[x]-bk-3))/p+ph/(2*np.pi)+.5)%1-.5)>.36,I[x,:,0],np.nan) for x in rows]; prf=np.nanmean(prf,1); ends.append(bool(prf.max()-F[gap].mean()>.42*con))
            bars=[]
            for m in range(-40,41):
                f=lambda u,dv:(m-ph/(2*np.pi))*p-rot*(u-bk-3)+dv
                if abs(f(um,0))>hw-.42: continue
                bars.append([W(u,f(u,s*wd/2)).round(3).tolist() for u,s in((u0,-1),(u0+Lb,-1),(u0+Lb,1),(u0,1))])
            bl=[[W(u,-hw+.2).round(3).tolist(),W(u,hw-.2).round(3).tolist()] for u,on in((u0+.1,ends[0]),(u0+Lb-.1,ends[1])) if on]; out.append(dict(rec,k='bars',y=yel,bars=bars,wd=wd,lines=bl,zone=[W(u,v).round(2).tolist() for u,v in((u0-.5,-hw),(u0+Lb+.5,-hw),(u0+Lb+.5,hw),(u0-.5,hw))])); far=u0+Lb
        else:
            F=I[...,0]; rm=cv2.blur(np.minimum(F,.3).mean(1,keepdims=True),(1,2)).ravel(); cv_=cv2.blur((F>.07).mean(1,keepdims=True).astype(np.float32),(1,2)).ravel(); lo=cv2.blur(rm[:,None],(1,13)).ravel(); s=rm-lo; best=None
            for d in np.arange(2.2,5.3,.08):
                k=int(d/SS)
                if k>=len(s)-2: break
                z=np.minimum(s[:-k],s[k:]); z=np.where(np.minimum(cv_[:-k],cv_[k:])>.42,z,0); x=int(z.argmax())
                if best is None or z[x]>best[0]: best=(float(z[x]),x,k)
            rec['ln']=round(best[0],3) if best else 0
            if best and best[0]>.05 and not big:
                x,k=best[1:]; u1,u2=U[x],U[x+k]; ch=I[...,1]; yel=float((ch[x]+ch[x+k]).mean()/2-ch.mean())>.07; out.append(dict(rec,k='lines',y=yel,bars=[],wd=.3,lines=[[W(u,-hw+.2).round(3).tolist(),W(u,hw-.2).round(3).tolist()] for u in(u1,u2)],zone=[W(u,v).round(2).tolist() for u,v in((u1-.4,-hw),(u2+.4,-hw),(u2+.4,hw),(u1-.4,hw))])); far=u2
            else: out.append(dict(rec,k='none')); far=b['w']/2+1.
        # the stop line behind it, on the side that drives toward the corner
        if a['ow']<=0 and not big:
            side=(V>0.) if a['ow']==0 else np.ones(len(V),bool); side&=np.abs(V)<hw-.6; F=np.minimum(I[...,0],.3)[:,side]; rm=F.mean(1); cv_=(I[...,0][:,side]>.07).mean(1); s=cv2.blur(rm[:,None],(1,2)).ravel()-cv2.blur(rm[:,None],(1,13)).ravel(); ok=(U>far+.7)&(U<far+5.5)&(cv_>.5); s=np.where(ok,s,0)
            if s.max()>.055: u=U[int(s.argmax())]; vv=(.15,hw-.3) if a['ow']==0 else (-hw+.3,hw-.3); out[-1]['stop']=[W(u,v).round(3).tolist() for v in vv]
    return out
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as PP
    if len(sys.argv)>1 and sys.argv[1]=='view':
        x,y=map(float,sys.argv[2:4]); n=min(ND,key=lambda n:np.hypot(*(ND[n][0]['c']-[x,y])) if len(ND[n])>2 else 1e9); c=ND[n][0]['c']; O=corner(ND[n]); print([{k:v for k,v in o.items() if k not in('bars','lines','zone')} for o in O])
        w=26; X,Y=np.meshgrid(c[0]-w+(np.arange(650)+.5)*.08,c[1]+w-(np.arange(650)+.5)*.08); I=samp(X,Y); a=np.clip(I[...,0]*380+80,0,255).astype(np.uint8); a=cv2.cvtColor(a,cv2.COLOR_GRAY2BGR); b=(a*.4).astype(np.uint8); g=lambda q:np.round((np.array(q)-[c[0]-w,c[1]+w])*[16/.08,-16/.08]).astype(np.int32)
        for o in O:
            col=(0,210,255) if o.get('y') else (255,255,255)
            for q in o.get('bars',[]): cv2.fillPoly(b,[g(q)],col,cv2.LINE_AA,4)
            for q in o.get('lines',[]): cv2.polylines(b,[g(q)],False,col,3,cv2.LINE_AA,4)
            if 'stop' in o: cv2.polylines(b,[g(o['stop'])],False,(120,120,255),3,cv2.LINE_AA,4)
        cv2.imwrite(sys.argv[4],np.hstack([a,b])); sys.exit()
    K=[n for n in ND if len(ND[n])>2 and -1400<ND[n][0]['c'][0]<1700]; K.sort(key=lambda n:(ND[n][0]['c'][0]//200,ND[n][0]['c'][1]//200))
    with PP(3) as ex: O=[o for r in ex.map(corner,[ND[n] for n in K],chunksize=12) for o in r]
    json.dump(O,open(R+'st_cross.json','w')); from collections import Counter; print(len(K),'corners',Counter(o['k'] for o in O),'stop lines',sum('stop' in o for o in O),'yellow',sum(bool(o.get('y')) for o in O))
