# City lidar (USGS 3DEP, San Francisco 2023) for our area -> raw/ept/*.laz
import json,math,os,sys,urllib.request,concurrent.futures as cf
U='https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanFrancisco_1_B23/'; O='/home/user/sf/raw/ept/'
sys.path.insert(0,'/home/user/sf/tools'); os.chdir('/home/user/sf/raw')
import numpy as np
M=np.array(json.load(open('fit.json'))); Mi=np.linalg.inv(M[:2])
def merc(x,y): ll=(np.array([x,y])-M[2])@Mi; lo,la=ll[0]-122.407,ll[1]+37.789; return 6378137*math.radians(lo),6378137*math.log(math.tan(math.pi/4+math.radians(la)/2))
c=[merc(x,y) for x in(-1420,1720) for y in(-1070,1200)]; X0,X1=min(p[0] for p in c),max(p[0] for p in c); Y0,Y1=min(p[1] for p in c),max(p[1] for p in c)
B=json.loads(urllib.request.urlopen(U+'ept.json').read())['bounds']; S=B[3]-B[0]
def get(u):
    for k in range(5):
        try: return urllib.request.urlopen(U+u,timeout=60).read()
        except Exception as e: err=e
    raise err
def hit(k):
    d,x,y,z=map(int,k.split('-')); s=S/2**d; return B[0]+x*s<X1 and B[0]+(x+1)*s>X0 and B[1]+y*s<Y1 and B[1]+(y+1)*s>Y0
def walk(k):
    h=json.loads(get(f'ept-hierarchy/{k}.json')); out={}; sub=[]
    for q,n in h.items():
        if not hit(q): continue
        if n==-1: sub.append(q)
        else: out[q]=n
    with cf.ThreadPoolExecutor(16) as ex:
        for r in ex.map(walk,sub): out.update(r)
    return out
if __name__=='__main__':
    H=walk('0-0-0-0'); json.dump(H,open('ept_h.json','w')); import collections
    c=collections.Counter(); n=collections.Counter()
    for k,v in H.items(): d=int(k.split('-')[0]); c[d]+=v; n[d]+=1
    for d in sorted(c): print(d,n[d],c[d],'spacing m',round(S/128/2**d*.79,3))
