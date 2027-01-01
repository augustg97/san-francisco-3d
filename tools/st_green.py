# green bike lanes, followed along each street in the 2025 aerial (only where paint is seen) -> added to raw/st_lanes.json as g:1
import sys; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; from yd_alb import ALL; from multiprocessing import Pool; from scipy import ndimage as nd
def one(t):
    cv2.setNumThreads(1); i,j=t; A=air(i,j); C=street(i,j); rd=(C==1); H=A.astype(np.float32); s=H.sum(2)+1; ex=(2*H[...,1]-H[...,0]-H[...,2])/s; md=float(np.median(ex[rd&(s>150)])) if (rd&(s>150)).any() else .03; m=rd&(ex>md+.055)&(H[...,1]>H[...,2]*1.06)&(s>150); z=np.load(f'{R}yd/h_{i}_{j}.npz')['h'] if os.path.exists(f'{R}yd/h_{i}_{j}.npz') else None
    if z is not None: m&=cv2.resize(cv2.dilate((z>2).astype(np.uint8),np.ones((3,3),np.uint8)),(N,N),interpolation=0)==0
    return i,j,np.packbits(cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))[64:1664,64:1664])
import os
if __name__=='__main__':
    G=np.zeros((12*1600,16*1600),bool)
    with Pool(3) as P:
        for i,j,m in P.imap_unordered(one,ALL,chunksize=4): G[(11-j)*1600:(12-j)*1600,i*1600:(i+1)*1600]=np.unpackbits(m).reshape(1600,1600)>0
    O=[]; tot={}
    for name,w,rw,p,a,b,ow,ped in json.load(open('/home/user/sf/site/data/meta.json'))['streets']:
        if ped or w<6 or name not in('2nd Street','Polk Street','Howard Street','Folsom Street','McAllister Street','Beale Street','Townsend Street','Battery Street','Sansome Street'): continue
        P_=np.array(p,float).reshape(-1,2)/10; d=np.r_[0,np.cumsum(np.hypot(*np.diff(P_,axis=0).T))]; L=d[-1]
        if L<25: continue
        u=np.arange(0,L,.5); x=np.interp(u,d,P_[:,0]); y=np.interp(u,d,P_[:,1]); tx=np.gradient(x); ty=np.gradient(y); l=np.hypot(tx,ty); tx/=l; ty/=l; o=np.arange(-w/2+.1,w/2-.1,.125); X=x[:,None]-ty[:,None]*o; Y=y[:,None]+tx[:,None]*o; T=G[((1350-Y)/PX).astype(int).clip(0,19199),((X+1400)/PX).astype(int).clip(0,25599)]
        q=nd.uniform_filter1d(T.astype(float),11,axis=1); c=q.max(1)   # most green width of 1.4 m at each half meter
        prof=(q>.5).mean(0)
        for _ in range(3):
            k=int(prof.argmax())
            if prof[k]<.035: break
            r=q[:,max(0,k-4):k+5].max(1)>.45; r=nd.binary_closing(np.pad(r,40),np.ones(21))[40:-40]; r=nd.binary_opening(r,np.ones(13)); prof[max(0,k-14):k+15]=0
            if r.sum()*.5<6: continue
            lb,n=nd.label(r)
            for s in nd.find_objects(lb):
                a0,a1=s[0].start,s[0].stop; B=T[a0:a1].mean(0); e=np.flatnonzero(B[max(0,k-16):k+17]>.3*B[max(0,k-16):k+17].max())+max(0,k-16); lo,hi=o[e[0]],o[e[-1]]; 
                if not .9<hi-lo<3.8: m_=o[k]; lo,hi=m_-.75,m_+.75
                z=np.unique(np.r_[np.arange(a0,a1,8),a1-1]); A=np.c_[x[z]-ty[z]*lo,y[z]+tx[z]*lo]; D=np.c_[x[z]-ty[z]*hi,y[z]+tx[z]*hi][::-1]; O.append(dict(g=1,n=name,p=np.vstack([A,D]).round(2).tolist())); tot[name]=tot.get(name,0)+(a1-a0)*.5
    L=[q for q in json.load(open(R+'st_lanes.json')) if q['g']==0]; json.dump(L+O,open(R+'st_lanes.json','w')); print(sorted(((round(v),k) for k,v in tot.items()),reverse=True)[:40])
