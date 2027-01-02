"""The city around, step 3: distance-to-curb picture of its streets and its trees -> site/real/ring_st.webp, site/real/ring_tr.bin. Run from raw/ after ring.py.
Streets: city centre lines (data.sf.gov 3psu-pn9h), width by class. Trees: the city's street tree list (tkzw-k3nq), and in parks and yards dark green spots of the federal aerial."""
import json,gzip,time,urllib.request,urllib.parse,numpy as np,cv2,pickle
from concurrent.futures import ThreadPoolExecutor
from ring_get import xy
AX,AY,AW,AH=json.load(open('../site/real/far.json'))['m']; t0=time.time(); B='latitude between 37.745 and 37.83 and longitude between -122.46 and -122.375'
def get(ds,q):
    for t in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f'https://data.sf.gov/resource/{ds}.json?'+urllib.parse.urlencode(q),headers={'User-Agent':'streets/1.0'}),timeout=90))
        except Exception as x: print(x); time.sleep(3)
with ThreadPoolExecutor(6) as ex:
    S=ex.submit(get,'3psu-pn9h',{'$select':'classcode,layer,line,streetname','$where':'active=true AND within_box(line,37.832,-122.462,37.743,-122.373)','$limit':30000})
    R=list(ex.map(lambda o:get('tkzw-k3nq',{'$select':'latitude,longitude,dbhrange,mapdbh,species','$where':B,'$order':'treeid','$limit':20000,'$offset':o}),range(0,80000,20000))); S=S.result()
R=[r for q in R for r in q]; print(len(S),'street pieces',len(R),'street trees',round(time.time()-t0),'s')
# streets at 1.2 m, then distance to the curb at 2.43 m
k=3; W,H=1536*k,1944*k; sx,sy=W/AW,H/AH; I=np.zeros((H,W),np.uint8); row=np.zeros((H,W),np.uint8); import collections; print(collections.Counter((s.get('classcode'),s.get('layer')) for s in S).most_common(14))
for s in S:
    if 'line' not in s or s.get('layer') in('PAPER','Paper_fwys','Paper_water','PARKS','Pseudo','UPROW_PAPER') : continue
    w={'1':17,'2':17,'3':15.5,'4':13.5,'5':11.6,'6':8}.get(s.get('classcode'),5.5); c=s['line']['coordinates']
    for L in (c if s['line']['type']=='MultiLineString' else [c]):
        p=xy(L); q=np.c_[(p[:,0]-AX)*sx,(AY+AH-p[:,1])*sy]; cv2.polylines(I,[np.round(q*16).astype(np.int32)],False,255,max(1,round(w*sx)),cv2.LINE_8,4)
d=cv2.distanceTransform(I,cv2.DIST_L2,5)-cv2.distanceTransform(255-I,cv2.DIST_L2,5); d=d/sx; small=cv2.resize(d,(1536*2,1944*2),interpolation=cv2.INTER_AREA); cv2.imwrite('../site/real/ring_st.webp',np.clip(128+small*12,0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,82])
# trees
T=[]; p=xy([[float(r['longitude']),float(r['latitude'])] for r in R]); rng=np.random.default_rng(4)
for (x,y),r in zip(p,R):
    db=float(r.get('mapdbh') or 0) or 6; palm='alm' in r.get('species',''); T.append((x,y,np.clip(1.3+db**.62*.42,1.5,5.2)*(.8 if palm else 1)))
n0=len(T); im=cv2.imread('../site/real/mid.jpg').astype(np.float32); h,w=im.shape[:2]; im=cv2.GaussianBlur(im,(0,0),.8); b_,g_,r_=im[...,0],im[...,1],im[...,2]; grn=(g_-np.maximum(r_,b_)>7)&(im.mean(2)<80)
j=json.load(open('../site/real/ring.json')); Z=np.frombuffer(gzip.decompress(open('../site/real/ring.bin','rb').read())[j['n']*12:],'<i2').reshape(j['ny'],j['nx']).astype(np.float32); land=cv2.resize(Z[::-1],(w,h))>8; grn&=land
F=np.zeros((h,w),np.uint8); from shapely.geometry import Polygon
for g0,hh,hm,L in pickle.load(open('ring/foot.pkl','rb')).values():
    for c in L: cv2.fillPoly(F,[np.round(np.c_[(c[:,0]-AX)*w/AW,(AY+AH-c[:,1])*h/AH]).astype(np.int32)],255)
ds=cv2.resize(d,(w,h),interpolation=cv2.INTER_AREA); ok=grn&(F==0)&(ds<-3.5); st=9.; gx,gy=np.meshgrid(np.arange(AX,AX+AW,st),np.arange(AY,AY+AH,st)); q=np.c_[gx.ravel(),gy.ravel()]+rng.uniform(-3,3,(gx.size,2)); a=np.clip(((q[:,0]-AX)*w/AW).astype(int),0,w-1); c=np.clip(((AY+AH-q[:,1])*h/AH).astype(int),0,h-1); q=q[ok[c,a]]
T=np.array(T+[(x,y,rng.uniform(2.4,5)) for x,y in q]); m=~((T[:,0]>-1395)&(T[:,0]<1695)&(T[:,1]>-1045)&(T[:,1]<1175))&(T[:,0]>AX+AW*.01)&(T[:,0]<AX+AW*.99)&(T[:,1]>AY+AH*.01)&(T[:,1]<AY+AH*.99); T=T[m]; print(n0,'street trees,',len(q),'green spots;',len(T),'kept')
key=((T[:,1]-AY)//600).astype(int)*100+((T[:,0]-AX)//600).astype(int); o=np.lexsort((T[:,0],key)); T,key=T[o],key[o]; u,at=np.unique(key,return_index=True); v=np.stack([np.round((T[:,0]-AX)*8),np.round((T[:,1]-AY)*6.5),np.round(T[:,2]*40)]).astype('<u2')
raw=b''.join((lambda b:b[:,0].tobytes()+b[:,1].tobytes())(z.view(np.uint8).reshape(-1,2)) for z in v); z=gzip.compress(raw,9); open('../site/real/ring_tr.bin','wb').write(z)
j['tn']=len(T); j['ta']=at.tolist()+[len(T)]; json.dump(j,open('../site/real/ring.json','w'),separators=(',',':')); print(len(z)/1e3,'KB',round(time.time()-t0),'s')
