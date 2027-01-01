# the city's 2025 aerial over the ground between buildings that the street and roof passes skipped (read only for what the ground is made of): into raw/air8/p2025_rgb8cm.db
import sys,json,sqlite3,numpy as np,shapely; sys.path.insert(0,'/home/user/sf/tools'); import air_tiles as A
a,b=A.t_of([(-1410,1190),(1710,1190),(-1410,-1060),(1710,-1060)]); I,J=np.meshgrid(np.arange(int(a.min()),int(a.max())+1),np.arange(int(b.min()),int(b.max())+1)); L=np.c_[I.ravel(),J.ravel()]
db=sqlite3.connect(A.R+'air8/p2025_rgb8cm.db'); have=set(db.execute('select i,j from t')); db.close(); L=np.array([x for x in L.tolist() if tuple(x) not in have]); print('all',I.size,'to get',len(L),flush=True)
if len(sys.argv)>1: exec(open(A.__file__).read().split("if __name__=='__main__':")[1].split('\n',2)[2].replace('\n    ','\n').replace('    lim=','lim=',1),{**vars(A),'L':L,'T0':__import__('time').time(),'sys':type('s',(),{'argv':['','p2025_rgb8cm']})})
