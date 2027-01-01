# how far each roof leans in the 2025 aerial: the scan's picture of the roof is slid over the photo -> raw/roof/reg_<n>.json {row:[dx,dy,score,h]}
import sys; sys.path.insert(0,'/home/user/sf/tools'); from rf_lib import *
S=shapes(); ID,DS,IN=grid('mid'),grid('dsm'),grid('int'); B=json.load(open('/home/user/sf/site/data/buildings.json')); HB={b[0]:b[2] for b in B}
K=4
def g1(a): a=cv2.GaussianBlur(a.astype(np.float32),(0,0),.8); return np.hypot(cv2.Sobel(a,5,1,0),cv2.Sobel(a,5,0,1))
PR=None
def prior(i,h,c):
    d=np.hypot(PR[:,4]-c[0],PR[:,5]-c[1]); w=np.exp(-(d/110)**2)*np.clip(PR[:,2]-.42,0,.3)*(PR[:,6]!=i); j=w>.002; o=[]
    if j.sum()<5: return .8,.7,3.+.05*h
    q=PR[j]; w=w[j]; A_=np.c_[q[:,3]/30,np.ones(len(q)),]; A_=np.r_[A_,[[1.5,0],[0,2.]]]
    for k in(0,1):
        v=np.r_[q[:,k],0,2*.75]; W=np.r_[w,.15,.15]
        for it in range(8): x=np.linalg.lstsq(A_*np.sqrt(W)[:,None],v*np.sqrt(W),rcond=None)[0]; e=np.abs(A_@x-v); W=np.r_[w,.15,.15]/np.maximum(.3,e)
        o.append(float(x[0]*h/30+x[1]))
    return o[0],o[1],1.2+.022*h
def one(i):
    o=S[i]; P=np.array([p for _,rs in o['r'] for p in rs[0]]+[v[:2] for t in o['t'] for v in t[1]]); h=HB[i]; s=int((.15*h+2.6)*K); pad=6
    c0,r0=int((P[:,0].min()-X0)/C)-pad,int((Y1-P[:,1].max())/C)-pad; c1,r1=int((P[:,0].max()-X0)/C)+pad,int((Y1-P[:,1].min())/C)+pad
    if c0-s<0 or r0-s<0 or c1+s>=ID.shape[1] or r1+s>=ID.shape[0]: return None
    q=(slice(r0,r1),slice(c0,c1)); m=np.array(ID[q])==i; d=np.array(DS[q]); t=np.array(IN[q]); 
    if m.sum()<200: return None
    lo=np.percentile(d[m],5); d=np.maximum(d,lo-4); ok=(t>0)&m; w=cv2.GaussianBlur(ok.astype(np.float32),(0,0),.9); t=cv2.GaussianBlur(np.where(ok,t,0).astype(np.float32),(0,0),.9)/np.maximum(w,1e-2); md=np.median(t[m]); t=np.clip(t,md*.3,md*2); t[~m]=md*.5
    e=np.minimum(g1(d),3.)/3+np.minimum(g1(t)/(md*.8),1)*.8; mk=cv2.dilate(m.astype(np.uint8),np.ones((5,5))).astype(np.float32)
    im=aerial(X0+(c0-s)*C,Y1-(r1+s)*C,X0+(c1+s)*C,Y1-(r0-s)*C,K); g=im.max(2).astype(np.float32); g[g<1]=100; a=np.minimum(g1(np.log(g+12)),1.4)
    M=cv2.matchTemplate(a,e.astype(np.float32),cv2.TM_CCOEFF_NORMED,mask=mk); M[~np.isfinite(M)]=-1
    if PR is not None: # second pass: buildings near by lean alike, so their lean counts
        gx,gy=np.meshgrid((np.arange(M.shape[1])-s)*C,-(np.arange(M.shape[0])-s)*C); px,py,sd=prior(i,h,P.mean(0)); M=M-.16*np.minimum(4,np.hypot(gx-px,gy-py)/sd)
    v=np.unravel_index(M.argmax(),M.shape); return [round((v[1]-s)*C,2),round(-(v[0]-s)*C,2),round(float(M.max()),3),h,round(float(P[:,0].mean())),round(float(P[:,1].mean())),int(m.sum())]
if __name__=='__main__':
    a,n=int(sys.argv[1]),int(sys.argv[2]); O={}
    if len(sys.argv)>3: PR=np.array([v[:6]+[int(k)] for b in range(4) for k,v in json.load(open(R+f'roof/reg1_{b}.json')).items() if v[2]>.42])
    for i in sorted(S)[a::n]:
        try: v=one(i)
        except cv2.error as e: v=None
        if v: O[i]=v
    json.dump(O,open(R+f'roof/reg_{a}.json','w')); print(a,len(O))
