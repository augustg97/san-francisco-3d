# finds windows, bays, doors... in the pictures of the fronts -> raw/det/<front>.json [[picture, class, score, u0, u1, z0, z1], ...] on the footprint line
import sys,json,os,glob,time,cv2,numpy as np; import openvino as ov; cv2.setNumThreads(1)
R='/home/user/sf/raw/'; W=sys.argv[1]; OUT='fdet_'+W; os.makedirs(R+OUT,exist_ok=True); NT=int(sys.argv[2]) if len(sys.argv)>2 else 1; M_=ov.Core().compile_model(R+f'ml/run/{W}/weights/best_openvino_model/best.xml','CPU',{'INFERENCE_NUM_THREADS':NT,'INFERENCE_PRECISION_HINT':os.environ.get('PREC','bf16'),'ENABLE_CPU_PINNING':False,'PERFORMANCE_HINT':'LATENCY'}); PART=[int(v) for v in sys.argv[4].split('/')] if len(sys.argv)>4 else [0,1]; idle=0
G=json.load(open(R+'groups.json')); CX,CY=map(float,os.environ.get('CXY','-920,170').split(','))
def predict(p,conf=.12,iou=.5):
    h,w=p.shape[:2]; r=min(960/h,960/w); nh,nw=round(h*r),round(w*r); H,W_=int(np.ceil(nh/32)*32),int(np.ceil(nw/32)*32); t=(H-nh)//2; l=(W_-nw)//2; x=np.full((H,W_,3),114,'uint8'); x[t:t+nh,l:l+nw]=cv2.resize(p,(nw,nh),interpolation=cv2.INTER_LINEAR)
    y=M_((x[:,:,::-1].transpose(2,0,1)[None]/255.).astype('f4'))[0][0].T; s=y[:,4:]; c=s.argmax(1); q=s.max(1); k=q>conf; y,c,q=y[k],c[k],q[k]
    if not len(y): return []
    b=np.c_[y[:,0]-y[:,2]/2-l,y[:,1]-y[:,3]/2-t,y[:,2],y[:,3]]/r; k=np.array(cv2.dnn.NMSBoxesBatched(b.tolist(),q.tolist(),c.tolist(),conf,iou)).reshape(-1).astype(int)
    return [((max(0,b[i,0]),max(0,b[i,1]),min(w,b[i,0]+b[i,2]),min(h,b[i,1]+b[i,3])),c[i],q[i]) for i in k]
def slices(im):
    # pieces of at most 1000 px high so that small parts stay readable
    h,w=im.shape[:2]
    if h<=1150: return [(0,im)]
    n=int(np.ceil((h-150)/850)); return [(int(i*(h-1000)/(n-1)),im[int(i*(h-1000)/(n-1)):int(i*(h-1000)/(n-1))+1000]) for i in range(n)]
while 1:
    T=[f for f in glob.glob(R+'rc_meta/*.json') if int(os.path.basename(f)[:-5])%PART[1]==PART[0] and not os.path.exists(R+OUT+'/'+os.path.basename(f))]
    if not T:
        idle+=1
        if idle>int(sys.argv[3] if len(sys.argv)>3 else 1): break
        time.sleep(30); continue
    idle=0; T.sort(key=lambda f:np.hypot(G[int(os.path.basename(f)[:-5])]['a'][0]-CX,G[int(os.path.basename(f)[:-5])]['a'][1]-CY)); t=time.time()
    for n,f in enumerate(T[:400]):
        i=os.path.basename(f)[:-5]; out=[]
        for j,(s,k,u0,z1,*_) in enumerate(json.load(open(f))):
            im=cv2.imread(R+f'rc2/{i}_{s}_{k}.jpg')
            if im is None: continue
            P=slices(im)
            for y0,p in P:
                for b,c,q in predict(p):
                    if len(P)>1 and (b[1]<3 and y0>0 or b[3]>p.shape[0]-3 and y0+p.shape[0]<im.shape[0]): continue
                    out.append([j,int(c),round(float(q),2),*[round(float(v),3) for v in (u0+b[0]*.02,u0+b[2]*.02,z1-(y0+b[3])*.02,z1-(y0+b[1])*.02)]])
        json.dump(out,open(R+OUT+f'/{i}.json','w'),separators=(',',':'))
        if n%50==49: print(n+1,len(T),'%.0fs'%(time.time()-t),flush=True)
