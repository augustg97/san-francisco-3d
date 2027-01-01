# the ground between buildings, on the 200 m tiles of the streets at 12.5 cm
import sys,json,cv2,numpy as np,shapely; sys.path.insert(0,'/home/user/sf/tools'); import st_tile as T
from shapely.geometry import Polygon
B_='/home/user/sf/'; R=B_+'raw/'; PX=.125; N=int(216/PX)   # with the 8 m margin: 1728
def rc(i,j): return -1400+200*i-8,-1050+200*(j+1)+8
BL=None
def blds():
    global BL
    if BL is None: BL=[(Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(0) if len(b[16])>5 else None) for b in json.load(open(B_+'site/data/buildings.json'))]
    return BL
def px(P,i,j): x0,y1=rc(i,j); return np.round((np.asarray(P,float)[:,:2]-[x0,y1])*[16/PX,-16/PX]).astype(np.int32)
def foot(i,j,grow=0):
    x0,y1=rc(i,j); m=np.zeros((N,N),np.uint8); bx=shapely.box(x0-3,y1-219,x0+219,y1+3)
    for p in blds():
        if p is None or not p.intersects(bx): continue
        for q in getattr(p,'geoms',[p]): 
            t=np.zeros_like(m); cv2.fillPoly(t,[px(q.exterior.coords,i,j)]+[px(h.coords,i,j) for h in q.interiors],1,cv2.LINE_8,4); m|=t
    return m
def air(i,j,yr='2025'):
    x0,y1,n=T.grid(i,j); a=T.year(yr,x0,y1,n); return None if a is None else cv2.resize(a,(N,N),interpolation=cv2.INTER_AREA)
def street(i,j): return cv2.resize(cv2.imread(f'{R}st/{i}_{j}_C.png',0),(N,N),interpolation=cv2.INTER_NEAREST)
def scan(name,i,j):
    global _G
    try: _G
    except NameError: _G={}
    if name not in _G: _G[name]=np.load(f'{R}g/{name}.npy',mmap_mode='r')
    return _G[name]
