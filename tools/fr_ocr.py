# reads the lettering on the ground floors -> raw/ocr/<front>.json [[text, score, u0, u1, z0, z1], ...]
import sys,json,os,glob,time,cv2,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); from pano import R
from concurrent.futures import ProcessPoolExecutor
G=json.load(open(R+'groups.json')); os.makedirs(R+'ocr',exist_ok=True); E=None
def job(i):
    global E
    if E is None:
        cv2.setNumThreads(1); from rapidocr_onnxruntime import RapidOCR; E=RapidOCR(intra_op_num_threads=1,inter_op_num_threads=1)
    try:
        out=[]; det=json.load(open(R+f'fdet/{i}.json')); M=json.load(open(R+f'rc_meta/{i}.json')); best={}
        if not any(d[1] in(3,4,5) and d[2]>.25 for d in det): json.dump([],open(R+f'ocr/{i}.json','w')); return 0
        for m in M:  # the newest sharp picture of each piece
            r=(-(m[7]=='marker_geo1'),-m[8]); 
            if m[0] not in best or r<best[m[0]][0]: best[m[0]]=(r,m)
        g=G[i]
        for _,m in best.values():
            f=R+f'rc2/{i}_{m[0]}_{m[1]}_g.jpg'; im=cv2.imread(f)
            if im is None: continue
            z1=np.arange(g['g1']+6.5,g['g0']-.3,-.0125)[0]; r,_=E(im)
            for q,t,c in r or []:
                q=np.array(q,float); u0,y0=q.min(0); u1,y1=q.max(0); out.append([t,round(float(c),2),*[round(float(v),2) for v in(m[2]+u0*.0125,m[2]+u1*.0125,z1-y1*.0125,z1-y0*.0125)]])
        json.dump(out,open(R+f'ocr/{i}.json','w'),ensure_ascii=False); return len(out)
    except Exception as ex: return repr(ex)[:100]
if __name__=='__main__':
    n=int(sys.argv[1]) if len(sys.argv)>1 else 4; t=time.time(); I=[int(os.path.basename(f)[:-5]) for f in glob.glob(R+'fdet/*.json') if not os.path.exists(R+'ocr/'+os.path.basename(f))]; print(len(I),flush=True)
    with ProcessPoolExecutor(n) as P:
        for k,r in enumerate(P.map(job,I,chunksize=4)):
            if isinstance(r,str) and k<50: print(I[k],r)
            if k%200==199: print(k+1,'%.0fs'%(time.time()-t),flush=True)
