# The ground tiles, drawn: asphalt and concrete for every street from the city's street lines and curbs. No picture is used.
# Each stretch of road keeps only its measured average grey (raw/st_tone.json, one number per 20 m). -> raw/st_c/c_<i>_<j>.jpg, then st_pack.py packs them.
#   st_make.py tone   measure the greys once      st_make.py i j   one tile      st_make.py all [k n]   every n-th tile
import sys,json,os,glob,re,zlib,cv2,numpy as np; sys.path.insert(0,'/home/user/sf/tools')
cv2.setNumThreads(1); B='/home/user/sf/'; R=B+'raw/st/'; O=B+'raw/st_c/'; TN=B+'raw/st_tone.json'; PX=.08; PAD=8; T=200; X0,Y0=-1400,-1050; N=2700
S=[(a,w,np.array(p,float).reshape(-1,2)/10) for a,_,w,p,*_ in json.load(open(B+'site/data/meta.json'))['streets']]; LN=json.load(open(B+'raw/st_lanes.json'))
rng0=np.random.default_rng(7); TB=rng0.random((8,512,512)).astype(np.float32)*2-1
def vn(x,y,k): return cv2.remap(TB[k%8],((x+k*13.7)%512).astype(np.float32),((y+k*7.3)%512).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def fb(x,y,sz,k): return (vn(x/sz,y/sz,k)+.5*vn(x/sz*2.1,y/sz*2.1,k+1)+.25*vn(x/sz*4.3,y/sz*4.3,k+2))/1.3
g=lambda v,s:np.exp(-(v/s)**2)
def segs(i,j,pad=PAD):
    x0,y0=X0+i*T-pad,Y0+j*T-pad; x1,y1=x0+T+2*pad,y0+T+2*pad
    for n,(a,w,p) in enumerate(S):
        for m in range(len(p)-1):
            q=p[m:m+2]
            if (q[:,0].min()-w<x1 and q[:,0].max()+w>x0 and q[:,1].min()-w<y1 and q[:,1].max()+w>y0): yield n,m,w,q
def tone():
    acc={}
    for f in glob.glob(R+'*_C.png'):
        i,j=map(int,re.findall(r'(\d+)_(\d+)_C',f)[0]); C=cv2.imread(f,0)[100:2600,100:2600]; G=cv2.cvtColor(cv2.imread(f.replace('_C','_g')),cv2.COLOR_BGR2GRAY)[100:2600,100:2600]
        for n,m,w,q in segs(i,j,0):
            L=np.hypot(*(q[1]-q[0])); d=(q[1]-q[0])/max(L,1e-6)
            for b in range(int(np.ceil(L/20))):
                s=np.arange(b*20,min(L,b*20+20),.5); o=np.arange(-w/2+1,w/2-1,.5); X=q[0][0]+d[0]*s[:,None]-d[1]*o; Y=q[0][1]+d[1]*s[:,None]+d[0]*o; u=((X-X0-i*T)/PX).astype(int); v=((Y0+j*T+T-Y)/PX).astype(int); k=(u>=0)&(u<2500)&(v>=0)&(v<2500)
                if k.any(): t=C[v[k],u[k]]==1; acc.setdefault(f'{n}_{m}_{b}',[]).extend(G[v[k],u[k]][t].tolist())
    V={k:float(np.median(v)) for k,v in acc.items() if len(v)>40}; md=float(np.median(list(V.values()))); json.dump({k:round(float(np.clip(np.log((v+4)/(md+4)),-.3,.3)),3) for k,v in V.items()},open(TN,'w')); print(len(V),'stretches, median',md)
def one(i,j,full=False):
    C=cv2.imread(f'{R}{i}_{j}_C.png',0); x0,y1=X0+i*T-PAD,Y0+(j+1)*T+PAD; X,Y=np.meshgrid(x0+(np.arange(N)+.5)*PX,y1-(np.arange(N)+.5)*PX); X=X.astype(np.float32); Y=Y.astype(np.float32); rd=C==1; V=json.load(open(TN)); px=lambda P:np.round((np.asarray(P)-[x0,y1])*[16/PX,-16/PX]).astype(np.int32)
    dc=cv2.distanceTransform(rd.astype(np.uint8),cv2.DIST_L2,5)*PX     # meters to the curb, inside the road
    grain=.035*vn(X/.11,Y/.11,1)+.03*vn(X/.31,Y/.31,2); L=.05*fb(X,Y,14,3)+.045*fb(X,Y,2.6,5)+grain; rub=np.zeros((N,N),np.float32); WB=np.full((N,N),99,np.float32); WV=np.zeros((N,N),np.float32)
    for n,m,w,q in sorted(segs(i,j),key=lambda a:(a[2],a[0],a[1])):   # wide streets run through crossings
        D=q[1]-q[0]; Ln=float(np.hypot(*D))
        if Ln<1: continue
        d=D/Ln; nr=np.array([-d[1],d[0]]); hw=w/2+7; P=px([q[0]-d*3+nr*hw,q[1]+d*3+nr*hw,q[1]+d*3-nr*hw,q[0]-d*3-nr*hw]); a=np.clip(P.min(0)//16-1,0,N); b=np.clip(P.max(0)//16+2,0,N)
        if (b<=a).any(): continue
        I=(slice(a[1],b[1]),slice(a[0],b[0])); k=np.zeros((b[1]-a[1],b[0]-a[0]),np.uint8); cv2.fillPoly(k,[P-a*16],255,cv2.LINE_8,4); wk=k>127
        x,y=X[I]-q[0][0],Y[I]-q[0][1]; s=x*d[0]+y*d[1]; o=-x*d[1]+y*d[0]; k=np.clip((w/2+1.5-np.abs(o))/.8+.5,0,1)*np.clip((s+3)/.8+.5,0,1)*np.clip((Ln+3-s)/.8+.5,0,1); k=k.astype(np.float32); t=np.abs(o)-w/2+np.clip(np.maximum(-s,s-Ln),0,9); wk&=t<WB[I]; rs=np.random.default_rng(zlib.crc32(f'{n}_{m}'.encode())); nb=int(np.ceil(Ln/20)); sl=np.sort(rs.uniform(0,Ln,int(Ln/5.5)+2)); sv=rs.normal(0,1,(2,len(sl)+1)).clip(-1.8,1.8).astype(np.float32); ix=np.searchsorted(sl,s); WB[I]=np.where(wk,t,WB[I]); WV[I]=np.where(wk,sv[(o>0).astype(int),ix],WV[I]); tv=[V.get(f'{n}_{m}_{b_}',0.) for b_ in range(nb)]; l=.55*np.interp(s,(np.arange(nb)+.5)*20,tv).astype(np.float32); z=n*3.1
        l+=.028*vn(s/11,o/.42+z,4)+.024*vn(s/3.5,o/.2+z,6)+.05*vn(s/23,o/2.6+z,2)                         # wear runs along the street
        lw=3.1; lo=np.abs(((o+(lw/2 if int(w/lw)%2 else 0))%lw)-lw/2); mid=(np.abs(o)<w/2-2.2); tr=g(lo-.8,.34)*(.7+.5*vn(s/17,o/3+z,7)); l+=np.where(mid,.045*tr-.06*g(lo,.45)*(.6+.6*vn(s/8,o/2+z,0)),0)   # polished wheel paths, oil between them
        def win(s0,s1,o0,o1,p):   # the part of the picture that a stretch s0..s1, o0..o1 covers
            c=np.array([q[0]+d*u+np.array([-d[1],d[0]])*v for u in(s0-p,s1+p) for v in(o0-p,o1+p)]); z=px(c)/16-a; u=np.clip(np.floor(z.min(0)).astype(int)-1,0,None); v=np.floor(z.max(0)).astype(int)+2
            return None if (v<=u).any() or u[1]>=l.shape[0] or u[0]>=l.shape[1] else (slice(u[1],v[1]),slice(u[0],v[0]))
        S_,O_=s,o
        def quad(s0,s1,o0,o1,dl,seam,ro=0.):
            J=win(s0,s1,o0,o1,.3)
            if J is None: return
            s,o,l_=S_[J],O_[J],l[J]
            e=np.minimum(np.minimum(s-s0,s1-s),np.minimum(o-o0,o1-o))+.05*vn(s/.5,o/.5,5); c=np.clip(e/.08+.5,0,1); l_=l_*(1-.55*c)+c*(dl+.02*vn(s/.6,o/.6,3)); l[J]=l_-seam*g(e,.07)
        for _ in range(rs.poisson(Ln*w/190)):                                     # repaired places
            a0=rs.uniform(0,Ln); wd=rs.choice([.9,1.3,1.9,2.8]); oo=rs.uniform(-w/2+.3,max(-w/2+.4,w/2-wd-.3)); quad(a0,a0+rs.choice([1.2,1.8,2.6,4,7,12],p=[.2,.22,.2,.18,.12,.08]),oo,oo+wd,rs.choice([-.2,-.13,-.08,.07,.12]),rs.uniform(.05,.2))
        for _ in range(rs.poisson(Ln/130)):                                       # trenches of water, gas and wires
            a0=rs.uniform(-5,Ln*.8); wd=rs.uniform(.5,1.1); oo=rs.uniform(-w/2+.8,max(-w/2+.9,w/2-1.8)); quad(a0,a0+rs.uniform(14,70),oo,oo+wd,rs.choice([-.15,-.1,.06,.09]),rs.uniform(.06,.16))
        for _ in range(rs.poisson(Ln/24)):                                        # cracks, some sealed with tar
            dk=rs.choice([.1,.16,.26]); wd=rs.uniform(.03,.07)
            if rs.random()<.55:
                a0=rs.uniform(0,Ln); u=rs.uniform(-w/2,0); u1=u+rs.uniform(1,3+w); J=win(a0,a0+.45,u,u1,.3)
                if not J: continue
                S1,O1=s[J],o[J]; e=S1-a0-.35*vn(O1/1.9,O1*0+a0,2)-.1*vn(O1/.5,O1*0+a0,3); r=(O1>u)&(O1<u1)
            else:
                oo=rs.uniform(-.5,.5)*max(.5,w-2); a0=rs.uniform(0,Ln); a1=a0+rs.uniform(5,28); J=win(a0,a1,oo,oo+.4,.3)
                if not J: continue
                S1,O1=s[J],o[J]; e=O1-oo-.3*vn(S1/3.1,S1*0+oo,2)-.08*vn(S1/.7,S1*0+oo,3); r=(S1>a0)&(S1<a1)
            l[J]-=np.where(r,dk*g(e,wd),0)
        for _ in range(rs.poisson(Ln/3.2)):                                       # oil under parked cars
            a0=rs.uniform(0,Ln); oo=(w/2-rs.uniform(.9,1.5))*rs.choice([-1,1]); r=rs.uniform(.12,.5); f=rs.uniform(.05,.2); J=win(a0,a0,oo,oo,3.2*r)
            if J: l[J]-=f*np.exp(-(((s[J]-a0)/r/1.3)**2+((o[J]-oo)/r)**2)*(1+.4*vn(s[J]/.3,o[J]/.3,1)))
        L[I]=L[I]*(1-k)+(l+.5*L[I]*0+grain[I]+.045*fb(X[I],Y[I],2.6,5)+.03*fb(X[I],Y[I],14,3))*k; rub[I]=np.maximum(rub[I],(tr*mid*k).astype(np.float32))
    gt=np.clip((.46-dc)/.06,0,1)*rd; L=L*(1-gt)+gt*(.2+.05*vn(X/2.3,Y/2.3,4)+grain)-.1*g(dc-.47,.05)*rd; L-=.07*np.exp(-dc/.9)*rd*(1-gt)      # concrete gutter and the dirt beside it
    base=np.float32([153,155,154]); road=base*np.exp(L*.95)[...,None]*np.float32([1,1,1]); warm=(.012*fb(X,Y,7,6))[...,None]*np.float32([-1,0,1]); road*=np.exp(warm)
    M=np.zeros((N,N),np.uint8)
    GR=M.copy()
    for q in LN: cv2.fillPoly(GR if q['g'] else M,[px(q['p'])],255,cv2.LINE_8,4)
    for M,pc in((M,(84,88,206)),(GR,(74,152,98))):
      if M.any():                                                                   # red lanes, worn where wheels run
        m=cv2.GaussianBlur(M,(0,0),1.2).astype(np.float32)/255; wr=np.clip(1.02-.28*rub-.9*np.clip(fb(X,Y,.9,0)-.42,0,1)-.5*np.clip(-L-.16,0,1),0,1)*m; rc=np.float32(pc)*np.exp(.75*L)[...,None]; road=road*(1-wr[...,None])+rc*wr[...,None]
    dw=cv2.distanceTransform((~rd).astype(np.uint8),cv2.DIST_L2,5)*PX; W=.045*WV+.05*fb(X,Y,9,2)+.035*fb(X,Y,1.3,4)+.5*grain-.1*np.clip(vn(X/.8,Y/.8,6)-.72,0,1)/.28-.05*np.exp(-dw/.7); dt=vn(X/.16,Y/.16,7); W-=.14*(dt>.93)*(vn(X/5,Y/5,5)>.1)
    walk=np.float32([161,166,168])*np.exp(W)[...,None]
    c=np.where(rd[...,None],road,walk)
    import yd_draw; c=yd_draw.draw(i,j,c,X,Y,vn,fb)                                # lots, yards and courts
    if full: return c[100:2600,100:2600]
    c=c[80:2620,80:2620]; c=cv2.resize(np.clip(c,0,255).astype(np.uint8),(1600,1600),interpolation=cv2.INTER_AREA); cv2.imwrite(f'{O}c_{i}_{j}.jpg',c,[cv2.IMWRITE_JPEG_QUALITY,82,cv2.IMWRITE_JPEG_OPTIMIZE,1]); print(i,j,os.path.getsize(f'{O}c_{i}_{j}.jpg')//1000,'KB',flush=True)
if __name__=='__main__':
    a=sys.argv[1:]; DONE=set(os.environ.get('DONE','').split())
    if a[0]=='tone': tone()
    elif a[0]=='all':
        k,n=map(int,a[1:3] if len(a)>2 else (0,1))
        for f in sorted((f for f in glob.glob(R+'*_C.png') if f.split('/')[-1][:-6] not in DONE))[k::n]: one(*map(int,re.findall(r'(\d+)_(\d+)_C',f)[0]))
    elif a[0]=='hyde':   # the pilot block at California & Hyde has a sharper picture of its own: 192 m at 8 cm
        m=np.zeros((5000,5000,3),np.float32)
        for i in(1,2):
            for j in(5,6): m[(6-j)*2500:(7-j)*2500,(i-1)*2500:i*2500]=one(i,j,True)
        u,v=round((-1016-(X0+T))/PX),round((Y0+7*T-260)/PX); cv2.imwrite(B+'site/blk/g.jpg',np.clip(m[v:v+2400,u:u+2400],0,255).astype(np.uint8),[1,86]); print('hyde',u,v)
    else: one(int(a[0]),int(a[1]))
