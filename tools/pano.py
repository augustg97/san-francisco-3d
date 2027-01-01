# camera model and pose helpers for the 360 photos: world is local metres (x east, y north, z up)
import json,numpy as np,cv2,os
R='/home/user/sf/raw/'; M=np.array(json.load(open(R+'fit.json')))
def rod(v): return cv2.Rodrigues(np.array(v,float))[0]
def local(lon,lat): return np.array([lon+122.407,lat-37.789,1])@M
class Pano:
    def __init__(s,q,pose=None):
        s.id=q['id']; s.t=q['captured_at']; s.W,s.H=q['width'],q['height']; s.q=q
        a,b=q['computed_geometry']['coordinates']; s.c=np.r_[local(a,b),q.get('computed_altitude') or 0]; s.R=rod(q['computed_rotation'])
        if pose: s.c=np.array(pose['c'],float); s.R=np.array(pose['R'],float)
    def img(s):
        if not hasattr(s,'_i'): s._i=cv2.imread(R+'mly/'+s.id+'.jpg'); s.H,s.W=s._i.shape[:2]
        return s._i
    def uv(s,P):  # P (...,3) world -> pixel maps
        d=(np.asarray(P,float)-s.c)@s.R.T; n=np.linalg.norm(d,axis=-1); lon=np.arctan2(d[...,0],d[...,2]); lat=np.arcsin(np.clip(-d[...,1]/n,-1,1))
        return ((lon/(2*np.pi)+.5)*s.W-.5).astype(np.float32),((.5-lat/np.pi)*s.H-.5).astype(np.float32),n
    def sample(s,P,interp=cv2.INTER_CUBIC):
        u,v,n=s.uv(P); return cv2.remap(s.img(),u,v,interp,borderMode=cv2.BORDER_WRAP),n
_T=None
def ground(X,Y):  # fine bare-earth height from the scan (1 m cells)
    global _T
    from scipy import ndimage as nd
    if _T is None: _T=nd.gaussian_filter(np.asarray(np.load(R+'g/dtm.npy',mmap_mode='r'),np.float32),.8)
    return cv2.remap(_T,(np.asarray(X)+1400-.5).astype(np.float32),(1180-np.asarray(Y)-.5).astype(np.float32),cv2.INTER_LINEAR)
import datetime
def items(tag,step=1):
    w,_,d=tag.partition('@'); return [q for q in json.load(open(R+'mly_pilot.json')) if (q.get('creator')or{}).get('username')==w and q['is_pano'] and q.get('computed_rotation') and str(datetime.date.fromtimestamp(q['captured_at']/1000)).startswith(d) and os.path.exists(R+'mly/'+q['id']+'.jpg')]
_rig={}
def rig(tag):
    if tag not in _rig: _rig[tag]=(cv2.erode(cv2.imread(R+f'rig_{tag}.png',0),np.ones((9,9)))>0).astype(np.uint8)
    return _rig[tag]
def rigmask(tag,lon,lat): m=rig(tag); return cv2.remap(m,((lon/(2*np.pi)+.5)*m.shape[1]-.5).astype(np.float32),((.5-lat/np.pi)*m.shape[0]-.5).astype(np.float32),cv2.INTER_NEAREST,borderMode=cv2.BORDER_WRAP)>0
