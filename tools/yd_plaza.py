# public squares are paved with stone or concrete: a shadow or a stain that yd_seg took for asphalt there becomes the paving beside it. Run after yd_seg, before st_make of the tiles it names.
import sys,json,glob,re,cv2,numpy as np,shapely,pyarrow.parquet as pq; sys.path.insert(0,'/home/user/sf/tools'); from geo import *
R='/home/user/sf/raw/'; G=[]
for k in('land_use','land'):
    for r in pq.read_table(R+f'ov/{k}.parquet').to_pylist():
        n=(r['names'] or {}).get('primary') or ''; g=shapely.transform(shapely.from_wkb(r['geometry']),lambda c:xy(c))
        if r['class'] in('plaza','square','park','pedestrian') and 'Polygon' in g.geom_type and 300<g.area<5e4: G.append((n,r['class'],g.buffer(0).buffer(-.5)))
S=200/2500; T=[]
for f in sorted(glob.glob(R+'yd/p_*.json')):
    i,j=map(int,re.findall(r'p_(\d+)_(\d+)',f)[0]); x0,y1=-1400+i*200,-1050+(j+1)*200; B=shapely.box(x0,y1-200,x0+200,y1); H=[g for g in G if g[2].intersects(B)]
    if not H: continue
    L=cv2.imread(f'{R}yd/l_{i}_{j}.png',-1); P=json.load(open(f)); pad=(L.shape[0]-2500)//2; ch=0
    for n,c,g in H:
        m=np.zeros(L.shape,np.uint8)
        for q in getattr(g,'geoms',[g]):
            if q.geom_type=='Polygon': cv2.fillPoly(m,[np.round(np.c_[(np.array(q.exterior.coords)[:,0]-x0)/S+pad,(y1-np.array(q.exterior.coords)[:,1])/S+pad]).astype(np.int32)],1)
        al=np.bincount(L.ravel(),minlength=len(P)+1); In=np.bincount(L[m>0],minlength=len(P)+1); hard=[k for k in range(1,len(P)+1) if P[k-1][0]=='c' and In[k]>.5*al[k]]; asp=[k for k in range(1,len(P)+1) if P[k-1][0]=='a' and In[k]>.5*al[k]]
        ha,aa=sum(In[k] for k in hard)*S*S,sum(In[k] for k in asp)*S*S
        if aa>60: print(i,j,c,n,'asphalt',round(aa),'hard',round(ha))
        if '--fix' in sys.argv and aa>60 and ha>aa*.4:
            z=np.average([P[k-1][1:4] for k in hard],axis=0,weights=[In[k] for k in hard]).round(1).tolist()
            for k in hard+asp:
                if k in asp or In[k]*S*S>60 and max(abs(P[k-1][1+q]-z[q]) for q in range(3))<32: P[k-1]=['c',*z,*P[k-1][4:5],*(P[hard[0]-1][5:])]; L[L==k]=hard[0]; ch=1   # one piece of paving, without a seam
    if ch: cv2.imwrite(f'{R}yd/l_{i}_{j}.png',L); json.dump(P,open(f,'w')); T.append((i,j))
print('tiles',*[f'{a}_{b}' for a,b in T])
