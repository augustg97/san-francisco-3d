# hanging signs set in type from the readings: redraws their faces inside site/real/b0/b1.webp;  sg_blade.py | sg_blade.py look
from sg_type import *
W='/home/user/sf/site/real/'; D='/home/user/sf/site/data/blades.json'; BK=R+'blade/drawn/'; os.makedirs(BK,exist_ok=True); import shutil
b=json.load(open(D)); a=json.load(open(R+'blade/blades.json'))
for k in range(b['n']):
    if not os.path.exists(BK+f'b{k}.webp'): shutil.copy(W+f'b{k}.webp',BK+f'b{k}.webp')
B=[cv2.imread(BK+f'b{k}.webp',-1) for k in range(b['n'])]; answers(); n=0; S_=[]; done={}
for i,(q,p) in enumerate(zip(b['s'],a['s'])):
    for s,k in(('l',8),('r',9)):
        r=q[k]; z=ANS.get(f'B{i}{s}')
        if tuple(r) in done or z is None or z['v']!='type': continue
        ph=cv2.imread(A_+f'c/B{i}{s}_p.png'); im=B[r[0]][r[2]:r[2]+r[4],r[1]:r[1]+r[3]]; old=im.copy(); done[tuple(r)]=1; n+=1; h,w=im.shape[:2]; H,W_=ph.shape[:2]; ppm=h/(q[6]-q[5]); u=4; al=old[...,3:].astype(np.float32)/255 if old.shape[2]==4 else np.ones((h,w,1),np.float32)
        big=np.zeros((h*u,w*u,3),np.uint8); big[:]=hx(z.get('bg') or '#333333'); T=[]; QQ=[]
        for t,l,tp,rr,d,col,st,wt,it,dr in z['L']:
            bb=[l*W_/100,tp*H/100,rr*W_/100,d*H/100]; bb=snap(ph,bb,col) if dr=='h' else bb; x0,x1=max(0,bb[0]/W_),min(1,bb[2]/W_); y1,y0=1-max(0,bb[1]/H),1-min(1,bb[3]/H)
            if x1-x0<.03 or y1-y0<.01: continue
            QQ.append((t,x0*w*u,y0*h*u,x1*w*u,y1*h*u,col,st,wt,it,dr,bb))
        bd=[]   # signs in two colors: each line brings the ground it stands on, as a band across the sign
        for t,x0,y0,x1,y1,col,st,wt,it,dr,bb in QQ:
            v=ph[int(max(0,bb[1])):int(bb[3])+1,int(max(0,bb[0])):int(bb[2])+1].reshape(-1,ph.shape[2])[:,:3].astype(np.float32)
            if len(v)<20: continue
            dc=np.linalg.norm(v-hx(col),axis=1); g=np.median(v[dc>=np.percentile(dc,60)],0); gc='#%02x%02x%02x'%tuple(int(c) for c in g[::-1])
            if far(gc,z.get('bg') or '#333333')>26 and far(gc,col)>20 and dr=='h': bd.append([y0-.22*(y1-y0),y1+.22*(y1-y0),g])
        bd.sort(key=lambda q:-q[1])
        for m_ in range(len(bd)-1):
            if np.linalg.norm(bd[m_][2]-bd[m_+1][2])<45 and bd[m_][0]-bd[m_+1][1]<.12*h*u: bd[m_][0]=min(bd[m_][0],bd[m_+1][1]-1)
        for lo,hi_,g in bd:
            if hi_>.9*h*u: hi_=h*u+1
            if lo<.1*h*u: lo=-1
            cv2.rectangle(big,(0,int(h*u-hi_)),(w*u,int(h*u-lo)),[float(c) for c in g],-1)
        for t,x0,y0,x1,y1,col,st,wt,it,dr,bb in QQ:
            stk=int(dr=='v' and len(t.replace(' ',''))>1); k_=None if ODD.search(t) else face(t,st,wt,x1-x0,y1-y0,stk)
            if k_ is None: continue
            O=setline(t,k_,int(bool(it)),stk,x0,y0,x1,y1); cv2.fillPoly(big,[np.round(np.c_[o[:,0],h*u-o[:,1]]*16).astype(np.int32) for o in O],[float(c) for c in hx(col)],cv2.LINE_AA,4)
        new=cv2.resize(big,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)
        for l,tp,rr,d in z.get('K') or []:   # emblems stay as drawn
            x0,x1,y0,y1=int(l*w/100),int(np.ceil(rr*w/100)),int(tp*h/100),int(np.ceil(d*h/100)); new[y0:y1,x0:x1]=old[y0:y1,x0:x1,:3]
        im[...,:3]=np.clip(new,0,255).astype(np.uint8); S_.append((f'B{i}{s}',ph,old,im.copy()))
for k in range(b['n']): cv2.imwrite(W+f'b{k}.webp',B[k],[cv2.IMWRITE_WEBP_QUALITY,88])
print(n,'faces set',[os.path.getsize(W+f'b{k}.webp')//1000 for k in range(b['n'])],'KB')
c=[]
for i,ph,o,m in S_[::max(1,len(S_)//22)][:22]:
    e=np.full((330,270,3),255,np.uint8)
    for z,q in enumerate((ph,o,m)): q=q[...,:3]; s=min(86/q.shape[1],306/q.shape[0]); q=cv2.resize(q,(max(2,int(q.shape[1]*s)),max(2,int(q.shape[0]*s))),interpolation=cv2.INTER_AREA); e[20:20+q.shape[0],2+z*89:2+z*89+q.shape[1]]=q
    cv2.putText(e,i,(3,15),0,.5,(0,0,200),1,16); c.append(e)
while len(c)%11: c.append(np.full((330,270,3),255,np.uint8))
if c: cv2.imwrite('/tmp/s/bl.jpg',np.vstack([np.hstack(c[z:z+11]) for z in range(0,len(c),11)]))
