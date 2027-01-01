# points of the laser scan around a place: ptx.py x y r out.npy  -> x,y,z,intensity (local metres, height above datum)
import sys,os,numpy as np,laspy; sys.path.insert(0,'/home/user/sf/tools'); import lidar_grid as G
def pts(x,y,r):
    P=[]
    for k in G.E:
        if int(k.split('-')[0])>9 or not G.E[k] or not os.path.exists(f'ept/{k}.laz'): continue
        b=G.boxof(k)
        if b[0]>x+r or b[2]<x-r or b[1]>y+r or b[3]<y-r: continue
        L=laspy.read(f'ept/{k}.laz'); u,v=G.loc(np.asarray(L.x),np.asarray(L.y)); m=(np.hypot(u-x,v-y)<r); P.append(np.c_[u[m],v[m],np.asarray(L.z)[m],np.asarray(L.intensity)[m]])
    return np.concatenate(P)
if __name__=='__main__': a=pts(*map(float,sys.argv[1:4])); np.save(sys.argv[4],a.astype(np.float32)); print(a.shape,a[:,2].min(),a[:,2].max())
