# turn hand marks (tools/lab/*.txt) into a training set
import glob,json,os,cv2,random,re
R='raw/'; C='wbdsatfgcm'; S=json.load(open('/tmp/labscale.json')); D=R+'ds/'; L={}
for f in sorted(glob.glob('tools/lab/*.txt')):
    k=None
    for ln in open(f):
        ln=ln.strip()
        if re.fullmatch(r'\d+',ln): k=ln; L.setdefault(k,[])
        elif ln:
            c,rest=ln[0],ln[2:]
            for g in rest.split(';'):
                g=g.strip()
                if not g: continue
                xs,ys=g.split('/')
                for x in xs.split(','):
                    for y in ys.split(','):
                        a,b=map(float,x.split('-')); p,q=map(float,y.split('-')); assert b>a and q>p,(k,g); L[k].append((C.index(c),a,p,b,q))
for k in ('7643','5723'): L[k]=[]
del L['7643']; L.pop('669',None); L.pop('8440',None)
os.system('rm -rf '+D); [os.makedirs(D+a+'/'+b) for a in('images','labels') for b in('train','val')]
ks=sorted(L,key=int); val=set(random.Random(4).sample(ks,8)); n=0; thumbs=[]
for k in ks:
    im=cv2.imread(f'{R}rc/{k}_0.jpg'); h,w=im.shape[:2]; s=S[k]; p='val' if k in val else 'train'; o=[]
    v=im.copy()
    for c,a,b,x,y in L[k]:
        a,b,x,y=max(0,a/s),max(0,b/s),min(w,x/s),min(h,y/s); o.append('%d %.5f %.5f %.5f %.5f'%(c,(a+x)/2/w,(b+y)/2/h,(x-a)/w,(y-b)/h)); n+=1
        cv2.rectangle(v,(int(a),int(b)),(int(x),int(y)),[(0,255,0),(255,120,0),(0,0,255),(255,255,0),(0,200,255),(255,0,255),(0,120,255),(180,180,255),(255,255,255),(60,60,160)][c],3)
    cv2.imwrite(f'{D}images/{p}/{k}.jpg',im,[1,94]); open(f'{D}labels/{p}/{k}.txt','w').write('\n'.join(o)); thumbs.append((k,v))
open(D+'d.yaml','w').write('path: /home/user/sf/raw/ds\ntrain: images/train\nval: images/val\nnames: [window,bay,door,shop,awning,sign,fire,garage,cornice,tiles]\n')
print(len(ks),n,sorted(val))
import numpy as np
H=520
for q in range(0,len(thumbs),20):
    rows=[];row=[];W=0
    for k,v in thumbs[q:q+20]:
        t=cv2.resize(v,None,fx=H/v.shape[0],fy=H/v.shape[0],interpolation=3); cv2.putText(t,k,(5,20),0,.7,(0,0,255),2)
        if W+t.shape[1]>2000 and row: rows.append(row); row=[];W=0
        row.append(t); W+=t.shape[1]
    rows.append(row); out=np.zeros((H*len(rows),2000,3),'uint8')
    for i,r in enumerate(rows):
        x=0
        for t in r: t=t[:, :2000-x]; out[i*H:i*H+H,x:x+t.shape[1]]=t; x+=t.shape[1]
    cv2.imwrite(f'/tmp/s/chk{q//20}.jpg',out)
