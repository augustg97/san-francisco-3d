# yard crops to name by hand: 64 m squares where most ground is neither street nor building. -> raw/yd/lab.json, /tmp/s/yl<n>.jpg
import sys,os,json; sys.path.insert(0,'/home/user/sf/tools'); from yd_lib import *; from multiprocessing import Pool
W=512
def lift(a): # open up the shadows
    f=a.astype(np.float32)+1; l=f.mean(2); b=cv2.GaussianBlur(cv2.erode(l,np.ones((3,3)))*.5+l*.5,(0,0),8); k=np.clip(118/b,.8,4.6)**.85; return np.clip(f*k[...,None],0,255).astype(np.uint8)
def masks(t): a=(foot(*t)>0)|(street(*t)>0); return ~a
def cand(t):
    m=masks(t).astype(np.float32); o=[]
    for u in range(0,N-W,304):
        for v in range(0,N-W,304): o.append((float(m[v:v+W,u:u+W].mean()),t[0],t[1],u,v))
    return o
def draw(im,m,path):
    c=cv2.resize(im,(896,896),interpolation=cv2.INTER_CUBIC); k=cv2.resize(m.astype(np.uint8),(896,896),interpolation=cv2.INTER_NEAREST); c[k==0]=c[k==0]//3+160
    for q in range(8,64,8): z=q*14; cv2.line(c,(z,0),(z,895),(0,255,255),1); cv2.line(c,(0,z),(895,z),(0,255,255),1); cv2.putText(c,str(q),(z+2,11),0,.42,(0,0,255),1,16); cv2.putText(c,str(q),(2,z-3),0,.42,(0,0,255),1,16)
    cv2.imwrite(path,c)
if __name__=='__main__':
    import glob,re,random; os.makedirs(R+'yd',exist_ok=True); ts=[tuple(map(int,re.findall(r'(\d+)_(\d+)_C',f)[0])) for f in glob.glob(R+'st/*_C.png')]
    with Pool(4) as P: C=[x for o in P.imap_unordered(cand,ts) for x in o]
    json.dump(C,open(R+'yd/cand.json','w')); print(len(C),np.percentile([c[0] for c in C],[10,50,90]))
