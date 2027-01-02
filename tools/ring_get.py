"""The city around the detailed area, step 1: every building outline of the city's 2010 survey (data.sf.gov ynuv-fyni), and what Overture Maps knows
beyond it (newer buildings, piers), as plain polygons in local metres -> raw/ring/foot.pkl, raw/ring/ov.pkl. Run from raw/."""
import json,pickle,sys,os,time,urllib.request,urllib.parse,numpy as np
from concurrent.futures import ThreadPoolExecutor
M=np.array(json.load(open('fit.json'))); xy=lambda c:(lambda a:np.c_[a[:,0]+122.407,a[:,1]-37.789,np.ones(len(a))]@M)(np.asarray(c,float)[:,:2])
LA0,LA1,LO0,LO1=37.745,37.830,-122.46,-122.375; K=6
def part(ij):
    i,j=ij; a=lambda k,p,q,n:p+(q-p)*k/n; s,n,w,e=a(i,LA0,LA1,K),a(i+1,LA0,LA1,K),a(j,LO0,LO1,K),a(j+1,LO0,LO1,K); R={}
    for off in range(0,10**6,10000):
        q={'$select':'area_id,gnd_min_m,hgt_median_m,hgt_maxcm,peak_1st_m,shape','$where':f'within_box(shape,{n},{w},{s},{e})','$order':'area_id','$limit':10000,'$offset':off}
        for t in range(4):
            try: L=json.load(urllib.request.urlopen(urllib.request.Request('https://data.sf.gov/resource/ynuv-fyni.json?'+urllib.parse.urlencode(q),headers={'User-Agent':'footprints/1.0'}),timeout=90)); break
            except Exception as x: print(ij,x); time.sleep(3)
        for r in L:
            if 'shape' in r and 'hgt_median_m' in r: R[r['area_id']]=(float(r['gnd_min_m']),float(r['hgt_median_m']),float(r.get('hgt_maxcm',0))/100,[xy(p[0]).round(2) for p in r['shape']['coordinates']])
        if len(L)<10000: return R
if __name__=='__main__':
    t=time.time(); F={}
    with ThreadPoolExecutor(8) as ex:
        for R in ex.map(part,[(i,j) for i in range(K) for j in range(K)]): F.update(R)
    pickle.dump(F,open('ring/foot.pkl','wb')); print(len(F),'outlines',round(time.time()-t),'s')
