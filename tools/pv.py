# solved photos: all() -> list of Pano with world pose (z from the scan ground plus the rig height)
import sys; sys.path.insert(0,'/home/user/sf/tools')
from pano import *
def rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
_all=None
def all_():
    global _all
    if _all is None:
        PO=json.load(open(R+'pose_all.json')); _all=[]
        for q in json.load(open(R+'mly_pilot.json')):
            if q['id'] in PO:
                x,y,yaw,H,tag,v=PO[q['id']]; p=Pano(q); p.c=np.array([x,y,float(ground(np.float32([[x]]),np.float32([[y]]))[0,0])+H]); p.R=p.R@rz(yaw).T; p.tag=tag; p.HH=H; p.v=v; _all.append(p)
    return _all
def mask(p,P):
    d=(np.asarray(P,float)-p.c)@p.R.T; n=np.linalg.norm(d,axis=-1); return rigmask(p.tag,np.arctan2(d[...,0],d[...,2]),np.arcsin(np.clip(-d[...,1]/n,-1,1)))
