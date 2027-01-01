# People for the streets from MakeHuman's body data and its own clothes, shoes and hair (all CC0 since 2020, LICENSE.md of the MakeHuman project).
# Each person: a body by sex, age, origin, build and height; clothes laid on it; arms lowered; a small picture of their own; weights for the walk. Output raw/people/<n>.json for people_pack.mjs.
import json,sys,math,numpy as np,cv2,functools
from scipy.spatial import cKDTree
import sys as _s; _s.path.insert(0,'/home/user/sf/tools'); import people_wear as PW
D='/home/user/sf/raw/mh/x/package/public/data/'; OUT='/home/user/sf/raw/people/'
T=np.memmap(D+'targets/targets.bin',np.int16,'r').reshape(1258,-1,3); NM={k[len('data/targets/'):-7]:i for i,k in enumerate(sorted(json.load(open(D+'../../src/json/targets/target-list.json'))['targets']))}
def mesh(j):
    F=j['faces']; i=0; Q=[]; UVI=[]; M=[]; uv=np.array(j['uvs'][0]).reshape(-1,2)
    while i<len(F):
        t=F[i]; n=4 if t&1 else 3; v=F[i+1:i+1+n]; m=F[i+1+n]; w=F[i+2+n:i+2+2*n]; i+=2+2*n
        for a in ((0,1,2),(0,2,3)) if n==4 else ((0,1,2),): Q.append([v[k] for k in a]); UVI.append([w[k] for k in a]); M.append(m)
    return np.array(Q),np.array(UVI),np.array(M),uv
B=json.load(open(D+'models/human_full_size.json')); BV=np.array(B['vertices'],float).reshape(-1,3); BF,BU,BM,Buv=mesh(B); MN=[m['DbgName'] for m in B['materials']]; BN=[b['name'] for b in B['bones']]; BSI=np.array(B['skinIndices']).reshape(-1,4); BSW=np.array(B['skinWeights']).reshape(-1,4)
JV={MN[m][6:]:np.unique(BF[BM==m]) for m in range(len(MN)) if MN[m].startswith('joint-')}
@functools.lru_cache(None)
def proxy(kind,n):
    j=json.load(open(D+f'proxies/{kind}/{n}/{n}.json')); return dict(n=n,ref=np.array(j['ref_vIdxs']),w=np.array(j['weights'],float).reshape(-1,3),o=np.array(j['offsets'],float),m=mesh(j),si=np.array(j['skinIndices']).reshape(len(j['ref_vIdxs']),-1),sw=np.array(j['skinWeights'],float).reshape(len(j['ref_vIdxs']),-1),bn=[b['name'] for b in j['bones']],tex=D+f"proxies/{kind}/{n}/"+j['materials'][0].get('mapDiffuse',''))
def fac(names,si,sw):
    # share of each vertex that follows hip, knee, foot, shoulder, elbow, and which side
    f=np.zeros((len(names),6))
    for i,n in enumerate(names):
        b=n.replace('____head',''); s=1 if b.endswith('.L') else -1 if b.endswith('.R') else 0; b=b[:-2] if s else b
        if b.startswith('upperleg01'): f[i,0]=.55
        elif b.startswith(('upperleg','lowerleg','foot','toe')): f[i,0]=1
        if b.startswith(('lowerleg','foot','toe')): f[i,1]=1
        if b.startswith(('foot','toe')): f[i,2]=1
        if b.startswith('shoulder'): f[i,3]=.08
        if b.startswith(('upperarm','lowerarm','wrist','finger','metacarpal')): f[i,3]=1
        if b.startswith(('lowerarm','wrist','finger','metacarpal')): f[i,4]=1
        f[i,5]=s
    return (f[si]*sw[...,None]).sum(1)/np.maximum(sw.sum(1),1e-6)[:,None]
def body(p):
    y=p['age']; A={'baby':(10-y)/9,'child':1-(10-y)/9} if y<10 else {'child':(25-y)/15,'young':1-(25-y)/15} if y<25 else {'young':(90-y)/65,'old':1-(90-y)/65}
    g=p['g']; G={'male':g,'female':1-g}; m=p.get('m',.5); w=p.get('w',.5); tri=lambda v,a,b,c:{a:max(0,1-2*v),b:1-abs(2*v-1),c:max(0,2*v-1)}; MU=tri(m,'minmuscle','averagemuscle','maxmuscle'); WE=tri(w,'minweight','averageweight','maxweight'); V=BV.copy(); h=p.get('h',.5)
    def add(n,k):
        if k>.001 and n in NM: V[:]+=k*T[NM[n]]*1e-3
    for a,ka in A.items():
        for s,ks in G.items():
            for r,kr in p['r'].items(): add(f'macrodetails/{r}-{s}-{a}',ka*ks*kr)
            for mu,km in MU.items():
                for we,kw in WE.items():
                    k=ka*ks*km*kw; add(f'macrodetails/universal-{s}-{a}-{mu}-{we}',k); add(f'macrodetails/proportions/{s}-{a}-{mu}-{we}-idealproportions',k*.45); add(f"macrodetails/height/{s}-{a}-{mu}-{we}-{'max' if h>.5 else 'min'}height",k*abs(2*h-1))
    for n,k in p.get('t',{}).items(): add(n,k)
    return V
def fit(P,V):
    s=(V[JV['l-shoulder']].mean(0)[0]-V[JV['r-shoulder']].mean(0)[0])/(BV[JV['l-shoulder']].mean(0)[0]-BV[JV['r-shoulder']].mean(0)[0]); s=.4+.6*s
    return (V[P['ref']]*P['w'][...,None]).sum(1)+P['o']*s
def rot(X,c,ax,a,w):
    # turns points about an axis through c by a part w of the angle
    a=a*w; x=X-c; co,si=np.cos(a),np.sin(a); i,j=[(1,2),(2,0),(0,1)][ax]; o=x.copy(); o[:,i]=x[:,i]*co-x[:,j]*si; o[:,j]=x[:,i]*si+x[:,j]*co; return o+c
def spin(X,c,d,a,w):
    # turns points about any axis d through c
    d=d/np.linalg.norm(d); a=(a*w)[:,None]; x=X-c; return x*np.cos(a)+np.cross(d,x)*np.sin(a)+d*(x@d)[:,None]*(1-np.cos(a))+c
def plain(im):
    # the makers' badge and orange piping go; the cloth under them is filled in
    a=im[...,:3].astype(int); o=((a[...,0]>a[...,2]-5)&(a[...,0]>120)&(a[...,0]>a[...,1]+12)).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(cv2.dilate(o,np.ones((3,3),np.uint8))); m=cv2.dilate(o,np.ones((9,9),np.uint8))
    for i in range(1,n):
        x,y,w,h,q=st[i]
        if 12<w<90 and 12<h<90 and y<250 and .5<w/h<2: r=int(max(w,h)*.85); cx,cy=x+w//2,y+h//2; cv2.circle(m,(cx,cy),r,1,-1)
    m[270:]=0; H=im.shape[0]
    big=cv2.medianBlur(im[...,:3].copy(),5); f=cv2.inpaint(big,m,5,cv2.INPAINT_TELEA); rng=np.random.default_rng(1); f=np.clip(f+cv2.GaussianBlur(rng.normal(0,9,im.shape[:2]),(0,0),1.1)[...,None],0,255); o=im.copy(); o[...,:3]=np.where(m[...,None]>0,f,im[...,:3]).astype(np.uint8); return o
def pattern(im,kind,c2,up=1):
    # stripes and checks woven in, with the folds kept
    c=np.array([int(c2[k:k+2],16) for k in(1,3,5)],np.float32); H,W=im.shape[:2]; y,x=np.mgrid[:H,:W]; u,v=(x,y) if up else (y,x)
    m={'stripe':((v%22)<8)*.85,'thin':((v%9)<2)*.7,'check':((v%26)<11)*.42+((u%26)<11)*.42,'block':(v>H*.2)*(v<H*.27)*.9}[kind][...,None]; a=im[...,:3].astype(np.float32); l=a.mean(-1,keepdims=True); l=l/max(np.median(l),20); o=im.copy(); o[...,:3]=np.clip(a*(1-m)+c*np.clip(l,.4,1.4)*m,0,255); return o
def charts(F,U):
    # connected pieces of the unwrapped surface
    import scipy.sparse as sp; n=U.max()+1; g=sp.coo_matrix((np.ones(len(F)*2),(np.r_[U[:,0],U[:,1]],np.r_[U[:,1],U[:,2]])),(n,n)); _,l=sp.csgraph.connected_components(g,directed=False); return l[U[:,0]]
def tint(im,c,keep=.0):
    # the cloth takes a new colour and keeps its folds and seams
    c=np.array([int(c[k:k+2],16) for k in(1,3,5)],np.float32); a=im[...,:3].astype(np.float32); l=a@np.float32([.3,.59,.11]); m=np.percentile(l[im[...,3]>128],60) if (im[...,3]>128).any() else 128; m=max(m,20); r=np.clip(l/m,0,1.7)[...,None]; o=im.copy(); br=np.clip((l/m-2.6)/.8,0,1)[...,None]*(m<70); o[...,:3]=np.clip((c*np.power(r,.85)*(1-keep)+a*keep)*(1-br)+a*br,0,255); return o
def img(f):
    a=cv2.imread(f,cv2.IMREAD_UNCHANGED); a=cv2.cvtColor(a,cv2.COLOR_BGRA2RGBA) if a.shape[2]==4 else np.dstack([a[...,::-1],np.full(a.shape[:2],255,np.uint8)]); return a
def skin(p):
    s='male' if p['g']>.5 else 'female'; o=0
    for r,k in p['r'].items():
        y=p['age']; y2=(0,1) if y<30 else ((y-30)/22,0) if y<52 else (1,1); L=['young','middleage'] if y<52 else ['middleage','old']; t=0 if y<30 else (y-30)/22 if y<52 else min(1,(y-52)/20)
        for a,ka in zip(L,(1-t,t)):
            if ka*k<.01: continue
            import glob; f=sorted(q for q in glob.glob(D+f'skins/{a}_{r}_{s}/textures/*diffuse*.png') if 'suit' not in q); o=o+k*ka*img(f[0]).astype(np.float32)
    o=np.clip(o,0,255); o[...,:3]=np.clip(o[...,:3]*np.float32(p.get('tone',(1,1,1))),0,255); return o
SZ=512; CURL=1.; TWI=1.15
def bake(n,p):
    p['_tint']=lambda im,c:tint(im,c,p.get('keep',.08))
    V=body(p); parts=[]; cl=[proxy('clothes',c) for c in p['c']]; CV=[fit(P,V) for P in cl]; top=p.get('top'); bot=p.get('bot')
    f=np.array([0]); keep=np.isin(BM,[MN.index('body')]); bf,bu=BF[keep],BU[keep]; tr=cKDTree(np.concatenate(CV)); d,_=tr.query(V); wf=fac(BN,BSI,BSW); 
    head=np.array([('head' in b.replace('____head','') or b.startswith(('jaw','oris','levator','special','temporalis','oculi','risorius','orbicularis','tongue','eye'))) for b in BN]); hs=(head[BSI]*BSW).sum(1); hand=np.array([b.startswith(('wrist','finger','metacarpal')) for b in BN]); ha=(hand[BSI]*BSW).sum(1)
    hid=(d<.42)&(hs<.5)&(ha<.45)
    ft=np.array([b.startswith(('foot','toe')) for b in BN]); hid|=(ft[BSI]*BSW).sum(1)>.3
    vis=np.unique(bf[~hid[bf].any(1)]); dv,_=cKDTree(V[vis]).query(V); N=np.zeros_like(V); fn=np.cross(V[bf[:,1]]-V[bf[:,0]],V[bf[:,2]]-V[bf[:,0]])
    for q in range(3): np.add.at(N,bf[:,q],fn)
    N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]; sh=(ha<.3)&(hs<.5); V=V-N*(np.clip(dv/.3,0,1)*.13*(dv>0)*sh)[:,None]; hid&=dv>.75
    ok=~hid[bf].all(1); bf,bu=bf[ok],bu[ok]
    # inside of the mouth is never seen: faces whose picture lies there are dropped by looking for backs deep in the head
    V0=V
    lv=np.zeros(len(BN)); fi=np.zeros(len(BN),int)
    for i,b in enumerate(BN):
        if b.startswith('finger'): fi[i]=int(b[6]); lv[i]=int(b[8])
    H=V.copy()
    for s_,L in((1,'l'),(-1,'r')):
        kn=lambda f,k: V0[JV[f'{L}-finger-{f}-{k}']].mean(0); ax=kn(5,1)-kn(2,1); sd=(V0[:,0]*s_>0)
        for f_ in range(2,6):
            for k_ in(3,2,1): m_=((fi==f_)&(lv>=k_)); ww_=(m_[BSI]*BSW).sum(1)*sd; H=spin(H,kn(f_,k_),ax*s_,CURL*(.30+.05*f_),ww_)
    sk_=skin(p); sk_=PW.face_paint(sk_,V0,bf,bu,Buv,JV,p.get('bc',p['hc']),p.get('beard',0),p.get('buzz',0)) if p.get('beard') or p.get('buzz') else sk_; parts.append((H,bf,bu,Buv,sk_,wf,'skin',(hs>.6)))
    for P,X in zip(cl,CV):
        q=img(P['tex']); q=plain(q) if P['n'][-6:] in('suit02','suit04','suit06') or P['n'] in('female_casualsuit01','female_sportsuit01') else q; w=fac(P['bn'],P['si'],P['sw']); parts.append((X,P['m'][0],P['m'][1],P['m'][3],q,w,'shoe' if P['n'].startswith('shoes') else 'hat' if 'fedora' in P['n'] else 'cloth',None))
    for i_,q_ in enumerate(parts):
        if q_[6]!='shoe': continue
        X=q_[0].copy()
        for L in 'lr':
            an,kn_=V[JV[L+'-ankle']].mean(0),V[JV[L+'-knee']].mean(0); t=(X[:,1]-an[1])/(kn_[1]-an[1]); m_=(t>.02)&((X[:,0]>0)==(an[0]>0)); c=an+(kn_-an)*t[:,None]; X[m_]=c[m_]+(X[m_]-c[m_])*(1-.22*np.clip(t[m_]/.08,0,1))[:,None]*[1,0,1]+[0,0,0]; X[m_,1]=q_[0][m_,1]
        parts[i_]=(X,)+q_[1:]
    e=proxy('eyes','Low-Poly'); parts.append((fit(e,V),e['m'][0],e['m'][1],e['m'][3],img(D+f"proxies/eyes/Low-Poly/textures/{p.get('eye','brown')}_eye.png"),fac(e['bn'],e['si'],e['sw']),'eye',None))
    b=proxy('eyebrows',p.get('brow','eyebrow001')); parts.append((fit(b,V),b['m'][0],b['m'][1],b['m'][3],tint(img(b['tex']),p['hc'],.1),fac(b['bn'],b['si'],b['sw']),'brow',None))
    if p.get('hair'): h=proxy('hair',p['hair']); parts.append((fit(h,V),h['m'][0],h['m'][1],h['m'][3],np.dstack([np.minimum(tint(img(h['tex']),p['hc'],.05)[...,:3],np.clip(np.array([int(p['hc'][k:k+2],16) for k in(1,3,5)])*1.9+14,0,235).astype(np.uint8)),img(h['tex'])[...,3]]),fac(h['bn'],h['si'],h['sw']),'hair',None))
    if p.get('puff'): parts=[PW.puff(q_,None,p['puff']) if q_[6]=='cloth' else q_ for q_ in parts]
    parts+=PW.wear(p,V0,parts,JV,wf,hs,np.unique(BF[np.isin(BM,[MN.index('body')])]))
    J={k:V[JV[k]].mean(0) for k in('l-shoulder','l-elbow','l-hand','l-upper-leg','l-knee','l-ankle','r-shoulder','r-upper-leg')}
    a=J['l-elbow']-J['l-shoulder']; down=math.atan2(a[0],-a[1])-p.get('arm',.13); g0=min(x[0][np.unique(x[1]),1].min() for x in parts); le=J['l-knee']-J['l-upper-leg']; lg=math.atan2(le[0],-le[1])-.035
    El=rot(J['l-elbow'][None],J['l-shoulder'],2,-down,np.ones(1))[0]; Wr=rot(J['l-hand'][None],J['l-shoulder'],2,-down,np.ones(1))[0]; fv=Wr-El; fd=math.atan2(fv[0],-fv[1])-.03; fz=math.atan2(fv[2],-fv[1]); TW=TWI
    hy=[x[0][:,1].min() for x in parts if x[6]=='hat']
    if hy: parts=[(a[0],a[1][a[0][a[1],1].min(1)<hy[0]+.35],a[2][a[0][a[1],1].min(1)<hy[0]+.35])+a[3:] if a[6]=='hair' else a for a in parts]
    out=[]; tall=max(x[0][np.unique(x[1]),1].max() for x in parts if x[6]=='skin')-g0; sc=p['cm']/100/tall
    for X,F,U,uv,im,w,k,hd in parts:
        X=X.copy()
        for s,m in((1,'l'),(-1,'r')):
            q=np.clip(w[:,5]*s,0,1)>0; c=J['l-shoulder']*[s,1,1]; h=J['l-upper-leg']*[s,1,1]; ww=w[:,3]*q; X=rot(X,c,2,-s*down,ww); dd=X-c; mm=np.clip((dd[:,1]+.1)/.5,0,1)*np.clip((dd[:,0]*s+.35)/.5,0,1)*(np.linalg.norm(dd,axis=1)<2.2)*q; X=c+dd*(1-mm[:,None]*[.37,.32,.1]); mir=[s,1,1]; el=El*mir; wr=Wr*mir; we=w[:,4]*q; tw=np.clip((X-el)@(wr-el)/((wr-el)@(wr-el)),0,1)*we; X=spin(X,el,wr-el,s*TW,tw); X=rot(X,el,2,-s*fd,we); X=rot(X,el,0,fz-.2,we); X=rot(X,h,2,-s*lg,w[:,0]*q)
        out.append((X,F,U,uv,im,w,k,hd))
    out+=PW.carried(p,out)
    # pictures: every chart gets room by its size on the body, faces more than legs
    CH=[]
    for t,(X,F,U,uv,im,w,k,hd) in enumerate(out):
        L=charts(F,U)
        for c in np.unique(L):
            I=np.where(L==c)[0]; u=uv[U[I]]; lo,hi=u.reshape(-1,2).min(0),u.reshape(-1,2).max(0); a3=np.linalg.norm(np.cross(X[F[I,1]]-X[F[I,0]],X[F[I,2]]-X[F[I,0]]),axis=1).sum()/2; ea,eb=u[:,1]-u[:,0],u[:,2]-u[:,0]; au=abs(ea[:,0]*eb[:,1]-ea[:,1]*eb[:,0]).sum()/2
            if a3<1e-4 or au<1e-9: continue
            kf=1.
            if k=='skin':
                c_=u.mean(1); px=im[np.clip(((1-c_[:,1])*im.shape[0]).astype(int),0,511),np.clip((c_[:,0]*im.shape[1]).astype(int),0,511),:3].astype(float).mean(0)
                if px[0]-px[1]>62 and px[1]<118 and X[F[I],1].min()>J['l-shoulder'][1] and len(I)<2500: continue
            if k=='skin' and hd[F[I]].mean()>.4: kf=1.9
            CH.append(dict(t=t,I=I,lo=lo,hi=hi,d=math.sqrt(a3/au)*kf*(.75 if k=='shoe' else .8 if k=='hair' else 1.9 if k=='eye' else 3. if k=='brow' else 1),k=k,y=float(X[F[I],1].mean()),w=w[F[I]].mean((0,1))))
    def pack(s):
        R=sorted([(max(3,int((c['hi'][1]-c['lo'][1])*c['d']*s)+3),max(3,int((c['hi'][0]-c['lo'][0])*c['d']*s)+3),i) for i,c in enumerate(CH)],reverse=True); sky=np.zeros(SZ,int); P={}
        for h,w,i in R:
            if w>SZ: return None
            m=[sky[x:x+w].max() for x in range(0,SZ-w+1,2)]; x=int(np.argmin(m))*2; y=m[x//2]
            if y+h>SZ: return None
            sky[x:x+w]=y+h; P[i]=(x,y,w,h)
        return P
    lo,hi=1,400.
    for _ in range(14):
        md=(lo+hi)/2
        if pack(md): lo=md
        else: hi=md
    P=pack(lo); AT=np.zeros((SZ,SZ,4),np.uint8); vv=[];uu=[];ww=[];kk=[];idx=[]; base=0; hipy=J['l-upper-leg'][1]
    for i,c in enumerate(CH):
        x,y,w,h=P[i]; X,F,U,uv,im,wt,k,hd=out[c['t']]; im=im.astype(np.uint8) if im.dtype!=np.uint8 else im; H,W=im.shape[:2]; S=[c['d']*lo*0+(w-3)/max(1e-6,(c['hi'][0]-c['lo'][0])),(h-3)/max(1e-6,(c['hi'][1]-c['lo'][1]))]
        if k=='cloth':
            leg=c['w'][0]>.3; col=bot if leg else top
            if col: im=tint(im,col,p.get('keep',.08))
            if not leg and p.get('pat'): im=pattern(im,*p['pat'],up=p['g']>.5)
        if k=='shoe' and p.get('sc'): im=tint(im,p['sc'],.3)
        gx,gy=np.meshgrid((np.arange(w)-1.5)/S[0]+c['lo'][0],c['hi'][1]-(np.arange(h)-1.5)/S[1]); r=W/max(S[0],1e-3); q=im
        if not np.isfinite(r) or r>200: print('odd chart',k,c['lo'],c['hi'],P[i]); r=1
        if r>1.5: b=int(round(r)); q=cv2.blur(im,(b,b))
        AT[y:y+h,x:x+w]=cv2.remap(q,(gx*W-.5).astype(np.float32),((1-gy)*H-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if k in('skin','cloth','shoe','hat','eye','cloth0','extra'): AT[y:y+h,x:x+w,3]=255
        f=F[c['I']]; u=U[c['I']]; key,inv=np.unique(np.stack([f.ravel(),u.ravel()],1),axis=0,return_inverse=True); inv=inv.ravel(); vv.append(X[key[:,0]]); q=uv[key[:,1]]; uu.append(np.stack([(q[:,0]-c['lo'][0])*S[0]+x+1.5,(c['hi'][1]-q[:,1])*S[1]+y+1.5],1)/SZ); ww.append(wt[key[:,0]]); kk+= [dict(skin=0,cloth=1,cloth0=1,extra=1,lens=3,shoe=2,hat=1,eye=3,brow=4,hair=5)[k]]*len(key); idx.append(inv.reshape(-1,3)+base); base+=len(key)
    X=np.concatenate(vv); X=np.stack([X[:,2],X[:,1]-g0,-X[:,0]],1)*sc; j=lambda k:[round(float(v),4) for v in ((J[k][2])*sc,(J[k][1]-g0)*sc,J[k][0]*sc)]; W=np.concatenate(ww)
    # the knee and elbow after the limbs were straightened
    def turned(k,c,a): x=rot(J[k][None],J[c],2,-a,np.ones(1))[0]; return [round(float(v),4) for v in (x[2]*sc,(x[1]-g0)*sc,x[0]*sc)]
    json.dump(dict(n=n,v=X.round(4).ravel().tolist(),u=np.concatenate(uu).round(5).ravel().tolist(),w=W.round(3).ravel().tolist(),k=kk,i=np.concatenate(idx).ravel().tolist(),j=dict(hip=j('l-upper-leg'),knee=turned('l-knee','l-upper-leg',lg),ank=turned('l-ankle','l-upper-leg',lg),sh=j('l-shoulder'),el=turned('l-elbow','l-shoulder',down)),cm=p['cm'],age=p['age']),open(OUT+f'{n}.json','w')); cv2.imwrite(OUT+f'{n}.png',cv2.cvtColor(AT,cv2.COLOR_RGBA2BGRA)); return len(X),sum(len(q) for q in idx),round(lo,1)
from people_list import PEOPLE
if __name__=='__main__':
    for n,p in enumerate(PEOPLE):
        if len(sys.argv)>1 and (n%int(sys.argv[1].split('/')[1])!=int(sys.argv[1].split('/')[0]) if '/' in sys.argv[1] else str(n) not in sys.argv[1:]): continue
        if 't' not in p: p['t']=PW.own_face(np.random.default_rng(1000+n),list(NM))
        print(n,bake(n,p),flush=True)
