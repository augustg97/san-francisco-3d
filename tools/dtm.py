# bare ground from the laser scan: g/dtm.npy at 1 m, and filled surface g/dsm.npy at 0.25 m
import numpy as np
from scipy import ndimage as nd
G='/home/user/sf/raw/g/'
a=np.load(G+'gnd.npy',mmap_mode='r'); H,W=a.shape
b=np.asarray(a).reshape(H//4,4,W//4,4).min((1,3)); b[b>900]=np.nan
m=nd.generic_filter if 0 else None
ok=~np.isnan(b)
def fill(z,ok):
    i=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); return z[tuple(i)]
f=fill(b,ok)
# smooth only where nothing was measured (under buildings): relax the gaps
med=nd.median_filter(f,5); f=np.where(np.abs(f-med)>1.5,med,f); s=f.copy(); hole=~ok
for sig in (24,12,6,3):
    w=nd.gaussian_filter((~hole).astype(np.float32),sig); v=nd.gaussian_filter(np.where(hole,0,f).astype(np.float32),sig); e=v/np.maximum(w,1e-6); u=hole&(w>.02); s[u]=e[u]
s=np.where(hole,nd.gaussian_filter(s,2),s); s=nd.gaussian_filter(s,.7); np.save(G+'dtm.npy',s.astype(np.float32)); print('dtm',s.min(),s.max(),'measured',ok.mean())
L=np.load(G+'last.npy'); ok=L>-900; i=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True); L=L[tuple(i)]; np.save(G+'dsm.npy',nd.median_filter(L,3)); print('dsm done')
