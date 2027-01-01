# the finished surfaces -> site/skin/s<n>.webp (big sheets, one band for each 60 m cell), site/data/skin.json, and where each front finds its piece (sk in fronts.json)
import sys; sys.path.insert(0,'/home/user/sf/tools'); from fr_fecol import fecol; from fr_awfit import fit as awfit
import json,gzip,base64,math,os,sys,cv2,numpy as np,glob; from PIL import Image; from concurrent.futures import ProcessPoolExecutor
R='/home/user/sf/'; SK=R+'raw/skin/'; OUT=R+'site/skin/'; W=4096; PAD=4; Q=int(os.environ.get('Q','54')); NP=int(os.environ.get('NP','110')); P=R+'site/data/fronts.json'
def cell(f):
    a,e=f['a'],f['e']; l=math.dist(a,e); t=((e[0]-a[0])/l,(e[1]-a[1])/l); return math.floor((a[0]+t[0]*l/2+t[1]*3)/60),math.floor((a[1]+t[1]*l/2-t[0]*3)/60)
def band(L):   # rectangles [w,h,key] on shelves of one width
    L.sort(key=lambda q:-q[1]); x=y=h=0; o={}
    for w,hh,k in L:
        if x+w+2*PAD>W: y+=h; x=h=0
        o[k]=(x+PAD,y+PAD,w,hh); x+=w+2*PAD; h=max(h,hh+2*PAD)
    return o,y+h
def look(k):   # middle brightness (linear) and tint of a front's wall
    for l in 'ba':
        im=cv2.imread(SK+f'{k}_{l}.webp',cv2.IMREAD_REDUCED_COLOR_4)
        if im is not None and l=='b' or im is not None and not os.path.exists(SK+f'{k}_b.webp'):
            x=(im.reshape(-1,3).astype(np.float32)/255)**2.2; q=x@np.float32([.07,.71,.22]); m=np.median(q) if len(q) else 0; c=np.median(x[np.abs(q-m)<=.35*m+1e-3],0) if m>0 else x.mean(0); 
            # white balance from the lightest trim: photos taken in shade are blue, late ones orange
            y=(im[len(im)//10 if len(im)>9 else 0:].reshape(-1,3).astype(np.float32)/255)**2.2; g=y@np.float32([.07,.71,.22]); lo,hi=np.percentile(g,(88,97)); h=y[(g>=lo)&(g<=hi)].mean(0)+1e-4; w=h[1]/h; e=.65 if h[0]>h[2] else .4; w=np.clip(w/np.float32([1.06,1,.97]),.62,1.6)**e; w/=float(w@np.float32([.07,.71,.22])); return k,float(m),(c/max(c.sum(),1e-4)).tolist(),w.tolist()
    return k,0,[.33]*3,[1,1,1]
def sheet(a):
    n,cells,src,gain=a; H=sum(c[2] for c in cells); S=np.zeros((H,W,3),np.uint8); y0=0
    for ij,o,h in cells:
        for (k,l),(x,y,w,hh) in o.items():
            im=cv2.imread(SK+f'{src.get(k,k)}_{l}.webp')
            if im.shape[1]!=w or im.shape[0]!=hh: im=cv2.resize(im,(w,hh),interpolation=cv2.INTER_AREA)
            g=gain.get(src.get(k,k)) or [1,1,1]; x_=(np.arange(256)/255.)**2.2; lut=[]
            for c in g: v=x_*c; v=np.where(v<.6,v,.6+.4*np.tanh((v-.6)/.4)); lut.append((v**(1/2.2)*255).clip(0,255).astype(np.uint8))
            im=cv2.LUT(im,np.dstack(lut)); b_=(gain.get('sat') or {}).get(src.get(k,k))
            if b_: y_=im.astype(np.float32)@np.float32([.11,.59,.3]); im=np.clip(y_[...,None]+(im-y_[...,None])*(1+.5*(1-b_)),0,255).astype(np.uint8)
            S[y0+y-PAD:y0+y+hh+PAD,x-PAD:x+w+PAD]=cv2.copyMakeBorder(im,PAD,PAD,PAD,PAD,cv2.BORDER_REPLICATE)
        y0+=h
    Image.fromarray(S[...,::-1]).save(OUT+f's{n}.webp',quality=Q,method=4); return n,H,os.path.getsize(OUT+f's{n}.webp')
if __name__=='__main__':
    SRC={}; os.makedirs(OUT,exist_ok=True); j=json.load(open(P)); F=json.loads(gzip.decompress(base64.b64decode(j['z']))); C={}; n=0; BY={f['k']:f for f in F}; BL={}
    for g in glob.glob(R+'raw/blades_[0-9].json'): BL.update({k:[r['u'] for r in v] for k,v in json.load(open(g)).items()})
    for f in F:
        # a front that borrows its looks borrows the surface too; the ground floor only where no shop's name would come along
        f.pop('sk',0); d=str(f['don']) if f.get('est') and 'don' in f else None; k0=d or f['k']; q=SK+k0+'.json'
        if not os.path.exists(q) or f.get('est') and not d: continue
        I=json.load(open(q))
        if not I or d and d not in BY: continue
        if d:
            D=BY[d]; kz=f['top']/D['top']; I={l:[v[0]*kz if v[0]>0 else v[0],v[1]*kz] for l,v in I.items() if l=='b' or not any(x[0] in('sign','blade','box','aw') for x in D['x'])}
            if not I: continue
        if not d:
            for x in f['x']:
                if x[0]=='fe': c=fecol(SK+k0,I,x); x[4]=c or x[4]; f['_c']=1 if c else 0
        if not d: awfit(SK+k0,I,f)
        f['_']=I; f['_d']=k0; SRC[f['k']]=k0; n+=1
        f['x']=[x for x in f['x'] if not(x[0]=='blade' and any(abs(u-x[1])<1.2 for u in BL.get(f['k'],())))]
        for l in I:
            w,h=Image.open(SK+f"{k0}_{l}.webp").size; s=min(1,(W-2*PAD)/w); C.setdefault(cell(f),[]).append([round(w*s),h,(f['k'],l)])
    hx=lambda c:[int(c[i:i+2],16) for i in(1,3,5)]
    for f in F:
        if f.pop('_c',0): continue
        for x in f['x']:   # no clear rail in the photo: painted with the building, as most in the city are
            if x[0]=='fe' and x[4]=='#1e2022' and f.get('t') and sum(hx(f['t']))>200: x[4]='#%02x%02x%02x'%tuple(round(.65*a+.35*b) for a,b in zip(hx(f['t']),hx(f['m'][1])))
    B={ij:band(L) for ij,L in C.items()}; tot=sum(b[1] for b in B.values())
    # one side of a building caught in shade, the other in sun: brought to one exposure where the wall is the same colour
    with ProcessPoolExecutor(4) as T: LK={k:(m,np.array(c),w) for k,m,c,w in T.map(look,sorted(set(SRC.values())),chunksize=40)}
    GA={}; bb={}
    for f in F:
        if f['k'] in SRC and SRC[f['k']]==f['k'] and LK[f['k']][0]>0: bb.setdefault(f['b'],[]).append(f)
    for L_ in bb.values():
        for f in L_:
            m,c,_w=LK[f['k']]; S_=[(LK[g['k']][0],math.dist(g['a'],g['e'])) for g in L_ if np.abs(LK[g['k']][1]-c).max()<.045 and .3<LK[g['k']][0]/m<3.3]
            if len(S_)>1: t=math.exp(sum(w*math.log(v) for v,w in S_)/sum(w for v,w in S_)); t=t**.6*max(v for v,_ in S_)**.4; GA[f['k']]=float(np.clip((t/m)**.85,.75,1.7))
    dk=lambda k:(lambda m:min(1.5,(.12/m)**.45) if 0<m<.12 else 1)(LK[k][0]*GA.get(k,1)); GA={k:[GA.get(k,1)*dk(k)*v for v in LK[k][2]] for k in LK}; 
    # brick and terracotta come out of a camera's automatic exposure too pale: brought down to brick's own brightness
    BR={}
    for k,(m,c,_) in LK.items():
        r=float(np.clip((c[2]-c[0]-.05)/.07,0,1)*np.clip((m-.17)/.08,0,1)*np.clip((.42-m)/.07,0,1)); 
        if r>0: BR[k]=1-.38*r; GA[k]=[v*BR[k] for v in GA[k]]
    print(len(BR),'brick fronts darkened'); GA.update({k:[1,1,1] for k in('2136','2136L','2136R')}); print(sum(abs(v[0]/v[2]-1)>.1 for v in GA.values()),'of',len(GA),'white-balanced'); GA['sat']=BR
    # neighbouring cells share a sheet: split the map in two until a part is small enough
    lim=max(tot/NP*1.25,1200); G=[]
    def split(L):
        h=sum(B[c][1] for c in L)
        if h<=lim or len(L)==1: G.append(L); return
        ax=0 if max(c[0] for c in L)-min(c[0] for c in L)>=max(c[1] for c in L)-min(c[1] for c in L) else 1; L=sorted(L,key=lambda c:(c[ax],c[1-ax])); s=0
        for i,c in enumerate(L):
            s+=B[c][1]
            if s>=h/2: break
        i=min(max(i+1,1),len(L)-1); split(L[:i]); split(L[i:])
    split(list(B)); cells={}; jobs=[]
    for m,L in enumerate(G):
        y=0
        for c in L: cells[f'{c[0]},{c[1]}']=[m,y,W,B[c][1]]; y+=B[c][1]
        jobs.append((m,[(c,*B[c]) for c in L],{k:SRC[k] for c in L for k,l in B[c][0]},GA))
    for f in F:
        I=f.pop('_',None); f.pop('_d',0); f.pop('don',0)
        if not I: continue
        o=B[cell(f)][0]; f['sk']=[[*o[(f['k'],l)],I[l][0],I[l][1]] if l in I else 0 for l in 'ab']
    [os.remove(x) for x in glob.glob(OUT+'s*.webp')]
    with ProcessPoolExecutor(4) as T: r=list(T.map(sheet,jobs))
    json.dump({'cells':cells},open(R+'site/data/skin.json','w'),separators=(',',':')); json.dump({'z':base64.b64encode(gzip.compress(json.dumps(F,separators=(',',':')).encode(),9)).decode()},open(P,'w'))
    print(n,'fronts',len(B),'cells',len(G),'sheets','tallest',max(q[1] for q in r),'MB',round(sum(q[2] for q in r)/1e6,1),'MP',round(tot*W/1e6))
    from fr_awsep import sep; F_=json.loads(gzip.decompress(base64.b64decode(json.load(open(P))['z']))); print(sep(F_)+sep(F_),'awnings set apart'); json.dump({'z':base64.b64encode(gzip.compress(json.dumps(F_,separators=(',',':')).encode(),9)).decode()},open(P,'w'))
