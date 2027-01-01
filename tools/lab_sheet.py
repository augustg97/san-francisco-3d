# sheets of pictures with the reader's marks and a ruler, for correcting by hand (tools/lab/fix*.txt) -> /tmp/lab2
import json,os,cv2,numpy as np,random,sys; sys.path.insert(0,'/home/user/sf/tools')
R='/home/user/sf/raw/'; G=json.load(open(R+'groups.json')); C='wbdsatfgcm'; random.seed(int(sys.argv[1])); out=sys.argv[2]
B={'C':lambda x,y:-330<=x<130 and y>=180,'U':lambda x,y:-330<=x<130 and -420<=y<180,'F':lambda x,y:x>=130 and y>x*1.0-620,'S':lambda x,y:x>=-330}; N=dict(C=8,U=11,F=17,S=14); H={k:[] for k in B}; have=set(open(R+'lab_done.txt').read().split()) if os.path.exists(R+'lab_done.txt') else set()
for f in os.listdir(R+'rc_meta'):
    i=int(f[:-5]); g=G[i]; x=(g['a'][0]+g['e'][0])/2; y=(g['a'][1]+g['e'][1])/2
    if x<-330 or str(i) in have: continue
    for j,m in enumerate(json.load(open(R+'rc_meta/'+f))):
        im=R+f'rc2/{i}_{m[0]}_{m[1]}.jpg'
        if os.path.exists(im): H[next(n for n,q in B.items() if q(x,y))].append((i,j,m[0],m[1]))
J={}; T=[]
if len(sys.argv)>3:   # marks of another reader: lab_sheet.py <seed> <folder> <run name> [pictures per neighborhood]
    src=open('/home/user/sf/tools/fr_det.py').read().split('while 1:')[0]; W0=sys.argv[3]; keep=sys.argv; sys.argv=['x',W0,'4']; ns={}; exec(src,ns); sys.argv=keep; PRED=ns['predict']
    if len(sys.argv)>4: N={k:int(sys.argv[4]) for k in N}
for h in B:
    random.shuffle(H[h]); n=0; seen=set()
    for i,j,s,k in H[h]:
        if n>=N[h]: break
        if i in seen: continue
        im=cv2.imread(R+f'rc2/{i}_{s}_{k}.jpg'); hh,ww=im.shape[:2]
        if hh<330 or ww<330 or hh>1100 or ww/hh>2.2: continue
        g=cv2.cvtColor(im,6); 
        if cv2.Laplacian(g,3).var()<250 or g.mean()<55: continue
        hs=cv2.cvtColor(im,40); green=((hs[...,0]>33)&(hs[...,0]<85)&(hs[...,1]>70)).mean()
        if green>.18: continue
        sc=min(620/hh,900/ww,1.6); v=cv2.resize(im,None,fx=sc,fy=sc,interpolation=3 if sc<1 else 1); u0,z1=[(m[2],m[3]) for m in [json.load(open(R+f'rc_meta/{i}.json'))[j]]][0]
        P=[]
        if len(sys.argv)>3: P=[[int(c),*[float(v)*sc for v in b],float(q)] for b,c,q in PRED(im) if q>.3]
        for d in [] if len(sys.argv)>3 else json.load(open(R+f'fdet/{i}.json')):
            if d[0]==j and d[2]>.3: P.append([d[1],(d[3]-u0)/.02*sc,(z1-d[6])/.02*sc,(d[4]-u0)/.02*sc,(z1-d[5])/.02*sc,d[2]])
        for q,(c,x0,y0,x1,y1,_) in enumerate(P):
            col=[(0,255,0),(255,120,0),(0,0,255),(255,255,0),(0,200,255),(255,0,255),(0,120,255),(180,180,255),(255,255,255),(60,60,160)][c]; cv2.rectangle(v,(int(x0),int(y0)),(int(x1),int(y1)),col,1); cv2.putText(v,f'{q}'+('' if c==0 else C[c]),(int(x0)+2,int(y0)+11),0,.38,(0,0,0),3); cv2.putText(v,f'{q}'+('' if c==0 else C[c]),(int(x0)+2,int(y0)+11),0,.38,col,1)
        b=np.full((v.shape[0]+34,v.shape[1]+34,3),30,'uint8'); b[34:,34:]=v; cv2.putText(b,f'{i}_{s}_{k}',(40,12),0,.45,(255,255,255),1)
        for a in range(0,v.shape[1],50): cv2.putText(b,str(a),(34+a,30),0,.36,(255,255,255),1); b[34:,34+a]=(b[34:,34+a]*.65+80).astype('uint8')
        for a in range(0,v.shape[0],50): cv2.putText(b,str(a),(2,38+a),0,.36,(255,255,255),1); b[34+a,34:]=(b[34+a,34:]*.65+80).astype('uint8')
        T.append(b); J[f'{i}_{s}_{k}']=dict(s=sc,p=P); seen.add(i); n+=1
json.dump(J,open(out+'/marks.json','w')); T.sort(key=lambda t:-t.shape[0]); pages=[]; rows=[]; row=[]; W=0
for t in T:
    if W+t.shape[1]>1900 and row: rows.append(row); row=[]; W=0
    row.append(t); W+=t.shape[1]
rows.append(row)
for p in range(0,len(rows),2):
    r2=rows[p:p+2]; o=np.zeros((sum(max(t.shape[0] for t in r) for r in r2),1900,3),'uint8'); y=0
    for r in r2:
        x=0
        for t in r: o[y:y+t.shape[0],x:x+t.shape[1]]=t[:,:1900-x]; x+=t.shape[1]
        y+=max(t.shape[0] for t in r)
    cv2.imwrite(f'{out}/p{p//2}.jpg',o,[1,88])
print(len(T),'pictures',(len(rows)+1)//2,'pages')
