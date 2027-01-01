# what stays the same in every photo of one camera rig (car roof, helmet, logo) -> raw/rig_<tag>.png, white = usable
import sys; sys.path.insert(0,'/home/user/sf/tools')
from pano import *; import random,datetime
from multiprocessing import Pool
tag=sys.argv[1]; WHO,_,DT=tag.partition('@')
L=[q for q in json.load(open(R+'mly_pilot.json')) if (q.get('creator')or{}).get('username')==WHO and str(datetime.date.fromtimestamp(q['captured_at']/1000)).startswith(DT) and os.path.exists(R+'mly/'+q['id']+'.jpg')]; random.seed(1); random.shuffle(L)
def f(q): return cv2.resize(cv2.imread(R+'mly/'+q['id']+'.jpg',cv2.IMREAD_REDUCED_COLOR_4),(1920,960),interpolation=cv2.INTER_AREA)[480:].astype(np.float32)
if __name__=='__main__':
    with Pool(4) as P: S=np.stack(P.map(f,L[:48]))
    med=np.median(S,0); mad=np.median(np.abs(S-med),0).mean(-1); cv2.imwrite(f'/tmp/s/rig_{tag}.jpg',np.vstack([med,np.dstack([np.clip(mad*5,0,255)]*3)])); np.save(R+f'rigmad_{tag}.npy',mad); print(tag,len(S),np.percentile(mad,[5,50,95]))
