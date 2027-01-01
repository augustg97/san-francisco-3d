# signs, awnings and window lettering of a front, found and traced in its street-level picture -> raw/sign/<k>.json
#   aw: [u0,u1,z0,z1,d,colour,art,texts]   sg: [kind,u0,u1,z0,z1,colour,art,texts]  kind box | let (letters on the wall) | vin (on glass) | pos (a sheet behind glass)
#   art: [[colour,[[u,z,u,z,..],..]],.. , ['t',string,u,z,h,w,colour]..]  in units of 4 mm, from the lower left corner of the sign
# fr_sign.py all k/n | <front> ...
import os; [os.environ.setdefault(k,"1") for k in("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")]
import sys,json,math,re,cv2,numpy as np,time; sys.path.insert(0,'/home/user/sf/tools'); cv2.setNumThreads(1)
from fr_trace import trace,draw,lab,dom,rgbh; import fr_paint as FP; R='/home/user/sf/raw/'; H=R+'hi/'; OUT=R+'sign/'; os.makedirs(OUT,exist_ok=True); PX=80.
FN=set(open(R+'first_names.txt').read().split()); PRO=re.compile(r'\d{3}\W{0,3}\d{3,4}\W?\d{4}|\d{3}-\d{4}|\b(m\.?\s?d|d\.?\s?d\.?\s?s|attorney|law offices? of|dr|drs|esq|cpa|optometrist|dentist|physician|acupuncturist|notary)\b\.?',re.I); BIZ=re.compile(r"market|restaurant|cafe|coffee|bar|grill|hotel|shop|store|salon|spa|bank|center|studio|deli|bakery|kitchen|pizza|sushi|liquor|clean|laundr|jewel|gift|house|room|club|lounge|theat|garden|co\b|inc|'s\b|st\b|street|&",re.I)
def person(t):
    if PRO.search(t): return True
    w=re.findall(r"[a-z'’]+",t.lower()); return len(w)==2 and w[0] in FN and not BIZ.search(t)
norm=lambda s:re.sub(r'[^a-z0-9\u4e00-\u9fff]','',s.lower())
def sim(a,b):
    from difflib import SequenceMatcher; return SequenceMatcher(None,norm(a),norm(b)).ratio()
E=None; M=None
def fast(E):   # the same networks through OpenVINO, about three times as fast on this kind of processor
    sys.path.append(os.environ.get('OV','/tmp/ov'))
    try: import openvino as ov
    except ImportError: return
    import rapidocr_onnxruntime as r; D=os.path.dirname(r.__file__)+'/models/'; C=ov.Core()
    class I:
        def __init__(s,o,m): s.o=o; s.k=m; s.m=C.compile_model(D+m,'CPU',{'INFERENCE_NUM_THREADS':1,'PERFORMANCE_HINT':'LATENCY','ENABLE_CPU_PINNING':False})
        def run(s,x): return np.array(s.m(x)[0])
        def __call__(s,x):   # a new size costs a new plan, so pictures are padded to a few sizes
            n,_,h,w=x.shape
            if 'det' in s.k: H_,W_=-(-h//160)*160,-(-w//160)*160; y=np.zeros((n,3,H_,W_),x.dtype); y[:,:,:h,:w]=x; return [s.run(y)[:,:,:h,:w]]
            if 'rec' in s.k:
                W_=-(-w//160)*160; y=np.zeros((n,3,h,W_),x.dtype); y[:,:,:,:w]=x; return [np.concatenate([s.run(y[i:i+1]) for i in range(n)])]
            return [np.concatenate([s.run(x[i:i+1]) for i in range(n)])]
        def __getattr__(s,k): return getattr(s.o,k)
    for p,a,m in((E.text_detector,'infer','ch_PP-OCRv3_det_infer.onnx'),(E.text_recognizer,'session','ch_PP-OCRv3_rec_infer.onnx'),(E.text_cls,'infer','ch_ppocr_mobile_v2.0_cls_infer.onnx')):
        setattr(p,a,I(getattr(p,a),m))
    from ch_ppocr_v3_det.utils import DetResizeForTest as Z; o=Z.__call__
    def z(q,d): q.limit_side_len=736 if min(d['image'].shape[:2])>500 else 352; return o(q,d)   # small cuttings need no such size
    Z.__call__=z
def ocr(im):
    global E
    if E is None:
        from rapidocr_onnxruntime import RapidOCR; E=RapidOCR(intra_op_num_threads=1,inter_op_num_threads=1); fast(E)
    r,_=E(im[...,::-1]); return [(np.array(q,float),t,float(c)) for q,t,c in r or []]
def lines(im,Q=1.7):
    im=cv2.resize(im,None,fx=Q,fy=Q,interpolation=cv2.INTER_CUBIC); r=[([v/Q for v in b],t,c) for b,t,c in lines_(im)]; return r
def lines_(im):
    h,w=im.shape[:2]; out=[]; x=0; T=1300
    while 1:
        a=min(x,max(0,w-T)); 
        for q,t,c in ocr(np.ascontiguousarray(im[:,a:a+T])):
            u0,y0=q.min(0); u1,y1=q.max(0); cutl=u0<6 and a>0; cutr=u1>min(T,w)-6 and a+T<w
            if cutl or cutr or c<.5 or not norm(t): continue
            b=[u0+a,u1+a,y0,y1]
            if any(min(b[1],o[0][1])-max(b[0],o[0][0])>.5*(b[1]-b[0]) and min(b[3],o[0][3])-max(b[2],o[0][2])>.5*(b[3]-b[2]) for o in out): continue
            out.append((b,t,c))
        if a+T>=w: return out
        x=a+T-420
def yolo(im):
    global M
    if M is None:
        import openvino as ov; M=[ov.Core().compile_model(R+f'ml/run/{r}/weights/best_openvino_model/best.xml','CPU',{'INFERENCE_NUM_THREADS':1,'ENABLE_CPU_PINNING':False}) for r in 'ef']
    s=.625; h,w=im.shape[:2]; J=cv2.resize(im,(round(w*s),round(h*s)),interpolation=cv2.INTER_AREA); H_,W_=J.shape[:2]; o=[]; x=0; T=900
    while 1:
        a=min(x,max(0,W_-T)); p=J[:,a:a+T]; hh,ww=p.shape[:2]; X=np.full((int(np.ceil(hh/32)*32),int(np.ceil(ww/32)*32),3),114,np.uint8); X[:hh,:ww]=p; X=(X.transpose(2,0,1)[None]/255.).astype('f4')
        for m in M:
            y=m(X)[0][0].T; q=y[:,4:].max(1); c=y[:,4:].argmax(1); k=q>.3; y,q,c=y[k],q[k],c[k]
            if len(y):
                b=np.c_[y[:,0]-y[:,2]/2,y[:,1]-y[:,3]/2,y[:,2],y[:,3]]
                for i in np.array(cv2.dnn.NMSBoxesBatched(b.tolist(),q.tolist(),c.tolist(),.3,.5)).reshape(-1).astype(int):
                    u0,v0,bw,bh=b[i]
                    if (u0<4 and a>0) or (u0+bw>ww-4 and a+T<W_): continue
                    o.append((int(c[i]),float(q[i]),[(u0+a)/s,(u0+bw+a)/s,v0/s,(v0+bh)/s]))
        if a+T>=W_: break
        x=a+T-350
    o.sort(key=lambda t:-t[1]); K=[]
    for c,q,b in o:
        if not any(c==d and ov2(b,e)>.5 for d,_,e in K): K.append((c,q,b))
    return K
def ov2(a,b): i=max(0,min(a[1],b[1])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[2],b[2])); return i/max(1e-6,min((a[1]-a[0])*(a[3]-a[2]),(b[1]-b[0])*(b[3]-b[2])))
def grow(X,b,bg):
    # the board around a line of lettering: its paint goes on to every side until something else begins
    h,w=X.shape[:2]; x0,x1,y0,y1=[int(v) for v in b]; x0,y0=max(0,x0),max(0,y0); x1,y1=min(w,x1),min(h,y1); d=X-bg; ok=(np.abs(d[...,1:]).max(-1)<10)&(np.abs(d[...,0])<17); ok=cv2.morphologyEx(ok.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); st=2; mvh=int(1.3*PX); go=[1,1,1,1]; ob=(x0,x1,y0,y1)
    while any(go):
        if go[0]: 
            if x0-st>=0 and ob[0]-x0<8*PX and ok[y0:y1,x0-st:x0].mean()>.55: x0-=st
            else: go[0]=0
        if go[1]:
            if x1+st<=w and x1-ob[1]<8*PX and ok[y0:y1,x1:x1+st].mean()>.55: x1+=st
            else: go[1]=0
        if go[2]:
            if y0-st>=0 and ob[2]-y0<mvh and ok[y0-st:y0,x0:x1].mean()>.45: y0-=st
            else: go[2]=0
        if go[3]:
            if y1+st<=h and y1-ob[3]<mvh and ok[y1:y1+st,x0:x1].mean()>.45: y1+=st
            else: go[3]=0
    return [x0,x1,y0,y1]
def art(im,b,L,bg=None,edge=True,near=False):
    # the drawing of one sign: traced shapes; lines too small to trace are set in type
    x0,x1,y0,y1=[int(round(v)) for v in b]; c=np.ascontiguousarray(im[y0:y1,x0:x1]); h,w=c.shape[:2]
    if h<8 or w<8: return None
    t=trace(c,bg=bg)
    if t is None: return None
    wd=[(q[1],[q[0][0]-x0,q[0][1]-x0,q[0][2]-y0,q[0][3]-y0]) for q in L if q[0][3]-q[0][2]>=11]
    if wd:
        best=(-1,t)
        for th in(.5,.64,.78):
            u=t if th==.5 else trace(c,bg=bg,thr=th)
            if u is None: continue
            r=ocr(np.ascontiguousarray(np.pad(draw(u,h,w,2),((16,16),(16,16),(0,0)),'edge'))); sc=0
            for s_,q in wd:
                m=[(bb[:,0].min(),s1) for bb,s1,cc in r if ov2([(bb[:,0].min()-16)/2,(bb[:,0].max()-16)/2,(bb[:,1].min()-16)/2,(bb[:,1].max()-16)/2],q)>.4]; sc+=max([sim(''.join(b_ for _,b_ in sorted(m)),s_)]+[sim(b_,s_) for _,b_ in m]) if m else 0
            sc=sc/len(wd)-(.0 if th==.5 else .02)
            if sc>best[0]: best=(sc,u)
            if sc>.88: break
        t=best[1]
    A=[]; tx=[]; ly=[]
    for k,s,q in L: ly.append(([k[0]-x0,k[1]-x0,k[2]-y0,k[3]-y0],s,q))
    if edge:
        for l in t['L']:
            keep=[]
            for p in l[1]:
                a0,a1=p.min(0),p.max(0); touch=(a0[0]<1.2)+(a0[1]<1.2)+(a1[0]>w-1.2)+(a1[1]>h-1.2); intext=any(ov2([a0[0],a1[0]+.1,a0[1],a1[1]+.1],q[0])>.6 for q in ly)
                if touch and not intext and (touch>1 or min(a1-a0)<.12*PX or (a1-a0)[1]>.8*h): continue
                keep.append(p)
            l[1]=keep
        t['L']=[l for l in t['L'] if l[1]]
    if near:   # on cloth the folds and shadows are no drawing: only what stands beside the lettering stays
        for l in t['L']: l[1]=[p for p in l[1] if any(p[:,0].min()>q[0][0]-1.6*(q[0][3]-q[0][2])-3 and p[:,0].max()<q[0][1]+1.6*(q[0][3]-q[0][2])+3 and p[:,1].min()>q[0][2]-.5*(q[0][3]-q[0][2])-3 and p[:,1].max()<q[0][3]+.5*(q[0][3]-q[0][2])+3 for q in ly)]
        t['L']=[l for l in t['L'] if l[1]]
    big=[q for q in ly if q[0][3]-q[0][2]>=11]
    good=set()
    if big:
        d=draw(t,h,w,2); r=ocr(np.ascontiguousarray(np.pad(d,((16,16),(16,16),(0,0)),'edge'))); 
        for q in ly:
            m=[s for bb,s,cc in r if ov2([(bb[:,0].min()-16)/2,(bb[:,0].max()-16)/2,(bb[:,1].min()-16)/2,(bb[:,1].max()-16)/2],q[0])>.4]; 
            if m and max(sim(' '.join(m),q[1]),max(sim(s,q[1]) for s in m))>(.55 if q[0][3]-q[0][2]>22 else .75): good.add(id(q))
            elif q[0][3]-q[0][2]>40 and q[2]<.8: good.add(id(q))
    for q in ly:
        s=q[1].strip(); hh=q[0][3]-q[0][2]; drop=person(s)
        if id(q) in good and not drop: tx.append(s); continue
        for l in t['L']: l[1]=[p for p in l[1] if not(ov2([p[:,0].min(),p[:,0].max()+.1,p[:,1].min(),p[:,1].max()+.1],[q[0][0]-2,q[0][1]+2,q[0][2]-2,q[0][3]+2])>.7 and np.ptp(p[:,1])<hh*1.4)]
        if drop: continue
        if q[2]>.84 and re.fullmatch(r"[\w\u4e00-\u9fff&'’.,!\-:/()#$+ ]+",s) and len(norm(s))>1:
            i0,i1,j0,j1=[int(max(0,v)) for v in q[0]]; z=lab(c[j0:j1,i0:i1]); 
            if z.size<30: continue
            e=np.abs(z-t['bg']).max(-1); k=e>np.percentile(e,80); f=np.median(z[k],0) if k.any() else np.float32([90,0,0]); A.append(['t',s,round((q[0][0]+q[0][1])/2/PX*250),round((h-(j0+j1)/2)/PX*250),round(hh/PX*250),round((q[0][1]-q[0][0])/PX*250),rgbh(f)]); tx.append(s)
    P=[[rgbh(c_),[[int(round(v)) for a in p for v in(a[0]/PX*250,(h-a[1])/PX*250)] for p in l]] for c_,l in t['L'] if l]
    return dict(bg=rgbh(t['bg']),lab=[float(v) for v in t['bg']],a=P+A,q=t['q'],con=t.get('con',0),n=t.get('n',0),tx=tx)
TN={}
def tenants(b):
    if not TN:
        try:
            import io,contextlib
            with contextlib.redirect_stdout(io.StringIO()): import fr_spec as FS
            TN['f']=FS
        except Exception as e: print('no register',e); TN['f']=None
    if TN['f'] is None: return []
    if b not in TN: TN[b]=[x for x in TN['f'].tenants(b) if not person(x)]
    return TN[b]
STOP=re.compile(r'\b(inc|llc|corp|co|ltd|lp|dba|the)\b\.?',re.I)
def spell(t,c,nm):
    n=norm(t)
    if len(n)<5 or c>.96: return t,c
    best=(0,None)
    for x in nm:
        W=STOP.sub(' ',x).split()
        for i in range(len(W)):
            for j in range(i+1,len(W)+1):
                q=norm(''.join(W[i:j]))
                if len(q)<max(5,.7*len(n)) or len(q)>1.4*len(n): continue
                v=sim(q,n); best=(v,' '.join(W[i:j])) if v>best[0] else best
    if best[0]>=.74 and best[1]: return best[1].upper() if t.isupper() or sum(a.isupper() for a in t)>len(t)/2 else best[1].title(),max(c,.9)
    return t,c
def job(f,dbg=0):
    k=f['k']; im=cv2.imread(H+k+'.webp')
    if im is None: return 'none'
    im=im[...,::-1]; lo,hi,seen=json.load(open(H+k+'.json')); h,w=im.shape[:2]; L=math.dist(f['a'],f['e']); X=lab(im); X=cv2.blur(X,(3,3)); U=lambda x:x/w*L; Zz=lambda y:hi-y/PX; bx=lambda u0,u1,z0,z1:[max(0,u0/L*w),min(w,u1/L*w),max(0,(hi-z1)*PX),min(h,(hi-z0)*PX)]
    LN=lines(np.ascontiguousarray(im)); nm=tenants(f['b']); LN=[(b,*spell(t,c,nm)) for b,t,c in LN]; Y=yolo(np.ascontiguousarray(im)); pt=json.load(open(R+f'paint/{k}.json'))['p'] if os.path.exists(R+f'paint/{k}.json') else []
    wall=lambda u,z: next((c for a,b,c_,d,c in pt if a<=u<b and c_<=z<d),f['m'][1]); hl=lambda c:lab([[[int(c[i:i+2],16) for i in(1,3,5)]]])[0,0]
    AW=[]; SG=[]; used=set(); sh=[bx(g[1],g[2],g[3],g[4]) for g in f['g'] if g[0]=='s']
    # awnings: what the reader sees in the finished picture, then those of the first reading it does not contradict
    for c,q,b in Y:
        if c==4 and q>.42 and (b[3]-b[2])>.3*PX and b[1]-b[0]>.6*PX and not any(ov2(b,a[0])>.35 for a in AW): AW.append((b,q))
    for x in f['x']:
        if x[0]=='aw':
            b=bx(*x[1:5]); 
            if b[3]-b[2]>.3*PX and not any(ov2(b,a[0])>.3 for a in AW): AW.append((b,.4))
    ra=[]; keep=[]
    def trim(b):   # the wall above, below or beside the cloth does not belong to it
        x0,x1,y0,y1=[int(max(0,v)) for v in b]; c=X[y0:y1,x0:x1]
        if c.shape[0]<20 or c.shape[1]<40: return b
        r=np.median(c[:,c.shape[1]//8:-c.shape[1]//8],1); n_=max(2,len(r)//12); wc=np.median(r[:n_],0); w2=np.median(r[-n_:],0)
        if np.hypot(wc[1],wc[2])<12 or np.abs((wc-w2)*[.4,1,1]).max()>14: return b
        off=np.abs((r-wc)*[.5,1,1]).max(1)>10
        n=cv2.morphologyEx(off.astype(np.uint8)[:,None],cv2.MORPH_CLOSE,np.ones((9,1),np.uint8))[:,0]; k,l,st,_=cv2.connectedComponentsWithStats(n[:,None])
        if k<2: return b
        i=1+st[1:,1:2].max(1).argmin()*0+st[1:,3].argmax(); a,e=st[i,1],st[i,1]+st[i,3]
        return [b[0],b[1],y0+a,y0+e] if .28*PX<e-a<.8*(y1-y0) else b
    for b,q in AW:
        if q<=.4 and Zz(b[3])>5.2: continue
        b=trim(b); i=[j for j,l in enumerate(LN) if ov2(l[0],b)>.6]; used|=set(i); r=art(im,b,[LN[j] for j in i],near=True)
        if r is None: continue
        if q<=.4 and not i:   # only the first reading saw it: it must stand out from the wall and be one cloth
            c=X[int(b[2]):int(b[3]),int(b[0]):int(b[1])]; wc=hl(wall(U((b[0]+b[1])/2),Zz(b[2])+.1)); g=np.float32(r['lab']); un=float((np.abs(c-g)*[.6,1,1]).max(-1).__lt__(11).mean())
            if np.abs((g-wc)*[.7,1,1]).max()<14 or un<.6 or Zz(b[3])<1.9 or (b[3]-b[2])/PX>1.9: continue
        d=next((x[5] for x in f['x'] if x[0]=='aw' and ov2(bx(*x[1:5]),b)>.3),None) or min(1.25,max(.6,(b[3]-b[2])/PX*.9)); a_=r['a'] if i else []
        ra.append([round(U(b[0]),2),round(U(b[1]),2),round(Zz(b[3]),2),round(Zz(b[2]),2),round(d,2),r['bg'],a_,r['tx']]); keep.append(b)
    # lettering outside the awnings: grouped by the board it stands on
    G=[]
    for j,l in enumerate(LN):
        b=l[0]
        if j in used or b[3]-b[2]<7 or l[2]<.6: continue
        if any(ov2(b,q)>.3 for q in keep): continue
        m=.18*(b[3]-b[2]); q=[max(0,b[0]-m),min(w,b[1]+m),max(0,b[2]-m),min(h,b[3]+m)]; cr=X[int(q[2]):int(q[3]),int(q[0]):int(q[1])]
        if cr.size<60: continue
        bg=dom(cr); p=grow(X,q,bg); u,z=U((b[0]+b[1])/2),Zz((b[2]+b[3])/2); gl=any(s[0]<=(b[0]+b[1])/2<=s[1] and s[2]<=(b[2]+b[3])/2<=s[3] for s in sh); onw=np.abs((bg-hl(wall(u,z)))*[.6,1,1]).max()<11; ph=(p[3]-p[2])/PX
        kind='vin' if gl and bg[0]<48 else 'pos' if gl else 'let' if onw or ph>1.9 and not gl else 'box'
        yb=[q[2] for q in Y if q[0]==5 and q[1]>.4 and ov2(q[2],b)>.7 and (q[2][1]-q[2][0])*(q[2][3]-q[2][2])>1.15*(b[1]-b[0])*(b[3]-b[2]) and q[2][3]-q[2][2]<2.6*PX]
        if yb and kind!='vin' and not(onw and yb[0][3]-yb[0][2]<1.7*(b[3]-b[2])): p=list(yb[0]); kind='pos' if gl else 'box'; bg=None if len(yb)<1 else dom(X[int(p[2]):int(p[3]),int(p[0]):int(p[1])])
        elif kind=='vin' or kind=='let': p=[max(0,b[0]-6),min(w,b[1]+6),max(0,b[2]-6),min(h,b[3]+6)]
        G.append([kind,p,[l],bg])
    for c,q,b in Y:   # boards with a picture and no lettering
        if c==5 and q>.5 and not any(ov2(b,a)>.3 for a in keep) and not any(ov2(b,g[1])>.3 for g in G) and (b[3]-b[2])*(b[1]-b[0])>.25*PX*PX and Zz(b[3])>1.8: G.append(['box',b,[],None])
    ch=1
    while ch:
        ch=0
        for i in range(len(G)):
            for j in range(i+1,len(G)):
                a,b=G[i],G[j]
                if a[0]!=b[0] or a[3] is None or b[3] is None or np.abs(a[3]-b[3]).max()>18: continue
                near=min(a[1][1],b[1][1])-max(a[1][0],b[1][0])>-.25*PX and min(a[1][3],b[1][3])-max(a[1][2],b[1][2])>-.12*PX if a[0] in('let','vin') else ov2(a[1],b[1])>.3
                if near: a[1]=[min(a[1][0],b[1][0]),max(a[1][1],b[1][1]),min(a[1][2],b[1][2]),max(a[1][3],b[1][3])]; a[2]+=b[2]; G.pop(j); ch=1; break
            if ch: break
    rs=[]
    for kind,b,l,bg in sorted(G,key=lambda g:-(g[1][1]-g[1][0])*(g[1][3]-g[1][2])):
        if any(ov2(b,q)>.35 for q in keep): continue
        r=art(im,b,l,bg,edge=kind in('box','pos'))
        if r is None or not r['a'] or not l and r['q']>.15: continue
        if l and not r['tx']: continue
        keep.append(b); rs.append([kind,round(U(b[0]),2),round(U(b[1]),2),round(Zz(b[3]),2),round(Zz(b[2]),2),r['bg'],r['a'],r['tx']])
    DS=[[c,round(q,2),round(U(b[0]),2),round(U(b[1]),2),round(Zz(b[3]),2),round(Zz(b[2]),2)] for c,q,b in Y if c!=0]
    json.dump(dict(aw=ra,sg=rs,det=DS),open(OUT+k+'.json','w'),ensure_ascii=False,separators=(',',':'),default=float)
    if dbg: return im,ra,rs,L,lo,hi
    return 'ok'
if __name__=='__main__':
    FR=FP.fronts()
    if sys.argv[1]=='all':
        a,n=map(int,sys.argv[2].split('/')); t=time.time(); done=0; c={}
        while 1:
            J=[f for f in FR if os.path.exists(H+f['k']+'.done') and not os.path.exists(OUT+f['k']+'.json') and int(re.sub(r'\D','',f['k']) or 0)%n==a and open(H+f['k']+'.done').read()=='ok']
            if not J: 
                if not any('fr_hi.py' in open(f'/proc/{p}/cmdline').read() for p in os.listdir('/proc') if p.isdigit() and os.path.exists(f'/proc/{p}/cmdline')): break
                time.sleep(20); continue
            for f in J:
                try: r=job(f)
                except Exception as e: r='err'; print(f['k'],repr(e)[:200],flush=True); open(OUT+f['k']+'.json','w').write('{"aw":[],"sg":[],"det":[]}')
                c[r]=c.get(r,0)+1; done+=1
                if done%50==0: print(done,len(J),c,round(time.time()-t),flush=True)
        print('end',c)
    else:
        for f in FR:
            if f['k'] in sys.argv[1:]: t=time.time(); print(f['k'],job(f),round(time.time()-t,1))
