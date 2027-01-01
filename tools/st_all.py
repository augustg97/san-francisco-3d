# every tile: bare ground, paint, export.  st_all.py part parts   (skips finished tiles)
import sys,os,time,subprocess; sys.path.insert(0,'/home/user/sf/tools'); a,b=int(sys.argv[1]),int(sys.argv[2]); sys.argv=['x','none','0']
import json,shapely,pickle
R='/home/user/sf/raw/'; ST=shapely.union_all([shapely.from_wkb(q) for q in pickle.load(open(R+'street.pkl','rb'))[:2]]); shapely.prepare(ST)
T=[(i,j) for i in range(16) for j in range(12)]; T.sort(key=lambda t:(t[0]-7)**2+(t[1]-6)**2); T=T[a::b]
for i,j in T:
    x,y=-1400+200*i,-1050+200*j
    if os.path.exists(f'/home/user/sf/raw/st_c/c_{i}_{j}.jpg') and os.path.exists(R+f'st/{i}_{j}_paint.json') and (i,j) not in((10,8),(9,4),(4,7)) or ST.intersection(shapely.box(x,y,x+200,y+200)).area<60: continue
    t=time.time(); e=''
    for s in('st_tile','st_paint','st_out'):
        r=subprocess.run(['nice','-n','8',sys.executable,f'/home/user/sf/tools/{s}.py',str(i),str(j)],capture_output=True,text=True); e+=r.stderr[-300:]
    print(i,j,round(time.time()-t),'s',e,flush=True)
print('all done',a)
