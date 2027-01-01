# every thing seen on a roof, by the scan (kind 0) or only by the photo as a patch of another tone (kind 1 bright, 2 dark) -> raw/roof/cand_<n>.npz with a small picture of each
import sys,math; sys.path.insert(0,'/home/user/sf/tools'); from rf_lib import *; import rf_obj as O
from rf_mosaic import shift,REG
S=O.S
PX=64
def crop(im,x,y,t,w,x0,y1,k):
    c,s=math.cos(t),math.sin(t); a=w/PX; M=np.float32([[a*c*k,a*s*k,(x-x0)*k-.5-(c*w/2+s*w/2)*k],[-a*s*k,a*c*k,(y1-y)*k-.5-(-s*w/2+c*w/2)*k]]); return cv2.warpAffine(im,M,(PX,PX),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
def shade(d):
    gy,gx=np.gradient(d,C); s=np.clip((1-gx*.5+gy*.5)/np.sqrt(1+gx*gx+gy*gy)*.6,0,1); return s
def one(i):
    e=O.one(i)
    if not e: return None
    E=O.rel(i); m=E['m']; H,W=m.shape; x0=X0+E['c0']*C; y1=Y1-E['r0']*C; K=8; cx,cy=x0+W*C/2,y1-H*C/2; dx,dy=shift(i,cx,cy); h0=max(5.,(REG.get(i) or [0,0,0,10])[3]); A_=aerial(x0+dx,y1-H*C+dy,x0+W*C+dx,y1+dy,K); big=cv2.resize(m.astype(np.uint8),(W*2,H*2),interpolation=cv2.INTER_NEAREST)
    ax=e['ax']; out=[]; r=np.clip(E['r'],-.5,4); sh=(np.dstack([shade(E['d'])*255,np.clip(r/3,0,1)*255,np.where(m,255,0)])).astype(np.uint8)
    # the roof's own colour per level, from its lit cells, and what differs from it
    im=cv2.resize(A_,(W*2,H*2),interpolation=cv2.INTER_AREA); lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32); ok=(big>0)&(im.max(2)>0); lev=cv2.resize(E['lev'].astype(np.float32),(W*2,H*2),interpolation=cv2.INTER_NEAREST).astype(int); cols={}
    occ=np.zeros((H*2,W*2),np.uint8)
    for o in e['ob']:
        c,s=math.cos(o[4]),math.sin(o[4]); p=[((o[0]+a*o[2]/2*c-b*o[3]/2*s-x0)*8-.5,(y1-o[1]-a*o[2]/2*s-b*o[3]/2*c)*8-.5) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; cv2.fillPoly(occ,[np.round(p).astype(np.int32)],1)
    blobs=[]
    for k in range(0,len(E['o']['r'])+1):
        g=ok&(lev==k)
        if g.sum()<64*(.5 if k else 1): continue
        L=lab[...,0][g]; md=np.percentile(L,62 if np.percentile(L,62)>1.5*np.median(L) else 50); lit=g&(lab[...,0]>.72*md)&(lab[...,0]<1.35*md); v=lab[lit] if lit.sum()>40 else lab[g]; c=np.median(v,0); cols[k]=[*map(float,c),float(np.std(v[:,0])),float(g.sum()/64)]
        in_=cv2.erode(g.astype(np.uint8),np.ones((3,3))); dl=lab[...,0]-c[0]; dc=np.hypot(lab[...,1]-c[1],lab[...,2]-c[2])
        for kind,M in((1,(dl>16)|(dc>13)&(dl>-25)),(2,dl<-max(26,.24*c[0]))):
            M=cv2.morphologyEx((M&(in_>0)).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3))); n,lb,st,_=cv2.connectedComponentsWithStats(M,connectivity=4)
            for q in range(1,n):
                a=st[q,4]/64
                if a<.2 or a>500 or min(st[q,2:4])<3: continue
                l_,t_,w_,h_=st[q,:4]; P=lb[t_:t_+h_,l_:l_+w_]==q
                if kind==2 and a>1: P2=cv2.morphologyEx(P.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3)))>0; P=P2 if P2.sum()>.4*P.sum() else P
                if occ[t_:t_+h_,l_:l_+w_][P].mean()>.45: continue
                yy,xx=np.nonzero(P); px=np.c_[x0+(xx+l_+.5)/8,y1-(yy+t_+.5)/8]; X,Y,l,w,t,_=O.rect(px,ax); l-=.12; w-=.12; f=len(px)/64/max(l*w,.01)
                if f<.55 or w<.4 or l>5*w and w<1.2 or l>9*w: continue
                rr=E['r'][np.clip((yy+t_)//2,0,H-1),np.clip((xx+l_)//2,0,W-1)]
                if abs(np.median(rr))>.3: continue
                blobs.append([round(X,2),round(Y,2),round(l,2),round(w,2),round(t,3),round(float(np.percentile(rr,90)),2),round(float(np.median(E['base'][np.clip((yy+t_)//2,0,H-1),np.clip((xx+l_)//2,0,W-1)])),2),round(min(f,1),2),int(a*16),0,round(float(np.median(rr)),2),0,0,0,0,k,kind])
    for o in [v+[0] for v in e['ob']]+blobs:
        w=max(4.,1.9*max(o[2],o[3])); t=o[4] if o[2]>1.3*o[3] else ax; f=1+(o[6]-0)/1e9; a=crop(A_,o[0],o[1],t,w,x0,y1,K); s=crop(sh,o[0],o[1],t,w,x0,y1,1/C); j=max(3,int(PX*o[2]/w/2)),max(3,int(PX*o[3]/w/2)); 
        if o[2]<=1.3*o[3] and abs(math.cos(o[4]-ax))<.7: j=j[::-1]
        cc=A_[max(0,int((y1-o[1])*K)-max(1,int(o[3]*2))):int((y1-o[1])*K)+max(2,int(o[3]*2)),max(0,int((o[0]-x0)*K)-max(1,int(o[3]*2))):int((o[0]-x0)*K)+max(2,int(o[3]*2))].reshape(-1,3); col=np.median(cc,0) if len(cc) else [0,0,0]
        out.append((o+[round(float(v)) for v in col]+[i,ax],a,s,j))
    return out,cols,e['par'],ax
if __name__=='__main__':
    a,n=int(sys.argv[1]),int(sys.argv[2]); F=[];AA=[];SS=[];J=[];M={}
    for i in sorted(S)[a::n]:
        v=one(i)
        if not v: continue
        M[i]=v[1:]; [(F.append(o),AA.append(p),SS.append(s),J.append(j)) for o,p,s,j in v[0]]
    np.savez_compressed(R+f'roof/cand_{a}.npz',f=np.array(F,np.float64),a=np.array(AA),s=np.array(SS),j=np.array(J)); pickle.dump(M,open(R+f'roof/meta_{a}.pkl','wb')); print(a,len(F),flush=True)
