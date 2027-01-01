# sets the signs in type from the readings (raw/ss/ans/*.jsonl): fronts.json 'cl' and 'sg' features, and the hanging signs' pictures   ->  raw/ss/new.json {id: art}, raw/ss/blade/<id>.png
#   art items: ['t', words, cx, cy, height, width, colour, typeface 0.., italic 0/1, stacked 0/1]  in 4 mm steps from the lower left corner of the sign, or traced outlines for raised letters
import sys,json,re,os,cv2,math,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); from fontTools.ttLib import TTFont; from fontTools.pens.recordingPen import DecomposingRecordingPen; from sg_font import KEYS,OUT
R='/home/user/sf/raw/'; A_=R+'ss/'; ZH=re.compile('[\u2e80-\u9fff\uf900-\ufaff]'); ODD=re.compile('[\u0590-\u1cff]')
FT={k:TTFont(OUT+k+'.ttf') for k in KEYS}; GS={k:f.getGlyphSet() for k,f in FT.items()}; CM={k:f.getBestCmap() for k,f in FT.items()}; UP={k:1/f['head'].unitsPerEm for k,f in FT.items()}; CA={}
def glyph(k,c):   # outlines in em, flattened; advance
    q=CA.get((k,c))
    if q is not None: return q
    g=CM[k].get(ord(c)); u=UP[k]
    if g is None: CA[k,c]=([],.3 if c==' ' else .5); return CA[k,c]
    p=DecomposingRecordingPen(GS[k]); GS[k][g].draw(p); C=[]; cur=[]
    for op,a in p.value:
        if op=='moveTo': cur=[a[0]]
        elif op=='lineTo': cur.append(a[0])
        elif op=='qCurveTo':
            pts=list(a); 
            if pts[-1] is None: pts=pts[:-1]; cur=[((pts[-1][0]+pts[0][0])/2,(pts[-1][1]+pts[0][1])/2)]; pts.append(cur[0])
            s=cur[-1]
            for i in range(len(pts)-1):
                c0=pts[i]; e=pts[i+1] if i==len(pts)-2 else ((pts[i][0]+pts[i+1][0])/2,(pts[i][1]+pts[i+1][1])/2)
                for t in(.5,1): cur.append(((1-t)**2*s[0]+2*t*(1-t)*c0[0]+t*t*e[0],(1-t)**2*s[1]+2*t*(1-t)*c0[1]+t*t*e[1]))
                s=e
        elif op=='curveTo':
            s=cur[-1]; b,c_,e=a
            for t in(.33,.67,1): cur.append(tuple((1-t)**3*s[z]+3*t*(1-t)**2*b[z]+3*t*t*(1-t)*c_[z]+t**3*e[z] for z in(0,1)))
        elif op in('closePath','endPath') and len(cur)>2: C.append(np.array(cur)*u); cur=[]
    CA[k,c]=(C,GS[k][g].width*u); return CA[k,c]
def line(k,t,sp=0.,it=0):   # a row of letters in em: outlines, ink box
    x=0; O=[]
    for c in t: C,a=glyph(k,c); O+=[p+[x,0] for p in C]; x+=a+sp
    if it: O=[np.c_[p[:,0]+.2*p[:,1],p[:,1]] for p in O]
    if not O: return O,None
    P=np.concatenate(O); return O,(*P.min(0),*P.max(0))
def asp(k,t,it=0): b=line(k,t,0,it)[1]; return (b[2]-b[0])/max(1e-3,b[3]-b[1]) if b else 1
def face(t,style,wt,w,h,stk):
    if ZH.search(t): return 'zf' if style=='zh-serif' else 'zb' if style=='zh-brush' else 'zs'
    b='b' if wt>=6 else 'r'; C={'sans':[f'a{z}{b}' for z in(82,100,125,62)],'condensed':[f'a62{b}',f'a82{b}'],'serif':['s8','pl'] if wt>=6 else ['s4','pl'],'slab':['l8' if wt>=6 else 'l4'],'round':['n8'],'script':['ka','pa'] if wt>=5 else ['gv','ka'],'deco':['li'],'blackletter':['un']}.get(style,[f'a100{b}'])
    if len(C)==1 or stk: return C[0]
    a=w/max(h,1e-3); return min(C,key=lambda k:abs(math.log(asp(k,t)/a))+.04*C.index(k))
def setline(t,k,it,stk,x0,y0,x1,y1):   # outlines placed in a box (y up), letters spread when the box is much wider than the words
    w,h=x1-x0,y1-y0
    if stk:
        cs=[c for c in t if c!=' ']; n=len(cs); O=[]
        for i,c in enumerate(cs):
            C,b=line(k,c,0,it)
            if b is None: continue
            cell=h/n; full=max(.72,b[3]-b[1]) if ZH.match(c) else .72; s=cell*.92/max(full,.1); sx=min(s*1.15,w/max(b[2]-b[0],.05)) if (b[2]-b[0])*s>w else s; cx,cy=(x0+x1)/2,y1-cell*(i+.5); O+=[np.c_[(p[:,0]-(b[0]+b[2])/2)*sx+cx,(p[:,1]-(b[1]+b[3])/2)*s+cy] for p in C]
        return O
    C,b=line(k,t,0,it)
    if b is None: return []
    s=h/max(1e-3,b[3]-b[1]); W=(b[2]-b[0])*s; n=len(t.strip())
    if W<w*.84 and n>1: sp=(w/1.04/s-(b[2]-b[0]))/(n-1); C,b=line(k,t,min(sp,1.6),it)
    sx=w/max(1e-3,b[2]-b[0]); q=min(s,sx/.84); sx=min(sx,q*1.45); cx=(x0+x1)/2; y0+=(h-q*(b[3]-b[1]))/2; return [np.c_[(p[:,0]-(b[0]+b[2])/2)*sx+cx,(p[:,1]-b[1])*q+y0] for p in C]
DROP={'9920-3','5119-1'}; NAME=re.compile('^('+json.load(open(R+'private_signs.json'))['name']+')',re.I)   # private people's names stay out of the repository
ANS={}
def answers():
    if ANS: return ANS
    rd=lambda f:{a['id']:a for a in map(json.loads,open(A_+f'ans/{f}.jsonl'))}; A,G=rd('astra'),rd('gemini'); useA={'6567-2','10198-2','6217-0','9033-6','4502-6','8938-6','6351-3','4953-2'} ; zh=lambda a:[l for l in a.get('L',[]) if ZH.search(l[0])]
    for i,a in A.items():
        g=G.get(i); a=dict(a)
        if g and g['v']=='type' and zh(g) and i not in useA:
            if a['v']=='type': a['L']=[l for l in a['L'] if not ZH.search(l[0])]+zh(g)
            elif a['v']=='none': a=dict(g)
        if i in DROP: a=dict(id=i,v='none')
        if a['v']=='type':
            L=[]
            for l in a['L']:
                t=re.sub(r'\s+',' ',str(l[0])).strip().replace('環瑞','環球').replace('瓊珠','環球')
                if not t or NAME.match(t) or min(l[3]-l[1],l[4]-l[2])<=0: continue
                L.append([t,*l[1:]])
            a['L']=L
            if not L: a['v']='none'
        ANS[i]=a
    return ANS
hx=lambda c:np.array([int(c[i:i+2],16) for i in(5,3,1)],np.float32)
def snap(im,b,col):   # a box in px drawn onto the ink it means
    l,t,r,d=b; w,h=r-l,d-t; H,W=im.shape[:2]; m=max(2,.1*min(w,h)); x0,y0,x1,y1=[int(round(v)) for v in(max(0,l-m),max(0,t-m),min(W,r+m),min(H,d+m))]
    if x1-x0<6 or y1-y0<5: return b
    q=im[y0:y1,x0:x1].astype(np.float32); c=hx(col); dc=np.linalg.norm(q-c,axis=2); ink=np.median(q[dc<=np.percentile(dc,12)],0); bg=np.median(q[dc>=np.percentile(dc,60)],0); v=ink-bg; n=float(v@v)
    if n<900: return b
    k=((q-bg)@v/n>.5); rw,cl=k.mean(1),k.mean(0); R_=np.flatnonzero(rw>.05); C_=np.flatnonzero(cl>.05)
    if len(R_)<3 or len(C_)<3: return b
    n_=[x0+C_[0],y0+R_[0],x0+C_[-1]+1,y0+R_[-1]+1]; o=[]
    for a,z,sz in zip(b,n_,(w,h,w,h)): o.append(z if abs(z-a)<max(2.5,.14*sz) else a)
    return o
def area(k_):   # photo crop of a sign, in meters of the front: left, top, size
    return None
def outl(O,col):   # outlines -> the delta form of the traced art, 4 mm steps
    r=[]
    for p in O:
        q=np.round(p/.004).astype(int); q=q[np.r_[True,np.any(np.diff(q,axis=0)!=0,1)]]
        if len(q)>1 and (q[0]==q[-1]).all(): q=q[:-1]
        if len(q)<3: continue
        # points on a straight run go
        a,b=np.roll(q,1,0),np.roll(q,-1,0); cr=(q[:,0]-a[:,0])*(b[:,1]-q[:,1])-(q[:,1]-a[:,1])*(b[:,0]-q[:,0]); q=q[cr!=0]
        if len(q)<3: continue
        d=np.diff(q,axis=0,prepend=np.zeros((1,2),int)); r.append([int(v) for v in d.ravel()])
    return [col,r]
def far(a,b): q=cv2.cvtColor(np.uint8([[hx(a),hx(b)]]),cv2.COLOR_BGR2LAB).astype(float)[0]; return float(np.linalg.norm((q[0]-q[1])*[.39,1,1]))
def lum(c): v=(hx(c)/255)**2.2; return float(v@[.07,.72,.21])
def art(x,f,ph):   # new art for feature x (list row of ss_list: id,b,kind,sub,u0,u1,z0,z1,bg,...), old art f, photo (im,lo,hi)
    i,_,kind,sub,u0,u1,z0,z1,bg=x[:9]; a=answers().get(i)
    if a is None or a['v']=='ok': return None
    if a['v']=='none': return [],bg,sub
    im,lo,hi=ph; m=.12; A0,B0=int(max(0,(u0-m)*80)),int(min(im.shape[1],(u1+m)*80)); C0,E0=int(max(0,(hi-z1-m)*80)),int(min(im.shape[0],(hi-z0+m)*80)); W,H=B0-A0,E0-C0; cr=im[C0:E0,A0:B0]; T=[]; keep=[]
    X=lambda p:(A0+p)/80-u0; Y=lambda p:hi-(C0+p)/80-z0; w,h=u1-u0,z1-z0; n2=0
    bx=[]; Q=[]
    for t,l,tp,r,d,col,st,wt,it,dr in a['L']:
        b=snap(cr,[l*W/100,tp*H/100,r*W/100,d*H/100],col) if dr=='h' else [l*W/100,tp*H/100,r*W/100,d*H/100]; x0,x1,y1,y0=X(b[0]),X(b[2]),Y(b[1]),Y(b[3]); x0,x1=max(x0,-.03),min(x1,w+.03); y0,y1=max(y0,-.03),min(y1,h+.03)
        if x1-x0<.02 or y1-y0<.015: continue
        Q.append([t,x0,y0,x1,y1,col,st,wt,it,dr,b])
    for m_ in range(len(Q)):      # lines that run into each other give way, each by half
        for n_ in range(len(Q)):
            a_,b_=Q[m_],Q[n_]
            if m_==n_ or a_[9]!='h' or b_[9]!='h' or (a_[2]+a_[4])<=(b_[2]+b_[4]) or min(a_[3],b_[3])-max(a_[1],b_[1])<.15*min(a_[3]-a_[1],b_[3]-b_[1]): continue
            o=b_[4]-a_[2]; 
            if 0<o+.008<.6*min(a_[4]-a_[2],b_[4]-b_[2]): a_[2]+=o/2+.004; b_[4]-=o/2+.004
    low=[q for q in Q if far(q[5],bg)<20]; rb=a.get('bg') or bg
    if len(low)*2>=max(1,len(Q)) and low and far(low[0][5],rb)>22: bg=rb; sub='box' if sub=='let' else sub
    for t,x0,y0,x1,y1,col,st,wt,it,dr,b in Q:
        stk=int(dr=='v' and len(t.replace(' ',''))>1); it=int(bool(it)); k=None if ODD.search(t) else face(t,st,wt,x1-x0,y1-y0,stk); bx.append((x0,y0,x1,y1)); hh=(y1-y0)/(len(t.replace(' ','')) if stk else 1)
        if k and (kind=='sg' and sub=='let' and hh>=.15): T.append(outl(setline(t,k,it,stk,x0,y0,x1,y1),col))
        else:
            if sub!='let' and far(col,bg)<20:   # a panel of its own color behind this line
                u=cr[int(max(0,b[1])):int(b[3])+1,int(max(0,b[0])):int(b[2])+1].reshape(-1,3).astype(np.float32)
                if len(u)>20:
                    dc=np.linalg.norm(u-hx(col),axis=1); g=np.median(u[dc>=np.percentile(dc,60)],0); gc='#%02x%02x%02x'%tuple(int(v) for v in g[::-1])
                    if far(gc,col)>20: e=.14*(y1-y0)+.01; T.append(outl([np.array([[max(0,x0-e),max(0,y0-e)],[min(w,x1+e),max(0,y0-e)],[min(w,x1+e),min(h,y1+e)],[max(0,x0-e),min(h,y1+e)]])],gc))
            T.append(['t',t,round((x0+x1)/2/.004),round((y0+y1)/2/.004),max(3,round((y1-y0)/.004)),max(3,round((x1-x0)/.004)),col,KEYS.index(k) if k else 99,it,stk])
    for l,tp,r,d in a.get('K') or []:
        q=(X(l*W/100)-.03,Y(d*H/100)-.03,X(r*W/100)+.03,Y(tp*H/100)+.03)
        for o in f:
            if o[0]=='t': continue
            L=[]
            for p in o[1]:
                z=np.cumsum(np.array(p).reshape(-1,2),0)*.004; lo_,hi_=z.min(0),z.max(0); c=(lo_+hi_)/2
                if q[0]<c[0]<q[2] and q[1]<c[1]<q[3] and hi_[0]-lo_[0]<(q[2]-q[0])*1.2 and not any(b[0]<c[0]<b[2] and b[1]<c[1]<b[3] for b in bx): L.append(p)
            if L: keep.append([o[0],L])
    return keep+T,bg,sub
def raster(A,w,h,bg,ppm=160):   # for checks
    im=np.zeros((max(2,int(h*ppm)),max(2,int(w*ppm)),3),np.uint8); im[:]=hx(bg); return paint(im,A,ppm)
def paint(im,A,ppm):
    H=im.shape[0]
    for q in A:
        if q[0]=='t':
            if q[7]==99: continue
            x0,y0=(q[2]-q[5]/2)*.004,(q[3]-q[4]/2)*.004; O=setline(q[1],KEYS[q[7]],q[8],q[9],x0,y0,x0+q[5]*.004,y0+q[4]*.004); c=q[6]
        else: O=[np.cumsum(np.array(p).reshape(-1,2),0)*.004 for p in q[1]]; c=q[0]
        cv2.fillPoly(im,[np.round(np.c_[p[:,0]*ppm,H-p[:,1]*ppm]*16).astype(np.int32) for p in O],[float(v) for v in hx(c)],cv2.LINE_AA,4)
    return im
