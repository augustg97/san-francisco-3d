# shared by the roof tools: the page's own shapes, the scan rasters, the 2025 aerial as data
import json,gzip,base64,sqlite3,sys,os,pickle,numpy as np,cv2
sys.path.insert(0,'/home/user/sf/tools'); import air_tiles as A
R='/home/user/sf/raw/'; X0,Y1,C=-1400,1180,.25
def shapes():
    f=R+'shape_dec.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    j=json.load(open('/home/user/sf/site/real/shape.json')); raw=np.frombuffer(gzip.decompress(base64.b64decode(j['z'])),np.uint8); n=j['n']; a=(raw[:n].astype(np.uint16)|(raw[n:].astype(np.uint16)<<8)).astype(np.int16).tolist(); it=iter(a); N=lambda: next(it); D=lambda: next(it)/10; S={}
    while 1:
        try: b=N()
        except StopIteration: break
        o=dict(w=[],r=[],t=[]); S[b]=o
        for _ in range(N()): o['w'].append([D() for _ in range(6)]+[N()])
        for _ in range(N()): y=D(); o['r'].append((y,[[(D(),D()) for _ in range(N())] for _ in range(N())]))
        for _ in range(N()):
            y0=D(); V=[(D(),D(),D()) for _ in range(N())]; F=[N() for _ in range(3*N())]; E=[N() for _ in range(2*N())]; o['t'].append((y0,V,F,E))
    pickle.dump(S,open(f,'wb')); return S
_db={}
def aerial(x0,y0,x1,y1,k,yr='p2025_rgb8cm'):
    "north-up picture of a box in local metres, k pixels a metre; BGR, 0 where nothing was loaded"
    db=_db.get(yr) or _db.setdefault(yr,sqlite3.connect(f'file:{R}air8/{yr}.db?mode=ro',uri=True,timeout=60)); a,b=A.t_of([(x0,y0),(x1,y0),(x0,y1),(x1,y1)]); i0,i1,j0,j1=int(a.min()),int(a.max()),int(b.min()),int(b.max()); im=np.zeros(((j1-j0+1)*256,(i1-i0+1)*256,3),np.uint8)
    for i,j,d in db.execute('select i,j,d from t where i between ? and ? and j between ? and ?',(i0,i1,j0,j1)):
        q=cv2.imdecode(np.frombuffer(d,np.uint8),1) if len(d)>100 else None
        if q is not None and q.shape==(256,256,3): im[(j-j0)*256:(j-j0+1)*256,(i-i0)*256:(i-i0+1)*256]=q
    W,H=round((x1-x0)*k),round((y1-y0)*k); s=max(1,round(17/k)) # about 17 px a metre in the tiles
    if s>1: im=cv2.blur(im,(s,s))
    X,Y=np.meshgrid(x0+(np.arange(W)+.5)/k,y1-(np.arange(H)+.5)/k); u,v=A.t_of(np.c_[X.ravel(),Y.ravel()]); return cv2.remap(im,((u-i0)*256-.5).reshape(H,W).astype(np.float32),((v-j0)*256-.5).reshape(H,W).astype(np.float32),1)
def grid(n): return np.load(R+f'g/{n}.npy',mmap_mode='r')
