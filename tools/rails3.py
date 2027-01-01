# the cable car tracks the map data lacks: straightened strips of the aerials, five years' median, tracks found by their profile (rails 1.067 m apart, slot between)
import sys; sys.path.insert(0,'/home/user/sf/tools')
from st_tile import *
M=json.load(open('/home/user/sf/site/data/meta.json'))['streets']
def line(name,lo,hi,ax):   # centre line of a street between two values of x (0) or y (1), ordered upward
    S=sorted([sorted((np.array(s[3]).reshape(-1,2)/10).tolist(),key=lambda p:p[ax]) for s in M if s[0]==name and lo-60<np.array(s[3]).reshape(-1,2)[:,ax].mean()/10<hi+60],key=lambda s:s[0][ax]); P=[]
    for s in S:
        for p in s:
            if not P or p[ax]>P[-1][ax]+.5: P.append(p)
    return np.array(P)
LG=[]
def strip(P,lo,hi,ax,half=6.5,ds=.16):
    sh={}; mk={}
    l=np.r_[0,np.hypot(*np.diff(P,axis=0).T).cumsum()]; k=np.arange(0,l[-1],ds); q=np.c_[np.interp(k,l,P[:,0]),np.interp(k,l,P[:,1])]; w=61; pad=np.pad(q,((w,w),(0,0)),'edge'); q=np.c_[np.convolve(pad[:,0],np.ones(w)/w,'same'),np.convolve(pad[:,1],np.ones(w)/w,'same')][w:-w]; q=q[(q[:,ax]>=lo)&(q[:,ax]<=hi)]; d=np.gradient(q,axis=0); d/=np.hypot(*d.T)[:,None]; n=np.c_[-d[:,1],d[:,0]]; T=np.arange(-half,half+.01,.08); X=q[:,0,None]+n[:,0,None]*T; Y_=q[:,1,None]+n[:,1,None]*T; out=[]
    for yr in('2025','2024','2023','2022','2021'):
        o=np.full(X.shape,np.nan,np.float32)
        for a in range(0,len(q),500):
            s=slice(a,a+500); x0=X[s].min()-2; y1=Y_[s].max()+2; m=int(max(X[s].max()-x0,y1-Y_[s].min())/PX)+30; im=year(yr,x0,y1,m)
            if yr=='2025': mk[a]=ras(ST[0],x0,y1,m,1).astype(np.float32)
            g_=np.log(im.astype(np.float32).mean(-1)+12); g_=np.clip(g_-cv2.GaussianBlur(g_,(0,0),9),-.5,.5)*mk[a]
            if yr=='2025': sh[a]=g_; dx=dy=0.
            else:
                (dx,dy),rs=cv2.phaseCorrelate(sh[a],g_,cv2.createHanningWindow((m,m),cv2.CV_32F)); dx,dy=(dx,dy) if rs>.02 and np.hypot(dx,dy)<12 else (0.,0.); LG.append((yr,round(dx,1),round(dy,1)))
            if im is not None: o[s]=cv2.remap(im.astype(np.float32).mean(-1),((X[s]-x0)/PX-.5+dx).astype(np.float32),((y1-Y_[s])/PX-.5+dy).astype(np.float32),cv2.INTER_LINEAR)
        g=np.log(o+12); out.append(g-cv2.GaussianBlur(g,(0,0),12))
    return q,n,T,np.median(out,0),out
if __name__=='__main__':
    J=dict(powell=('Powell Street',436,686,1),jackson=('Jackson Street',-982,-252,0),washington=('Washington Street',-965,-236,0),mason=('Mason Street',556,1180,1),hyde=('Hyde Street',280,1180,1)); nm=sys.argv[1]; s=J[nm]; P=line(*s); q,n,T,h,o=strip(P,*s[1:]); np.savez(f'/tmp/rl_{nm}.npz',q=q,n=n,T=T,h=h)
    c=np.clip(cv2.resize(h,(h.shape[1]*3,h.shape[0]//3),interpolation=cv2.INTER_AREA)*300+128,0,255).astype(np.uint8); m=700; c=np.hstack([np.pad(c[a:a+m],((0,m-len(c[a:a+m])),(0,6))) for a in range(0,len(c),m)]); cv2.imwrite(f'/tmp/s/rl_{nm}.png',c); print(nm,h.shape,LG[::3])
