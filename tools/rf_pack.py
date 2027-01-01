# puts the scan's objects, the finder's names and the photo's colours together -> site/data/roofs.json
import glob,base64,gzip,shapely,shapely.geometry; from rf_mosaic import *; import rf_seg as Z_
CL='ufvsphdctgkqxrm'; SC=Z_.CL; S=O.S
ld=lambda p:{k:v for f in sorted(glob.glob(R+'roof/'+p)) for k,v in pickle.load(open(f,'rb')).items()}
COL=ld('col_*.pkl'); CLS=ld('cls_*.pkl'); print(len(COL),len(CLS))
def lin(bgr): # the photo is a little yellow-green, and the page's film curve deepens colours, so both are taken out
    v=np.clip(np.array(bgr[::-1],float)/255,0,1)**2.2*.7*np.array([.975,.98,1.06]); y=float(v@[.3,.59,.11]); sa=(v.max()-v.min())/(v.max()+1e-3); return np.clip(y+(v-y)*(.5+.3*min(1,sa/.6)),0,1)
def c555(c): v=np.clip(np.round(np.clip(c,0,1)**(1/2.2)*31),0,31).astype(int); return int(v[0]<<10|v[1]<<5|v[2])
def lab(c): return cv2.cvtColor(np.uint8([[np.clip(c[:3],0,255)]]),cv2.COLOR_LAB2BGR)[0,0]
def edged(o,rings): # lies along the raised edge, and is most likely part of it
    if min(o[2],o[3])>1.6 or max(o[2],o[3])<2.2*min(o[2],o[3]): return False
    t=(math.cos(o[4]),math.sin(o[4]))
    for rg in rings:
        for j in range(len(rg)):
            p,q=rg[j],rg[(j+1)%len(rg)]; L=math.hypot(q[0]-p[0],q[1]-p[1])
            if L<1: continue
            d=((q[0]-p[0])/L,(q[1]-p[1])/L)
            if abs(d[0]*t[0]+d[1]*t[1])<.97: continue
            u=(o[0]-p[0])*d[0]+(o[1]-p[1])*d[1]; e=abs(-(o[0]-p[0])*d[1]+(o[1]-p[1])*d[0])
            if -.5<u<L+.5 and e<o[3]/2+.75: return True
    return False
FW={}
for f_ in json.loads(gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z']))): FW.setdefault(f_['b'],[]).append((*f_['a'],*f_['e']))
def front(i,o): # touches the street wall: a false front or the top of a bay, not equipment
    for ax_,ay_,bx,by in FW.get(i,[]):
        L=math.hypot(bx-ax_,by-ay_)
        if L<1: continue
        t=((bx-ax_)/L,(by-ay_)/L); x,y=o[0]-ax_,o[1]-ay_; u=x*t[0]+y*t[1]; c,s=math.cos(o[4]),math.sin(o[4]); r=abs(c*t[1]-s*t[0])*o[2]/2+abs(-s*t[1]-c*t[0])*o[3]/2; d=abs(x*t[1]-y*t[0])
        if -.5<u<L+.5 and d-r<.55 and d<3: return True
    return False
def kind(o,p):
    x,y,l,w,t,h,base,fl,n,vg,mh,pf,sx,sy,res,lev=o[:16]; A=l*w; M=max(l,w); m=min(l,w); asp=M/max(m,.1)
    if h>3.2 and A<1.8: return 'm',1
    if m<.6 and M>1.9 and .7<h<2.4 and vg>.45: return 'r',1
    ok=dict(u=.5<A<70 and .28<h<5,f=M<2.3 and asp<1.9 and h<2.6,v=M<1.1,s=h<2 and A<90,p=h<2 and A>1.2,h=h>1.65 and 2.2<A<90 and m>1.25,d=(asp>1.5 or A>2) and h<3.5,c=h>.45 and A<12,t=h>1.2 and 2<A<40 and asp<1.5,g=vg>.2 or h<1.2,k=h<2.8,q=h<.3)
    q={c:float(p[j+1])*(1 if ok[c] else .06) for j,c in enumerate(SC)}; q['g']*=1+1.5*(vg>.55); q['f']*=1+.8*(M<1.3); b=max(q,key=q.get); s=q[b]
    if s>.16: return b,s
    if A<.7: return ('v',0) if h>.22 and fl>.4 else (None,0)
    if vg>.6 and fl<.45: return (b,s) if s>.07 else (None,0)
    if h>1.75 and 2.5<A<70 and pf>.35 and m>1.25: return 'h',0
    if A>50: return 'x',0
    if M<1.25: return ('f' if asp<1.4 and h>.25 else 'v'),0
    if asp>3.2 and h<1.6: return 'd',0
    return ('u' if A<30 and .3<h<3.2 and pf>.25 else 'x' if h>.2 else None),0
BN=json.load(open('/home/user/sf/site/data/buildings.json')); SKIP={1835,5561,1365,5254}|{b[0] for b in BN if b[17] in('Salesforce Tower','181 Fremont','Transamerica Pyramid')} # modelled by hand, up to the top
ROUND=[(80.6,343.6,4.5),(86.4,313.2,4.5),(170.4,789.4,5),(-462.4,-914.6,7.5)]
OUT=[]; cnt={}; drop=0; mats={}
for i in sorted(COL):
    ob,cols,par,ax=COL[i]; o=S[i]; cl=CLS.get(i); e_ob=[v for v in ob if v[16]==0]; bl=[v for v in ob if v[16]>0]; P=cl[0] if cl and len(cl[0])==len(e_ob) else np.zeros((len(e_ob),len(SC)+1)); comps=cl[1] if cl else []; rings=[r for _,rs in o['r'] for r in rs]; g0=cols.get(0) or (max(cols.values(),key=lambda c:c[4]) if cols else [90,128,128,0,0]); sd=(math.sin(i*12.9898)*43758.5453)%1
    first=(o['r'][0][1][0][0] if o['r'] else o['t'][0][1][0][:2]); X,Y=round(first[0],1),round(first[1],1); D=[i,round(ax*1e4),round(X*10),round(Y*10),len(o['r'])]
    PG=[shapely.geometry.Polygon(rs[0],rs[1:]).buffer(0) for _,rs in o['r']]
    for k,(y,rs) in enumerate(o['r']):
        up=[PG[j] for j in range(len(PG)) if o['r'][j][0]>y+.4]; up=shapely.union_all(up) if up else None; vis=PG[k].difference(up) if up else PG[k]; thin=up is not None and vis.area>.1 and vis.buffer(-.5).area<.2*vis.area; shapely.prepare(up) if up is not None else 0
        c=cols.get(k+1) or g0; L=lin(lab(c)); Yl=float(L@[.3,.59,.11]); a_,b_=c[1]-128,c[2]-128; ar=abs(sum(rs[0][j][0]*rs[0][j-1][1]-rs[0][j-1][0]*rs[0][j][1] for j in range(len(rs[0])))/2)
        m=7 if a_<-7 and b_>9 and Yl<.3 and ar>60 else 1 if Yl>.37 else 8 if sd<.45 and Yl>.07 else 0
        if thin: m=9; ledge=globals().get('ledge',0)+1 # a mere ledge in the wall: the page paints it like the wall
        mats[m]=mats.get(m,0)+ar; pr=[(None if e is None else list(e)) for rp in par[k] for e in rp]; q=[]; s0=0
        for ri,rg in enumerate(rs):
            E=pr[s0:s0+len(rg)]; n=len(rg)
            for j in range(n):
                v=E[j]
                if v is None: # a short side takes the edge of its neighbours
                    nb=[E[(j+d)%n] for d in(-1,1)]; nb=[z for z in nb if z and z[0]>.1]; v=[min(z[0] for z in nb),min(z[1] for z in nb)] if len(nb)==2 else None
                if v and up is not None: # no parapet where the next storey rises right behind the edge
                    (ax_,ay_),(bx,by)=rg[j][:2],rg[(j+1)%n][:2]; l_=math.hypot(bx-ax_,by-ay_)
                    if l_>.1:
                        nx,ny=-(by-ay_)/l_,(bx-ax_)/l_; hit=0
                        for f_ in(.2,.5,.8):
                            mx,my=ax_+(bx-ax_)*f_,ay_+(by-ay_)*f_; hit+=any(up.intersects(shapely.Point(mx+nx*d_*s_,my+ny*d_*s_)) for s_ in(1,-1) for d_ in(.5,1.))
                        if hit>1: v=None; cutp=globals().get('cutp',0)+1
                if v and v[0]>.1: q+=[s0+j,round(v[0]*100),round(min(.55,max(.2,v[1]-.3))*100)]
            s0+=n
        D+=[m,c555(L),len(q)//3]+q
    D.append(len(o['t']))
    for t in o['t']:
        V=np.array(t[1]); F=np.array(t[2]).reshape(-1,3); n_=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); ar=np.abs(n_[:,2]).sum()/2; sl=float((np.hypot(n_[:,0],n_[:,1])).sum()/max(1e-6,np.abs(n_[:,2]).sum())); c=g0; L=lin(lab(c)); Yl=float(L@[.3,.59,.11]); a_=c[1]-128; m=(1 if Yl>.37 else 0) if sl<.12 else 4 if a_>7 and sl>.15 else 2 if Yl>.4 else 3; D+=[m,c555(L)]; mats[m]=mats.get(m,0)+ar
    N=[]
    for j,v in enumerate(e_ob):
        k,sc_=kind(v,P[j])
        if k is None or k!='p' and edged(v,rings) and v[5]<2.6 and not(k=='d' and sc_>.35): drop+=1; continue
        if k in'ufvxdshc' and v[5]<2.6 and front(i,v): drop+=1; fd=globals().get('fd',0)+1; continue
        A=v[2]*v[3]; sl=k=='p' or k=='x' and A>6 and v[14]<.35; c,s=math.cos(v[4]),math.sin(v[4]); N.append([k,*v[:7],lin(v[17:20]),v[12]*c+v[13]*s if sl else 0,-v[12]*s+v[13]*c if sl else 0,A])
    for c_ in comps: # seen only in the photo: solar panels and flat skylights
        k,x,y,l,w,t,h,base,pr,fl,su,sv,oc=c_
        if pr<.55 or fl<.45 or k=='s' and (oc>.35 or l*w<.5 or min(l,w)<.5 or max(l,w)/min(l,w)>6) or k=='p' and min(l,w)<.9: continue
        if k=='p': # replaces what the scan saw there
            c,s=math.cos(t),math.sin(t); ins=lambda n:abs((n[1]-x)*c+(n[2]-y)*s)<l/2 and abs(-(n[1]-x)*s+(n[2]-y)*c)<w/2; N=[n for n in N if not(ins(n) and (n[0] in'pquxs' and n[6]<.9))]
        elif any(abs(n[1]-x)<(n[3]+l)/2.4 and abs(n[2]-y)<(n[4]+w)/2.4 and n[0]!='q' for n in N): continue
        N.append([k,x,y,l,w,t,max(.15,min(h,.5)),base,np.array([.05,.05,.07]) if k=='p' else np.array([.3,.3,.3]),su if k=='p' else 0,sv if k=='p' else 0,l*w])
    for v in bl: # patches of another tone lie flat on the roof
        if v[2]*v[3]<1.2 or v[16]==2 and v[2]*v[3]>60 or any(abs(n[1]-v[0])<(n[3]+v[2])/2.2 and abs(n[2]-v[1])<(n[4]+v[3])/2.2 for n in N if n[0]!='q'): continue
        if v[16]==1: N.append(['q',*v[:5],.02,v[6],lin(v[17:20]),0,0,v[2]*v[3]])
    N=[] if i in SKIP else [n for n in N if not any(math.hypot(n[1]-a,n[2]-b)<r for a,b,r in ROUND)]
    lim=lambda v:int(max(-32000,min(32000,round(v)))); D.append(len(N))
    for n in N:
        k=n[0]; cnt[k]=cnt.get(k,0)+1; t=n[5]; l,w=n[3],n[4]
        D+=[CL.index(k),lim((n[1]-X)*100),lim((n[2]-Y)*100),lim(l*100),lim(w*100),lim(t*1e4),lim(n[6]*100),lim(n[7]*50),c555(n[8]),lim(n[9]*1e3),lim(n[10]*1e3)]
    OUT+=D
a=np.array(OUT,np.int64); assert np.abs(a).max()<32768,np.abs(a).max(); a=a.astype(np.int16).astype(np.uint16); raw=np.concatenate([(a&255).astype(np.uint8),(a>>8).astype(np.uint8)]).tobytes(); z=gzip.compress(raw,9,mtime=0); json.dump({'n':len(a),'z':base64.b64encode(z).decode()},open('/home/user/sf/site/data/roofs.json','w')); print(len(a),len(z)*4//3,'ledges',globals().get('ledge',0),'parapets left out',globals().get('cutp',0),cnt,'left out',drop,'at the street wall',globals().get('fd',0),{k:round(v) for k,v in mats.items()})
