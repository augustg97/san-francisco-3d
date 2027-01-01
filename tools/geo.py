# Expanded area: footprints, parcels, terrain, streets -> site/data (existing rows keep their order and data)
import json,re,numpy as np,collections,rasterio
from shapely.geometry import shape,Polygon,Point,LineString,box
from shapely.strtree import STRtree
from shapely.ops import unary_union
M=np.array(json.load(open('fit.json'))); Mi=np.linalg.inv(M[:2])
def xy(c): c=np.asarray(c,float)[:,:2]; return np.c_[c[:,0]+122.407,c[:,1]-37.789,np.ones(len(c))]@M
def big(g):
    if g.geom_type=='MultiPolygon' or g.geom_type=='GeometryCollection': L=[q for q in g.geoms if q.geom_type=='Polygon']; return max(L,key=lambda q:q.area) if L else Polygon()
    return g
def geom(s): return unary_union([Polygon(xy(r[0]),[xy(h) for h in r[1:]]).buffer(0) for r in s['coordinates']])
X0,Y0,X1,Y1=-1400,-1050,1700,1180; REG=box(X0,Y0,X1,Y1)
D=rasterio.open('dem.tif')
def dem(x,y):
    ll=(np.c_[np.atleast_1d(x),np.atleast_1d(y)]-M[2])@Mi; c=(ll[:,0]-122.407-D.bounds.left)/D.res[0]-.5; r=(D.bounds.top-ll[:,1]-37.789)/D.res[1]-.5
    global DA,r0,c0
    if 'DA' not in globals():
        from rasterio.windows import Window
        r0,c0=int(r.min())-90,int(c.min())-90; DA=D.read(1,window=Window(c0,r0,int(c.max())-c0+180,int(r.max())-r0+180)).astype(float)
    r-=r0;c-=c0; i=np.clip(r.astype(int),0,DA.shape[0]-2);j=np.clip(c.astype(int),0,DA.shape[1]-2);u=r-i;v=c-j
    return DA[i,j]*(1-u)*(1-v)+DA[i+1,j]*u*(1-v)+DA[i,j+1]*(1-u)*v+DA[i+1,j+1]*u*v
GS=10; nx,ny=(X1-X0)//GS+1,(Y1-Y0)//GS+1
_T=np.load('/home/user/sf/raw/g/dtm.npy',mmap_mode='r')
def ground():
    from scipy import ndimage as nd
    t=nd.gaussian_filter(np.asarray(_T,np.float32),1.6); return nd.map_coordinates(t,np.meshgrid(Y1-(Y0+GS*np.arange(ny))-.5,GS*np.arange(nx)-.5,indexing='ij'),order=1,mode='nearest')
Z=ground()
def gz(x,y):
    fx=np.clip((x-X0)/GS,0,nx-1.001);fy=np.clip((y-Y0)/GS,0,ny-1.001);i=int(fx);j=int(fy);u=fx-i;v=fy-j;a,b,c,e=Z[j,i],Z[j,i+1],Z[j+1,i],Z[j+1,i+1]
    return a+(b-a)*u+(e-b)*v if u>=v else a+(e-c)*u+(c-a)*v
if __name__=='__main__':
    B=json.load(open('orig_buildings.json')); old=[Polygon(np.array(b[16]).reshape(-1,2)/10).buffer(0) for b in B]; TO=STRtree(old)
    d=[gz(*g.centroid.coords[0])-b[3] for g,b in zip(old,B)]; print('ground vs old rows',np.percentile(d,[1,5,50,95,99]))
