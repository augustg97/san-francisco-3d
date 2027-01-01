# cars of all tiles -> street.json 'cars': [x,y,heading,kind 0 sedan 1 SUV 2 van,colour or -1]
import sys,json,glob,re,subprocess,math,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
from scipy.spatial import cKDTree as KD
R='/home/user/sf/raw/st/'; T=[re.findall(r'(\d+)_(\d+)_now',f)[0] for f in glob.glob(R+'*_now.png')]
if len(sys.argv)<2: list(TP(3).map(lambda t:subprocess.run([sys.executable,'/home/user/sf/tools/st_cars.py',*t],capture_output=True),T))
M=[s for s in json.load(open('/home/user/sf/site/data/meta.json'))['streets'] if not s[7]]; sg=[]; mk=[]   # nobody parks on Market Street
for s in M:
    p=np.array(s[3]).reshape(-1,2)/10
    for a,b in zip(p[:-1],p[1:]):
        for k in np.linspace(0,1,max(2,int(np.hypot(*(b-a))/6))): sg.append([*(a+(b-a)*k),math.atan2(*(b-a)[::-1]),s[6] or 0,s[1]]); mk.append(s[0]=='Market Street')
sg=np.array(sg); K=KD(sg[:,:2]); bars=[]; C=[]
for i,j in T:
    bars+=[np.mean(b['q'],0) for b in json.load(open(f'{R}{i}_{j}_paint.json'))['bars'] if True] if glob.glob(f'{R}{i}_{j}_paint.json') else []
    C+=json.load(open(f'{R}{i}_{j}_cars.json')) if glob.glob(f'{R}{i}_{j}_cars.json') else []
B=KD(np.array(bars)); out=[]; seen=[]
for x,y,a,l,c in C:
    if -1016<x<-824 and 68<y<260: continue
    if any(math.hypot(x-u,y-v)<3.4 for u,v in seen[-400:]) or len(B.query_ball_point([x,y],2.4))>1: continue
    if mk[K.query([x,y])[1]]: continue
    q=sg[K.query([x,y])[1]]; h=q[2] if q[3]>0 else q[2]+math.pi if q[3]<0 else a   # one way: with the traffic; else the kerb on the right
    if math.cos(h-a)<0: a+=math.pi
    r=math.sin(x*12.98+y*78.2)*43758.5; r-=math.floor(r); seen.append((x,y)); out.append([round(x,1),round(y,1),round(a%(2*math.pi),2),2 if l>5.3 and r<.35 else 1 if l>4.9 or r<.4 else 0,c])
p='/home/user/sf/site/data/street.json'; d=json.load(open(p)); d['cars']=out; json.dump(d,open(p,'w'),separators=(',',':')); print(len(T),'tiles',len(C),'found',len(out),'cars kept',sum(o[4]<0 for o in out),'under trees')
