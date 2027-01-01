# writes the newly set signs into site/data/fronts.json;  sg_put.py (all)  |  sg_put.py look <n>  (n random signs: photo, old, new -> /tmp/s/sg.jpg)
import sys,gzip,base64; from sg_type import *; from multiprocessing import Pool
P='/home/user/sf/site/data/fronts.json'; BK=R+'ss/fronts_before.json'
if not os.path.exists(BK): import shutil; shutil.copy(P,BK)
L=json.loads(gzip.decompress(base64.b64decode(json.load(open(BK))['z']))); LS={}; [LS.setdefault(x[0].split('-')[0],[]).append(x) for x in json.load(open(A_+'list.json'))]
def job(f):
    k=str(f['k']); o=[]; p=R+f'hi/{k}.webp'
    if k not in LS or not os.path.exists(p): return o
    if not any(answers().get(x[0],{}).get('v') in('type','none') for x in LS[k]): return o
    im=cv2.imread(p); lo,hi,_=json.load(open(R+f'hi/{k}.json'))
    for x in LS[k]:
        j=int(x[0].split('-')[1]); r=art(x,f['x'][j][7],(im,lo,hi))
        if r is not None: o.append((x[0],*r))
    return o
if __name__=='__main__':
    answers()
    if sys.argv[1:2]==['look']:
        rs=np.random.default_rng(int(sys.argv[3]) if len(sys.argv)>3 else 0); by={str(f['k']):f for f in L}; ids=[x for v in LS.values() for x in v if ANS.get(x[0],{}).get('v')=='type']; c=[]
        for q in rs.permutation(len(ids))[:int(sys.argv[2])]:
            x=ids[q]; k,j=x[0].split('-'); r=next((r for r in job(by[k]) if r[0]==x[0]),None)
            if not r: continue
            a,b=cv2.imread(A_+f'c/{x[0]}_p.png'),cv2.imread(A_+f'c/{x[0]}_d.png'); d=raster(r[1],x[5]-x[4],x[7]-x[6],r[2]); e=np.full((150,930,3),255,np.uint8)
            for z,i in enumerate((a,b,d)):
                if i is None: continue
                s=min(304/i.shape[1],126/i.shape[0]); i=cv2.resize(i,(max(2,int(i.shape[1]*s)),max(2,int(i.shape[0]*s))),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC); e[20:20+i.shape[0],3+z*310:3+z*310+i.shape[1]]=i
            cv2.putText(e,x[0]+' '+x[2]+' '+x[3],(4,15),0,.5,(0,0,200),1,16); c.append(e)
        while len(c)%2: c.append(np.full((150,930,3),255,np.uint8))
        cv2.imwrite('/tmp/s/sg.jpg',np.vstack([np.hstack(c[z:z+2]) for z in range(0,len(c),2)]),[1,88]); sys.exit()
    n=0; at={}
    with Pool(4) as Q:
        for o in Q.imap_unordered(job,L,chunksize=40):
            for i,a,b,c in o: at[i]=(a,b,c)
    for f in L:
        for j,x in enumerate(f.get('x',[])):
            r=at.get(f"{f['k']}-{j}")
            if r is None: continue
            x[7]=r[0]; x[6]=r[1]; n+=1
            if x[0]=='sg': x[1]=r[2]
    z=base64.b64encode(gzip.compress(json.dumps(L,separators=(',',':'),ensure_ascii=False).encode(),9,mtime=0)).decode(); json.dump(dict(z=z),open(P,'w')); print(n,'signs set,',len(z)//1000,'KB, was',os.path.getsize(BK)//1000)
