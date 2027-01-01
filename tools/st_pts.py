# laser points standing over the streets and walks (0.3 to 15 m above ground) -> raw/st_pts_<part>.npy: x, y, height, intensity
import sys; sys.path.insert(0,'/home/user/sf/tools'); import lidar_grid as G,numpy as np,laspy,os,pickle,shapely,cv2,time
part,n=map(int,sys.argv[1:3]); g=[shapely.from_wkb(b) for b in pickle.load(open('street.pkl','rb'))]; a=g[0].union(g[1]).buffer(.6); R=.25; M=np.zeros((G.H,G.W),np.uint8); f=lambda c:np.round((np.array(c)[:,:2]-[G.X0,G.Y1])*[1/R,-1/R]).astype(np.int32)
for q in a.geoms: cv2.fillPoly(M,[f(q.exterior.coords)]+[f(h.coords) for h in q.interiors],1)
Z=np.load('g/dtm.npy',mmap_mode='r'); s=Z.shape[0]/G.H; O=[]; t=time.time(); K=sorted(k for k in G.E if int(k.split('-')[0])<=9 and G.E[k] and os.path.exists(f'ept/{k}.laz'))[part::n]
from scipy.ndimage import map_coordinates
Zr=1/( (G.X1-G.X0)/Z.shape[1])
for k in K:
    b=G.boxof(k)
    if b[1]>G.Y1 or b[3]<G.Y0 or b[0]>G.X1 or b[2]<G.X0: continue
    c0,c1=max(0,int((b[0]-G.X0)/R)),int((b[2]-G.X0)/R)+1; r0,r1=max(0,int((G.Y1-b[3])/R)),int((G.Y1-b[1])/R)+1
    if not M[r0:r1,c0:c1].any(): continue
    try: L=laspy.read(f'ept/{k}.laz')
    except Exception: continue
    x,y=G.loc(np.asarray(L.x),np.asarray(L.y)); cl=np.asarray(L.classification); m=(x>G.X0)&(x<G.X1-.3)&(y>G.Y0+.3)&(y<G.Y1)&(cl!=7)&(cl!=18); x,y=x[m],y[m]; m2=M[((G.Y1-y)/R).astype(int),((x-G.X0)/R).astype(int)]>0; x,y=x[m2],y[m2]
    if not len(x): continue
    z=np.asarray(L.z)[m][m2]; h=z-map_coordinates(Z,[(G.Y1-y)*Zr-.5,(x-G.X0)*Zr-.5],order=1,mode='nearest'); m3=(h>.3)&(h<15); O.append(np.c_[x[m3]-0,y[m3],h[m3],np.asarray(L.intensity)[m][m2][m3]].astype(np.float32))
O=np.concatenate(O); np.save(f'st_pts_{part}.npy',O); print(part,O.shape,round(time.time()-t),'s')
