# the city's 2025 aerial over every roof (plus 7 m for the lean of tall ones), into the same pack as the street tiles: raw/air8/p2025_rgb8cm.db
import json,sys,sqlite3,numpy as np,shapely; sys.path.insert(0,'/home/user/sf/tools'); import air_tiles as A
from shapely.geometry import Polygon
def need():
    B=json.load(open('/home/user/sf/site/data/buildings.json')); P=[Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(min(3+b[2]*.06,12)) for b in B if len(b[16])>5]; T=shapely.STRtree(P)
    a,b=A.t_of([(-1410,1190),(1710,1190),(-1410,-1060),(1710,-1060)]); I,J=np.meshgrid(np.arange(int(a.min()),int(a.max())+1),np.arange(int(b.min()),int(b.max())+1)); I=I.ravel();J=J.ravel()
    c=shapely.polygons(np.stack([A.p_of(I+u,J+v) for u,v in((0,0),(1,0),(1,1),(0,1))],1)); m=np.zeros(len(I),bool); m[np.unique(T.query(c,'intersects')[0])]=1; return np.c_[I[m],J[m]]
if __name__=='__main__':
    L=need(); db=sqlite3.connect(A.R+'air8/p2025_rgb8cm.db'); have=set(db.execute('select i,j from t')); print('roof tiles',len(L),'still to get',sum(tuple(x) not in have for x in L.tolist()),flush=True); db.close()
    exec(open(A.__file__).read().split("if __name__=='__main__':")[1].split('\n',2)[2].replace('\n    ','\n').replace('    lim=','lim=',1),{**vars(A),'L':L,'T0':__import__('time').time(),'sys':type('s',(),{'argv':['','p2025_rgb8cm']})})
