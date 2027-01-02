# candidate street views of a tall tower (Russ, Shell): lmk_tower.py russ_building -> /tmp/cand/*.jpg and .tsv; needs /tmp/survey from survey.py; look and pick by eye
import sys,json,os; sys.path.insert(0,'/home/user/sf/tools'); import cv2,numpy as np,concurrent.futures as cf
from fr_shot import fetch,pose,Pano,R
name=sys.argv[1]; OUT='/tmp/cand/'; os.makedirs(OUT,exist_ok=True); D=np.load(R+'g/dsm.npy',mmap_mode='r'); Z=np.load(R+'mly_xy.npz'); XY,ID,WHO=Z['xy'],Z['id'],Z['who']; HAVE={f[:-5] for f in os.listdir(R+'pose2')}
B={b[0]:b for b in json.load(open('/home/user/sf/site/data/buildings.json'))}; r={'russ_building':610,'shell_building':365}[name]; b=B[r]; P=np.array(b[16],float).reshape(-1,2)/10; g=b[3]; top=g+b[2]
j=json.load(open(f'/tmp/survey/{name}.json')); lv=j['outlines_at_height']; ks=sorted(map(float,lv)); k=[q for q in ks if q<top*.9][-1]; T=np.array(max(lv[str(k)],key=lambda q:cv2.contourArea(np.array(q,np.float32)))) ; c=(T.min(0)+T.max(0))/2; half=np.ptp(T,0).max()/2; print(name,k,c,half,g,top)
def h(x,y): return np.asarray(D[np.clip(((1180-y)*4).astype(int),0,8919),np.clip(((x+1400)*4).astype(int),0,12399)])
d=np.hypot(*(XY-c).T); C=[]
for i in np.flatnonzero((d>25)&(d<260)):
    if ID[i] not in HAVE: continue
    o=XY[i]; oz=float(h(o[:1],o[1:])[0])+2.5; F=[]
    if oz>g+25: continue
    for p in T[::max(1,len(T)//10)]:
        for f in (.15,.35,.6,.85):
            zt=g+(top-g)*f; n=np.hypot(*(p-o)); s=np.linspace(.03,1-2/n,90); F.append((f,np.all(h(o[0]+(p[0]-o[0])*s,o[1]+(p[1]-o[1])*s)<oz+(zt-oz)*s+1)))
    v=np.mean([a for _,a in F]); C.append((v+(.12 if str(WHO[i]).startswith('marker_geo') else 0)-max(0,d[i]-150)/600-max(0,45-d[i])/80,i))
C.sort(reverse=True); take=[]
for v,i in C:
    if all(np.hypot(*(XY[i]-XY[t]))>22 for _,t in take): take.append((v,i))
    if len(take)==12: break
print([(round(v,2),ID[i],str(WHO[i])) for v,i in take]); W={ID[i] for _,i in take}; Q={q['id']:q for q in json.load(open(R+'mly_box.json')) if q['id'] in W}
def cut(a):
    n,(v,i)=a; q=Q.get(ID[i]); f=q and q['is_pano'] and fetch(q['id'])
    if not f: return
    ps,p=pose(q); im=Pano(q,ps); im._i=cv2.imread(f)
    if im._i is None: return
    im.H,im.W=im._i.shape[:2]; o=np.array(im.c); D2=np.r_[c,(g+top)/2]-o; dist=np.linalg.norm(D2); e=D2/dist; r=np.cross(e,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,e); n2=np.hypot(*(c-o[:2])); hi=np.arctan2(top-o[2],n2-half*.5); lo=np.arctan2(g-o[2],n2); va=min((hi-lo)/2*1.25+.05,1.0); ha=min(np.arctan(half*1.9/n2)+.08,1.0); px=2*np.tan(va)/1300; w=int(2*np.tan(ha)/px); U,V=np.meshgrid((np.arange(w)-w/2)*px,(650-np.arange(1300))*px); m,_=im.sample(o+e+r*U[...,None]+u*V[...,None],cv2.INTER_AREA); cv2.imwrite(f'{OUT}{name}_{n}.jpg',m,[1,88]); return f"{name}_{n}.jpg\t{q['id']}\t{WHO[i]}\t{o[0]:.1f}\t{o[1]:.1f}\t{o[2]:.1f}"
with cf.ThreadPoolExecutor(4) as ex: open(OUT+name+'.tsv','w').write('\n'.join(x for x in ex.map(cut,enumerate(take)) if x)+'\n')
