# every lettered sign and awning on the page with its photo and its drawing side by side -> raw/ss/list.json, raw/ss/c/<id>_p.png / _d.png ; ss_list.py
import json,gzip,base64,os,sys,cv2,numpy as np,re; from multiprocessing import Pool
R='/home/user/sf/raw/'; OUT=R+'ss/'; os.makedirs(OUT+'c',exist_ok=True)
L=json.loads(gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z'])))
hx=lambda c:tuple(int(c[i:i+2],16) for i in(5,3,1))
def draw(w,h,A,bg,ppm=160):
    k=ppm*.004; im=np.zeros((max(2,int(h*ppm)),max(2,int(w*ppm)),3),np.uint8); im[:]=hx(bg)
    for q in A:
        if q[0]=='t':
            s=max(.3,q[4]*k/24); cv2.putText(im,re.sub(r'[^ -~]','?',q[1]),(int((q[2]-q[5]/2)*k),int(h*ppm-(q[3]-q[4]/2)*k)),0,s*.9,hx(q[6]),max(1,int(s*2)),16); continue
        P=[]
        for r in q[1]:
            a=b=0; p=[]
            for i in range(0,len(r),2): a+=r[i]; b+=r[i+1]; p.append([a*k,h*ppm-b*k])
            P.append(np.round(np.array(p)*16).astype(np.int32))
        cv2.fillPoly(im,P,hx(q[0]),16,4)
    return im
def job(f):
    k=f['k']; o=[]; p=R+f'hi/{k}.webp'; im=cv2.imread(p) if os.path.exists(p) else None
    if im is not None: lo,hi,_=json.load(open(R+f'hi/{k}.json'))
    src=next((json.load(open(p)) for p in(R+f'sign2/{k}.json',R+f'sign/{k}.json') if os.path.exists(p)),{'aw':[],'sg':[]})
    for j,x in enumerate(f.get('x',[])):
        if x[0] not in('cl','sg'): continue
        u0,u1,z0,z1=x[1:5] if x[0]=='cl' else x[2:6]; A=x[7] if x[0]=='cl' else x[7]; bg=x[6] if x[0]=='cl' else x[6]
        if not A: continue
        id_=f'{k}-{j}'; tx=next((a[7] for a in(src['aw'] if x[0]=='cl' else src['sg']) if abs((a[0] if x[0]=='cl' else a[1])-u0)<.06 and len(a)>7),[]); ys=[]
        for q in A:
            if q[0]=='t': ys.append(q[4]); continue
            for r in q[1]: c=np.cumsum(np.array(r[1::2])); ys.append(float(c.max()-c.min()))
        o.append([id_,f['b'],x[0],x[1] if x[0]=='sg' else '',u0,u1,z0,z1,bg,tx,sum(len(q[1]) for q in A if q[0]!='t'),round(float(np.median(ys))*.004,3) if ys else 0,sum(q[0]=='t' for q in A)])
        d=draw(u1-u0,z1-z0,A,bg); cv2.imwrite(OUT+f'c/{id_}_d.png',d)
        if im is not None:
            m=.12; a,b=int(max(0,(u0-m)*80)),int(min(im.shape[1],(u1+m)*80)); c,e=int(max(0,(hi-z1-m)*80)),int(min(im.shape[0],(hi-z0+m)*80))
            if b-a>4 and e-c>4: cv2.imwrite(OUT+f'c/{id_}_p.png',im[c:e,a:b])
    return o
if __name__=='__main__':
    with Pool(4) as p: O=[y for x in p.imap(job,L,chunksize=50) for y in x]
    json.dump(O,open(OUT+'list.json','w'),ensure_ascii=False); a=np.array([x[11] for x in O]); print(len(O),'letter height m',np.percentile(a,[10,25,50,75,90])); print('chinese',sum(bool(re.search('[\u4e00-\u9fff]',''.join(x[9]))) for x in O),'no photo',sum(not os.path.exists(OUT+f'c/{x[0]}_p.png') for x in O))
