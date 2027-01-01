# street walls of a building from its scan outline, and flat photo views of them. fronts.py preview <row>...
import sys; sys.path.insert(0,'/home/user/sf/tools'); from pv import *
SHP=json.load(open(R+'shapes.json')); ROWS=json.load(open(R+'rows.json'))
def ring(row):
    s=SHP.get(str(row)); 
    if s: return max((np.array(q,float).reshape(-1,2)/10 for part in s[1][:1] for poly in part[1] for q in poly[:1]),key=len),s[1][0][0]
    return np.array(ROWS[row][16],float).reshape(-1,2)/10,ROWS[row][2]
class Wall:
    def __init__(s,a,b,h,row=None): # a->b with the street on the right-hand side
        s.a=np.array(a,float); s.b=np.array(b,float); s.w=np.hypot(*(s.b-s.a)); s.t=(s.b-s.a)/s.w; s.n=np.array([s.t[1],-s.t[0]]); s.h=h; s.row=row; e=np.array([s.a+s.n*.6,s.b+s.n*.6]); g=ground(e[None,:,0].astype(np.float32),e[None,:,1].astype(np.float32))[0]; s.z0=float(g.min())-.2; s.g=g
    def pts(s,px,off=0.,top=2.,x0=0,x1=None):
        x1=s.w if x1 is None else x1; nx=int((x1-x0)/px); nz=int((s.h+top)/px); u=x0+(np.arange(nx)+.5)*px; z=s.z0+s.h+top-(np.arange(nz)+.5)*px; U,Z=np.meshgrid(u,z); X=s.a[0]+s.t[0]*U+s.n[0]*off; Y=s.a[1]+s.t[1]*U+s.n[1]*off; return np.dstack([X,Y,Z]).astype(np.float32)
    def views(s,far=38,mind=2.5):
        o=[]
        for p in all_():
            d=(p.c[:2]-s.a)@s.n; u=(p.c[:2]-s.a)@s.t
            if d<mind or d>far or u<-1.6*d or u>s.w+1.6*d: continue
            o.append((d,u,p))
        return o
if __name__=='__main__' and sys.argv[1]=='list':
    for r in map(int,sys.argv[2:]): c,h=ring(r); print(r,ROWS[r][1],h,c.round(1).tolist())
