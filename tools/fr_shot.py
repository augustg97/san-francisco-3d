# straight-on pictures of fronts from the placed photos -> raw/rc/<front>_<k>.jpg (2 cm a pixel; outside + 1.5 m) and what hides the wall -> _m.png
import sys; sys.path.insert(0,'/home/user/sf/tools'); from pano import *; import mly_det as D,urllib.request,time
os.makedirs(R+'rc',exist_ok=True); os.makedirs('/tmp/mly',exist_ok=True); PX=.02; MG=1.5; UPZ=2.5
def fetch(i):
    f=f'/tmp/mly/{i}.jpg'
    if os.path.exists(f): return f
    for t in range(4):
        try:
            u=json.load(urllib.request.urlopen(f'https://graph.mapillary.com/{i}?fields=thumb_original_url',timeout=60))['thumb_original_url']; b=urllib.request.urlopen(u,timeout=120).read(); open(f+'.p','wb').write(b); os.replace(f+'.p',f); return f
        except Exception as e: time.sleep(1+t)
    return None
def pose(q):
    p=json.load(open(R+f"pose2/{q['id']}.json")); z=float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0])+p[3]; a=np.radians(p[2]); Z=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); return dict(c=[p[0],p[1],z],R=rod(q['computed_rotation'])@Z.T),p
def rect(g,q,k,name,off=0.):
    f=fetch(q['id'])
    if not f: return None
    ps,p=pose(q); P=Pano(q,ps); P._i=cv2.imread(f)
    if P._i is None: return None
    P.H,P.W=P._i.shape[:2]; a,e=np.array(g['a']),np.array(g['e']); t=(e-a)/g['l']; n=np.array([t[1],-t[0]]); z0=g['g0']-.6; z1=g['top']+UPZ; U=np.arange(-MG,g['l']+MG,PX)+PX/2; Z=np.arange(z1,z0,-PX)-PX/2; uu,zz=np.meshgrid(U,Z); W=np.dstack([a[0]+t[0]*uu+n[0]*off,a[1]+t[1]*uu+n[1]*off,zz]); im,d=P.sample(W); m=D.mask(q['id'],2048); u,v,_=P.uv(W[::4,::4]); mm=cv2.remap(m,u*(2048/P.W),v*(1024/P.H),cv2.INTER_NEAREST,borderMode=cv2.BORDER_WRAP); cv2.imwrite(R+f'rc/{name}.jpg',im,[1,84]); cv2.imwrite(R+f'rc/{name}_m.png',mm); return im,mm
