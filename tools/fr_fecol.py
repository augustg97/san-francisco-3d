# the true colour of a fire escape, from its rails and landing edges in the photo surface: thin level lines that run its whole width
import cv2,numpy as np,json
def fecol(sk,I,x):
    if 'b' not in I: return None
    im=cv2.imread(sk+'_b.webp')
    if im is None: return None
    z0,z1=I['b'][:2]; h,w=im.shape[:2]; p=h/(z1-z0); G=im.astype(np.float32); g=G.mean(2); V=[]
    a,c=max(0,int(x[1]*p)+2),min(w,int(x[2]*p)-2)
    if c-a<14: return None
    bg=cv2.blur(g[:,a:c],(1,11)); d=np.median(g[:,a:c]-bg,1)
    for z in x[3]:
        for lo,hi in((-.35,.3),(.65,1.35)):
            y0,y1=int((z1-z-hi)*p),int((z1-z-lo)*p)
            if y0<6 or y1>h-6: continue
            for s in(1,-1):
                y=y0+int(np.argmax(s*d[y0:y1])); V.append((s,s*d[y],np.median(G[y,a:c],0)))
    if len(V)<4: return None
    L=[v for v in V if v[0]>0]; D=[v for v in V if v[0]<0]; l,k=np.mean([v[1] for v in L]),np.mean([v[1] for v in D])
    if max(l,k)<7 or min(l,k)*1.2>max(l,k): return None
    Q=L if l>k else D; m=np.median([v[2] for v in Q],0); m=m+(m-np.median(G[:,a:c].reshape(-1,3),0))*(1 if l>k else .5); return '#%02x%02x%02x'%tuple(int(v) for v in np.clip(m,18,235)[::-1])
