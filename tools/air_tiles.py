# all street tiles of the city's yearly aerials, zoom 21, kept as jpg packs: raw/air8/<year>.npz-like folder db (one sqlite file per year). usage: air_tiles.py year...
import json,math,sys,io,sqlite3,pickle,time,numpy as np,shapely,http.client,ssl,threading,queue,urllib.request
from shapely import STRtree
R='/home/user/sf/raw/'; M=np.array(json.load(open(R+'fit.json'))); Mi=np.linalg.inv(M[:2]); Z=21; n=2**Z
def ll(p): q=(np.asarray(p,float)-M[2])@Mi; return q[:,0]-122.407,q[:,1]+37.789
def t_of(p): lon,lat=ll(p); s=np.sin(np.radians(lat)); return (lon+180)/360*n,(.5-np.log((1+s)/(1-s))/(4*math.pi))*n
def p_of(i,j): lon=np.asarray(i)/n*360-180; lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*np.asarray(j)/n)))); return np.c_[lon+122.407,lat-37.789,np.ones(np.size(lon))]@M
def need():
    road,walk,lots,land=[shapely.from_wkb(b) for b in pickle.load(open(R+'street.pkl','rb'))]; g=road.union(walk).buffer(2.5).simplify(.5); shapely.prepare(g)
    a,b=t_of([(-1410,1190),(1710,1190),(-1410,-1060),(1710,-1060)]); I,J=np.meshgrid(np.arange(int(a.min()),int(a.max())+1),np.arange(int(b.min()),int(b.max())+1)); I=I.ravel();J=J.ravel()
    c=np.stack([p_of(I+u,J+v) for u,v in((0,0),(1,0),(1,1),(0,1))],1); m=g.intersects(shapely.polygons(c)); return np.c_[I[m],J[m]]
if __name__=='__main__':
    L=need(); print('tiles',len(L),flush=True); T0=time.time()
    lim=int(__import__('os').environ.get('LIM','0'))
    for yr in sys.argv[1:]:
        db=sqlite3.connect(R+f'air8/{yr}.db'); db.execute('create table if not exists t(i int,j int,d blob,primary key(i,j))'); have=set(db.execute('select i,j from t')); Q=queue.Queue(); O=queue.Queue(200); k=0
        for i,j in L.tolist():
            if (i,j) not in have: Q.put((i,j)); k+=1
            if lim and k>=lim: break
        def work():
            op=urllib.request.build_opener()
            while 1:
                try: i,j=Q.get_nowait()
                except queue.Empty: O.put(None); return
                d=b''
                for t in range(4):
                    try: d=op.open(f'https://tile.sf.gov/api/tiles/{yr}/{Z}/{i}/{j}',timeout=40).read(); break
                    except Exception as e:
                        if '404' in str(e): break
                        time.sleep(1+t*2)
                O.put((i,j,d))
        N=16; [threading.Thread(target=work,daemon=True).start() for _ in range(N)]; e=0; s=0;c=0
        while e<N:
            r=O.get()
            if r is None: e+=1; continue
            db.execute('insert or replace into t values(?,?,?)',r); c+=1; s+=len(r[2])
            if c%1000==0: db.commit(); print(yr,c,k,round(s/1e6),'MB',round(time.time()-T0),'s',flush=True)
        db.commit(); print(yr,'done',c,round(s/1e6),'MB',round(time.time()-T0),'s',flush=True)
