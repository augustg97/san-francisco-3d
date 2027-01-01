# second look at awnings and boards: each cloth or panel on its own, every line of lettering traced against the ground right behind it, no loose specks
# fr_sign2.py all k/n  -> raw/sign2/<front>.json (same form as raw/sign)
import sys,os,json,math,re,time,glob; import fr_sign as S; import numpy as np,cv2
from fr_sign import lab,dom,rgbh,trace,draw,ocr,ov2,sim,norm,person,spell,tenants,PX,H,R
OUT2=R+'sign2/'; os.makedirs(OUT2,exist_ok=True)
D=lambda a,b,w=(.55,1,1): float(np.abs((np.asarray(a)-np.asarray(b))*w).max())
def rec(im,conf=0):   # what one drawn line says
    if S.E is None: ocr(np.zeros((40,80,3),np.uint8))
    h,w=im.shape[:2]; im=np.ascontiguousarray(cv2.resize(im,(max(16,int(w*48/h)),48),interpolation=cv2.INTER_AREA)[...,::-1])
    r=S.E.text_recognizer([im])[0]; return (str(r[0][0]),float(r[0][1])) if conf and r else ('',0.) if conf else str(r[0][0]) if r else ''
def base(c):
    # the colour of the cloth: light and shade of one paint count as one, so a dark gap beside it does not win
    v=np.float32(c).reshape(-1,3); v=v[::max(1,len(v)//2500)]
    if len(v)<40: return np.median(v,0)
    cv2.setRNGSeed(7); _,l,m=cv2.kmeans(v,6,None,(3,12,1.),1,cv2.KMEANS_PP_CENTERS); l=l.ravel(); n=np.bincount(l,minlength=6); g=list(range(6))
    for i in range(6):
        for j in range(i):
            if g[i]!=g[j] and abs(m[i][0]-m[j][0])<26 and np.abs(m[i]-m[j])[1:].max()<(11 if max(np.hypot(*m[i][1:]),np.hypot(*m[j][1:]))>14 else 5): a,b=g[i],g[j]; g=[b if x==a else x for x in g]
    w={k:sum(n[i] for i in range(6) if g[i]==k) for k in set(g)}; k=max(w,key=w.get); i=max((i for i in range(6) if g[i]==k),key=lambda i:n[i]); return np.median(v[l==i],0)
def read(im,b,nm):
    # lettering in and around a box, read from an enlarged cutting
    h,w=im.shape[:2]; m=.3*PX; x0,x1,y0,y1=[int(v) for v in(max(0,b[0]-m),min(w,b[1]+m),max(0,b[2]-m*.8),min(h,b[3]+m*.6))]; c=np.ascontiguousarray(im[y0:y1,x0:x1]); o=[]
    if min(c.shape[:2])<12: return o
    q=float(np.clip(150/max(20,b[3]-b[2]),1.5,2.6)); lo,hi=np.percentile(c,[1,99]); c=np.clip((c.astype(np.float32)-lo)*(255/max(40,hi-lo)),0,255).astype(np.uint8)
    for bb,t,cf in S.lines(c,q):
        s,cc=spell(t,cf,nm)[:2]; o.append([[bb[0]+x0,bb[1]+x0,bb[2]+y0,bb[3]+y0],s,cc])
    return [l for l in o if (l[0][0]+l[0][1])/2>b[0]-.1*PX and (l[0][0]+l[0][1])/2<b[1]+.1*PX and (l[0][2]+l[0][3])/2>b[2]-.12*PX and (l[0][2]+l[0][3])/2<b[3]+.08*PX and l[0][3]-l[0][2]>=7 and l[2]>.55]
def panels(X,b,LN):
    # where the cloth changes colour, or a strip of something else shows between two
    x0,x1,y0,y1=[int(v) for v in b]; c=X[y0:y1,x0:x1]; st=6; n=(x1-x0)//st
    if n<24: return [[x0,x1]]
    c=c[int((y1-y0)*.12):max(int((y1-y0)*.9),int((y1-y0)*.12)+4)]; K=np.array([dom(c[:,max(0,i*st-3):i*st+st+3]) for i in range(n)]); inl=np.zeros(n+1,bool)
    for l in LN: inl[max(0,int((l[0][0]-x0)/st)):max(0,int((l[0][1]-x0)/st)+1)]=1
    G=[[0,1]]   # runs of like colour
    for i in range(1,n):
        a=np.median(K[max(G[-1][0],i-14):i],0)
        if D(K[i],a)<13 or inl[i] and inl[i-1]: G[-1][1]=i+1
        else: G.append([i,i+1])
    med=lambda g:np.median(K[g[0]:g[1]],0); ch=1; gap=set()
    while ch and len(G)>1:
        ch=0
        for i,g in enumerate(G):
            if (g[1]-g[0])*st<.5*PX:
                nb=[j for j in(i-1,i+1) if 0<=j<len(G)]
                if len(nb)==2 and D(med(G[i-1]),med(G[i+1]))<16 and (g[1]-g[0])*st>=6 and min(G[i-1][1]-G[i-1][0],G[i+1][1]-G[i+1][0])*st>1.1*PX and not inl[g[0]:g[1]].any():
                    k=c[:,g[0]*st:g[1]*st]; 
                    if float((np.abs(k-med(G[i-1])).max(-1)>14).mean())>.8: gap.add((g[0]+g[1])//2)
                j=min(nb,key=lambda j:D(med(G[j]),med(g))); a,e=sorted((i,j)); G[a]=[G[a][0],G[e][1]]; G.pop(e); ch=1; break
        else:
            for i in range(len(G)-1):
                if D(med(G[i]),med(G[i+1]))<14: G[i]=[G[i][0],G[i+1][1]]; G.pop(i+1); ch=1; break
    o=[]
    for g in G:
        cut=[g[0]]+sorted(v for v in gap if g[0]+12<v<g[1]-12)+[g[1]]; o+=[[x0+a*st,x0+e*st] for a,e in zip(cut,cut[1:])]
    o[0][0]=x0; o[-1][1]=x1; return o
def strong(c,g,lh):   # thin strokes blur into the cloth in a photo: their own colour lies further out
    c=np.float32(c); g=np.float32(g); o=g+(c-g)*(1.4 if lh<26 else 1.28 if lh<44 else 1.12); o[0]=np.clip(o[0],4,96); return o
def cut(c,g,up=3):   # letters set off by hue more than by light: one paint, cut where it differs most from the cloth
    y=lab(cv2.bilateralFilter(c,5,16,2)); d=np.sqrt((((y-g)*[.45,1.25,1.25])**2).sum(-1)); d=cv2.resize(d.astype(np.float32),None,fx=up,fy=up,interpolation=cv2.INTER_CUBIC); d=d-.35*cv2.GaussianBlur(d,(0,0),up*7); e=np.clip(d*4,0,255).astype(np.uint8)
    th,m=cv2.threshold(e,0,1,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    if not .03<m.mean()<.6: return None
    a,b=e[m>0].mean(),e[m==0].mean()
    if a-b<34: return None
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); P=[]
    for q in cs:
        if cv2.contourArea(q)<up*up*3: continue
        q=cv2.approxPolyDP(q,.6,True)[:,0]
        if len(q)>2: P.append((q.astype(np.float32)+.5)/up)
    if not P: return None
    k=cv2.resize(m,(c.shape[1],c.shape[0]),interpolation=cv2.INTER_AREA)>0; v=y[k]; w=np.sqrt((((v-g)*[.45,1.25,1.25])**2).sum(-1)); col=np.median(v[w>=np.percentile(w,55)],0); return dict(bg=np.float32(g),L=[[col,P]],q=float(np.clip(.32-(a-b)/500,.05,.3)),con=float((a-b)/4))
def rows(X,x0,x1,y0,y1,T):   # wall above the cloth and dark below it do not belong to it
    c=X[int(y0):int(y1),int(x0):int(x1)]; h=len(c)
    if h<24 or c.shape[1]<24: return [y0,y1]
    core=c[int(h*.25):int(h*.8)] if not T else X[int(max(y0,min(t[2] for t in T)-3)):int(min(y1,max(t[3] for t in T)+3)),int(x0):int(x1)]
    g=base(core); ok=(np.abs((c-g)*[.35,1,1]).max(-1)<13).mean(1)>.42
    if g[0]<14: return [y0,y1]
    a=0
    while a<h*.45 and not ok[a:a+4].all(): a+=1
    e=h
    while e>h*.6 and not ok[max(0,e-4):e].all(): e-=1
    if a>=h*.45: a=0
    if e<=h*.6: e=h
    a,e=y0+a,y0+e
    for t in T: a=min(a,t[2]-2); e=max(e,t[3]+2)
    a=max(y0,a); e=min(y1,e); return [a,e] if e-a>.3*PX else [y0,y1]
def poly(P,x,y,h): return [[int(round(v)) for a in p for v in((a[0]+x)/PX*250,(h-a[1]-y)/PX*250)] for p in P]
def one(im,X,b,L,ground=None):
    # one cloth or board -> ground colour, drawing, words
    x0,x1,y0,y1=[int(round(v)) for v in b]; h,w=y1-y0,x1-x0; bg=base(X[y0+h//8:y1-h//10,x0:x1]) if ground is None else ground; T=[]; pad=[]
    for l in sorted(L,key=lambda l:-(l[0][3]-l[0][2])):
        q=l[0]; lh=q[3]-q[2]; mx,my=max(4,.45*lh),max(3,.2*lh); a0,a1,b0,b1=[int(round(v)) for v in(max(x0,q[0]-mx),min(x1,q[1]+mx),max(y0,q[2]-my),min(y1,q[3]+my))]; c=np.ascontiguousarray(im[b0:b1,a0:a1])
        if min(c.shape[:2])<7: continue
        cx=X[b0:b1,a0:a1]; g=dom(cx); g=bg if D(g,bg)<9 else g; best=None
        # the ground is what lies around the letters; where they cover most of the strip, take the rim
        rim=np.concatenate([cx[:2].reshape(-1,3),cx[-2:].reshape(-1,3)]); r=dom(rim)
        cand=[g]+([r] if D(r,g)>12 else [])
        for g_ in cand:
            for th in(.5,.66,0):
                if th==0 and best and best[0]>.62: break
                t=trace(c,bg=g_,thr=th) if th else cut(c,g_)
                if t is None or not t['L']: continue
                K=[]
                for col,P in t['L']:
                    k=[]
                    for p in P:
                        i0,i1=p.min(0)+[a0,b0],p.max(0)+[a0,b0]; s=i1-i0; ins=ov2([i0[0],i1[0]+.1,i0[1],i1[1]+.1],[q[0]-2,q[1]+2,q[2]-2,q[3]+2])>.55; edge=(i0[0]<a0+1.2)+(i1[0]>a1-1.2)+(i0[1]<b0+1.2)+(i1[1]>b1-1.2)
                        if not ins and (max(s)<.3*lh or edge) or edge>1 and s[0]>.5*(a1-a0) or max(s)<.07*lh: continue
                        k.append(p)
                    if k: K.append([col,k])
                if not K: continue
                sc=sim(rec(draw(dict(bg=np.float32([96,0,0]),L=[[np.float32([8,0,0]),P] for _,P in K]),c.shape[0],c.shape[1],2)),l[1])
                if sc<.7: sc=max(sc,sim(rec(draw(dict(bg=g_,L=K),c.shape[0],c.shape[1],2)),l[1]))
                sc-=.02 if th!=.5 else 0
                if best is None or sc>best[0]: best=(sc,K,g_,t['q'],t['con'])
                if sc>.85: break
            if best and best[0]>.85: break
        T.append((l,best,(a0,a1,b0,b1)))
    A=[]; tx=[]; done=[]; W=[]
    for l,B,(a0,a1,b0,b1) in T:
        s=l[1].strip(); q=l[0]; lh=q[3]-q[2]
        if person(s): continue
        if any(ov2(q,d)>.6 for d in done): continue
        ok=B and (B[0]>(.5 if lh>22 else .66) or lh>34 and l[2]<.85 and B[0]>.2 or lh>20 and B[3]<(.2 if re.search('[\u4e00-\u9fff]',s) else .13) and B[4]>25)
        if not ok and l[2]>.62 and lh>=9 and q[1]-q[0]>1.5*lh:   # too blurred to trace: set in type when two more readings say the same
            i=[int(v) for v in(max(x0,q[0]-2),min(x1,q[1]+2),max(y0,q[2]-2),min(y1,q[3]+2))]; c=np.ascontiguousarray(im[i[2]:i[3],i[0]:i[1]]); d=np.sqrt((((lab(c)-dom(X[b0:b1,a0:a1]))*[.5,1.2,1.2])**2).sum(-1)); d=np.clip(255-d*(230/max(18,np.percentile(d,96))),0,255).astype(np.uint8); Rd=[rec(c,1),rec(np.dstack([d]*3),1),(s,float(l[2]))]
            ag=[(sum(sim(a[0],b[0]) for b in Rd)-1)/2+.15*a[1] for a in Rd]; m=int(np.argmax(ag)); two=sorted((sim(Rd[m][0],b[0]) for n_,b in enumerate(Rd) if n_!=m),reverse=True)[0]
            if two>.84 and len(norm(Rd[m][0]))>2: s=Rd[m][0].strip(); l=[q,s,max(l[2],.9)]
            if re.search('[a-z]',s): s=re.sub(r'(?<!Mc)(?<=[a-z])(?=[A-Z])',' ',s)
            if person(s): continue
        typ=not ok and l[2]>.86 and re.fullmatch(r"[\w\u4e00-\u9fff&'’.,!\-:/()#$+ ]+",s) and len(norm(s))>1 and lh>=8
        if not ok and not typ: continue
        g=B[2] if B else dom(X[b0:b1,a0:a1])
        if D(g,bg)>13:   # lettering on a stripe or patch of its own colour
            r=[a0,a1,b0,b1]; m=next((v for v in W if D(v[1],g)<12 and min(v[0][1],r[1])-max(v[0][0],r[0])>-.4*PX and min(v[0][3],r[3])-max(v[0][2],r[2])>-.12*PX),None)
            if m: m[0]=[min(m[0][0],r[0]),max(m[0][1],r[1]),min(m[0][2],r[2]),max(m[0][3],r[3])]
            else: W.append([r,g])
        done.append(q); tx.append(s)
        if ok: A+=[[rgbh(strong(col,B[2],lh)),poly(P,a0-x0,b0-y0,h)] for col,P in B[1]]
        else:
            z=X[int(q[2]):int(q[3])+1,int(q[0]):int(q[1])+1]; e=np.abs(z-g).max(-1); k=e>np.percentile(e,80); f=np.median(z[k],0) if k.any() else np.float32([90,0,0]); A.append(['t',s,round(((q[0]+q[1])/2-x0)/PX*250),round((y1-(q[2]+q[3])/2)/PX*250),round(lh/PX*250),round((q[1]-q[0])/PX*250),rgbh(f)])
    # a mark beside the lettering: a few large clean shapes
    t=trace(np.ascontiguousarray(im[y0:y1,x0:x1]),bg=bg) if w<16*PX else None; lg=[]; paints=[col for l,B,_ in T if B and l[0] in done for col,_ in B[1]]
    if t and t['q']<.3:
        for col,P in t['L']:
            k=[p for p in P if (lambda i0,i1:.3*h<max(i1-i0) and min(i1-i0)>.14*h and i0[0]>3 and i0[1]>2 and i1[0]<w-3 and i1[1]<h-2 and (i1-i0)[0]<1.6*h and not any(ov2([i0[0]+x0,i1[0]+x0,i0[1]+y0,i1[1]+y0],[d[0]-4,d[1]+4,d[2]-3,d[3]+3])>.12 for d in done) and any(min(i1[0]+x0,d[1])-max(i0[0]+x0,d[0])>-1.6*h for d in done))(p.min(0),p.max(0))]
            if t['q']<.17 and t['con']>28 and (not paints and len(P)>2 or any(D(col,v)<20 for v in paints)):   # a clean board: letters the reader missed stay too
                k+=[p for p in P if not any(p is x for x in k) and (lambda i0,i1:.09*h<max(i1-i0) and min(i1-i0)>.03*h and i0[0]>2 and i0[1]>2 and i1[0]<w-2 and i1[1]<h-2 and (i1-i0)[0]<1.2*h and not any(ov2([i0[0]+x0,i1[0]+x0,i0[1]+y0,i1[1]+y0],[d[0]-4,d[1]+4,d[2]-3,d[3]+3])>.12 for d in done))(p.min(0),p.max(0))]
            if k and (len(k)<9 or t['q']<.17): lg.append([rgbh(col),poly(k,0,0,h)])
    pt=[[rgbh(g),[[int(round(v)) for v in((r[0]-x0)/PX*250,(y1-r[3])/PX*250,(r[1]-x0)/PX*250,(y1-r[3])/PX*250,(r[1]-x0)/PX*250,(y1-r[2])/PX*250,(r[0]-x0)/PX*250,(y1-r[2])/PX*250)]]] for r,g in W]
    return rgbh(bg),pt+lg+A,tx
def job(f,j):
    k=f['k']; im=cv2.imread(H+k+'.webp')[...,::-1]; lo,hi,_=json.load(open(H+k+'.json')); h,w=im.shape[:2]; X=cv2.blur(lab(im),(3,3)); nm=tenants(f['b']); u=lambda x:round(x/PX,2); z=lambda y:round(hi-y/PX,2); bx=lambda a:[max(0,a[0]*PX),min(w,a[1]*PX),max(0,(hi-a[3])*PX),min(h,(hi-a[2])*PX)]
    aw=[]
    for a in j['aw']:
        b=bx(a)
        if b[1]-b[0]<30 or b[3]-b[2]<16: aw.append(a); continue
        LN=read(im,b,nm)
        for l in LN:   # the box ended inside a word
            if l[2]>.8 and l[0][3]-l[0][2]>12: b=[max(0,min(b[0],l[0][0]-5)),min(w,max(b[1],l[0][1]+5)),max(0,min(b[2],l[0][2]-4)),min(h,max(b[3],l[0][3]+4))]
        PN=panels(X,b,LN); new=[]
        for p in PN:
            q=[p[0],p[1],*rows(X,p[0],p[1],b[2],b[3],[l[0] for l in LN if ov2([l[0][0],l[0][1],0,1],[p[0],p[1],0,1])>.5])]; L=[l for l in LN if ov2([l[0][0],l[0][1],0,1],[p[0],p[1],0,1])>.5]
            if not L and q[1]-q[0]>.9*PX:   # letters that differ from the cloth in hue alone: read how far each spot is from the cloth
                g=base(X[int(q[2]):int(q[3]),int(q[0]):int(q[1])]); d=np.sqrt((((lab(im[int(q[2]):int(q[3]),int(q[0]):int(q[1])])-g)*[.5,1.2,1.2])**2).sum(-1)); d=np.clip(255-d*4.2,0,255).astype(np.uint8)
                L=[[[v[0]+q[0],v[1]+q[0],v[2]+q[2],v[3]+q[2]],*spell(t,cf,nm)[:2]] for v,t,cf in S.lines(np.ascontiguousarray(np.dstack([d]*3)),2.) if cf>.6 and v[3]-v[2]>=8]
            bg,A,tx=one(im,X,q,L); c=X[int(q[2]):int(q[3]),int(q[0]):int(q[1])]; un=float((np.abs((c-base(c))*[.4,1,1]).max(-1)<12).mean()); new.append([[u(q[0]),u(q[1]),z(q[3]),z(q[2]),a[4],bg,A,tx],un])
        if any(n[0][7] for n in new): new=[n for n in new if n[0][7] or n[1]>.55]
        elif len(new)>1: new=[n for n in new if n[1]>.5] or [[[*a[:6],[],[]],1]]
        aw+=[n[0] for n in new]
    sg=[]
    for s in j['sg']:
        b=bx(s[1:5])
        if s[0]!='box' or b[1]-b[0]<24 or b[3]-b[2]<14: sg.append(s); continue
        LN=read(im,b,nm); bg,A,tx=one(im,X,b,LN); old=sum(len(norm(t)) for t in s[7]); sg.append([*s[:5],bg,A,tx] if tx and sum(len(norm(t)) for t in tx)>=.7*old else s)
    return dict(aw=aw,sg=sg,det=j.get('det',[]))
if __name__=='__main__':
    FR={f['k']:f for f in S.FP.fronts()}; al=sys.argv[1]=='all'; a,n=map(int,sys.argv[2].split('/')) if al else (0,1); t=time.time(); m=0
    K=[os.path.basename(p)[:-5] for p in sorted(glob.glob(R+'sign/*.json'))][a::n] if al else sys.argv[1:]
    for k in K:
        if al and os.path.exists(OUT2+k+'.json'): continue
        j=json.load(open(R+f'sign/{k}.json'))
        if not j['aw'] and not any(s[0]=='box' for s in j['sg']) or k not in FR: continue
        try: r=job(FR[k],j)
        except Exception as e: print(k,repr(e)[:200],flush=True); continue
        json.dump(r,open(OUT2+k+'.json','w'),ensure_ascii=False,separators=(',',':'),default=float); m+=1
        if m%50==0 or not al: print(m,len(K),round(time.time()-t),flush=True)
    print('end',m)
